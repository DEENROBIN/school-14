{
    'name': 'Education Event',
    'version': '14.0',
    'category': 'Education',
    'summary': 'Manage Education Events like Exams, Meetings, etc.',
    'description': 'This module allows you to create and manage education events like exams, assignments, meetings, etc.',
    'author': 'Deen Islam Robin',
    'depends': ['base','ems'],
    'data': [
        'security/ir.model.access.csv',
        'views/education_event_views.xml',
    ],
    'application': True,
    'installable': True,
    'application': True,
}
