# -*- coding: utf-8 -*-
from odoo import models
import json
import logging

_logger = logging.getLogger(__name__)

try:
    import requests
except ImportError:
    _logger.error("requests library not found. Install: pip install requests")
    requests = None

try:
    from google.auth.transport.requests import Request
    from google.oauth2 import service_account
    GOOGLE_AUTH_AVAILABLE = True
except ImportError:
    _logger.error("google-auth library not found. Install: pip install google-auth")
    GOOGLE_AUTH_AVAILABLE = False
    service_account = None


class FirebaseMixin(models.AbstractModel):
    """Mixin for sending Firebase Cloud Messaging notifications"""
    _name = 'firebase.mixin'
    _description = 'Firebase Mixin for sending push notifications'

    def send_firebase_notification(self, tokens, title, body, data=None, priority='high'):
        """Send push notification using legacy Firebase API"""
        IrConfigSudo = self.env['ir.config_parameter'].sudo()
        server_key = IrConfigSudo.get_param('firebase.server_key')
        api_url = IrConfigSudo.get_param('firebase.api_url', 'https://fcm.googleapis.com/fcm/send')

        if not server_key:
            return {'error': 'Firebase server key not configured'}

        # Build notification payload
        payload = {
            'notification': {'title': title, 'body': body},
            'priority': priority
        }

        # Convert data values to strings (Firebase requirement)
        if data:
            payload['data'] = {k: str(v) if v is not None else '' for k, v in data.items()}

        # Handle single or multiple tokens
        payload['to' if isinstance(tokens, str) else 'registration_ids'] = tokens

        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'key={server_key}'
        }

        try:
            response = requests.post(api_url, headers=headers, data=json.dumps(payload))
            return response.json()
        except Exception as e:
            _logger.error("Firebase notification error: %s", str(e))
            return {'error': str(e)}

    def _get_access_token(self):
        """Get OAuth2 access token from service account credentials"""
        if not GOOGLE_AUTH_AVAILABLE:
            return None

        IrConfigSudo = self.env['ir.config_parameter'].sudo()
        service_account_json = IrConfigSudo.get_param('firebase.service_account')

        if not service_account_json:
            return None

        try:
            credentials_info = json.loads(service_account_json)
            credentials = service_account.Credentials.from_service_account_info(
                credentials_info,
                scopes=['https://www.googleapis.com/auth/firebase.messaging']
            )
            request = Request()
            credentials.refresh(request)
            return credentials.token
        except Exception as e:
            _logger.error("Error getting access token: %s", str(e))
            return None

    def send_firebase_notification_v1_with_service_account(self, tokens, title, body, data=None, priority='high', notification_type='default'):
        """Send notification using Firebase HTTP v1 API with service account authentication"""
        if not requests or not GOOGLE_AUTH_AVAILABLE:
            return {'error': 'Required libraries not available'}

        IrConfigSudo = self.env['ir.config_parameter'].sudo()
        project_id = IrConfigSudo.get_param('firebase.project_id')

        if not project_id:
            return {'error': 'Firebase project ID not configured'}

        access_token = self._get_access_token()
        if not access_token:
            return {'error': 'Could not get access token'}

        if isinstance(tokens, str):
            tokens = [tokens]

        results = []
        for token in tokens:
            # Convert data values to strings
            processed_data = {k: str(v) if v is not None else '' for k, v in (data or {}).items()}

            # Build v1 API payload with platform-specific settings
            payload = {
                'message': {
                    'token': token,
                    'notification': {'title': title, 'body': body},
                    'data': processed_data,
                    'android': {
                        'priority': priority,
                        'notification': {
                            'channel_id': 'default_channel',
                            'click_action': 'FLUTTER_NOTIFICATION_CLICK'
                        }
                    },
                    'apns': {
                        'headers': {'apns-priority': '10' if priority == 'high' else '5'},
                        'payload': {
                            'aps': {
                                'alert': {'title': title, 'body': body},
                                'sound': 'default'
                            }
                        }
                    }
                }
            }

            api_url = f"https://fcm.googleapis.com/v1/projects/{project_id}/messages:send"
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }

            try:
                response = requests.post(api_url, headers=headers, data=json.dumps(payload))
                results.append(response.json())
            except Exception as e:
                _logger.error("Firebase HTTP v1 error: %s", str(e))
                results.append({'error': str(e)})

        return results[0] if len(results) == 1 else results

    def send_firebase_notification_modern(self, tokens, title, body, data=None, priority='high', notification_type='default'):
        """Send notification using Firebase HTTP v1 API with server key (fallback to service account)"""
        if not requests:
            return {'error': 'requests library not available'}

        IrConfigSudo = self.env['ir.config_parameter'].sudo()
        server_key = IrConfigSudo.get_param('firebase.server_key')
        project_id = IrConfigSudo.get_param('firebase.project_id')

        # Fallback to service account if no server key
        if not server_key:
            return self.send_firebase_notification_v1_with_service_account(tokens, title, body, data, priority, notification_type)

        if isinstance(tokens, str):
            tokens = [tokens]

        results = []
        for token in tokens:
            processed_data = {k: str(v) if v is not None else '' for k, v in (data or {}).items()}

            payload = {
                'message': {
                    'token': token,
                    'notification': {'title': title, 'body': body},
                    'data': processed_data,
                    'android': {
                        'priority': priority,
                        'notification': {
                            'channel_id': 'default_channel',
                            'click_action': 'FLUTTER_NOTIFICATION_CLICK'
                        }
                    },
                    'apns': {
                        'headers': {'apns-priority': '10' if priority == 'high' else '5'},
                        'payload': {
                            'aps': {
                                'alert': {'title': title, 'body': body},
                                'sound': 'default'
                            }
                        }
                    }
                }
            }

            api_url = f"https://fcm.googleapis.com/v1/projects/{project_id}/messages:send" if project_id else "https://fcm.googleapis.com/fcm/send"
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'key={server_key}'
            }

            try:
                response = requests.post(api_url, headers=headers, data=json.dumps(payload))
                results.append(response.json())
            except Exception as e:
                _logger.error("Firebase HTTP v1 error: %s", str(e))
                results.append({'error': str(e)})

        return results[0] if len(results) == 1 else results

    def send_notification_to_users(self, user_ids, title, body, data=None, priority='high'):
        """Send notification to multiple users by ID"""
        if isinstance(user_ids, int):
            user_ids = [user_ids]

        # Filter users with Firebase enabled and valid tokens
        users = self.env['res.users'].sudo().browse(user_ids).filtered(
            lambda u: u.fcm_token and u.firebase_enabled
        )

        return {user.id: user.send_notification_to_user(title, body, data) for user in users}

    def send_notification_by_domain(self, domain, title, body, data=None, priority='high'):
        """Send notification to users matching a search domain"""
        users = self.env['res.users'].sudo().search(domain).filtered(
            lambda u: u.fcm_token and u.firebase_enabled
        )

        return {user.id: user.send_notification_to_user(title, body, data) for user in users}
