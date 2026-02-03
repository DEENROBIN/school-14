from odoo import models

class ExamResult(models.Model):
    _inherit = 'exam.result'

    def write(self, vals):
        res = super().write(vals)

        if vals.get('state') == 'confirm':
            helper = self.env['ems.notification.helper']
            for result in self:
                helper.notify_user(
                    result.student_id.user_id,
                    "Exam Result Published",
                    "Your exam result is now available",
                    {
                        "type": "exam_result",
                        "exam_id": result.id
                    }
                )
        return res
