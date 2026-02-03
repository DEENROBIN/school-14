from odoo import http
from odoo.http import request
import base64

class ClassRoutineAPI(http.Controller):

    # 🧩 Public image route (works for Flutter)
    @http.route('/public/class_routine/image/<int:routine_id>', type='http', auth='public', csrf=False)
    def public_class_routine_image(self, routine_id):
        """Serve the class routine image publicly (for Flutter)."""
        routine = request.env['class.routine'].sudo().browse(routine_id)
        if not routine or not routine.image:
            return request.redirect('/web/static/img/placeholder.png')
        img = base64.b64decode(routine.image)
        headers = [('Content-Type', 'image/png')]
        return request.make_response(img, headers)

    # 🧩 Public file route (works for Flutter)
    @http.route('/public/class_routine/file/<int:att_id>', type='http', auth='public', csrf=False)
    def public_class_routine_file(self, att_id, download=False):
        """Serve attached files publicly without requiring login."""
        attachment = request.env['ir.attachment'].sudo().browse(att_id)
        if not attachment:
            return request.not_found()

        file_data = base64.b64decode(attachment.datas)
        content_type = attachment.mimetype or 'application/octet-stream'
        headers = [('Content-Type', content_type)]
        if download or request.params.get('download'):
            headers.append(('Content-Disposition', f'attachment; filename="{attachment.name}"'))
        return request.make_response(file_data, headers)

    # 📘 Main API route for fetching class routines
    @http.route('/api/class_routines/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_class_routines_by_pid(self, pid):
        """
        Return class routines for the student identified by PID.
        Includes public-access URLs for images and files.
        """

        # 1️⃣ Find student
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

        # 2️⃣ Get class routines
        # 2️⃣ Get **class only** routines
        routines = request.env['class.routine'].sudo().search([
            ('routine_type', '=', 'class'),  # ⬅ ONLY CLASS ROUTINES
            '|',
            ('student_ids', 'in', student.id),
            ('class_id', '=', student.class_id.id),
        ], order='id desc')

        base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')

        # 🧩 File payload builder
        def _file_payload(att):
            mt = att.mimetype or ''
            return {
                'id': att.id,
                'name': att.name or f'file_{att.id}',
                'mimetype': mt,
                'is_image': mt.startswith('image/'),
                'is_pdf': (mt == 'application/pdf'),
                'view_url': f"{base_url}/public/class_routine/file/{att.id}",
                'download_url': f"{base_url}/public/class_routine/file/{att.id}?download=true",
            }

        routines_list = []
        for routine in routines:
            # Image
            image_info = {'has_image': False}
            if routine.image:
                image_info = {
                    'has_image': True,
                    'view_url': f"{base_url}/public/class_routine/image/{routine.id}",
                    'download_url': f"{base_url}/public/class_routine/image/{routine.id}",
                }

            # Files
            file_list = []
            if routine.attachment_ids:
                file_list = [_file_payload(att) for att in routine.attachment_ids.sudo()]

            routines_list.append({
                'id': routine.id,
                'class': routine.class_id.display_name if routine.class_id else '',
                'image': image_info,
                'files': file_list,
            })

        # ✅ Response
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
            'routines': routines_list,
        }

class ExamRoutineAPI(http.Controller):

    # ------------------------------------------------------------
    #  PUBLIC IMAGE (same as existing)
    # ------------------------------------------------------------
    @http.route('/public/class_routine/image/<int:routine_id>', type='http', auth='public', csrf=False)
    def public_class_routine_image(self, routine_id):
        routine = request.env['class.routine'].sudo().browse(routine_id)
        if not routine or not routine.image:
            return request.redirect('/web/static/img/placeholder.png')

        img = base64.b64decode(routine.image)
        headers = [('Content-Type', 'image/png')]
        return request.make_response(img, headers)

    # ------------------------------------------------------------
    #  PUBLIC FILE ROUTE (same as existing)
    # ------------------------------------------------------------
    @http.route('/public/class_routine/file/<int:att_id>', type='http', auth='public', csrf=False)
    def public_class_routine_file(self, att_id, download=False):
        attachment = request.env['ir.attachment'].sudo().browse(att_id)
        if not attachment:
            return request.not_found()

        file_data = base64.b64decode(attachment.datas)
        content_type = attachment.mimetype or 'application/octet-stream'
        headers = [('Content-Type', content_type)]

        if download or request.params.get('download'):
            headers.append(('Content-Disposition', f'attachment; filename=\"{attachment.name}\"'))

        return request.make_response(file_data, headers)

    # ------------------------------------------------------------
    #  📘 NEW API — EXAM ROUTINES ONLY
    #  /api/exam_routines/<pid>
    # ------------------------------------------------------------
    @http.route('/api/exam_routines/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_exam_routines_by_pid(self, pid):
        """
        Return *exam* routines only (routine_type='exam') for given PID.
        Includes public-access URLs for images and files.
        """

        # 1️⃣ Find student
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

        # 2️⃣ Fetch EXAM routines only
        routines = request.env['class.routine'].sudo().search([
            ('routine_type', '=', 'exam'),
            '|',
            ('student_ids', 'in', student.id),
            ('class_id', '=', student.class_id.id),
        ], order='id desc')

        base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')

        # Helper: create file JSON
        def _file_payload(att):
            mt = att.mimetype or ''
            return {
                'id': att.id,
                'name': att.name or f"file_{att.id}",
                'mimetype': mt,
                'is_image': mt.startswith('image/'),
                'is_pdf': mt == 'application/pdf',
                'view_url': f"{base_url}/public/class_routine/file/{att.id}",
                'download_url': f"{base_url}/public/class_routine/file/{att.id}?download=true",
            }

        routines_list = []
        for routine in routines:
            # Image JSON
            image_info = {'has_image': False}
            if routine.image:
                image_info = {
                    'has_image': True,
                    'view_url': f"{base_url}/public/class_routine/image/{routine.id}",
                    'download_url': f"{base_url}/public/class_routine/image/{routine.id}",
                }

            # Files JSON
            file_list = []
            if routine.attachment_ids:
                file_list = [_file_payload(a) for a in routine.attachment_ids.sudo()]

            routines_list.append({
                'id': routine.id,
                'class': routine.class_id.display_name if routine.class_id else '',
                'routine_type': routine.routine_type,
                'image': image_info,
                'files': file_list,
            })

        # 3️⃣ Final response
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
            'exam_routines': routines_list,
        }
