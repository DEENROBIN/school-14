# -*- coding: utf-8 -*-
{
    # =====[ name ]=====
    'name': "Custom Exam Ems",
    # =====[ author ]=====
    'author': "Deen ISlam Robin",
    # =====[ website ]=====
    'website': "",
    # =====[ category ]=====
    'category': 'Uncategorized',
    # =====[ version ]=====
    'version': '0.1',
    # =====[ depends ]=====
    'depends': ['base', 'op_exam', ],
    # =====[ data ]=====
    'data': [
        # =====[ security ]=====
        'security/ir.model.access.csv',
        # =====[ report ]=====
        'report/additional_exam_report.xml',
        'report/all_additional_exam_report.xml',
        'report/exam_result_report_card_board_standard.xml',
        'report/exam_result_report_card.xml',
        'report/exam_result_card.xml',
        'report/final_exam_result_report_card.xml',
        'report/report_view.xml',
        # =====[ views ]=====
        'views/inherited_exam.xml',
        'views/all_additional_exam.xml',
    ],
    # =====[ end ]=====
}
