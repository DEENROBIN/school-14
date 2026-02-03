import logging
import base64
import json

from odoo import http
from odoo.http import request, Response

_logger = logging.getLogger(__name__)


# elearning document
class ElearningDocumentAPI(http.Controller):

    @http.route('/api/elearning/document/<int:student_id>', auth='public', type='json', methods=['GET'])
    def get_elearning_slides(self, student_id, **kwargs):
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

        # Fetch all slides content that have content type as 'Document' and course is not null
        slides = request.env['slide.slide'].sudo().search([
            ('slide_type', '=', 'document'),
            ('channel_id', '!=', False),
            ('channel_id.class_id', '=', cls.id)
        ])
        # Group the slides content by course name
        result_data = []
        for slide in slides:
            # if slide.channel_id.name not in slide_data:
            #     slide_data[slide.channel_id.name] = []
            if slide.datas:
                document_url = request.httprequest.host_url + 'web/content/%s?download=true' % slide.id
            result_data.append({
                'id': slide.id,
                'name': slide.name,
                'description': slide.description,
                'document': document_url
            })
        # # Convert the grouped slides content to a list of dictionaries
        # slide_list = [{'course': course_name, 'slides': slide_data[course_name]} for course_name in slide_data]
        return {'success': True, 'result_data': result_data}


# elearning presentation
class ElearningPresentationAPI(http.Controller):

    @http.route('/api/elearning/presentation/<int:student_id>', auth='public', type='json', methods=['GET'])
    def get_elearning_slides(self, student_id, **kwargs):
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

        slides = request.env['slide.slide'].sudo().search([
            ('slide_type', '=', 'presentation'),
            ('channel_id', '!=', False),
            ('channel_id.class_id', '=', cls.id)
        ])
        result_data = []
        for slide in slides:
            # if slide.channel_id.name not in slide_data:
            #     slide_data[slide.channel_id.name] = []
            if slide.datas:
                document_url = request.httprequest.host_url + 'web/content/%s?download=true' % slide.id
            result_data.append({
                'id': slide.id,
                'name': slide.name,
                'description': slide.description,
                'document': document_url
            })
        # # Convert the grouped slides content to a list of dictionaries
        # slide_list = [{'course': course_name, 'slides': slide_data[course_name]} for course_name in slide_data]
        return {'success': True, 'result_data': result_data}


# elearning video content
class ElearningVideoAPI(http.Controller):

    @http.route('/api/elearning/video/<int:student_id>', auth='public', type='json', methods=['GET'])
    def get_elearning_slides(self, student_id, **kwargs):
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

        slides = request.env['slide.slide'].sudo().search([
            ('slide_type', '=', 'video'),
            ('channel_id', '!=', False),
            ('channel_id.class_id', '=', cls.id)
        ])
        result_data = []
        for slide in slides:
            # if slide.channel_id.name not in slide_data:
            #     slide_data[slide.channel_id.name] = []
            result_data.append({
                'id': slide.id,
                'name': slide.name,
                'description': slide.description,
                'url': slide.url
            })
        # # Convert the grouped slides content to a list of dictionaries
        # slide_list = [{'course': course_name, 'slides': slide_data[course_name]} for course_name in slide_data]
        return {'success': True, 'result_data': result_data}


# elearning Infographic content
class ElearningInfographicAPI(http.Controller):

    @http.route('/api/elearning/infographic/<int:student_id>', auth='public', type='json', methods=['GET'])
    def get_elearning_slides(self, student_id, **kwargs):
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

        slides = request.env['slide.slide'].sudo().search([
            ('slide_type', '=', 'infographic'),
            ('channel_id', '!=', False),
            ('channel_id.class_id', '=', cls.id)
        ])
        result_data = []
        for slide in slides:
            # if slide.channel_id.name not in slide_data:
            #     slide_data[slide.channel_id.name] = []
            result_data.append({
                'id': slide.id,
                'name': slide.name,
                'description': slide.description,
            })
        # # Convert the grouped slides content to a list of dictionaries
        # slide_list = [{'course': course_name, 'slides': slide_data[course_name]} for course_name in slide_data]
        return {'success': True, 'result_data': result_data}

# elearning Quiz content
class ElearningQuizAPI(http.Controller):

    @http.route('/api/elearning/quiz/<int:student_id>', auth='public', type='json', methods=['GET'])
    def get_elearning_slides(self, student_id, **kwargs):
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

        slides = request.env['slide.slide'].sudo().search([
            ('slide_type', '=', 'quiz'),
            ('channel_id', '!=', False),
            ('channel_id.class_id', '=', cls.id)
        ])
        result_data = []
        for slide in slides:
            # if slide.channel_id.name not in slide_data:
            #     slide_data[slide.channel_id.name] = []
            result_data.append({
                'id': slide.id,
                'name': slide.name,
                'description': slide.description,
            })
        # # Convert the grouped slides content to a list of dictionaries
        # slide_list = [{'course': course_name, 'slides': slide_data[course_name]} for course_name in slide_data]
        return {'success': True, 'result_data': result_data}
