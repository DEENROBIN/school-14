from odoo import http
from odoo.http import request
import json
import base64
import hashlib
from datetime import datetime, timedelta

class StudentAttendance(http.Controller):
    @http.route('/student/attendance/<int:student_id>', auth='user', type='json', methods=['POST'], csrf=False)
    def get_student_attendance(self, student_id, **kwargs):
        user_id = request.env.user.id
        student = request.env['op.student'].sudo().search([('user_id', '=', student_id)], limit=1)
        if not student:
            return {'error': 'No student record found for user'}

        # Get the selected month from the request body
        month = kwargs.get('month')
        # Get student attendance data
        attendance_lines = request.env['op.attendance.line'].sudo().search([('student_id', '=', student.id)])

        # Filter attendance data for selected month, if specified
        if month:
            try:
                selected_month = datetime.strptime(month, '%Y-%m')
                attendance_lines = attendance_lines.filtered(lambda
                                                                 line: line.attendance_date.year == selected_month.year and line.attendance_date.month == selected_month.month)
            except ValueError:
                return {'error': 'Invalid month format. Use YYYY-MM format.'}

        # Group student attendance data by day
        attendance_dict = {}
        for line in attendance_lines:
            attendance_date = datetime.strptime(line.attendance_date.strftime('%Y-%m-%d'), '%Y-%m-%d').date()
            if attendance_date not in attendance_dict:
                attendance_dict[attendance_date] = {'status': None}
            if not line.present:
                attendance_dict[attendance_date]['status'] = 'absent'
            else:
                attendance_dict[attendance_date]['status'] = 'present'

        # Format attendance data for response
        attendance_list = []
        for date, attendance in attendance_dict.items():
            attendance_list.append({
                'date': date.strftime('%d'),
                attendance['status']: 1,
            })

        # Include month in the response if a specific month was selected
        if month:
            month_year = datetime.strptime(month, '%Y-%m').strftime('%B %Y')
        else:
            month_year = None

        return {
            'id': user_id,
            'month': month_year,
            'attendance': attendance_list
        }




