# -*- coding: utf-8 -*-
import json
import hashlib
import base64
from odoo import http
from odoo.http import request

class UserAuthAPI(http.Controller):

    # ============================================================
    #   ✔ PUBLIC STUDENT IMAGE ROUTES (Flutter-safe)
    # ============================================================
 # AUTHENTICION
    @http.route('/public/student/image/<int:student_id>', type='http', auth='public', csrf=False)
    def public_student_image(self, student_id):
        """Serve student image publicly (Flutter-safe)."""
        student = request.env['op.student'].sudo().browse(student_id)
        if not student or not student.image_1920:
            # return placeholder image
            return request.redirect('/web/static/img/placeholder.png')

        try:
            img = base64.b64decode(student.image_1920)
        except Exception:
            return request.redirect('/web/static/img/placeholder.png')

        headers = [('Content-Type', 'image/png')]
        return request.make_response(img, headers)

    @http.route('/public/student/image/download/<int:student_id>', type='http', auth='public', csrf=False)
    def public_student_image_download(self, student_id):
        """Public download URL for student image."""
        student = request.env['op.student'].sudo().browse(student_id)
        if not student or not student.image_1920:
            return request.not_found()

        img = base64.b64decode(student.image_1920)
        headers = [
            ('Content-Type', 'image/png'),
            ('Content-Disposition', f'attachment; filename="student_{student_id}.png"')
        ]
        return request.make_response(img, headers)

    # ============================================================
    #   ✔ USER AUTH API WITH PUBLIC IMAGE URL
    # ============================================================

    @http.route('/api/user/authenticate', type='json', auth='public', methods=['POST'], csrf=False)
    def authenticate(self, **kwargs):
        data = json.loads(request.httprequest.data)
        email = data.get('email')
        password = data.get('password')

        try:
            # Login authentication
            request.session.authenticate(request.db, email, password)
            user = request.env.user
            token = self.generate_token(user)
            session_id = request.session.sid

            # -------------------------------------------
            #   FIND STUDENT RECORD FOR LOGGED USER
            # -------------------------------------------
            student = request.env['op.student'].sudo().search([
                '|', ('user_id', '=', user.id), ('email', '=', email)
            ], limit=1)

            student_profile = {}

            if student:

                def fmt_date(d):
                    if not d:
                        return ''
                    try:
                        return d.strftime('%Y-%m-%d')
                    except Exception:
                        return str(d)

                # Institute
                institute_name = student.company_id.name if student.company_id else request.env.company.name

                # Class / Grade / Branch
                cls = student.class_id
                grade_value = cls.display_name if cls else ''
                branch_name = ''

                if cls:
                    if hasattr(cls, 'branch_id') and cls.branch_id:
                        branch_name = cls.branch_id.name or cls.branch_id.display_name or ''
                    elif hasattr(cls, 'branch'):
                        temp = getattr(cls, 'branch')
                        branch_name = getattr(temp, 'name', temp) or ''

                # Academic Year
                year_rec = (
                    getattr(student, 'year_id', False)
                    or getattr(student, 'academic_year_id', False)
                    or getattr(student, 'year', False)
                )
                issue_date = fmt_date(getattr(year_rec, 'date_start', False) if year_rec else False)
                expire_date = fmt_date(getattr(year_rec, 'date_stop', False) if year_rec else False)

                # -------------------------------------------
                #   PUBLIC IMAGE URL (Flutter-friendly)
                # -------------------------------------------
                base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url', '').rstrip('/')

                image_url = f"{base_url}/public/student/image/{student.id}"
                image_download_url = f"{base_url}/public/student/image/download/{student.id}"

                # Base64 image fallback
                image_b64 = ''
                if student.image_1920:
                    try:
                        image_b64 = base64.b64encode(student.image_1920).decode('utf-8')
                    except Exception:
                        image_b64 = ''

                # Father / Mother
                father = getattr(student, 'father_name', '') or getattr(student, 'fathername', '') or ''
                mother = getattr(student, 'mother_name', '') or getattr(student, 'mothername', '') or ''

                # ------------------------------------------------
                #   FINAL STUDENT PROFILE PAYLOAD
                # ------------------------------------------------
                student_profile = {
                    'pid': student.pid or '',
                    'student_name': getattr(student, 'first_name', '') or student.name or '',
                    'email': student.email or '',
                    'institute': institute_name or '',
                    'branch': branch_name,
                    'grade': grade_value,
                    'bloodgroup': getattr(student, 'blood_group', '') or '',
                    'gender': getattr(student, 'gender', '') or '',
                    'dob': fmt_date(student.birth_date),
                    'issue_date': issue_date,
                    'expire_date': expire_date,
                    'fathername': father,
                    'mothername': mother,
                    'cellphone': student.mobile or student.phone or '',
                    'image_url': image_url,
                    'image_download_url': image_download_url,
                    'image_base64': image_b64,
                }

            # ============================================================
            #   ✔ SUCCESS RESPONSE
            # ============================================================
            response = {
                'success': True,
                'uid': user.id,
                'token': token,
                'session_id': session_id,
                'student_profile': student_profile or None
            }
            return {'result': json.dumps(response)}

        except Exception as e:
            # ============================================================
            #   ❌ ERROR RESPONSE
            # ============================================================
            error_response = {
                'success': False,
                'error': str(e)
            }
            return {'result': json.dumps(error_response)}

    # ============================================================
    #   TOKEN GENERATOR
    # ============================================================
    def generate_token(self, user):
        salt = 'random_string'
        email = user.email or ''
        text = email + salt
        hashed = hashlib.sha256(text.encode('utf-8')).digest()
        return base64.b64encode(hashed).decode('utf-8')



# class UserAuthAPI(http.Controller):
#
#     @http.route('/public/student/image/<int:student_id>', type='http', auth='public', csrf=False)
#     def public_student_image(self, student_id):
#         """Serve student image publicly (Flutter-safe)."""
#         student = request.env['op.student'].sudo().browse(student_id)
#         if not student or not student.image_1920:
#             # return a placeholder image if not found
#             return request.redirect('/web/static/img/placeholder.png')
#
#         img = base64.b64decode(student.image_1920)
#         headers = [('Content-Type', 'image/png')]
#         return request.make_response(img, headers)
#
#     @http.route('/public/student/image/download/<int:student_id>', type='http', auth='public', csrf=False)
#     def public_student_image_download(self, student_id):
#         """Public download URL for student image."""
#         student = request.env['op.student'].sudo().browse(student_id)
#         if not student or not student.image_1920:
#             return request.not_found()
#
#         img = base64.b64decode(student.image_1920)
#         headers = [
#             ('Content-Type', 'image/png'),
#             ('Content-Disposition', f'attachment; filename="student_{student_id}.png"')
#         ]
#         return request.make_response(img, headers)
#
#     @http.route('/api/user/authenticate', type='json', auth='public', methods=['POST'], csrf=False)
#     def authenticate(self, **kwargs):
#         data = json.loads(request.httprequest.data)
#         email = data.get('email')
#         password = data.get('password')
#
#         try:
#             # Authenticate user
#             request.session.authenticate(request.db, email, password)
#             user = request.env.user
#             token = self.generate_token(user)
#             session_id = request.session.sid  # Session ID
#
#             # --- Try to find related student record ---
#             student = request.env['op.student'].sudo().search([
#                 '|', ('user_id', '=', user.id), ('email', '=', email)
#             ], limit=1)
#
#             student_profile = {}
#             if student:
#                 def fmt_date(d):
#                     if not d:
#                         return ''
#                     try:
#                         return d.strftime('%Y-%m-%d')
#                     except Exception:
#                         return str(d)
#
#                 # Institute
#                 institute_name = student.company_id.name if student.company_id else request.env.company.name
#
#                 # Class / Grade and Branch
#                 cls = student.class_id
#                 grade_value = cls.display_name if cls else ''
#                 branch_name = ''
#                 if cls:
#                     if hasattr(cls, 'branch_id') and cls.branch_id:
#                         branch_name = getattr(cls.branch_id, 'name', '') or getattr(cls.branch_id, 'display_name', '')
#                     elif hasattr(cls, 'branch'):
#                         val = getattr(cls, 'branch')
#                         branch_name = getattr(val, 'name', val) or ''
#
#                 # Academic Year (issue/expire dates)
#                 year_rec = (
#                         getattr(student, 'year_id', False)
#                         or getattr(student, 'academic_year_id', False)
#                         or getattr(student, 'year', False)
#                 )
#                 date_start = getattr(year_rec, 'date_start', False) if year_rec else False
#                 date_stop = getattr(year_rec, 'date_stop', False) if year_rec else False
#                 issue_date = fmt_date(date_start)
#                 expire_date = fmt_date(date_stop)
#
#                 # Image URLs
#                 base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url', '').rstrip('/')
#                 img_path = f"/web/image?model=op.student&id={student.id}&field=image_1920"
#                 image_url = f"{base_url}{img_path}"
#                 image_download_url = f"{image_url}&download=1&filename={(student.pid or 'student')}.png"
#
#                 # Parents
#                 father = getattr(student, 'father_name', False) or getattr(student, 'fathername', '') or ''
#                 mother = getattr(student, 'mother_name', False) or getattr(student, 'mothername', '') or ''
#
#                 # ✅ Safe image encoding for JSON
#                 image_b64 = ''
#                 if student.image_1920:
#                     try:
#                         image_b64 = base64.b64encode(student.image_1920).decode('utf-8')
#                     except Exception:
#                         image_b64 = ''
#
#                 # Student profile data
#                 student_profile = {
#                     'pid': student.pid or '',
#                     'student_name': getattr(student, 'first_name', '') or (student.name or ''),
#                     'email': student.email or '',
#                     'institute': institute_name or '',
#                     'branch': branch_name,
#                     'grade': grade_value,
#                     'bloodgroup': getattr(student, 'blood_group', '') or '',
#                     'gender': getattr(student, 'gender', '') or '',
#                     'dob': fmt_date(getattr(student, 'birth_date', None)),
#                     'issue_date': issue_date,
#                     'expire_date': expire_date,
#                     'fathername': father,
#                     'mothername': mother,
#                     'cellphone': student.mobile or student.phone or '',
#                     'image_url': image_url,
#                     'image_download_url': image_download_url,
#                     'image_base64': image_b64,
#                 }
#
#             # --- Success Response ---
#             response = {
#                 'success': True,
#                 'uid': user.id,
#                 'token': token,
#                 'session_id': session_id,
#                 'student_profile': student_profile or None
#             }
#             return {'result': json.dumps(response)}
#
#         except Exception as e:
#             # --- Error Response ---
#             error_response = {
#                 'success': False,
#                 'error': str(e)
#             }
#             return {'result': json.dumps(error_response)}
#
#     def generate_token(self, user):
#         """Generate secure base64 token using email + salt."""
#         salt = 'random_string'
#         email = user.email or ''
#         text = email + salt
#         hash_object = hashlib.sha256(text.encode('utf-8'))
#         hash_string = base64.b64encode(hash_object.digest()).decode('utf-8')
#         return hash_string
