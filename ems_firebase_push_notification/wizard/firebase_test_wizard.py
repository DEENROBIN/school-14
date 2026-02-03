# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging
import json

_logger = logging.getLogger(__name__)


class FirebaseTestWizard(models.TransientModel):
    _name = 'firebase.test.wizard'
    _description = 'Firebase Test Wizard'

    user_id = fields.Many2one('res.users', string='User', required=True)
    user_name = fields.Char(string='User Name', readonly=True)
    title = fields.Char(string='Notification Title', default='Test Notification', required=True)
    body = fields.Text(string='Notification Body', default='This is a test notification from Odoo', required=True)
    data = fields.Text(string='Data Payload (JSON)', default='{"test": true}')
    result = fields.Text(string='Result', readonly=True)

    def send_test_notification(self):
        """Send test notification to selected user"""
        for wizard in self:
            try:
                # Parse and validate JSON data
                data = {}
                if wizard.data:
                    try:
                        parsed_data = json.loads(wizard.data)
                        if isinstance(parsed_data, dict):
                            # Convert all values to strings (Firebase requirement)
                            data = {k: str(v) if v is not None else '' for k, v in parsed_data.items()}
                        else:
                            data = {'message': str(parsed_data)}
                    except ValueError:
                        data = {'message': str(wizard.data)}

                # Send notification
                result = wizard.user_id.send_notification_to_user(
                    title=wizard.title,
                    body=wizard.body,
                    data=data
                )
                
                wizard.write({'result': str(result)})
                
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Test Result',
                        'message': f'Notification sent. Result: {str(result)[:200]}...',
                        'sticky': True,
                        'type': 'success'
                    }
                }
                
            except Exception as e:
                _logger.error("Error sending test notification: %s", str(e))
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Error',
                        'message': f'Error sending notification: {str(e)}',
                        'sticky': True,
                        'type': 'danger'
                    }
                }
