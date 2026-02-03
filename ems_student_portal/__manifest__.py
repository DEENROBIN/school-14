# -*- coding: utf-8 -*-
{
    'name': "Custom Portal",

    'summary': """
        Custom Portal for student profile""",

    'description': """
       Custom Portal
    """,

    'author': "Deen Islam",
    'website': "",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/14.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': '',
    'version': '14.0.0.1',

    # any module necessary for this one to work correctly
    'depends': ['portal', 'account', 'ems', 'wsm_assignment', 'education_event','base', 'web', 'bus','ems_class_material'],

    # always loaded
    'data': [
        'security/student_access.xml',
        'views/menu.xml',
        'views/asset.xml',
        'views/custom_portal_templates.xml',
        'views/ems_student_portal_templates.xml',
    ],
    # only loaded in demonstration mode
    'demo': [],
    'installable': True,
    'application': True,
}
