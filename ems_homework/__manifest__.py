# -*- coding: utf-8 -*-


{
    'name': "Ems Homework",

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
    'depends': ['base', 'ems','openeducat_attendance'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/home_work.xml',
        # 'reports/report_view.xml',
        'menus/home_work_menus.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        # 'demo/base_demo.xml',
    ],
}
