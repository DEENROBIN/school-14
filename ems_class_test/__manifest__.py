# -*- coding: utf-8 -*-
{
    'name': "Ems Class Test",

    'summary': """
        Ems Class Test Module""",
    'description': """
        Long description of module's purpose
    """,
    'author': "Deen Islam Robin",
    'website': "",
    'category': 'Uncategorized',
    'version': '0.1',
    'depends': ['base', 'openeducat_core', 'ems', 'report_xlsx'],
    # always loaded
    'data': [
        "security/ir.model.access.csv",
        "data/ct_exam_sequence.xml",
        "views/assets.xml",
        "views/ct_exam_views.xml",
        "views/ct_exam_select_students_wizard_views.xml",
        "views/ct_exam_generate_marks_wizard_views.xml",
        "views/ct_mark_run_views.xml",
        "views/admit_card_views.xml",
        "views/report_student_admit_card.xml",
        "reports/report_ct_mark_run.xml",
        'views/ems_ct_report_card_wizard_views.xml',  # New wizard view file
        'reports/ct_report_card_template.xml',  # New report template
        'reports/ct_report_card_action.xml',  # New report action
        # 'reports/bearer_card_report.xml',
    ],
    "installable": True,
}
