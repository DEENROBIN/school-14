from odoo import models

class WSMAssignmentLine(models.Model):
    _inherit = 'wsm.assignment.line'

    def write(self, vals):
        res = super().write(vals)

        if 'obtained_marks' in vals or 'remarks' in vals:
            helper = self.env['ems.notification.helper']
            for line in self:
                helper.notify_user(
                    line.student_id.user_id,
                    "Assignment Result",
                    "Your assignment has been checked",
                    {
                        "type": "assignment_result",
                        "line_id": line.id,
                        "marks": line.obtained_marks
                    }
                )
        return res
