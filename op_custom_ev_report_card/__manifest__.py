# -*- coding: utf-8 -*-
{
    # =====[ name ]=====
    'name': "Custom EV Exam Ems",
    # =====[ author ]=====
    'author': "Deen ISlam Robin",
    # =====[ website ]=====
    'website': "",
    # =====[ category ]=====
    'category': 'Uncategorized',
    # =====[ version ]=====
    'version': '0.1',
    # =====[ depends ]=====
    'depends': ['base', 'op_ev_exam', ],
    # =====[ data ]=====
    'data': [
        # =====[ security ]=====
        'security/ir.model.access.csv',
        # =====[ report ]=====
        'report/exam_elementary_school_report.xml',
        'report/exam_result_report_card_board_standard.xml',
        'report/class_v_viii_report_card.xml',
        'report/class_i_to_ix_result_card.xml',
        'report/class_ix_x_report_card.xml',
        'report/exam_junior_school_report.xml',
        'report/exam_result_report_card.xml',
        'report/pg_kg_report_card.xml',
        'report/exam_result_card.xml',
        'report/report_view.xml',
        # =====[ views ]=====
        'views/inherited_exam.xml',
        'views/all_additional_exam.xml',
    ],
    # =====[ end ]=====
}
