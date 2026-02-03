{
    'name': 'Ems Student Auto Due Payment Notification',
    'version': '14',
    'category': 'Payment',
    'summary': '',
    'depends': ['account','ems','openeducat_core'],  # main module
    'data': [
        'data/mail_cron.xml',
        'data/mail_template.xml',
        'data/admission_mail_template.xml',
        'data/payment_confirmation_mail.xml',
    ],
    'installable': True,
}
