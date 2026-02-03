# -*- coding: utf-8 -*-

{
    "name": "Ems Assessment",
    # ------------------------------
    "version": "14.0.1",
    # ------------------------------
    "author": "Deen Islam Robin",
    # ------------------------------
    "depends": ["base", "openeducat_core", "ems", "openeducat_timetable", "op_ev_exam"],
    # ------------------------------
    "data": [
        # ------------------------------
        'views/assessment_views.xml',
        'views/assessment_result_view.xml',
        # 'reports/report_view.xml',
        'security/ir.model.access.csv',
        'menus/assessment_menu.xml',
        # ------------------------------
    ],
}
