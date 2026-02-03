from odoo import models

class CTMarkRun(models.Model):
    _inherit = 'ems.ct.mark.run'

    def action_confirm(self):
        res = super().action_confirm()

        helper = self.env['ems.notification.helper']
        for run in self:
            for entry in run.entry_ids:
                helper.notify_user(
                    entry.student_id.user_id,
                    "CT Result Published",
                    f"{run.subject_id.name} CT result available",
                    {
                        "type": "ct_result",
                        "mark": entry.mark
                    }
                )
        return res
