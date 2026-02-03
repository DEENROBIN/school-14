# -*- coding: utf-8 -*-
from odoo import models, api, _
import logging

_logger = logging.getLogger(__name__)

class MailActivity(models.Model):
    _inherit = "mail.activity"

    def _get_record_url(self):
        """Generate deep link URL to the activity's record"""
        if not self.res_model or not self.res_id:
            return ""

        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
        if not base_url:
            return ""

        return f"{base_url}/web#id={self.res_id}&model={self.res_model}"

    def _send_firebase_notification(self, user, title, body, data=None):
        """Send Firebase notification to assigned user"""
        if data is None:
            data = {}

        # Add record URL to notification data
        if 'record_url' not in data:
            if hasattr(self, 'res_model') and hasattr(self, 'res_id') and self.res_model and self.res_id:
                data['record_url'] = self._get_record_url()

        if user.firebase_enabled and user.fcm_token:
            try:
                result = user.send_notification_to_user(title, body, data)
                if 'error' in result:
                    _logger.warning("Failed to send activity notification to %s: %s", user.name, result.get('error', {}).get('message', 'Unknown error'))
            except Exception as e:
                _logger.error("Error in activity Firebase sending: %s", str(e))

    def action_create_calendar_event(self):
        """Override to notify when activity is scheduled"""
        res = super().action_create_calendar_event()
        for activity in self:
            if activity.user_id:
                title = _("Activity Scheduled")
                body = f"A task has been scheduled: {activity.summary or 'No Summary'}"
                data = {
                    'notification_type': 'activity_scheduled',
                    'activity_id': str(activity.id),
                    'res_model': activity.res_model,
                    'res_id': str(activity.res_id),
                }
                activity._send_firebase_notification(activity.user_id, title, body, data)
        return res

    @api.model
    def create(self, vals):
        """Notify user when new activity is assigned"""
        activity = super().create(vals)
        if activity.user_id:
            title = _("New Activity Assigned")
            body = f"New task assigned: {activity.summary or 'No Summary'}"
            data = {
                'notification_type': 'new_activity',
                'activity_id': str(activity.id),
                'res_model': activity.res_model,
                'res_id': str(activity.res_id),
            }
            activity._send_firebase_notification(activity.user_id, title, body, data)
        return activity

    def write(self, vals):
        """Notify user when activity is updated"""
        res = super().write(vals)

        # Only notify on significant changes
        if 'state' in vals or 'date_deadline' in vals or 'summary' in vals:
            for activity in self:
                if activity.user_id:
                    title = _("Activity Updated")
                    body = f"Activity updated: {activity.summary or 'No Summary'}"
                    data = {
                        'notification_type': 'activity_updated',
                        'activity_id': str(activity.id),
                        'res_model': activity.res_model,
                        'res_id': str(activity.res_id),
                    }
                    activity._send_firebase_notification(activity.user_id, title, body, data)
        return res

    def unlink(self):
        """Notify user when activity is deleted"""
        for activity in self:
            if activity.user_id:
                title = _("Activity Deleted")
                body = f"Activity deleted: {activity.summary or 'No Summary'}"
                data = {
                    'notification_type': 'activity_deleted',
                    'activity_id': str(activity.id),
                    'res_model': activity.res_model,
                    'res_id': str(activity.res_id),
                }
                activity._send_firebase_notification(activity.user_id, title, body, data)
        return super().unlink()
