{
    'name': 'EMS Facility',
    'version': '14.0',
    'license': 'LGPL-3',
    'category': 'Education',
    "sequence": 3,
    'summary': 'Manage Facility',
    'complexity': "easy",
    'author': 'Daffodil Software Ltd.',
    'website': 'http://daffodilsoft.com/',
    'depends': ['openeducat_core'],
    'data': [
        'security/ir.model.access.csv',
        'views/facility_view.xml',
        'views/facility_line_view.xml',
        'menus/op_menu.xml',
    ],
    'demo': [
        'demo/facility_demo.xml'
    ],
    'images': [
        'static/description/openeducat_facility_banner.jpg',
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}
