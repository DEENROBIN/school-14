{
    'name': 'Mobile Push Notification',
    'version': '14.0.1.0.0',
    'summary': 'Firebase push notifications for mobile apps',
    'depends': [
        'base',
        'openeducat_core','ems','wsm_assignment'  # because you use op.student
    ],
    'data': [
        'security/ir.model.access.csv',
    ],
    'installable': True,
    'application': False,
}
