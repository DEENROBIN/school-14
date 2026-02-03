
from odoo import models

class EMSNotificationHelper(models.AbstractModel):
    _name = 'ems.notification.helper'
    _description = 'EMS Notification Helper'

    def notify_user(self, user, title, body, data=None):
        if not user or not user.exists():
            return
        if not user.firebase_enabled or not user.fcm_token:
            return

        user.send_notification_to_user(
            title=title,
            body=body,
            data=data or {}
        )
