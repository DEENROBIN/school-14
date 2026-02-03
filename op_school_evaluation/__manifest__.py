# See LICENSE file for full copyright and licensing details.

{
    "name": "Evaluation Management for Education ERP",
    "version": "14.0.1.0.0",
    "author": "Deen Islam Robin",
    "website": "http://www.daffodil-bd.com",
    "category": "School Management",
    "license": "AGPL-3",
    "complexity": "easy",
    "summary": "A Module For Evaluation Management In School",
    "images": ["static/description/Evaluation1.jpg"],
    "depends": ["ems", "rating"],
    "data": [
        # "security/evaluation_security.xml",
        "views/generate_template_wizard_view.xml",
        "security/ir.model.access.csv",

        "views/school_evaluation_view.xml",
        "views/templates.xml",
        "views/pre_evaluation.xml",
        "reports/student_report.xml",
        "reports/student_evaluation.xml"
    ],
    'assets': {
        'web.assets_backend': [
            'op_school_evaluation/static/src/js/student_evaluation_button.js',
        ],
    },

    # "demo": ["demo/school_evaluation_demo.xml"],
    "installable": True,
    "application": True,
}
