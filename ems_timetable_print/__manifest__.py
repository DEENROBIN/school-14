# -*- coding: utf-8 -*-
{
    # =====[ name ]=====
    'name': "Tabular printed format of timetable",
    # =====[ author ]=====
    'author': "Deen Islam Robin",
    # =====[ website ]=====
    'website': "",
    # =====[ category ]=====
    'category': 'Uncategorized',
    # =====[ version ]=====
    'version': '0.1',
    # =====[ depends ]=====
    'depends': ['base', 'ems', 'openeducat_timetable', ],
    # =====[ data ]=====
    'data': [
        # =====[ security ]=====
        'security/ir.model.access.csv',
        # =====[ report & menus ]=====
        # 'report/all_additional_exam_report.xml',
        # 'report/exam_result_report_card_board_standard.xml',
        # 'report/exam_result_report_card.xml',
        # 'report/exam_result_card.xml',
        # 'report/report_view.xml',
        # # =====[ wizard ]=====
        # 'wizard/attendance_report_card_view.xml',
        'menus/menus.xml',
        'reports/report_action.xml',
        'views/class_routine_wizard_form.xml',
        'reports/class_routine_report.xml'

    ],
    "application": True,
    "installable": True,
    # =====[ end ]=====
}
