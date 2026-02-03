# -*- coding: utf-8 -*-
from odoo import models, api
import logging

_logger = logging.getLogger(__name__)

class BusBus(models.Model):
    _inherit = 'bus.bus'

    def _notify_firebase_users(self, notifications):
        """Forward bus notifications to Firebase"""
        for notification in notifications:
            channel = notification['channel']
            
            if isinstance(channel, (list, tuple)) and len(channel) >= 3:
                channel_type = channel[0] if len(channel) >= 1 else None
                model_name = channel[1] if channel_type == 'res.partner' else (channel[2] if len(channel) >= 3 else None)
                
                # Handle direct messages to partners
                if channel_type == 'res.partner':
                    partner_id = channel[2] if len(channel) >= 3 else (channel[1] if len(channel) >= 2 else None)
                    if partner_id:
                        self._send_firebase_to_partner(partner_id, notification)
                # Handle record updates
                elif model_name and self._should_forward_to_firebase(model_name, notification):
                    self._send_firebase_to_followers(model_name, notification)
    
    def _should_forward_to_firebase(self, model_name, notification):
        """Check if bus notification should be sent to Firebase"""
        # Whitelist of models for direct forwarding
        allowed_models = ['mail.channel', 'mail.chat', 'res.partner']
        
        if model_name in allowed_models:
            return True
        
        # Forward for models with followers (exclude system models)
        if model_name and model_name not in ['bus', 'ir', 'res.users', 'res.groups']:
            return True
            
        return False

    def _send_firebase_to_partner(self, partner_id, notification):
        """Send Firebase notification to partner's users"""
        partner = self.env['res.partner'].browse(partner_id)
        if not partner.exists():
            return

        # Get Firebase-enabled users
        users = partner.user_ids.filtered(lambda u: u.firebase_enabled and u.fcm_token)

        for user in users:
            try:
                base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
                record_url = f"{base_url}/web#id={partner_id}&model=res.partner" if base_url else ""

                result = user.send_notification_to_user(
                    'Direct Message',
                    self._extract_body_from_notification(notification),
                    {
                        'notification_type': 'direct_message',
                        'channel': str(notification['channel']),
                        'message': notification.get('message', ''),
                        'record_url': record_url,
                    }
                )

                if 'error' in result:
                    _logger.warning("Failed to send Firebase notification to %s", user.name)
            except Exception as e:
                _logger.error("Error in bus_bus Firebase sending: %s", str(e))

    def _get_record_url(self, model_name, record_id):
        """Generate deep link URL to record"""
        if not model_name or not record_id:
            return ""

        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
        if not base_url:
            return ""

        return f"{base_url}/web#id={record_id}&model={model_name}"

    def _send_firebase_to_followers(self, model_name, notification):
        """Send Firebase notification to record followers"""
        if len(notification['channel']) >= 3:
            record_id = notification['channel'][2]
            if record_id:
                record = self.env[model_name].browse(record_id)
                if record.exists() and hasattr(record, 'message_follower_ids'):
                    # Get Firebase-enabled followers
                    firebase_users = record.message_follower_ids.mapped('partner_id').mapped('user_ids').filtered(
                        lambda u: u.firebase_enabled and u.fcm_token
                    )

                    for user in firebase_users:
                        try:
                            result = user.send_notification_to_user(
                                f'Update on {model_name}',
                                self._extract_body_from_notification(notification),
                                {
                                    'notification_type': 'record_update',
                                    'model': model_name,
                                    'record_id': str(record_id),
                                    'message': notification.get('message', ''),
                                    'record_url': self._get_record_url(model_name, record_id),
                                }
                            )

                            if 'error' in result:
                                _logger.warning("Failed to send Firebase notification to %s", user.name)
                        except Exception as e:
                            _logger.error("Error in bus_bus Firebase sending: %s", str(e))

    def _extract_body_from_notification(self, notification):
        """Extract readable text from bus notification payload"""
        message = notification.get('message', {})
        
        if isinstance(message, dict):
            if 'id' in message:
                return f"Update on record ID: {message['id']}"
            elif 'name' in message:
                return f"Update on: {message['name']}"
            elif 'message_type' in message:
                return f"New {message['message_type']}"
        
        return "New activity in Odoo"

    def _publish(self, channel, message):
        """Override to forward bus messages to Firebase"""
        result = super(BusBus, self)._publish(channel, message)
        
        # Forward to Firebase
        notification_for_firebase = {
            'channel': channel,
            'message': message
        }
        
        self._notify_firebase_users([notification_for_firebase])
        
        return result
