# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
import json
import logging

_logger = logging.getLogger(__name__)

class FirebaseController(http.Controller):

    @http.route('/api/push/register-token', type='json', auth='public', methods=['POST'], csrf=False, cors='*')
    def register_fcm_token(self):
        """Register or update FCM token for a user"""
        try:
            # Decode incoming JSON data automatically with 'type=json'
            data = request.jsonrequest or {}

            # Extract necessary fields from the incoming request
            user_id = data.get('user_id')
            fcm_token = data.get('fcm_token')
            device_id = data.get('device_id')
            device_type = data.get('type')

            # Check for required fields
            if not user_id or not fcm_token:
                return {
                    'status': 'error',
                    'message': 'Missing user_id or fcm_token'
                }

            # Get the user record based on user_id
            user_model = request.env['res.users'].sudo()
            success = user_model.update_fcm_token(user_id, fcm_token, device_id, device_type)

            if success:
                return {
                    'status': 'success',
                    'message': 'Device registered successfully'
                }
            else:
                return {
                    'status': 'error',
                    'message': 'User not found'
                }

        except Exception as e:
            # Log any errors that occur
            _logger.error("Error in register_fcm_token: %s", str(e))
            return {
                'status': 'error',
                'message': str(e)
            }


    @http.route('/firebase/send_notification', type='http', auth='user', methods=['POST'], csrf=False, cors='*')
    def send_notification_from_odoo(self):
        """Manually send notification to a user"""
        try:
            data = json.loads(request.httprequest.data.decode('utf-8'))

            user_id = data.get(
                'user_id') or request.env.user.id  # Get user_id from payload or default to the current user
            title = data.get('title')
            body = data.get('body')
            data_payload = data.get('data')  # This can be additional data payload for notifications

            # Ensure title and body are provided
            if not title or not body:
                return json.dumps({'status': 'error', 'message': 'Missing title or body'})

            # Fetch the user record from res.users using the user_id
            user = request.env['res.users'].sudo().browse(int(user_id))
            if not user.exists():
                return json.dumps({'status': 'error', 'message': 'User not found'})

            # Now using the updated logic, check if the user has a valid fcm_token
            if not user.fcm_token:
                return json.dumps({'status': 'error', 'message': 'No FCM token found for this user'})

            # Send notification to the user
            result = user.send_notification_to_user(title, body, data_payload)

            return json.dumps({'status': 'success', 'message': 'Notification sent', 'result': result})

        except Exception as e:
            _logger.error("Error in send_notification_from_odoo: %s", str(e))
            return json.dumps({'status': 'error', 'message': str(e)})

    @http.route('/firebase/test_connection', type='http', auth='user', methods=['POST'], csrf=False, cors='*')
    def test_firebase_connection(self):
        """Test Firebase connection for current user"""
        try:
            user = request.env.user

            # Ensure the user has a valid FCM token
            if not user.fcm_token:
                return json.dumps({'status': 'error', 'message': 'No FCM token found for current user'})

            # Send a test notification to the user
            result = user.send_notification_to_user(
                title="Test Notification",
                body="This is a test notification from Odoo"
            )

            return json.dumps({'status': 'success', 'message': 'Test notification sent', 'result': result})

        except Exception as e:
            _logger.error("Error in test_firebase_connection: %s", str(e))
            return json.dumps({'status': 'error', 'message': str(e)})


