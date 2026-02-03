# -*- coding: utf-8 -*-
{
    # ====[ name ]====
    'name': "Custom Evaluation Ems",
    # ====[ author ]====
    'author': "Nova",
    # ====[ website ]====
    'website': "",
    # ====[ category ]====
    'category': 'Uncategorized',
    # ====[ version ]====
    'version': '0.1',
    # ====[ dependency on other module ]====
    'depends': ['base', 'school', 'school_evaluation'],
    # ====[ data ]====
    'data': [
        # ====[ views ]====
        'views/evaluation_view.xml',
        # ====[ reports ]====
        'reports/student_report.xml',
        'reports/student_evaluation.xml',
    ],
    # ====[ end ]====
}
