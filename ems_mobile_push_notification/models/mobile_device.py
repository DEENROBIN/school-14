from odoo import models, fields

class PushToken(models.Model):
    _name = 'push.token'
    _description = 'FCM Device Tokens'
    _rec_name = 'user_id'

    user_id = fields.Many2one(
        'res.users', required=True, ondelete='cascade'
    )
    token = fields.Char(required=True, index=True)
    platform = fields.Selection([
        ('android', 'Android'),
        ('ios', 'iOS'),
        ('web', 'Web'),
    ], default='android')
