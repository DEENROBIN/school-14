# -*- coding: utf-8 -*-
{
    'name': "Ems Notice Board",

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
    'depends': ['base','openeducat_core','ems'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        # 'menus/notice_board_menus.xml',
        'views/notice_board_view.xml',
        'views/noticeboard_email_template.xml',
        # 'reports/report_view.xml',

    ],
    # only loaded in demonstration mode
    'demo': [
        # 'demo/base_demo.xml',
    ],
}
