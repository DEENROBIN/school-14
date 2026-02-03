# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
import base64
import base64
import mimetypes
from datetime import timedelta
from odoo import http, fields, _
from odoo.http import request
from odoo.exceptions import UserError, AccessError

MAX_ZIP_BYTES = 10 * 1024 * 1024  # 10 MB
GRACE_HOURS = 12  # same grace window used in the portal UI


class AssignmentAPIController(http.Controller):

    # 🧩 Public route: teacher feedback file
    @http.route('/public/teacher/feedback/view/<int:line_id>', type='http', auth='public', csrf=False)
    def public_feedback_view(self, line_id, **kw):
        """Serve teacher feedback file (view)."""
        line = request.env['wsm.assignment.line'].sudo().browse(line_id)
        if not line or not line.attachment:
            return request.not_found()
        data = base64.b64decode(line.attachment)
        headers = [('Content-Type', 'application/pdf')]
        return request.make_response(data, headers)

    @http.route('/public/teacher/feedback/download/<int:line_id>', type='http', auth='public', csrf=False)
    def public_feedback_download(self, line_id, **kw):
        """Serve teacher feedback file (download)."""
        line = request.env['wsm.assignment.line'].sudo().browse(line_id)
        if not line or not line.attachment:
            return request.not_found()
        data = base64.b64decode(line.attachment)
        headers = [
            ('Content-Type', 'application/pdf'),
            ('Content-Disposition', f'attachment; filename="feedback_{line_id}.pdf"'),
        ]
        return request.make_response(data, headers)

    # 🧩 Public route: attachment viewer
    @http.route('/public/assignment/file/<int:att_id>', type='http', auth='public', csrf=False)
    def public_assignment_file(self, att_id, **kw):
        """Serve public file (teacher or student attachment)."""
        att = request.env['ir.attachment'].sudo().browse(att_id)
        if not att or not att.datas:
            return request.not_found()
        data = base64.b64decode(att.datas)
        mt = att.mimetype or 'application/octet-stream'
        headers = [('Content-Type', mt)]
        if kw.get('download'):
            headers.append(('Content-Disposition', f'attachment; filename="{att.name}"'))
        return request.make_response(data, headers)

    # 📘 Main API endpoint
    @http.route('/api/student/assignments/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_student_assignments(self, pid, **kw):
        """
        Return all assignment records for a student identified by PID.
        Public URLs for teacher/student attachments and feedback included.
        """

        # 1️⃣ Find student
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

        # 2️⃣ Fetch all assignment lines for this student
        lines = request.env['wsm.assignment.line'].sudo().search(
            [('student_id', '=', student.id)],
            order='subject_id, end_date asc, id desc'
        )

        base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url', '').rstrip('/')

        # 3️⃣ Helper: file payload (now public routes)
        def _file_payload(att):
            mt = att.mimetype or ''
            return {
                'id': att.id,
                'name': att.name or f'file_{att.id}',
                'mimetype': mt,
                'is_image': mt.startswith('image/'),
                'is_pdf': mt == 'application/pdf',
                'view_url': f"{base_url}/public/assignment/file/{att.id}",
                'download_url': f"{base_url}/public/assignment/file/{att.id}?download=1",
            }

        # 4️⃣ Group by subject
        grouped = {}
        for line in lines:
            subject_name = line.subject_id.name or 'Uncategorized'
            assignment = line.wsm_assignment_id

            # Assignment info
            desc_text = (assignment.description or '').strip() if assignment else ''
            end_date = str(line.end_date or '')
            state = line.state or 'draft'

            # Teacher attachments
            teacher_files = []
            if assignment and hasattr(assignment, 'assignment_file_ids'):
                teacher_files = [_file_payload(a) for a in assignment.assignment_file_ids.sudo()]

            # Student attachments
            student_files = request.env['ir.attachment'].sudo().search([
                ('res_model', '=', 'wsm.assignment.line'),
                ('res_id', '=', line.id),
            ])
            student_files_json = [_file_payload(a) for a in student_files]

            # Feedback file (binary field)
            feedback_info = {'has_feedback': False}
            if line.attachment:
                feedback_info = {
                    'has_feedback': True,
                    'view_url': f"{base_url}/public/teacher/feedback/view/{line.id}",
                    'download_url': f"{base_url}/public/teacher/feedback/download/{line.id}",
                }

            line_data = {
                'line_id': line.id,
                'assignment_title': assignment.name if assignment else '',
                'subject': subject_name,
                'description': desc_text,
                'state': state,
                'end_date': end_date,
                'submission_text': line.submission_text or '',
                'can_submit': state == 'draft',
                'can_resubmit': state in ('draft', 'submit'),
                'teacher_files': teacher_files,
                'student_files': student_files_json,
                'teacher_feedback': feedback_info,
                # 🆕 NEW FIELDS
                # ✅ Correct fields
                'obtained_marks': line.obtained_marks or 0.0,
                'remarks': line.remarks or '',
            }

            grouped.setdefault(subject_name, []).append(line_data)

        # 5️⃣ Rebuild JSON structure
        subject_data = [
            {'subject': subject, 'assignments': assignments}
            for subject, assignments in grouped.items()
        ]

        # 6️⃣ Final response
        return {
            'pid': pid,
            'student': {
                'id': student.id,
                'name': student.name,
                'email': student.email or '',
                'phone': student.mobile or '',
                'partner_id': student.partner_id.id if student.partner_id else None,
                'class': student.class_id.display_name if student.class_id else '',
            },
            'subjects': subject_data,
        }

    # 📥 API: Student submits assignment
    @http.route('/api/student/assignment/submit/<int:line_id>',
                type='http', auth='public', methods=['POST'], csrf=False)
    def api_student_assignment_submit(self, line_id, **post):
        import json

        # 1️⃣ PID check
        pid = post.get('pid')
        if not pid:
            return request.make_response(
                json.dumps({"error": "PID required"}),
                headers=[('Content-Type', 'application/json')]
            )

        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return request.make_response(
                json.dumps({"error": "Invalid PID"}),
                headers=[('Content-Type', 'application/json')]
            )

        # 2️⃣ Assignment line
        line = request.env['wsm.assignment.line'].sudo().browse(line_id)
        if not line or line.student_id.id != student.id:
            return request.make_response(
                json.dumps({"error": "Access denied"}),
                headers=[('Content-Type', 'application/json')]
            )

        # 3️⃣ Deadline
        if line.end_date:
            now = fields.Datetime.context_timestamp(student, fields.Datetime.now())
            end_time = fields.Datetime.context_timestamp(student, line.end_date)
            if now > end_time:
                return request.make_response(
                    json.dumps({"error": "Deadline passed"}),
                    headers=[('Content-Type', 'application/json')]
                )

        # 4️⃣ Submission text
        submission_text = (post.get('submission_text') or '').strip()

        # 5️⃣ Files
        uploaded_files = request.httprequest.files.getlist('files') or []
        new_files = []

        for upfile in uploaded_files:
            raw = upfile.read()
            name = upfile.filename
            mimetype = upfile.content_type

            new_files.append({
                'name': name,
                'datas': base64.b64encode(raw).decode(),  # <-- FIX
                'mimetype': mimetype,
            })

        # 6️⃣ Clear old if resubmitting
        if line.state != 'draft' and new_files:
            request.env['ir.attachment'].sudo().search([
                ('res_model', '=', 'wsm.assignment.line'),
                ('res_id', '=', line.id)
            ]).unlink()

        # 7️⃣ Create new attachments
        for f in new_files:
            request.env['ir.attachment'].sudo().create({
                'name': f['name'],
                'res_model': 'wsm.assignment.line',
                'res_id': line.id,
                'datas': f['datas'],
                'mimetype': f['mimetype'],
                'type': 'binary',
            })

        # 8️⃣ Update line
        line.sudo().write({
            'submission_text': submission_text,
            'submitted_at': fields.Datetime.now(),
            'state': 'submit'
        })

        # 9️⃣ Build JSON response
        base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')

        attachments = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'wsm.assignment.line'),
            ('res_id', '=', line.id)
        ])

        files_payload = [{
            "id": a.id,
            "name": a.name,
            "mimetype": a.mimetype,
            "view_url": f"{base_url}/public/assignment/file/{a.id}",
            "download_url": f"{base_url}/public/assignment/file/{a.id}?download=1",
        } for a in attachments]

        response = {
            "success": True,
            "line_id": line.id,
            "submission_text": line.submission_text,
            "student_files": files_payload,
        }

        return request.make_response(
            json.dumps(response),
            headers=[('Content-Type', 'application/json')]
        )











