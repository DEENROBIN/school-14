from odoo import http
from odoo.http import request
import json
import base64
import hashlib
from odoo.addons.ems_api.controllers.main import _generate_image_path

class UserProfile(http.Controller):
    @http.route('/api/user-profile/<int:student_id>', type='json', auth='user')
    def get_student_profile(self, student_id):
        user_id = request.env.user.id
        student = request.env['op.student'].sudo().search([('user_id', '=', student_id)], limit=1)
        if not student:
            return {'error': 'No student record found for user'}

        # Create a response dictionary
        for stu in student:
            response = {
                'id': user_id,
                'currency': stu.currency_id.name,
                'address': stu.p_street,
                'city': stu.city,
                'postcode': stu.zip,
                'country': stu.country_id.name,
                'student_id': stu.pid,
                'roll_no': stu.roll_no,
                'blood_group': stu.blood_group,
                'class': stu.class_id.name,
                'student_name': stu.name,
                'birth_date': stu.birth_date,
                'mobile': stu.mobile,
                'email': stu.email,
                'image': _generate_image_path(model=stu._name, id=stu.id,
                                                  field='image_1920') or None,
            }
        return response