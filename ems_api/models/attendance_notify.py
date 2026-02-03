from odoo import models, api

class AttendanceLine(models.Model):
    _inherit = 'dsl.attendance.line'

    @api.model
    def create(self, vals):
        line = super().create(vals)

        helper = self.env['ems.notification.helper']
        helper.notify_user(
            line.student_id.user_id,
            "Attendance Update",
            f"You are marked {line.status}",
            {
                "type": "attendance",
                "date": str(line.attendance_date)
            }
        )
        return line
