# -*- coding: utf-8 -*-
from odoo import models, api, _
import logging
import re

_logger = logging.getLogger(__name__)

class MailNotification(models.AbstractModel):
    _inherit = 'mail.notification'

    def _get_record_url(self, message):
        """Generate deep link URL to record"""
        if not message.model or not message.res_id:
            return ""

        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
        if not base_url:
            return ""

        return f"{base_url}/web#id={message.res_id}&model={message.model}"

    def _notify_by_firebase(self, message, recipients_groups):
        """Send Firebase notifications for email notifications"""
        for partner, recipients in recipients_groups.items():
            if not partner or not partner.user_ids:
                continue

            # Get first user associated with partner
            user = partner.user_ids[0]
            if not (user.firebase_enabled and user.fcm_token):
                continue

            try:
                result = user.send_notification_to_user(
                    _('New Notification'),
                    self._get_notification_content(message),
                    {
                        'notification_type': 'mail_notification',
                        'message_id': str(message.id),
                        'model': message.model,
                        'res_id': str(message.res_id),
                        'record_url': self._get_record_url(message),
                    }
                )

                if 'error' in result:
                    _logger.warning("Failed to send Firebase notification to %s", user.name)
            except Exception as e:
                _logger.error("Error in mail_notification Firebase sending: %s", str(e))

    def _get_notification_content(self, message):
        """Extract clean text from message body"""
        clean_body = re.sub(r'<[^>]+>', ' ', message.body)
        clean_body = ' '.join(clean_body.split())
        
        if len(clean_body) > 100:
            clean_body = clean_body[:97] + "..."
        return clean_body.strip() or _("New notification received")

    def _notify(self, message, rgroups):
        """Override to add Firebase notifications alongside email"""
        result = super(MailNotification, self)._notify(message, rgroups)
        
        # Filter for Firebase-enabled users
        firebase_groups = {}
        for partner, recipients in rgroups.items():
            if partner and partner.user_ids:
                user = partner.user_ids[0]
                if user.firebase_enabled and user.fcm_token:
                    firebase_groups[partner] = recipients
        
        if firebase_groups:
            self._notify_by_firebase(message, firebase_groups)
        
        return result
