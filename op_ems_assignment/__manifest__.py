# -*- coding: utf-8 -*-


{
    'name': "Ems Assignment",

    'summary': """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",

    'description': """
        Long description of module's purpose
    """,

    'author': "Deen Islam Robin",
    'website': "",
    'category': 'Uncategorized',
    'version': '0.1',
    'depends': ['base', 'ems','openeducat_assignment'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/assignment.xml',
        # # 'reports/report_view.xml',
        # 'menus/home_work_menus.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        # 'demo/base_demo.xml',
    ],
}
