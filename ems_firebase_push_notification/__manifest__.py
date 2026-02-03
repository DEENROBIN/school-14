{
    'name': 'Firebase Push Notifications',
    'version': '16.0.1.0.0',
    'category': 'Tools',
    'summary': 'Complete Firebase push notification integration for Odoo',
    'description': """
    Complete Firebase Cloud Messaging (FCM) integration for Odoo.
    
    Sends push notifications for:
    - Activities (create, update, delete, schedule)
    - Messages and comments
    - Channel messages
    - Email notifications
    - Real-time bus updates
    
    Features:
    - Firebase HTTP v1 API support
    - Legacy API fallback
    - Service account authentication
    - User-level notification preferences
    - Test notification wizard
    - REST API endpoints
    """,
    'author': 'Custom Development',
    'depends': [
        'base',
        'mail','ems','wsm_assignment','account','ems_class_material','ems_class_test'
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/res_config_settings_views.xml',
        'views/res_users_views.xml',
        'wizard/firebase_test_wizard_view.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
    'external_dependencies': {
        'python': ['requests', 'google-auth'],
    },

    'contributors': [
        'MD Azharul Amin Mulla<https://github.com/azharul77>',
        'Rasel Ali<https://github.com/raaselali>',
    ],
    
}
