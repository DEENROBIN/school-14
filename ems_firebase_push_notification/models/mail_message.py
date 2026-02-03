# -*- coding: utf-8 -*-
from odoo import models, api, _
import logging
import re

_logger = logging.getLogger(__name__)

class MailMessage(models.Model):
    _inherit = 'mail.message'

    def _notify_firebase_recipients(self, recipients_ids=False):
        """Send Firebase notifications for messages"""
        for message in self:
            # Only process comments and notifications
            if message.message_type not in ['notification', 'comment']:
                continue

            recipients = self.env['res.users']

            # Determine recipients based on message context
            if recipients_ids:
                recipients = self.env['res.users'].browse(recipients_ids)
            elif hasattr(message, 'needaction_partner_ids') and message.needaction_partner_ids:
                recipients = message.needaction_partner_ids.mapped('user_ids')
            elif message.subtype_id and not message.subtype_id.internal:
                # Handle channel messages
                if message.model == 'mail.channel':
                    channel = self.env['mail.channel'].browse(message.res_id)
                    if channel.exists():
                        recipients = channel.channel_partner_ids.mapped('user_ids')
                        # Exclude message author
                        if message.author_id and message.author_id.user_ids:
                            recipients = recipients - message.author_id.user_ids
                # Handle follower notifications
                else:
                    if message.model and message.res_id:
                        record = self.env[message.model].browse(message.res_id)
                        if hasattr(record, 'message_follower_ids'):
                            recipients = record.message_follower_ids.mapped('partner_id').mapped('user_ids')
                            # Exclude message author
                            if message.author_id and message.author_id.user_ids:
                                recipients = recipients - message.author_id.user_ids

            # Filter for Firebase-enabled users with tokens
            firebase_users = recipients.filtered(lambda u: u.firebase_enabled and u.fcm_token)

            if not firebase_users:
                return

            # Send notification to each user
            for user in firebase_users:
                try:
                    title = self._get_notification_title(message)
                    body = self._get_notification_body(message)
                    notification_type = 'channel_message' if message.model == 'mail.channel' else 'message_comment'

                    if hasattr(user, 'send_notification_to_user'):
                        result = user.send_notification_to_user(title, body, {
                            'message_id': str(message.id),
                            'model': message.model,
                            'res_id': str(message.res_id),
                            'author_id': str(message.author_id.id) if message.author_id else '',
                            'author_name': message.author_id.name if message.author_id else '',
                            'notification_type': notification_type,
                            'record_url': self._get_record_url(message),
                        })

                        if 'error' in result:
                            _logger.warning("Failed to send Firebase notification to %s", user.name)
                except Exception as e:
                    _logger.error("Error sending Firebase notification: %s", str(e))

    def _get_notification_title(self, message):
        """Generate notification title from message"""
        author_name = message.author_id.name if message.author_id and message.author_id.id != self.env.user.id else 'System'
        
        if message.message_type == 'notification':
            return _('Notification')
        elif message.subject:
            return message.subject
        elif message.record_name:
            return f"{author_name}: {message.record_name}"
        return f"{author_name} sent a message"

    def _get_notification_body(self, message):
        """Extract clean text from message body"""
        clean_body = re.sub('<[^<]+?>', '', message.body)
        if len(clean_body) > 100:
            clean_body = clean_body[:97] + "..."
        return clean_body.strip() or "New message received"

    def _get_record_url(self, message):
        """Generate deep link URL to the record"""
        if not message.model or not message.res_id:
            return ""

        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
        if not base_url:
            return ""

        return f"{base_url}/web#id={message.res_id}&model={message.model}"

    @api.model
    def create(self, values):
        """Override to send Firebase notifications on message creation"""
        message = super(MailMessage, self).create(values)

        if message._should_notify_firebase(message):
            message._notify_firebase_recipients()

        return message

    def _should_notify_firebase(self, message):
        """Check if message qualifies for Firebase notification"""
        # Must have model and record
        if not message.model or not message.res_id:
            return False

        # Only comment and notification types
        if message.message_type not in ['comment', 'notification']:
            return False

        # Skip internal subtypes
        if message.subtype_id and message.subtype_id.internal:
            return False

        # Check channel members
        if message.model == 'mail.channel':
            channel = self.env['mail.channel'].browse(message.res_id)
            if channel.exists():
                potential_recipients = channel.channel_partner_ids.mapped('user_ids')
                if message.author_id and message.author_id.user_ids:
                    potential_recipients = potential_recipients - message.author_id.user_ids
                return bool(potential_recipients.filtered(lambda u: u.firebase_enabled and u.fcm_token))

        # Check record followers
        elif message.model and message.res_id:
            record = self.env[message.model].browse(message.res_id)
            if hasattr(record, 'message_follower_ids'):
                potential_recipients = record.message_follower_ids.mapped('partner_id').mapped('user_ids')
                if message.author_id and message.author_id.user_ids:
                    potential_recipients = potential_recipients - message.author_id.user_ids
                return bool(potential_recipients.filtered(lambda u: u.firebase_enabled and u.fcm_token))

        return False
