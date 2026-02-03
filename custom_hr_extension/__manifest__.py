{
    'name': 'Custom HR Extension',
    'version': '1.0',
    'summary': 'Override HR Applicant Functionality',
    'description': 'Extends the HR Recruitment module to create users along with employees.',
    'author': 'Deen Islam',
    'depends': ['hr', 'hr_recruitment', 'openeducat_core'],  # Ensure 'hr_recruitment' is listed as a dependency
    'data': [
        # 'views/hr_employee_view.xml',
        'security/teacher_security.xml',
        'security/ir.model.access.csv',
        'views/employee_create_teacher_wizard_view.xml',
        'wizards/teacher_popup.xml',
    ],
    'installable': True,
    'application': False,
}
