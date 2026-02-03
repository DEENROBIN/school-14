# -*- coding: utf-8 -*-
{
    'name': "EMS Api",

    'summary': """EMS api""",

    'description': """
        Long description of module's purpose
    """,

    'author': "Nahid Jawad Angon",
    'website': "",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/14.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'website', 'openeducat_erp', 'crm', 'account', 'education_erp_1','wsm_assignment'],

    # always loaded
    'data': [

    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/base_demo.xml',
    ],
}
