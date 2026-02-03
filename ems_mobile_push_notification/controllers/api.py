from odoo import http
from odoo.http import request

class PushController(http.Controller):

    @http.route(
        '/api/push/register-token',
        type='json',
        auth='user',
        methods=['POST']
    )
    def register_token(self, **payload):

        token = payload.get('fcm_token')
        platform = payload.get('platform', 'android')
        user = request.env.user

        if not token:
            return {'success': False, 'message': 'Token missing'}

        PushToken = request.env['push.token'].sudo()

        existing = PushToken.search([
            ('token', '=', token),
            ('user_id', '=', user.id)
        ], limit=1)

        if not existing:
            PushToken.create({
                'user_id': user.id,
                'token': token,
                'platform': platform
            })

        return {'success': True}
