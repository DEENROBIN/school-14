# Firebase Push Notification API Documentation

## Register Device Token

Register a device's FCM token with Odoo to receive push notifications.

### Endpoint
```
POST /firebase/register_token
```

### Authentication
- Type: `public` (no authentication required)
- CSRF: Disabled

### Request Headers
```
Content-Type: application/json
```

### Request Body
```json
{
  "user_id": 7,
  "fcm_token": "eY9Tqcs91...",
  "device_id": "abcd-1234",
  "type": "android"
}
```

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| user_id | integer | Yes | Odoo user ID |
| fcm_token | string | Yes | Firebase Cloud Messaging token |
| device_id | string | No | Unique device identifier |
| type | string | No | Device type: `android` or `ios` |

### Response

**Success (200)**
```json
{
  "status": "success",
  "message": "Device registered successfully"
}
```

**Error (200)**
```json
{
  "status": "error",
  "message": "Missing user_id or fcm_token"
}
```

or

```json
{
  "status": "error",
  "message": "User not found"
}
```

### Example cURL Request
```bash
curl -X POST https://your-odoo-domain.com/firebase/register_token \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 7,
    "fcm_token": "eY9Tqcs91...",
    "device_id": "abcd-1234",
    "type": "android"
  }'
```

### Example Python Request
```python
import requests
import json

url = "https://your-odoo-domain.com/firebase/register_token"
payload = {
    "user_id": 7,
    "fcm_token": "eY9Tqcs91...",
    "device_id": "abcd-1234",
    "type": "android"
}

response = requests.post(url, json=payload)
print(response.json())
```

### Notes
- The endpoint is public and doesn't require authentication
- If device_id and type are provided, they will be stored for reference
- The same user can update their token by calling this endpoint again
- Firebase notifications will only be sent if the user has `firebase_enabled=True` in their profile
