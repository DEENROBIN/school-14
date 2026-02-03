from odoo import http, fields
from odoo.http import request, Response
from datetime import datetime

class ElearningEnrollment(http.Controller):
    @http.route('/api/elearning/enroll/<int:student_id>/<int:course_id>', auth='public', type='json', methods=['POST'])
    def enroll_user_in_course(self, student_id=None, course_id=None, **kwargs):
        student = request.env['op.student'].sudo().search([('user_id', '=', student_id)], limit=1)

        # Check if the student object exists
        if not student:
            return {'success': False, 'message': 'Student not found'}

        # Fetch the course object
        course = request.env['slide.channel'].sudo().search([('id', '=', course_id), ('name', '!=', False)])

        # Check if the course object exists for the student
        if not course:
            return {'success': False, 'message': 'Course not found'}

        # Check if the student is already enrolled in the course
        if student.partner_id.id in course.partner_ids.ids:
            return {'success': False, 'message': 'Student is already enrolled in this course'}

        # Create a new record in slide.channel.partner for the student enrollment
        enroll_data = {
            'partner_id': student.partner_id.id,
            'channel_id': course.id,
        }
        request.env['slide.channel.partner'].sudo().create(enroll_data)

        # Enroll the student in the course
        course.write({'partner_ids': [(4, student.partner_id.id)]})

        return {'success': True, 'message': 'Student enrolled in the course successfully'}


