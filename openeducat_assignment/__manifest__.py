{
    'name': 'EMS Assignment',
    'version': '14.0',
    'license': 'LGPL-3',
    'category': 'Education',
    "sequence": 3,
    'summary': 'Manage Assgiments',
    'complexity': "easy",
    'author': 'Daffodil Software Ltd.',
    'website': 'http://daffodilsoft.com/',
    'depends': [
        'base_automation',
        'openeducat_core',
    ],
    'data': [
        'security/op_security.xml',
        'security/ir.model.access.csv',
        'views/assignment_view.xml',
        'views/assignment_type_view.xml',
        'views/assignment_sub_line_view.xml',
        'views/student_view.xml',
        'data/action_rule_data.xml',
        'menus/op_menu.xml',
    ],
    'demo': [
        'demo/assignment_type_demo.xml',
        'demo/assignment_demo.xml',
        'demo/assignment_sub_line_demo.xml'
    ],
    'images': [
        'static/description/openeducat_assignment_banner.jpg',
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}
