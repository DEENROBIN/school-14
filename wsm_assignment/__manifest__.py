# -*- coding: utf-8 -*-
{
    'name': 'WSM Assignment',
    'summary': 'Class Assignment app using OpenEduCat data with a simplified workflow',
    'version': '14.0.1.0.0',
    'category': 'Education',
    'author': 'Deen Islam',
    'license': 'LGPL-3',
    'depends': [
        'base', 'mail','ems','ks_binary_file_preview',
        'openeducat_core',           # students, faculty
        'openeducat_classroom',      # classroom/section/standard (adjust if needed)
        'openeducat_assignment',     # assignment types, scale/rubrics
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/wsm_assignment_views.xml',
        'views/class_routine.xml',
        'report/assignmet_report.xml',
    ],
    'installable': True,
    'application': True,
}