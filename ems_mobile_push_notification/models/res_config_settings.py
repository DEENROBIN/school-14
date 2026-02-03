from odoo import models
from ..services.fcm_sender import send_push

class ResUsers(models.Model):
    _inherit = 'res.users'

    def push_notify(self, title, body, data=None):
        tokens = self.env['push.token'].sudo().search([
            ('user_id', '=', self.id)
        ]).mapped('token')

        if tokens:
            send_push(tokens, title, body, data)
