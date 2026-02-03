# controllers/student_profile_api.py
from odoo import http
from odoo.http import request
import base64

class StudentProfileAPIController(http.Controller):

    # 🧩 Public image route (for Flutter)
    @http.route('/public/student/image/<int:student_id>', type='http', auth='public', csrf=False)
    def public_student_image(self, student_id):
        """
        Serve student image publicly (for Flutter mobile app).
        """
        student = request.env['op.student'].sudo().browse(student_id)
        if not student or not student.image_1920:
            # Fallback placeholder
            return request.redirect('/web/static/img/placeholder.png')

        img = base64.b64decode(student.image_1920)
        headers = [('Content-Type', 'image/png')]
        return request.make_response(img, headers)

    # 📘 Main API endpoint
    @http.route('/api/student/profile/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_student_profile_by_pid(self, pid, **kw):
        """
        Return student profile info by PID.
        Includes public-access image URLs for Flutter.
        """
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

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
                branch_name = getattr(cls.branch_id, 'name', '') or getattr(cls.branch_id, 'display_name', '')
            elif hasattr(cls, 'branch'):
                val = getattr(cls, 'branch')
                branch_name = getattr(val, 'name', val) or ''

        # Academic Year (issue/expire dates)
        year_rec = (
            getattr(student, 'year_id', False)
            or getattr(student, 'academic_year_id', False)
            or getattr(student, 'year', False)
        )
        issue_date = fmt_date(getattr(year_rec, 'date_start', False) if year_rec else False)
        expire_date = fmt_date(getattr(year_rec, 'date_stop', False) if year_rec else False)

        # 👇 Public image URLs
        base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url', '').rstrip('/')
        image_url = f"{base_url}/public/student/image/{student.id}"
        image_download_url = f"{base_url}/public/student/image/{student.id}?download=1"

        # Parent details
        father = getattr(student, 'father_name', '') or getattr(student, 'fathername', '') or ''
        mother = getattr(student, 'mother_name', '') or getattr(student, 'mothername', '') or ''

        # 🧩 Build final profile dict
        profile = {
            'pid': student.pid or '',
            'student_name': getattr(student, 'first_name', '') or (student.name or ''),
            'email': student.email or '',
            'institute': institute_name or '',
            'branch': branch_name,
            'grade': grade_value,
            'bloodgroup': getattr(student, 'blood_group', '') or '',
            'gender': getattr(student, 'gender', '') or '',
            'dob': fmt_date(getattr(student, 'birth_date', None)),
            'issue_date': issue_date,
            'expire_date': expire_date,
            'fathername': father,
            'mothername': mother,
            'cellphone': student.mobile or student.phone or '',
            'image_url': image_url,
            'image_download_url': image_download_url,
            'image_base64': student.image_1920 or '',
        }

        return {
            'pid': pid,
            'student_profile': profile,
        }
