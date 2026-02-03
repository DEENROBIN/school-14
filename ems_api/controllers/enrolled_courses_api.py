from odoo import http, fields
from odoo.http import request, Response
from datetime import datetime
from odoo.addons.ems_api.controllers.main import _generate_image_path
class EnrolledCourses(http.Controller):
    @http.route('/api/enrolled/courses/<int:student_id>', auth='public', type='json', methods=['GET'])
    def get_student_courses(self, student_id=None, **kwargs):
        # Fetch the student object
        student = request.env['op.student'].sudo().search([('user_id', '=', student_id)], limit=1)

        # Check if the student object exists
        if not student:
            return {'success': False, 'message': 'Student not found'}

        # Fetch all the enroll courses
        all_courses = request.env['slide.channel'].sudo().search(
            [('partner_ids.id', '=', student.partner_id.id), ('name', '!=', False)])

        # Create a list of dictionaries for each course with the course name, enrollment status, enrolled date, and course image URL
        course_list = []
        for course in all_courses:
            enrolled = ''
            enrolled_date = ''
            if course.partner_ids.filtered(lambda p: p.id == student.partner_id.id):
                enrolled = 'enrolled'
                enrolled_partner = request.env['slide.channel.partner'].sudo().search(
                    [('partner_id', '=', student.partner_id.id), ('channel_id', '=', course.id)], limit=1)
                if enrolled_partner:
                    enrolled_date = enrolled_partner.create_date.date()
            course_dict = {'name': course.name, 'status': enrolled, 'enrolled_date': enrolled_date,
                           'image':_generate_image_path(model=course._name, id=course.id,
                                                  field='image_1920') or None,}
            course_list.append(course_dict)

        return {'success': True, 'courses': course_list}

