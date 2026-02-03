from odoo import http
from odoo.http import request

from odoo import http
from odoo.http import request


class ExamApi(http.Controller):

    @http.route('/api/exam/schedule/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_exam_details_by_pid(self, pid, **kw):
        """
        Return all exam schedules for a student based on PID.
        Same API style as exam results & invoice APIs.
        """

        # 1️⃣ Find student using PID
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

        # 2️⃣ Get class of the student
        cls = student.class_id
        if not cls:
            return {'error': 'Class not found for this student'}

        # 3️⃣ Fetch exams for this class
        exams = request.env['exam.exam'].sudo().search([
            ('student_class', '=', cls.id)
        ])

        exam_data = []

        # 4️⃣ Loop through each exam
        for exam in exams:
            schedule_data = []

            # 5️⃣ Iterate schedule IDs (exam.exam_schedule_ids)
            for schedule in exam.exam_schedule_ids:
                timetable = schedule.timetable_id

                if not timetable:
                    continue

                # 6️⃣ Iterate timetable lines
                for line in timetable.exam_timetable_line_ids:
                    schedule_data.append({
                        'exam_date': str(line.exm_date) if line.exm_date else '',
                        'day_of_week': line.day_of_week or '',
                        'subject_name': line.subject_id.name if line.subject_id else '',
                        'start_time': str(line.start_time) if line.start_time else '',
                        'end_time': str(line.end_time) if line.end_time else '',
                        'teacher_name': line.teacher_id.name if line.teacher_id else '',
                        'class_room': line.class_room_id.name if line.class_room_id else '',
                    })

            exam_data.append({
                'exam_id': exam.id,
                'exam_code': exam.exam_code,
                'exam_name': exam.name,
                'academic_year': exam.academic_year.name if exam.academic_year else '',
                'start_date': str(exam.start_date) if exam.start_date else '',
                'end_date': str(exam.end_date) if exam.end_date else '',
                'class': exam.student_class.name if exam.student_class else '',
                'schedules': schedule_data,
            })

        # 7️⃣ Final output (same structure as other APIs)
        return {
            'pid': pid,
            'student_id': student.id,
            'student_name': student.name,
            'email': student.email or '',
            'partner_id': student.partner_id.id if student.partner_id else False,
            'phone': student.mobile or '',
            'result_data': exam_data,  # Keeping same key name for easy frontend mapping
        }

#
#


# class ExamApi(http.Controller):
#     @http.route('/api/exam/<int:student_id>', type='json', auth='user')
#     def get_exam_details(self, student_id):
#         student = request.env['op.student'].sudo().search([('user_id', '=', student_id)], limit=1)
#
#         # Check if the student object exists
#         if not student:
#             return {'success': False, 'message': 'Student not found'}
#
#         # Fetch the class object associated with the student
#         cls = student.class_id
#
#         # Check if the class object exists
#         if not cls:
#             return {'success': False, 'message': 'Class not found'}
#
#         # Fetch all channels that have course name and class_id
#         exams = request.env['exam.exam'].sudo().search([
#             ('student_class', '=', cls.id)
#         ])
#         result_data = []
#
#         # Group the channels by course name
#         for exam in exams:
#             result_data.append({
#                 'id': exam.id,
#                 'exam_code': exam.exam_code,
#                 'exam_name': exam.name,
#                 'academic_year': exam.academic_year.name,
#                 'start_date': exam.start_date,
#                 'end_date': exam.end_date,
#                 'class': exam.student_class.name
#             })
#
#         return {'success': True, 'result_data': result_data}
