from odoo import http
from odoo.http import request
import json
import hashlib
import base64

class AuthController(http.Controller):
    @http.route('/user/logout', type='json', auth='user', methods=['POST'], csrf=False)
    def logout(self):
        #user logout
        request.session.logout()
        token = request.httprequest.headers.get('Authorization')
        if token:
            user = request.env['res.users'].sudo().search([('token', '=', token)])
            if user:
                user.write({'token': False})
        return {'success': True}
