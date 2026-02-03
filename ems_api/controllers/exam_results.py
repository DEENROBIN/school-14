from odoo import http, fields
from odoo.http import request
import json
import base64
import hashlib


class AuthController(http.Controller):

    @http.route('/api/exam/results/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_exam_results_by_pid(self, pid, **kw):
        """Return confirmed exam results for a student found by PID."""

        # 1️⃣ Find student by PID
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

        # 2️⃣ Fetch ONLY CONFIRMED exam results ✅
        exam_results = request.env['exam.result'].sudo().search([
            ('student_id', '=', student.id),
            ('state', '=', 'confirm')   # 🔥 THIS IS THE KEY
        ])

        exam_data = []
        for exam_result in exam_results:

            # Resolve exam name safely
            exam_name = ''
            try:
                if getattr(exam_result, 's_exam_ids', False):
                    names = exam_result.s_exam_ids.mapped('name')
                    exam_name = ', '.join([n for n in names if n]) if names else ''
                elif getattr(exam_result, 'exam_id', False):
                    exam_name = exam_result.exam_id.name or ''
            except Exception:
                exam_name = getattr(exam_result, 'name', '') or str(exam_result.id)

            # Result lines
            result_details = []
            for line in exam_result.result_ids:
                result_details.append({
                    'subject_id': line.subject_id.id if line.subject_id else False,
                    'subject_name': line.subject_id.name if line.subject_id else '',
                    'maximum_marks': line.maximum_marks or 0.0,
                    'sba_marks': line.sba_marks or 0.0,
                    'ct_marks': line.ct_marks or 0.0,
                    'terms': line.terms or '',
                    'obtain_marks': line.obtain_marks or 0.0,
                    'total_percentage': line.total_percentage or 0.0,
                    'gpa': line.gpa or 0.0,
                    'grade_line': line.grade_line_id.name if line.grade_line_id else '',
                })

            exam_data.append({
                'exam_id': exam_result.id,
                'exam_name': exam_name,
                'result_details': result_details,
            })

        # 3️⃣ Final response (unchanged)
        return {
            'pid': pid,
            'student_id': student.id,
            'student_name': student.name,
            'email': student.email,
            'partner_id': student.partner_id.id if student.partner_id else False,
            'phone': student.mobile,
            'result_data': exam_data,
        }






    # @http.route('/api/exam/results/<int:student_id>', auth='user', type='json', methods=['GET'])
    # def get_exam_results(self, student_id, **kw):
    #     user_id = request.env.user.id
    #     student = request.env['op.student'].sudo().search([('user_id', '=', student_id)], limit=1)
    #     if not student:
    #         return {'error': 'No student record found for user'}
    #
    #     result_data = []
    #     result_data = request.env['exam.result'].sudo().search([('student_id', '=', student.id)])
    #     if result_data:
    #         student_name = student.name
    #         exam_data = []
    #
    #         for exam_result in result_data:
    #             exam_name = exam_result.s_exam_ids.name
    #             result_details = []
    #
    #             for result in exam_result.result_ids:
    #                 subject_name = result.subject_id.name
    #                 maximum_marks = result.maximum_marks
    #                 sba_marks = result.sba_marks
    #                 ct_marks = result.ct_marks
    #                 terms = result.terms
    #                 obtain_marks = result.obtain_marks
    #                 total_percentage = result.total_percentage
    #                 # highest_marks = exam_result.highest_mark(exam_result.id, result.subject_id.id)
    #                 gpa = result.gpa
    #                 grade_line = result.grade_line_id.name
    #
    #                 result_details.append({
    #                     'subject_name': subject_name,
    #                     'maximum_marks': maximum_marks,
    #                     'sba_marks': sba_marks,
    #                     'ct_marks': ct_marks,
    #                     'terms': terms,
    #                     'obtain_marks': obtain_marks,
    #                     'total_percentage': total_percentage,
    #                     # 'highest_marks': highest_marks,
    #                     'gpa': gpa,
    #                     'grade_line': grade_line
    #                 })
    #
    #             exam_data.append({
    #                 'exam_name': exam_name,
    #                 'result_details': result_details
    #             })
    #
    #         return {
    #             'id': user_id,
    #             'student_name': student_name,
    #             'result_data': exam_data
    #         }
    #     else:
    #         return {'error': 'No exam results found for student'}
