# See LICENSE file for full copyright and licensing details.
{
    "name": "Exam Management for Education ERP",
    "version": "14.0.1.0.0",
    "author": "Deen Islam Robin",
    "website": "http://www.daffodil-bd.com",
    "category": "School Management",
    "license": "AGPL-3",
    "summary": "A Module For Exams Management Taken In School",
    "complexity": "easy",
    "images": ["static/description/exam_banner.png"],
    "depends": ["ems", "openeducat_timetable"],
    "data": [
        # "security/exam_security.xml",
        # "security/op_subject_rules.xml",
        'views/assets.xml',
        "security/ir.model.access.csv",
        "data/exam_sequence.xml",
        "views/exam_view.xml",
        'views/exam_generate_marks_wizard_views.xml',
        # "views/ct_exam.xml",
        "report/exam_result_report.xml",
        "report/exam_result_report_card.xml",
        "report/exam_result_report_card_board_standard.xml",
        "report/additional_exam_report.xml",
        "report/result_information_report.xml",
        "report/batch_exam.xml",
        "report/report_view.xml",
        "report/paper_format_view.xml",
        "wizard/subject_result.xml",
        "wizard/batch_result.xml",
    ],
    'assets': {
        'web.assets_backend': [
            # If you prefer asset dict-style in v14, you can also put the JS here
            'op_exam/static/src/js/exam_result_buttons.js',
        ],
    },
    "demo": [
        # "demo/exam_demo.xml"
    ],
    "installable": True,
    "application": True,
}
