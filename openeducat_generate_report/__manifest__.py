# -*- coding: utf-8 -*-
{
    'name': "OpenEduCat Generate Report",

    'summary': "Manage Attendances (Extended)",

    'description': """
        Long description of module's purpose
    """,

    'author': "My Company",
    'website': "http://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/14.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '14.0.1',

    # any module necessary for this one to work correctly
    'depends': ['base',
                'openeducat_timetable',
                'openeducat_attendance'
                ],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/attendance_sheet_percentage.xml',
        'wizard/generate_attendance_report_wizard_view.xml',
        # 'views/faculty.xml',

        'report/attendance_sheet_report.xml',
        'report/attendance_sheet_report_template.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}
