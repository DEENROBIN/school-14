# -*- coding: utf-8 -*-

{
    'name': "EMS",

    'summary': """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",

    'description': """
        Long description of module's purpose
    """,

    'author': "Deen Islam Robin",
    'website': "",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/14.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'website', 'openeducat_erp', 'crm', 'account', 'education_erp_1','openeducat_admission', 'crm'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/student_class_view.xml',
        'views/faculty_view.xml',
        'views/department_view.xml',
        'views/course_view.xml',
        # 'views/course_view.xml',
        'views/batch_view.xml',
        'views/admission_register_view.xml',
        'views/admission_view.xml',
        'views/student_view.xml',
        'views/student_course_view.xml',
        'views/subject_view.xml',
        'views/email_template.xml',
        'views/noticeboard_email_template.xml',
        'views/view_timetable.xml',
        'views/previous_educational_view.xml',
        'views/edu_fees_view.xml',
        'views/op_classroom_view_inherit.xml',
        'reports/student_payslip.xml',
        'reports/student_fees_register.xml',
        'reports/report_view.xml',
        'reports/admission_register_report_inherit.xml',
        'menus/edu_menu.xml',
        'menus/admission_menu.xml',
        'menus/faculty_menu.xml',
        'menus/student_menu.xml',
        'views/view_session_inherit.xml',
        'views/inherited_view.xml',
        'views/notice_board.xml',
        'data/school_fees_sequence.xml',
        'website/application.xml',
        'website/website_menus.xml',
        'views/academic_year_view.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/base_demo.xml',
    ],
}
