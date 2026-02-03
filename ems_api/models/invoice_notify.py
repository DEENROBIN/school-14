from odoo import models, api

class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.model
    def create(self, vals):
        move = super().create(vals)

        if move.move_type == 'out_invoice':
            helper = self.env['ems.notification.helper']
            for user in move.partner_id.user_ids:
                helper.notify_user(
                    user,
                    "New Invoice",
                    f"Invoice {move.name} generated",
                    {
                        "type": "invoice",
                        "invoice_id": move.id
                    }
                )
        return move
