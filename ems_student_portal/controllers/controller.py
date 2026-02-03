# -*- coding: utf-8 -*-
from odoo import http, fields
from odoo.http import request
from odoo.addons.web.controllers.main import Home
import mimetypes
import re
import logging
import base64
from odoo.exceptions import AccessError
from odoo import fields
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError
from dateutil.relativedelta import relativedelta  # <-- ADD THIS IMPORT
from werkzeug.urls import url_quote
from datetime import timedelta
from datetime import datetime
from datetime import datetime
import random
import hashlib
import calendar

today = datetime.now().date()
GRACE_HOURS = 6
MAX_ZIP_BYTES = 10 * 1024 * 1024  # 10 M
_logger = logging.getLogger(__name__)


class SchoolStudentPortal(Home):

    @http.route('/web/login', type='http', auth='public', website=True, csrf=False)
    def web_login(self, redirect=None, *args, **kw):
        """Redirect portal users (students) to their dashboard."""
        resp = super(SchoolStudentPortal, self).web_login(redirect=redirect, *args, **kw)
        try:
            if request.env.user and request.env.user.has_group('base.group_portal'):
                return request.redirect('/student/portal')
        except Exception:
            pass
        return resp

    def _current_student(self):
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1
        )

    # dashboard
    @http.route(['/student/avatar/<int:sid>'], type='http', auth='user', website=True)
    def student_avatar(self, sid, **kw):
        """Serve the student's avatar with sudo after access check."""
        student = self._current_student()
        if not student or student.id != sid:
            # prevent seeing others' images
            return request.not_found()

        if not student.image_1920:
            # tiny transparent pixel (fallback)
            blank = base64.b64decode(
                b'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAr8B3hHkP0wAAAAASUVORK5CYII='
            )
            return request.make_response(blank, [('Content-Type', 'image/png')])

        data = base64.b64decode(student.image_1920)
        # if you store PNG/JPEG interchangeably, guessing is fine; JPEG is typical
        return request.make_response(data, [('Content-Type', 'image/jpeg')])

    @http.route(['/student/portal'], type='http', auth='user', website=True)
    def student_portal(self, **kwargs):
        user = request.env.user.sudo()
        student = request.env['op.student'].sudo().search([('user_id', '=', user.id)], limit=1)
        if not student:
            return request.redirect('/my')
        # Akhane update hbe (present, absent, leave, no attendance bar hbe) student date waise status
        # date 27 oct 2025

        today_attendance_line = request.env['dsl.attendance.line'].sudo().search([
            ('student_id', '=', student.id),
            ('sheet_id.date', '=', fields.Date.today())
        ], limit=1)
        attendance_status = None
        attendance_style = None

        if today_attendance_line:
            if today_attendance_line.status == 'present':
                attendance_status = "Present in class"
                # deep Green background, white text
                attendance_style = "background-color: #006400; color: white; border-color: #005a00;"
            elif today_attendance_line.status == 'absent':
                attendance_status = "Absent in class"
                # red background, white text
                attendance_style = "background-color: #dc3545; color: white; border-color: #d32535;"
            elif today_attendance_line.status == 'leave':
                attendance_status = "Student on leave"
                # blue background, white text
                attendance_style = "background-color: #007bff; color: white; border-color: #006fe6;"
        else:
            # No attendance sheet found for today
            attendance_status = "No class today"
            # yellow background, black text (for readability)
            attendance_style = "background-color: #ffc107; color: #212529; border-color: #e6ad00;"
        # --- END: Today's Attendance Logic ---

        # use our safe route
        image_url = f"/student/avatar/{student.id}"

        invoices = request.env['account.move'].sudo().search([
            ('partner_id', '=', student.partner_id.id),
            ('move_type', '=', 'out_invoice'),
            ('state', 'in', ['posted', 'paid'])
        ])

        AssignmentLine = request.env['wsm.assignment.line'].sudo()
        assignment_lines = AssignmentLine.search([('student_id', '=', student.id)],
                                                 order="end_date asc, id desc")

        stats = {
            'total': len(assignment_lines),
            'in_progress': len(assignment_lines.filtered(lambda l: l.state in ('draft', 'submit'))),
            'evaluated': len(assignment_lines.filtered(lambda l: l.state == 'evaluate')),
            'overdue': len(assignment_lines.filtered(
                lambda l: l.end_date and l.end_date < fields.Datetime.now() and l.state in ('draft', 'submit'))),
        }

        return request.render('ems_student_portal.student_portal_page', {
            'student': student,
            'invoices': invoices,
            'image_url': image_url,  # <-- pass this
            'assignment_lines': assignment_lines,
            'a_stats': stats,
            'path': request.httprequest.path,
            'today_attendance_status': attendance_status,  # Pass the new variables date 27 oct
            'today_attendance_style': attendance_style,
            # 'today_attendance_class': attendance_class,  # Pass the new variables date 27 oct
        })


# Attachment controller
class AttachmentController(http.Controller):

    @http.route('/attachment/view/<int:attachment_id>', type='http', auth='user')
    def attachment_view_inline(self, attachment_id, **kwargs):
        att = request.env['ir.attachment'].sudo().browse(attachment_id).exists()
        if not att:
            return request.not_found()

        # Decode safely (Python 3)
        data = base64.b64decode(att.datas or b'')
        ctype = att.mimetype or 'application/octet-stream'
        headers = [
            ('Content-Type', ctype),
            ('Content-Disposition', f'inline; filename="{att.name or "file"}"'),
            ('Cache-Control', 'max-age=86400'),
        ]
        return request.make_response(data, headers)


# Assignment controller
class StudentAssignments(http.Controller):

    def _current_student(self):
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1
        )

    def _tz_user(self, student):
        """Return an env user with tz set: user.tz → partner.tz → company.tz → UTC."""
        tz = (
                request.env.user.tz
                or (student and student.partner_id and student.partner_id.tz)
                or request.env.company.partner_id.tz
                or 'UTC'
        )
        return request.env.user.with_context(tz=tz)

    # @http.route(['/student/assignments'], type='http', auth='user', website=True)
    # def student_assignments(self, **kw):
    #     student = self._current_student()
    #     if not student:
    #         return request.redirect('/my')
    #
    #     lines = request.env['wsm.assignment.line'].sudo().search(
    #         [('student_id', '=', student.id)],
    #         order='subject_id, end_date asc, id desc'
    #     )
    #
    #     # Group lines by subject
    #     grouped = {}
    #     for line in lines:
    #         subject = line.subject_id.name if line.subject_id else 'Uncategorized'
    #         grouped.setdefault(subject, []).append(line)
    #
    #     return request.render('ems_student_portal.student_assignments_page', {
    #         'student': student,
    #         'grouped_assignments': grouped,
    #         'path': request.httprequest.path,
    #     })

    @http.route(['/student/assignments'], type='http', auth='user', website=True)
    def student_assignments(self, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        lines = request.env['wsm.assignment.line'].sudo().search(
            [('student_id', '=', student.id)],
            order='subject_id, end_date asc, id desc'
        )

        # Group assignments by subject
        grouped_assignments = {}
        for line in lines:
            subject = line.subject_id.name or 'Uncategorized'
            grouped_assignments.setdefault(subject, []).append(line)

        # ✅ Generate unique but consistent color for each subject
        import hashlib
        def subject_color(name):
            h = int(hashlib.sha1(name.encode('utf-8')).hexdigest(), 16) % 360
            return f"hsl({h}, 70%, 45%)"  # consistent hue-based color

        subject_colors = {name: subject_color(name) for name in grouped_assignments.keys()}

        # Student photo logic
        image_url = (
            f"/web/image/op.student/{student.id}/image_1920"
            if student.image_1920
            else "/web/static/img/placeholder.png"
        )

        return request.render('ems_student_portal.student_assignments_page', {
            'student': student,
            'image_url': image_url,
            'grouped_assignments': grouped_assignments,
            'subject_colors': subject_colors,  # ✅ always provided
            'path': request.httprequest.path,
        })

    # assignment subject controller
    @http.route(['/student/assignments/subject/<string:subject_name>'], type='http', auth='user', website=True)
    def assignments_by_subject(self, subject_name, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        subject_clean = subject_name.replace('_', ' ')
        assignments = request.env['wsm.assignment.line'].sudo().search([
            ('student_id', '=', student.id),
            ('subject_id.name', '=', subject_clean)
        ], order='end_date desc')

        return request.render('ems_student_portal.student_assignments_subject_page', {
            'student': student,
            'subject_name': subject_clean,
            'assignments': assignments,
        })

    #
    # assignment details controller
    #    @http.route(['/student/assignments/<int:line_id>'], type='http', auth='user', website=True)
    #    def assignment_detail(self, line_id, **kw):
    #        student = self._current_student()
    #        if not student:
    #            return request.redirect('/my')
    #
    #        line = request.env['wsm.assignment.line'].sudo().browse(line_id).exists()
    #        if not line or line.student_id.id != student.id:
    #            raise AccessError("You cannot access this assignment.")
    #
    #        # can submit / resubmit logic (unchanged)
    #        tz_user = self._tz_user(student)
    #        now_user = fields.Datetime.context_timestamp(tz_user, fields.Datetime.now())
    #        end_user = fields.Datetime.context_timestamp(tz_user, line.end_date) if line.end_date else None
    #        end_user_plus = end_user + timedelta(hours=GRACE_HOURS) if end_user else None
    #        can_submit = (line.state == 'draft') and (not end_user_plus or now_user <= end_user_plus)
    #        can_resubmit = (line.state in ('draft', 'submit')) and (not end_user_plus or now_user <= end_user_plus)
    #
    #        # DESCRIPTION is plain text now – no HTML normalization
    #        desc_text = (line.wsm_assignment_id and line.wsm_assignment_id.description) or ''
    #
    #        # files uploaded by teacher specifically as "Assignment Files"
    #        assign_files = line.wsm_assignment_id.assignment_file_ids.sudo()
    #
    #        # teacher attachments (if you still want to show the older section)
    #        parent_atts = line.wsm_assignment_id.attachment_ids.sudo()
    #
    #        # student's submitted files
    #        student_files = request.env['ir.attachment'].sudo().search([
    #            ('res_model', '=', 'wsm.assignment.line'),
    #            ('res_id', '=', line.id),
    #        ], order='id desc')
    #
    #        return request.render('ems_student_portal.student_assignment_detail_page', {
    #            'student': student,
    #            'line': line,
    #            'path': request.httprequest.path,
    #            'can_submit': can_submit,
    #            'can_resubmit': can_resubmit,
    #            'desc_text': desc_text,  # <- plain text now
    #            'assign_files': assign_files,  # <- new section
    #            'parent_atts': parent_atts,
    #            'student_files': student_files,
    #            'teacher_feedback_file': line.attachment,
    #        })
    # submit controller
    @http.route(['/student/assignments/<int:line_id>/submit'], type='http', auth='user',
                website=True, methods=['POST'], csrf=True)
    def assignment_submit(self, line_id, **post):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        line = request.env['wsm.assignment.line'].sudo().browse(line_id)
        if not line or line.student_id.id != student.id:
            raise AccessError("You cannot submit for this assignment.")

        # Deadline guard with grace
        if line.end_date:
            tz_user = self._tz_user(student)
            now_user = fields.Datetime.context_timestamp(tz_user, fields.Datetime.now())
            end_user = fields.Datetime.context_timestamp(tz_user, line.end_date)
            end_user_plus = end_user + timedelta(hours=GRACE_HOURS)
            if now_user > end_user_plus:
                raise UserError("This assignment is closed. The deadline (with grace window) has passed.")

        desc = (post.get('submission_text') or '').strip()
        att_type = (post.get('attachment_type') or '').strip()
        files = request.httprequest.files.getlist('submission_file') or []

        # Validate & collect new attachments (in memory)
        new_files = []
        for upfile in files:
            if not upfile or not upfile.filename:
                continue
            raw = upfile.read()
            fname = (upfile.filename or '').lower()
            guessed = mimetypes.guess_type(upfile.filename or '', strict=False)[0]
            ctype = (upfile.content_type or guessed or 'application/octet-stream').lower()

            inferred = ''
            if ctype.startswith('image/'):
                inferred = 'image'
            elif ctype == 'application/pdf' or fname.endswith('.pdf'):
                inferred = 'pdf'
            elif fname.endswith('.doc') or fname.endswith('.docx'):
                inferred = 'doc'
            elif fname.endswith('.zip') or 'zip' in ctype:
                inferred = 'zip'
            eff_type = att_type or inferred

            # Validation
            if eff_type == 'image':
                if not ctype.startswith('image/'):
                    raise UserError("Only image files are allowed when 'Image' is selected.")
            elif eff_type == 'pdf':
                if not (ctype == 'application/pdf' or fname.endswith('.pdf')):
                    raise UserError("Please upload a valid PDF file.")
            elif eff_type == 'doc':
                if not (fname.endswith('.doc') or fname.endswith('.docx')):
                    raise UserError("Please upload a DOC or DOCX file.")
            elif eff_type == 'zip':
                if len(raw) > MAX_ZIP_BYTES:
                    raise UserError("ZIP file is too large. Maximum allowed size is 10 MB.")
                if not (fname.endswith('.zip') or 'zip' in ctype):
                    raise UserError("Please upload a valid ZIP file.")

            new_files.append((upfile.filename, base64.b64encode(raw), ctype))

        # If this is a re-submit (not draft) AND student uploaded something, replace old files.
        if line.state != 'draft' and new_files:
            old_atts = request.env['ir.attachment'].sudo().search([
                ('res_model', '=', 'wsm.assignment.line'),
                ('res_id', '=', line.id),
            ])
            if old_atts:
                old_atts.unlink()

        # Create new attachments (if any)
        for name, b64, ctype in new_files:
            request.env['ir.attachment'].sudo().create({
                'name': name,
                'res_model': 'wsm.assignment.line',
                'res_id': line.id,
                'datas': b64,
                'mimetype': ctype,
                'type': 'binary',
            })

        # Mark submitted / resubmitted
        line.sudo().write({
            'submission_text': desc,
            'submitted_at': fields.Datetime.now(),
            'state': 'submit',
        })

        return request.redirect(f'/student/assignments/{line.id}')

    # Newly Added

    @http.route(['/student/assignments/<int:line_id>'], type='http', auth='user', website=True)
    def assignment_detail(self, line_id, **kw):

        student = self._current_student()
        if not student:
            return request.redirect('/my')

        line = request.env['wsm.assignment.line'].sudo().browse(line_id)
        if not line or line.student_id.id != student.id:
            raise AccessError("You cannot access this assignment.")

        # submit / resubmit
        tz_user = self._tz_user(student)
        now_user = fields.Datetime.context_timestamp(tz_user, fields.Datetime.now())
        end_user = fields.Datetime.context_timestamp(tz_user, line.end_date) if line.end_date else None
        end_user_plus = end_user + timedelta(hours=GRACE_HOURS) if end_user else None
        can_submit = (line.state == 'draft') and (not end_user_plus or now_user <= end_user_plus)
        can_resubmit = (line.state in ('draft', 'submit')) and (not end_user_plus or now_user <= end_user_plus)

        # DESCRIPTION is now Text (not HTML)
        desc_text = (line.wsm_assignment_id.description or '').strip()

        # TEACHER FILES: use the new many2many (assignment_file_ids)
        parent_atts = request.env['ir.attachment']
        if line.wsm_assignment_id and hasattr(line.wsm_assignment_id, 'assignment_file_ids'):
            parent_atts = line.wsm_assignment_id.assignment_file_ids.sudo()

        # student's submitted files (unchanged)
        student_files = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'wsm.assignment.line'),
            ('res_id', '=', line.id),
        ], order='id desc')

        # 🔔 Mark assignment notification as read (if exists)
        request.env['student.portal.notification'].sudo().search([
            ('user_id', '=', request.env.user.id),
            ('type', '=', 'assignment'),
            ('record_id', '=', line.id),
            ('is_read', '=', False),
        ]).write({'is_read': True})

        request.env.cr.commit()

        return request.render('ems_student_portal.student_assignment_detail_page', {
            'student': student,
            'line': line,
            'path': request.httprequest.path,
            'can_submit': can_submit,
            'can_resubmit': can_resubmit,
            'desc_text': desc_text,  # <— use this in the template
            'parent_atts': parent_atts,  # <— now points at assignment_file_ids
            'student_files': student_files,
        })

    # assignment file dowmload
    @http.route(['/attachment/download/<int:aid>'], type='http', auth='user', website=True)
    def attachment_download(self, aid, **kw):
        """Download an attachment after portal-friendly access checks."""
        student = request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1)
        if not student:
            return request.redirect('/my')

        att = request.env['ir.attachment'].sudo().browse(aid).exists()
        if not att or not att.datas:
            return request.not_found()

        # --- Authorize ---
        allowed = False

        # 1) Student's own submission on a line
        if att.res_model == 'wsm.assignment.line' and att.res_id:
            line = request.env['wsm.assignment.line'].sudo().browse(att.res_id)
            allowed = bool(line and line.student_id.id == student.id)

        # 2) File on the assignment record (teacher resource)
        elif att.res_model == 'wsm.assignment' and att.res_id:
            assignment = request.env['wsm.assignment'].sudo().browse(att.res_id)
            if assignment:
                has_line = request.env['wsm.assignment.line'].sudo().search_count([
                    ('wsm_assignment_id', '=', assignment.id),
                    ('student_id', '=', student.id),
                ])
                allowed = bool(has_line)

        # 3) File linked via M2M (assignment_file_ids) – no res_model/res_id
        else:
            assignment = request.env['wsm.assignment'].sudo().search(
                [('assignment_file_ids', 'in', att.id)],
                limit=1
            )
            if assignment:
                has_line = request.env['wsm.assignment.line'].sudo().search_count([
                    ('wsm_assignment_id', '=', assignment.id),
                    ('student_id', '=', student.id),
                ])
                allowed = bool(has_line)

        if not allowed:
            raise AccessError("Sorry, you are not allowed to access this document.")

        # --- Serve as download ---
        data = base64.b64decode(att.datas)
        fname = att.name or 'file'
        ctype = att.mimetype or mimetypes.guess_type(fname)[0] or 'application/octet-stream'
        headers = [
            ('Content-Type', ctype),
            ('Content-Disposition', 'attachment; filename="%s"' % fname),
            ('Cache-Control', 'max-age=86400'),
        ]
        return request.make_response(data, headers)

    # feedback download
    @http.route(['/teacher/feedback/download/<int:line_id>'], type='http', auth='user', website=True)
    def download_teacher_feedback(self, line_id, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        line = request.env['wsm.assignment.line'].sudo().browse(line_id).exists()
        if not line or line.student_id.id != student.id:
            raise AccessError("You cannot access this feedback file.")

        # --- Validate and decode correctly ---
        if not line.attachment:
            return request.not_found()

        try:
            data = base64.b64decode(line.attachment)  # ✅ decode once only
        except Exception:
            raise UserError("The feedback file could not be decoded properly.")

        # Try to detect MIME type (default PDF)
        ctype = 'application/pdf'
        filename = (line.name or 'teacher_feedback') + '.pdf'

        headers = [
            ('Content-Type', ctype),
            ('Content-Disposition', f'attachment; filename="{filename}"'),
            ('Cache-Control', 'max-age=86400'),
        ]
        return request.make_response(data, headers)

    # view
    @http.route(['/teacher/feedback/view/<int:line_id>'], type='http', auth='user', website=True)
    def view_teacher_feedback(self, line_id, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        line = request.env['wsm.assignment.line'].sudo().browse(line_id).exists()
        if not line or line.student_id.id != student.id:
            raise AccessError("You cannot access this feedback file.")

        if not line.attachment:
            return request.not_found()

        try:
            data = base64.b64decode(line.attachment)
        except Exception:
            raise UserError("The feedback file could not be decoded properly.")

        ctype = 'application/pdf'  # change to 'image/png' etc. if you want to detect type
        filename = (line.name or 'teacher_feedback') + '.pdf'
        headers = [
            ('Content-Type', ctype),
            ('Content-Disposition', f'inline; filename="{filename}"'),  # 👈 inline view
        ]
        return request.make_response(data, headers)


class StudentTimetable(http.Controller):
    # routine
    @http.route(['/student/timetable'], type='http', auth='user', website=True)
    def student_timetable(self, **kw):
        user = request.env.user.sudo()
        student = request.env['op.student'].sudo().search([('user_id', '=', user.id)], limit=1)
        if not student:
            return request.redirect('/my')

        routines = request.env['class.routine'].sudo().search(
            [('class_id', '=', student.class_id.id)],
            order='id desc'
        )

        # Build dictionary with dynamic values (safe!)
        routine_info = {}
        for r in routines:
            routine_info[r.id] = {
                'label': "Exam Routine" if r.routine_type == "exam" else "Class Routine"
            }

        request.env['student.portal.notification'].sudo().search([
            ('user_id', '=', request.env.user.id),
            ('type', '=', 'routine'),
            ('is_read', '=', False),
        ]).write({'is_read': True})

        request.env.cr.commit()

        return request.render('ems_student_portal.student_timetable_page', {
            'student': student,
            'path': request.httprequest.path,
            'routines': routines,
            'routine_info': routine_info,
        })

    # @http.route(['/student/timetable'], type='http', auth='user', website=True)
    # def student_timetable(self, **kw):
    #     user = request.env.user.sudo()
    #     student = request.env['op.student'].sudo().search([('user_id', '=', user.id)], limit=1)
    #     if not student:
    #         return request.redirect('/my')
    #
    #     routines = request.env['class.routine'].sudo().search(
    #         [('class_id', '=', student.class_id.id)], order='id desc'
    #     )
    #     return request.render('ems_student_portal.student_timetable_page', {
    #         'student': student,
    #         'path': request.httprequest.path,
    #         'routines': routines,
    #     })

    # -------- helpers --------
    def _check_routine_access(self, routine):
        user = request.env.user.sudo()
        student = request.env['op.student'].sudo().search([('user_id', '=', user.id)], limit=1)
        if not student or routine.class_id.id != student.class_id.id:
            raise AccessError("Not allowed.")
        return student

    def _verstamp(self, rec):
        """
        Return a version string like 'YYYYMMDDHHMMSS' from write_date/create_date.
        Works whether the field is a datetime or a string; empty string if none.
        """
        ts = getattr(rec, 'write_date', None) or getattr(rec, 'create_date', None)
        if not ts:
            return ''
        # Odoo may give datetime (most common) or str in some contexts
        if isinstance(ts, datetime):
            return ts.strftime('%Y%m%d%H%M%S')
        if isinstance(ts, str):
            # strip all non-digits to normalize
            return re.sub(r'\D', '', ts)
        # anything else: fallback
        return ''

    @http.route(['/student/timetable/image/<int:rid>'], type='http', auth='user', website=True)
    def student_timetable_image(self, rid, **kw):
        routine = request.env['class.routine'].sudo().browse(rid)
        if not routine or not routine.exists() or not routine.image:
            return request.not_found()
        self._check_routine_access(routine)

        data = base64.b64decode(routine.image)
        download = (request.httprequest.args.get('download') or '').lower() in ('1', 'true', 'yes')
        disp = 'attachment' if download else 'inline'
        etag = self._verstamp(routine)

        headers = [
            ('Content-Type', 'image/png'),
            ('Content-Disposition', '{}; filename="timetable_{}.png"'.format(disp, rid)),
            # strong bypass of caches; the v= query you add in the template helps too
            ('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0'),
            ('Pragma', 'no-cache'),
            ('Expires', '0'),
        ]
        if etag:
            headers.append(('ETag', etag))
        return request.make_response(data, headers)

    @http.route(['/student/timetable/file/<int:aid>'], type='http', auth='user', website=True)
    def student_timetable_file(self, aid, **kw):
        att = request.env['ir.attachment'].sudo().browse(aid)
        if not att or not att.exists():
            return request.not_found()
        if att.res_model != 'class.routine' or not att.res_id:
            raise AccessError("Not allowed.")
        routine = request.env['class.routine'].sudo().browse(att.res_id)
        self._check_routine_access(routine)

        data = base64.b64decode(att.datas or b'')
        ctype = att.mimetype or mimetypes.guess_type(att.name or '')[0] or 'application/octet-stream'
        download = (request.httprequest.args.get('download') or '').lower() in ('1', 'true', 'yes')
        disp = 'attachment' if download else 'inline'
        etag = self._verstamp(att)

        headers = [
            ('Content-Type', ctype),
            ('Content-Disposition', '{}; filename="{}"'.format(disp, att.name or 'file')),
            ('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0'),
            ('Pragma', 'no-cache'),
            ('Expires', '0'),
        ]
        if etag:
            headers.append(('ETag', etag))
        return request.make_response(data, headers)


# notice
class StudentAnnouncements(http.Controller):

    def _current_student(self):
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1
        )

    @http.route(['/student/announcements'], type='http', auth='user', website=True)
    def announcements_list(self, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        date_from = kw.get('date_from')
        date_to = kw.get('date_to')

        domain = [('user_ids', 'in', request.env.user.id)]
        if date_from and date_to:
            try:
                start = datetime.strptime(date_from, '%Y-%m-%d')
                end = datetime.strptime(date_to, '%Y-%m-%d')
                domain += [('date', '>=', start), ('date', '<=', end)]
            except Exception:
                pass
        elif date_from:
            try:
                single_date = datetime.strptime(date_from, '%Y-%m-%d')
                domain += [
                    ('date', '>=', single_date),
                    ('date', '<', single_date.replace(hour=23, minute=59, second=59)),
                ]
            except Exception:
                pass

        notices = request.env['op.notice.board'].sudo().search(
            domain, order='date desc, id desc'
        )

        image_url = (
            f"/web/image/op.student/{student.id}/image_1920"
            if student.image_1920
            else "/web/static/img/placeholder.png"
        )

        return request.render('ems_student_portal.student_announcements_page', {
            'student': student,
            'image_url': image_url,
            'path': request.httprequest.path,
            'notices': notices,
            'date_from': date_from or '',
            'date_to': date_to or '',
            'today': today,
            'now': datetime.now(),
        })

    # view
    @http.route(['/student/announcements/<int:notice_id>'], type='http', auth='user', website=True)
    def announcement_detail(self, notice_id, **kw):
        """Detail page for a single announcement; enforces membership in user_ids."""
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        # Fetch the notice record securely
        notice = request.env['op.notice.board'].sudo().browse(notice_id).exists()
        if not notice or request.env.user not in notice.user_ids:
            raise AccessError("You cannot access this announcement.")

        image_url = (
            f"/web/image/op.student/{student.id}/image_1920"
            if student.image_1920
            else "/web/static/img/placeholder.png"
        )

        # --- Handle Attachment Safely ---
        attachment_exists = bool(notice.attachment)
        attachment_view_url = None
        attachment_download_url = None

        if attachment_exists:
            # /web/content automatically serves Binary fields inline or as download
            attachment_view_url = f"/web/content/op.notice.board/{notice.id}/attachment?download=false"
            attachment_download_url = f"/web/content/op.notice.board/{notice.id}/attachment?download=true"
        else:
            # no attachment file found
            attachment_view_url = ''
            attachment_download_url = ''

        # Render the student announcement detail page
        return request.render('ems_student_portal.student_announcement_detail_page', {
            'student': student,
            'image_url': image_url,
            'path': request.httprequest.path,
            'notice': notice,
            'attachment_view_url': attachment_view_url,
            'attachment_download_url': attachment_download_url,
        })

    # download
    @http.route(['/student/announcements/download/<int:notice_id>'], type='http', auth='user', website=True)
    def announcement_download(self, notice_id, **kw):
        """Secure download for notice attachments."""
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        notice = request.env['op.notice.board'].sudo().browse(notice_id).exists()
        if not notice or request.env.user not in notice.user_ids or not notice.attachment:
            raise AccessError("You cannot access this file.")

        data = base64.b64decode(notice.attachment)
        filename = notice.subject or "notice_attachment"
        headers = [
            ('Content-Type', 'application/octet-stream'),
            ('Content-Disposition', f'attachment; filename="{filename}.pdf"'),
        ]
        return request.make_response(data, headers)

    @http.route(['/student/announcements/view/<int:notice_id>'], type='http', auth='user', website=True)
    def announcement_view(self, notice_id, **kw):
        """Secure inline view for notice attachments."""
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        notice = request.env['op.notice.board'].sudo().browse(notice_id).exists()
        if not notice or request.env.user not in notice.user_ids or not notice.attachment:
            raise AccessError("You cannot access this file.")

        # Decode binary data
        data = base64.b64decode(notice.attachment or b'')
        # Determine file type dynamically (default to PDF)
        ctype = notice._fields.get('attachment').type or 'application/octet-stream'
        filename = (notice.subject or "notice_attachment").replace(" ", "_")

        # Guess mimetype based on stored filename or type
        guessed_type = mimetypes.guess_type(filename)[0] or 'application/pdf'

        headers = [
            ('Content-Type', guessed_type),
            ('Content-Disposition', f'inline; filename="{filename}.pdf"'),
            ('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0'),
        ]
        return request.make_response(data, headers)


# Event management

class StudentEvents(http.Controller):

    def _current_student(self):
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1
        )

    @http.route(['/student/events'], type='http', auth='user', website=True)
    def student_events(self, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        date_from = kw.get('date_from')
        date_to = kw.get('date_to')

        domain = [('teacher_student', '=', 'student')]
        if date_from:
            domain.append(('start_date', '>=', date_from))
        if date_to:
            domain.append(('end_date', '<=', date_to))

        events = request.env['education.event'].sudo().search(domain, order='start_date asc')

        today = datetime.now().date()  # ✅ Added

        image_url = f"/web/image/op.student/{student.id}/image_1920" if student.image_1920 else "/web/static/img/placeholder.png"

        return request.render('ems_student_portal.student_events_page', {
            'student': student,
            'image_url': image_url,
            'path': request.httprequest.path,
            'events': events,
            'date_from': date_from,
            'date_to': date_to,
            'today': today,  # ✅ Pass to template
        })

    @http.route(['/student/events/<int:event_id>'], type='http', auth='user', website=True)
    def student_event_detail(self, event_id, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        event = request.env['education.event'].sudo().browse(event_id).exists()
        if not event or event.teacher_student != 'student':
            return request.not_found()

        attachments = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'education.event'),
            ('res_id', '=', event.id)
        ])

        image_url = f"/web/image/op.student/{student.id}/image_1920" if student.image_1920 else "/web/static/img/placeholder.png"
        request.env['student.portal.notification'].sudo().search([
            ('user_id', '=', request.env.user.id),
            ('type', '=', 'event'),
            ('record_id', '=', event.id),
            ('is_read', '=', False),
        ]).write({'is_read': True})

        request.env.cr.commit()

        return request.render('ems_student_portal.student_event_detail_page', {
            'student': student,
            'image_url': image_url,
            'path': request.httprequest.path,
            'event': event,
            'attachments': attachments,
        })

    @http.route(['/student/events/download/<int:aid>'], type='http', auth='user', website=True)
    def download_attachment(self, aid, **kw):
        att = request.env['ir.attachment'].sudo().browse(aid).exists()
        if not att:
            return request.not_found()

        data = base64.b64decode(att.datas or b'')
        filename = att.name or 'file'
        ctype = att.mimetype or mimetypes.guess_type(filename)[0] or 'application/octet-stream'
        headers = [
            ('Content-Type', ctype),
            ('Content-Disposition', f'attachment; filename="{filename}"'),
        ]
        return request.make_response(data, headers)


# Notification Management
class StudentNotifications(http.Controller):

    def _current_student(self):
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1
        )

    @http.route('/student/notifications/unread', type='json', auth='user')
    def unread_notifications(self):
        notes = request.env['student.portal.notification'].sudo().search([
            ('user_id', '=', request.env.user.id),
            ('is_read', '=', False)
        ], order='create_date desc', limit=5)

        return [{
            'id': n.id,
            'title': n.name,
            'type': n.type,
            'record_id': n.record_id,
        } for n in notes]

    @http.route('/student/notifications/mark_read', type='json', auth='user')
    def mark_read(self, note_id):
        note = request.env['student.portal.notification'].sudo().browse(note_id)
        if note and note.user_id.id == request.env.user.id:
            note.write({'is_read': True})
        return True

    @http.route(['/student/notifications/mark_all_read'], type='http', auth='user', website=True)
    def mark_all_notifications_read(self, **kw):
        notifications = request.env['student.portal.notification'].sudo().search([
            ('user_id', '=', request.env.user.id),
            ('is_read', '=', False),
        ])

        if notifications:
            notifications.write({'is_read': True})

        return request.redirect('/student/notifications')

    @http.route(['/student/notifications'], type='http', auth='user', website=True)
    def student_notifications(self, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        notifications = request.env['student.portal.notification'].sudo().search([
            ('user_id', '=', request.env.user.id)
        ], order='create_date desc')

        unread_count = len(notifications.filtered(lambda n: not n.is_read))
        deleted_flag = bool(kw.get('deleted'))

        image_url = (
            f"/web/image/op.student/{student.id}/image_1920"
            if student.image_1920 else "/web/static/img/placeholder.png"
        )

        return request.render('ems_student_portal.student_notifications_page', {
            'student': student,
            'image_url': image_url,
            'notifications': notifications,
            'unread_count': unread_count,
            'today': today,
            'path': request.httprequest.path,
            'deleted_flag': deleted_flag,
        })

    @http.route('/student/notifications/open/<int:note_id>', type='http', auth='user', website=True)
    def open_notification(self, note_id, **kw):
        note = request.env['student.portal.notification'].sudo().browse(note_id)

        if not note or note.user_id.id != request.env.user.id:
            return request.not_found()

        # ✅ Mark as read
        note.write({'is_read': True})
        request.env.cr.commit()

        record_exists = True
        redirect_url = '/student/portal'

        try:
            if note.type == 'announcement':
                rec = request.env['op.notice.board'].sudo().browse(note.record_id)
                record_exists = rec.exists()
                redirect_url = f"/student/announcements/{note.record_id}"

            elif note.type == 'assignment':
                rec = request.env['wsm.assignment.line'].sudo().browse(note.record_id)
                record_exists = rec.exists()
                redirect_url = f"/student/assignments/{note.record_id}"

            elif note.type == 'event':
                rec = request.env['education.event'].sudo().browse(note.record_id)
                record_exists = rec.exists()
                redirect_url = f"/student/events/{note.record_id}"

            elif note.type == 'material':
                rec = request.env['class.material'].sudo().browse(note.record_id)
                record_exists = rec.exists()
                redirect_url = f"/student/materials/{note.record_id}"

            elif note.type == 'routine':
                rec = request.env['class.routine'].sudo().browse(note.record_id)
                record_exists = rec.exists()
                redirect_url = "/student/timetable"

            elif note.type == 'pre_evaluation':
                rec = request.env['school.pre.evaluation'].sudo().browse(note.record_id)
                record_exists = rec.exists()
                redirect_url = f"/student/pre-evaluations/{note.record_id}"

        except Exception:
            record_exists = False

        # ❌ Record deleted → stay on notification page with warning
        if not record_exists:
            return request.redirect('/student/notifications?deleted=1')

        return request.redirect(redirect_url)

    # @http.route('/student/notifications/open/<int:note_id>', type='http', auth='user', website=True)
    # def open_notification(self, note_id, **kw):
    #     note = request.env['student.portal.notification'].sudo().browse(note_id)
    #
    #     if not note or note.user_id.id != request.env.user.id:
    #         return request.not_found()
    #
    #     # ✅ Mark as read
    #     note.write({'is_read': True})
    #
    #     # 🔥 FORCE DB COMMIT (THIS WAS MISSING)
    #     request.env.cr.commit()
    #
    #     redirect_url = '/student/portal'
    #     if note.type == 'announcement':
    #         redirect_url = f"/student/announcements/{note.record_id}"
    #     elif note.type == 'assignment':
    #         line = request.env['wsm.assignment.line'].sudo().browse(note.record_id)
    #         if line.exists():
    #             redirect_url = f"/student/assignments/{line.id}"
    #         else:
    #             redirect_url = "/student/assignments"
    #
    #     elif note.type == 'event':
    #         redirect_url = f"/student/events/{note.record_id}"
    #     elif note.type == 'routine':
    #         redirect_url = "/student/timetable"
    #     elif note.type == 'pre_evaluation':
    #         redirect_url = f"/student/pre-evaluations/{note.record_id}"
    #
    #     return request.redirect(redirect_url)


# material
class StudentMaterials(http.Controller):

    def _current_student(self):
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1
        )

    @http.route(['/student/materials'], type='http', auth='user', website=True)
    def student_materials(self, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        materials = request.env['class.material'].sudo().search(
            [('class_id', '=', student.class_id.id)], order='subject_id'
        )

        # group by subject
        grouped = {}
        for m in materials:
            subject = m.subject_id.name or 'Uncategorized'
            grouped.setdefault(subject, []).append(m)

        # deterministic color per subject (stable across reloads)
        def subject_color(name: str) -> str:
            # hue from 0..359, pleasant saturation/lightness
            h = int(hashlib.sha1(name.encode('utf-8')).hexdigest(), 16) % 360
            return f"hsl({h}, 64%, 46%)"

        subject_colors = {subj: subject_color(subj) for subj in grouped.keys()}

        image_url = (
            f"/web/image/op.student/{student.id}/image_1920"
            if student.image_1920 else "/web/static/img/placeholder.png"
        )

        return request.render('ems_student_portal.student_materials_page', {
            'student': student,
            'image_url': image_url,
            'grouped': grouped,
            'subject_colors': subject_colors,  # <- guaranteed mapping
            'path': request.httprequest.path,
        })

    # details
    @http.route(['/student/materials/<int:material_id>'], type='http', auth='user', website=True)
    def student_material_detail(self, material_id, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        material = request.env['class.material'].sudo().browse(material_id).exists()
        if not material:
            return request.not_found()

        material_lines = request.env['material.line'].sudo().search([
            ('class_material_id', '=', material.id)
        ])

        image_url = f"/web/image/op.student/{student.id}/image_1920" if student.image_1920 else "/web/static/img/placeholder.png"

        request.env['student.portal.notification'].sudo().search([
            ('user_id', '=', request.env.user.id),
            ('type', '=', 'material'),
            ('record_id', '=', material.id),
            ('is_read', '=', False),
        ]).write({'is_read': True})

        request.env.cr.commit()

        return request.render('ems_student_portal.student_material_detail_page', {
            'student': student,
            'image_url': image_url,
            'material': material,
            'material_lines': material_lines,
            'path': request.httprequest.path,
        })

    # view
    @http.route(['/student/materials/view/<int:line_id>'], type='http', auth='user', website=True)
    def view_material(self, line_id, **kw):
        """Inline preview of material attachment (PDF or image)."""
        line = request.env['material.line'].sudo().browse(line_id).exists()
        if not line or not line.attachment:
            return request.not_found()

        try:
            data = base64.b64decode(line.attachment)
        except Exception:
            return request.not_found()

        ctype = mimetypes.guess_type(line.file_name or '')[0] or 'application/pdf'
        headers = [
            ('Content-Type', ctype),
            ('Content-Disposition', f'inline; filename="{line.file_name or "material"}"'),
        ]
        return request.make_response(data, headers)

    # download
    @http.route(['/student/materials/download/<int:line_id>'], type='http', auth='user', website=True)
    def download_material(self, line_id, **kw):
        """Download the material attachment as file."""
        line = request.env['material.line'].sudo().browse(line_id).exists()
        if not line or not line.attachment:
            return request.not_found()

        try:
            data = base64.b64decode(line.attachment)
        except Exception:
            return request.not_found()

        ctype = mimetypes.guess_type(line.file_name or '')[0] or 'application/octet-stream'
        headers = [
            ('Content-Type', ctype),
            ('Content-Disposition', f'attachment; filename="{line.file_name or "material"}"'),
        ]
        return request.make_response(data, headers)


# attendance
class StudentAttendance(http.Controller):

    def _current_student(self):
        """Helper to get the student record for the logged-in portal user."""
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1
        )

    @http.route(['/student/attendance'], type='http', auth='user', website=True)
    def student_attendance(self, **kw):
        """
        Displays the student's attendance record, filterable by month or specific date.
        Stat cards will show statistics for the entire selected year.
        """
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        today = fields.Date.today()

        # --- These values will be sent to the template ---
        render_values = {
            'student': student,
            'path': '/student/attendance',
            'filter_mode': 'month',  # Default is month view
        }

        # --- 1. Create values for the filter dropdown ---
        # List of months (Jan, Feb...)
        render_values['month_list'] = [
            (month_num, month_name)
            for month_num, month_name in enumerate(calendar.month_name)
            if month_num > 0
        ]
        # List of years (e.g., 2025, 2024, 2023...)
        current_year = today.year
        render_values['year_list'] = list(range(current_year, current_year - 6, -1))

        # --- NEW (A): Determine the year for statistics ---
        stats_year = today.year  # Default
        filter_date_str = kw.get('filter_date')

        if filter_date_str:
            try:
                filter_date = fields.Date.from_string(filter_date_str)
                stats_year = filter_date.year
            except (ValueError, TypeError):
                pass  # Default year (today.year) will be used
        else:
            try:
                # Take the year from the month/year filter
                stats_year = int(kw.get('year', today.year))
            except (ValueError, TypeError):
                pass  # Default year (today.year) will be used

        render_values['stats_year'] = stats_year

        # --- NEW (B): Calculate yearly statistics (for the stat cards) ---
        year_start_date = datetime(stats_year, 1, 1).date()
        year_end_date = datetime(stats_year, 12, 31).date()

        yearly_attendance_lines = request.env['dsl.attendance.line'].sudo().search(
            [
                ('student_id', '=', student.id),
                ('sheet_id.date', '>=', year_start_date),
                ('sheet_id.date', '<=', year_end_date)
            ]
        )

        stats = {'present': 0, 'absent': 0, 'leave': 0}
        for line in yearly_attendance_lines:
            if line.status == 'present':
                stats['present'] += 1
            elif line.status == 'absent':
                stats['absent'] += 1
            elif line.status == 'leave':
                stats['leave'] += 1

        stats['total'] = len(yearly_attendance_lines)

        # --- FIX: Updated presence calculation ---
        # This is the denominator (total days excluding leave)
        denominator = stats['total'] - stats['leave']

        if denominator > 0:
            # We have days to calculate against
            stats['presence_percent'] = round((stats['present'] / denominator) * 100, 2)
        else:
            # No records, or only 'leave' records. In both cases, presence is 0%.
            stats['presence_percent'] = 0.0
        # --- End of FIX ---

        # stats['total'] = len(yearly_attendance_lines)
        # if stats['total'] > 0:
        #     stats['presence_percent'] = round((stats['present'] / (stats['total'] - stats['leave'])) * 100, 2) if (
        #                                                                                                                   stats[
        #                                                                                                                       'total'] -
        #                                                                                                                   stats[
        #                                                                                                                       'leave']) > 0 else 100
        # else:
        #     stats['presence_percent'] = 100

        render_values['a_stats'] = stats  # This 'a_stats' is now yearly

        # --- 2. Check the specific date filter (for the table) ---
        # filter_date_str is already defined above
        if filter_date_str:
            # --- If searching by specific date ---
            try:
                # Re-parse filter_date for safety, as it was in a try-except block
                filter_date = fields.Date.from_string(filter_date_str)

                # --- FIX START ---
                # The 'order' parameter has been removed from here,
                # because sorting directly by 'sheet_id.date' is not possible.
                attendance_lines = request.env['dsl.attendance.line'].sudo().search(
                    [
                        ('student_id', '=', student.id),
                        ('sheet_id.date', '=', filter_date),
                    ]
                )
                # --- FIX END ---

                render_values['display_date_str'] = f"Records for {filter_date.strftime('%B %d, %Y')}"
                render_values['filter_mode'] = 'date'

            except (ValueError, TypeError):
                # If the date is wrong, redirect to the default page
                return request.redirect('/student/attendance')

        else:
            # --- 3. If filtering by month (default) (for the table) ---
            # ... (This part will remain unchanged)
            try:
                display_year = int(kw.get('year', today.year))
                display_month = int(kw.get('month', today.month))
                display_date = datetime(display_year, display_month, 1).date()
            except (ValueError, TypeError):
                display_date = today.replace(day=1)

            # ... (rest of the 'else' block) ...
            render_values['current_month'] = display_date.month
            render_values['current_year'] = display_date.year

            first_day_of_month = display_date.replace(day=1)
            last_day_of_month = first_day_of_month + relativedelta(months=1) - relativedelta(days=1)

            prev_month_date = first_day_of_month - relativedelta(months=1)
            next_month_date = first_day_of_month + relativedelta(months=1)

            render_values['prev_month_params'] = {'year': prev_month_date.year, 'month': prev_month_date.month}
            render_values['next_month_params'] = {'year': next_month_date.year, 'month': next_month_date.month}

            today_first_day = today.replace(day=1)
            render_values['disable_next'] = next_month_date > today_first_day
            render_values['display_date_str'] = first_day_of_month.strftime('%B %Y')

            attendance_lines_unsorted = request.env['dsl.attendance.line'].sudo().search(
                [
                    ('student_id', '=', student.id),
                    ('sheet_id.date', '>=', first_day_of_month),
                    ('sheet_id.date', '<=', last_day_of_month)
                ]
            )
            attendance_lines = sorted(
                attendance_lines_unsorted,
                key=lambda line: line.sheet_id.date if line.sheet_id else False,
                reverse=True
            )

            # --- NEW: Calculate monthly stats for the header ---
            m_stats = {'present': 0, 'absent': 0, 'leave': 0}
            for line in attendance_lines:  # Use the already-filtered monthly lines
                if line.status == 'present':
                    m_stats['present'] += 1
                elif line.status == 'absent':
                    m_stats['absent'] += 1
                elif line.status == 'leave':
                    m_stats['leave'] += 1
            render_values['m_stats'] = m_stats
            # --- End of NEW ---

            # Add total and presence % to m_stats
            m_stats['total'] = len(attendance_lines)
            m_denominator = m_stats['total'] - m_stats['leave']

            if m_denominator > 0:
                m_stats['presence_percent'] = round((m_stats['present'] / m_denominator) * 100, 2)
            else:
                m_stats['presence_percent'] = 0.0  # Default to 0% if no attendance days

            render_values['m_stats'] = m_stats
            # --- End of UPDATED BLOCK ---

        # --- 4. Calculate statistics ---
        # This section is removed, as 'a_stats' is now calculated at the top
        # and contains the yearly stats. 'attendance_lines' is already set
        # for the table.

        render_values['attendance_lines'] = attendance_lines

        return request.render('ems_student_portal.student_attendance_page', render_values)


# student leave
class StudentLeave(http.Controller):

    def _current_student(self):
        """Helper to get the student record for the logged-in portal user."""
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1
        )

    @http.route(['/student/leave'], type='http', auth='user', website=True)
    def student_leave_list(self, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        leaves = request.env['dsl.leave'].sudo().search(
            [('name', '=', student.id)],
            order='from_date desc'
        )

        return request.render('ems_student_portal.student_leave_list_page', {
            'student': student,
            'leaves': leaves,
            'path': '/student/leave',
        })

    @http.route(['/student/leave/apply'], type='http', auth='user', website=True, methods=['GET'])
    def student_leave_apply_form(self, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        leave_types = request.env['dsl.leave.type'].sudo().search([])
        all_teachers = request.env['op.faculty'].sudo().search([])

        return request.render('ems_student_portal.student_leave_apply_page', {
            'student': student,
            'leave_types': leave_types,
            'all_teachers': all_teachers,
            'path': '/student/leave',
            'error': kw.get('error'),
            'success': kw.get('success'),
        })

    @http.route(['/student/leave/apply'], type='http', auth='user', website=True, methods=['POST'], csrf=True)
    def student_leave_apply_submit(self, **post):
        """
        Handles the submission of the new leave request form.
        """
        student = self._current_student()
        if not student:
            raise AccessError("No student found for your user.")

        try:
            from_date = post.get('from_date')
            to_date = post.get('to_date')
            leave_type_id = post.get('leave_type_id')
            reason = post.get('reason')
            faculty_id = post.get('faculty_id')

            if not all([from_date, to_date, leave_type_id, faculty_id]):
                raise UserError(
                    "Please fill in all required fields: From Date, To Date, Leave Type, and Assigned Teacher.")

            if from_date > to_date:
                raise UserError("The 'From Date' must be before or the same as the 'To Date'.")

            post_file = post.get('supporting_document')
            file_data = post_file.read() if post_file and post_file.filename else False
            file_name = post_file.filename if file_data else False

            # --- NEW VALIDATION BLOCK ---
            if leave_type_id:
                leave_type = request.env['dsl.leave.type'].sudo().browse(int(leave_type_id))
                # Use .lower() for a robust check (catches 'Sick Leave', 'sick', etc.)
                if 'sick' in leave_type.name.lower() and not file_data:
                    raise UserError("A supporting document (e.g., medical certificate) is required for sick leave.")
            # --- END OF NEW VALIDATION ---

            # The 'dsl.leave' model uses 'faculty_id'
            vals = {
                'name': student.id,
                'from_date': from_date,
                'to_date': to_date,
                'leave_type': int(leave_type_id),
                'reason': reason,
                'state': 'draft',
                'faculty_id': int(faculty_id)
            }

            if file_data:
                vals['supporting_document'] = base64.b64encode(file_data)
                vals['supporting_document_filename'] = file_name

            request.env['dsl.leave'].sudo().create(vals)

        except (UserError, ValidationError) as e:
            error_msg = url_quote(str(e.name or 'Validation Error'))
            return request.redirect(f'/student/leave/apply?error={error_msg}')
        except Exception as e:
            _logger.error(f"Error creating leave request: {e}")
            error_msg = url_quote('An unknown error occurred.')
            return request.redirect(f'/student/leave/apply?error={error_msg}')

        return request.redirect('/student/leave')


class StudentPreEvaluation(http.Controller):

    def _current_student(self):
        return request.env['op.student'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1
        )

    # -------------------------------
    # LIST PAGE (CARD VIEW)
    # -------------------------------
    @http.route(['/student/pre-evaluations'], type='http', auth='user', website=True)
    def pre_evaluation_list(self, **kw):
        student = self._current_student()
        if not student:
            return request.redirect('/my')

        evaluations = request.env['school.pre.evaluation'].sudo().search([
            ('class_id', '=', student.class_id.id)
        ], order='create_date desc')

        return request.render('ems_student_portal.student_pre_evaluation_page', {
            'student': student,
            'evaluations': evaluations,
            'path': request.httprequest.path,
        })

    # -------------------------------
    # DETAIL PAGE
    # -------------------------------
    @http.route(['/student/pre-evaluations/<int:eval_id>'], type='http', auth='user', website=True)
    def pre_evaluation_detail(self, eval_id, **kw):
        student = self._current_student()
        evaluation = request.env['school.pre.evaluation'].sudo().browse(eval_id)

        if not evaluation or evaluation.class_id != student.class_id:
            raise AccessError("Not allowed")

        line = request.env['school.pre.evaluation.line'].sudo().search([
            ('pre_eval_id', '=', evaluation.id),
            ('student_id', '=', student.id)
        ], limit=1)
        request.env['student.portal.notification'].sudo().search([
            ('user_id', '=', request.env.user.id),
            ('type', '=', 'pre_evaluation'),
            ('record_id', '=', evaluation.id),
            ('is_read', '=', False),
        ]).write({'is_read': True})

        request.env.cr.commit()

        return request.render('ems_student_portal.student_pre_evaluation_detail_page', {
            'student': student,
            'evaluation': evaluation,
            'line': line,
            'path': request.httprequest.path,
        })

    # -------------------------------
    # VIEW FILE
    # -------------------------------
    @http.route(['/student/pre-evaluations/view/<int:line_id>'], type='http', auth='user')
    def view_pre_eval_file(self, line_id, **kw):
        line = request.env['school.pre.evaluation.line'].sudo().browse(line_id)
        if not line or not line.attachment_id:
            return request.not_found()

        data = base64.b64decode(line.attachment_id.datas)
        ctype = line.attachment_id.mimetype or 'application/pdf'
        headers = [
            ('Content-Type', ctype),
            ('Content-Disposition', f'inline; filename="{line.attachment_id.name}"')
        ]
        return request.make_response(data, headers)

    # -------------------------------
    # DOWNLOAD FILE
    # -------------------------------
    @http.route(['/student/pre-evaluations/download/<int:line_id>'], type='http', auth='user')
    def download_pre_eval_file(self, line_id, **kw):
        line = request.env['school.pre.evaluation.line'].sudo().browse(line_id)
        if not line or not line.attachment_id:
            return request.not_found()

        data = base64.b64decode(line.attachment_id.datas)
        fname = line.attachment_id.name
        ctype = line.attachment_id.mimetype or mimetypes.guess_type(fname)[0]

        headers = [
            ('Content-Type', ctype or 'application/octet-stream'),
            ('Content-Disposition', f'attachment; filename="{fname}"')
        ]
        return request.make_response(data, headers)
