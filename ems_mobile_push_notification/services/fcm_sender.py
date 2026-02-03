import requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request

SERVICE_ACCOUNT_PATH = '/opt/odoo/fcm_service_account.json'
PROJECT_ID = 'eduvas-dis'   # 🔴 USE THE PROJECT ID FROM APP TEAM

FCM_URL = f'https://fcm.googleapis.com/v1/projects/{PROJECT_ID}/messages:send'


def send_push(tokens, title, body, data=None):
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_PATH,
        scopes=['https://www.googleapis.com/auth/firebase.messaging']
    )
    credentials.refresh(Request())

    headers = {
        'Authorization': f'Bearer {credentials.token}',
        'Content-Type': 'application/json',
    }

    for token in tokens:
        payload = {
            "message": {
                "token": token,
                "notification": {
                    "title": title,
                    "body": body,
                },
                "data": data or {},
            }
        }

        requests.post(FCM_URL, headers=headers, json=payload)
