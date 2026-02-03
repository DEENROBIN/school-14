from odoo import http, fields
from odoo.http import request

class StudentAttendanceAPIController(http.Controller):

# attendance
    @http.route('/api/attendance/student/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_student_attendance(self, pid, **kw):
        """
        Return detailed attendance data for a student identified by PID.
        Structure similar to your other APIs.
        """

        # 1️⃣ Find student by PID
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

        # 2️⃣ Fetch all attendance lines for this student
        attendance_lines = request.env['dsl.attendance.line'].sudo().search(
            [('student_id', '=', student.id)],
            order='attendance_date desc'
        )

        if not attendance_lines:
            return {
                'pid': pid,
                'student_id': student.id,
                'student_name': student.name,
                'attendance_summary': {
                    'total_present': 0,
                    'total_absent': 0,
                    'total_leave': 0,
                },
                'attendance_records': [],
                'message': 'No attendance records found for this student.'
            }

        # 3️⃣ Helper for formatting date
        def _fmt_date(d):
            if not d:
                return ''
            try:
                return fields.Date.to_string(d)
            except Exception:
                return str(d)

        # 4️⃣ Build attendance list
        attendance_data = []
        for line in attendance_lines:
            sheet = line.sheet_id
            attendance_data.append({
                'attendance_id': sheet.id,
                'date': _fmt_date(sheet.date),
                'class': sheet.student_class.display_name if sheet.student_class else '',
                'teacher': sheet.teacher_id.display_name if sheet.teacher_id else '',
                'status': line.status or '',
                'remark': line.remark or '',
                'is_present': bool(line.present),
                'is_absent': bool(line.absent),
                'is_leave': bool(line.leave),
            })

        # 5️⃣ Summary counts
        total_present = student.total_present
        total_absent = student.total_absent
        total_leave = student.total_leave

        # 6️⃣ Final structured response
        return {
            'pid': pid,
            'student_id': student.id,
            'student_name': student.name,
            'email': student.email or '',
            'phone': student.mobile or '',
            'partner_id': student.partner_id.id if student.partner_id else False,
            'class': student.class_id.display_name if student.class_id else '',
            'attendance_summary': {
                'total_present': total_present,
                'total_absent': total_absent,
                'total_leave': total_leave,
            },
            'attendance_records': attendance_data,
        }
