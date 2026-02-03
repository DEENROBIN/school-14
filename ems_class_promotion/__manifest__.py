# -*- coding: utf-8 -*-
{
    # =====[ name ]=====
    'name': "Ems Class Promotion",
    # =====[ author ]=====
    'author': "Deen Islam Robin",
    # =====[ website ]=====
    'website': "",
    # =====[ category ]=====
    'category': 'Uncategorized',
    # =====[ version ]=====
    'version': '0.1',
    # =====[ depends ]=====
    'depends': ['ems','sh_message'],
    # =====[ data ]=====
    'data': [
        # =====[ security ]=====
        'security/ir.model.access.csv',

        # # =====[ wizard ]=====
        'wizard/class_promotion.xml',
        'menus/menus.xml',
        # 'report/report_action.xml',
        # 'report/attendance_report_card_report.xml',
        # 'views/inherit_calendar_resource.xml'
        # 'views/all_additional_exam.xml',
    ],
    "application": True,
    "installable": True,
    # =====[ end ]=====
}
