from odoo import http
from odoo.http import request



class AuthController(http.Controller):

    @http.route('/api/ct/markrun/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_ct_mark_run_by_pid(self, pid, **kw):
        """
        Return aggregated CT marks for a student identified by PID.
        Similar structure to /api/ct/exams/<pid>, but sourced from ems.ct.mark.run.
        """
        # 1) Find student
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

        # 2) Find all CT mark runs that include entries for this student
        ct_runs = request.env['ems.ct.mark.run'].sudo().search([
            ('entry_ids.student_id', '=', student.id)
        ], order='create_date desc')

        if not ct_runs:
            return {
                'pid': pid,
                'student_id': student.id,
                'student_name': student.name,
                'email': student.email,
                'partner_id': student.partner_id.id if student.partner_id else False,
                'phone': student.mobile,
                'ct_mark_runs': [],
                'message': 'No CT mark run records found for this student',
            }

        # 3) Collect data for each mark run
        ct_mark_runs = []
        for run in ct_runs:
            entries = run.entry_ids.filtered(lambda e: e.student_id.id == student.id)

            entry_details = []
            for entry in entries:
                entry_details.append({
                    'entry_id': entry.id,
                    'mark': float(entry.mark or 0.0),
                    'method': entry.method or '',
                    'start_date': str(entry.start_date or ''),
                    'end_date': str(entry.end_date or ''),
                })

            ct_mark_runs.append({
                'run_id': run.id,
                'run_name': run.name,
                'academic_year': run.academic_year_id.display_name if run.academic_year_id else '',
                'class_name': run.class_id.display_name if run.class_id else '',
                'subject_name': run.subject_id.display_name if run.subject_id else '',
                'method': run.method or '',
                'start_date': str(run.start_date or ''),
                'end_date': str(run.end_date or ''),
                'entry_count': run.entry_count,
                'entries': entry_details,
            })

        # 4) Final response payload
        return {
            'pid': pid,
            'student_id': student.id,
            'student_name': student.name,
            'email': student.email,
            'partner_id': student.partner_id.id if student.partner_id else False,
            'phone': student.mobile,
            'ct_mark_runs': ct_mark_runs,
        }

    @http.route('/api/ct/exams/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_ct_exams_by_pid(self, pid, **kw):
        """
        Return CT exam records for the student identified by PID.
        Structure is aligned with /api/exam/results/<pid> for consistency.
        """
        # 1) Find student
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

        # 2) Fetch CT exam lines for that student (each line belongs to one exam)
        line_model = request.env['ct.exam.line'].sudo()
        lines = line_model.search([('student_id', '=', student.id)], order='id desc')

        ct_data = []
        for line in lines:
            exam = line.exam_id  # ems.ct.exam
            # Best-effort exam name
            exam_name = ''
            try:
                exam_name = exam.name or ''
            except Exception:
                exam_name = str(exam.id)

            ct_data.append({
                # Exam header
                'ct_exam_id': exam.id,
                'ct_exam_name': exam_name,
                'exam_date': str(exam.date or '') if hasattr(exam, 'date') else '',
                'state': getattr(exam, 'state', '') or '',
                'academic_year': exam.academic_year_id.display_name if exam.academic_year_id else '',
                'class_name': exam.class_id.display_name if exam.class_id else '',
                'subject_name': exam.subject_id.display_name if exam.subject_id else '',

                # Per-student details (keep a list to mirror "result_details" style)
                'ct_details': [{
                    'mark': float(line.mark or 0.0),
                    'remarks': line.remarks or '',
                }],
            })

        # 3) Top-level payload (same friendly student fields as your other API)
        return {
            'pid': pid,
            'student_id': student.id,
            'student_name': student.name,
            'email': student.email,
            'partner_id': student.partner_id.id if student.partner_id else False,
            'phone': student.mobile,
            'ct_data': ct_data,  # analogous to "result_data" in your exam API
        }
