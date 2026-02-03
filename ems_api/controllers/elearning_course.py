import logging
import base64
import json

from odoo import http
from odoo.http import request, Response
from odoo.addons.ems_api.controllers.main import _generate_image_path
_logger = logging.getLogger(__name__)


class ElearningAPI(http.Controller):

    @http.route('/api/elearning/courses/<int:student_id>', auth='public', type='json', methods=['GET'])
    def get_elearning_channels(self, student_id, **kwargs):
        # Fetch the student object
        student = request.env['op.student'].sudo().search([('user_id', '=', student_id)], limit=1)

        # Check if the student object exists
        if not student:
            return {'success': False, 'message': 'Student not found'}

        # Fetch the class object associated with the student
        cls = student.class_id

        # Check if the class object exists
        if not cls:
            return {'success': False, 'message': 'Class not found'}

        # Fetch all channels that have course name and class_id
        channels = request.env['slide.channel'].sudo().search([
            ('name', '!=', False),
            ('class_id', '=', cls.id)
        ])
        result_data = []

        # Group the channels by course name
        for course in channels:
            result_data.append({
                'id': course.id,
                'course_name': course.name,
                'image':_generate_image_path(model=course._name, id=course.id,
                                                  field='image_1920') or None,
            })

        # Convert the grouped channels to a list of dictionaries
        # channel_list = [channel_data[course_name] for course_name in channel_data]

        return {'success': True, 'result_data': result_data}




