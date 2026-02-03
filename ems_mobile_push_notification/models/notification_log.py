from odoo import models, api

class OpNoticeBoard(models.Model):
    _inherit = 'op.notice.board'

    @api.model
    def create(self, vals):
        notice = super().create(vals)

        # Decide who gets the notice
        if notice.general:
            students = self.env['op.student'].search([])
        else:
            students = self.env['op.student'].search([
                ('class_id', '=', notice.class_id.id)
            ])

        # 🔔 PUSH NOTIFICATION
        for student in students:
            if student.user_id:
                student.user_id.push_notify(
                    title="New Notice",
                    body=notice.subject or "New notice published",
                    data={
                        "type": "notice",
                        "notice_id": notice.id,
                        "class_id": notice.class_id.id if notice.class_id else None
                    }
                )

        return notice

class WSMAssignment(models.Model):
    _inherit = 'wsm.assignment'

    @api.model
    def create(self, vals):
        assignment = super().create(vals)

        students = self.env['op.student'].search([
            ('class_id', '=', assignment.class_id.id)
        ])

        for student in students:
            if student.user_id:
                student.user_id.push_notify(
                    title="New Assignment",
                    body=assignment.name,
                    data={
                        "type": "assignment",
                        "assignment_id": assignment.id
                    }
                )

        return assignment

class WSMAssignmentLine(models.Model):
    _inherit = 'wsm.assignment.line'

    def write(self, vals):
        res = super().write(vals)

        # Notify only when marks/remarks updated
        if 'obtained_marks' in vals or 'remarks' in vals:
            for line in self:
                if line.student_id.user_id:
                    line.student_id.user_id.push_notify(
                        title="Assignment Checked",
                        body="Your assignment has been reviewed",
                        data={
                            "type": "assignment_result",
                            "line_id": line.id,
                            "marks": line.obtained_marks or 0
                        }
                    )
        return res

class CTMarkRun(models.Model):
    _inherit = 'ems.ct.mark.run'

    def action_confirm(self):
        res = super().action_confirm()

        for run in self:
            for entry in run.entry_ids:
                if entry.student_id.user_id:
                    entry.student_id.user_id.push_notify(
                        title="CT Result Published",
                        body=f"{run.subject_id.name} CT result available",
                        data={
                            "type": "ct_result",
                            "mark": entry.mark
                        }
                    )
        return res

class ExamResult(models.Model):
    _inherit = 'exam.result'

    def write(self, vals):
        res = super().write(vals)

        if vals.get('state') == 'confirm':
            for result in self:
                if result.student_id.user_id:
                    result.student_id.user_id.push_notify(
                        title="Exam Result Published",
                        body="Your exam result is now available",
                        data={
                            "type": "exam_result",
                            "exam_id": result.id
                        }
                    )
        return res

class AttendanceLine(models.Model):
    _inherit = 'dsl.attendance.line'

    @api.model
    def create(self, vals):
        line = super().create(vals)

        if line.student_id.user_id:
            line.student_id.user_id.push_notify(
                title="Attendance Update",
                body=f"You are marked {line.status}",
                data={
                    "type": "attendance",
                    "date": str(line.attendance_date)
                }
            )
        return line
