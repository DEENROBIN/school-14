# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class ResUsers(models.Model):
    _inherit = 'res.users'

    fcm_token = fields.Char(string='FCM Token', help='Firebase Cloud Messaging token for push notifications')
    firebase_enabled = fields.Boolean(string='Enable Firebase Notifications', default=True)
    device_id = fields.Char(string='Device ID', help='Unique device identifier')
    device_type = fields.Selection([('android', 'Android'), ('ios', 'iOS')], string='Device Type')

    @api.model
    def update_fcm_token(self, user_id, token, device_id=None, device_type=None):
        """Update FCM token for user (called from mobile app)"""
        user = self.browse(int(user_id))
        if user.exists():
            vals = {'fcm_token': token}
            if device_id:
                vals['device_id'] = device_id
            if device_type:
                vals['device_type'] = device_type
            user.sudo().write(vals)
            return True
        return False

    def send_notification_to_user(self, title, body, data=None):
        """Send Firebase notification to this user"""
        if not self.exists():
            return {'error': 'User does not exist'}

        if not self.fcm_token or not self.firebase_enabled:
            return {'error': 'No FCM token or notifications disabled'}

        # Prepare data payload
        formatted_data = {}
        if data:
            formatted_data = data.copy()
            # Add 'url' key for mobile app compatibility
            if 'record_url' in formatted_data and 'url' not in formatted_data:
                formatted_data['url'] = formatted_data['record_url']

        firebase_mixin = self.env['firebase.mixin']
        IrConfigSudo = self.env['ir.config_parameter'].sudo()
        project_id = IrConfigSudo.get_param('firebase.project_id')

        # Use modern API if project_id configured, else legacy
        if project_id:
            return firebase_mixin.send_firebase_notification_modern(
                tokens=self.fcm_token,
                title=title,
                body=body,
                data=formatted_data
            )
        else:
            return firebase_mixin.send_firebase_notification(
                tokens=self.fcm_token,
                title=title,
                body=body,
                data=formatted_data
            )

    def send_test_notification(self):
        """Open wizard to send test notification"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Send Test Notification',
            'res_model': 'firebase.test.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_user_id': self.id,
                'default_user_name': self.name,
            }
        }

    def push_notify(self, title, body, data=None):
        """Send Firebase notification to the user"""
        if self.fcm_token and self.firebase_enabled:
            # Your code to send the notification using Firebase API
            result = self.send_notification_to_user(title, body, data)
            return result
        else:
            return {"error": "No valid FCM token or notifications disabled"}
