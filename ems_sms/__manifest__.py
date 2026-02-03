# See LICENSE file for full copyright and licensing details.

{
    "name": "EMS SMS INTEGRATION",
    "version": "14.0.1.0.0",
    "author": "Deen Islam Robin",
    "website": "",
    "category": "School Management",
    "license": "AGPL-3",
    "summary": "A Module For Sms Integration In Ems",

    "depends": ["base", "ems", "openeducat_attendance", "skill_jobs_sms","openeducat_fees","ems_waiver"],
    "data": [
        'views/attendance_button.xml',
        'views/fees_register_button.xml'
        # "security/exam_security.xml",
        # "security/ir.model.access.csv",
        # "data/exam_sequence.xml",
        # "views/exam_view.xml",
        # "report/exam_result_report.xml",
        # "report/exam_result_report_card.xml",
        # "report/exam_result_report_card_board_standard.xml",
        # "report/additional_exam_report.xml",
        # "report/result_information_report.xml",
        # "report/batch_exam.xml",
        # "report/report_view.xml",
        # "report/paper_format_view.xml",
        # "wizard/subject_result.xml",
        # "wizard/batch_result.xml",
    ],
    "demo": [
        # "demo/exam_demo.xml"
    ],
    "installable": True,
    "application": True,
}
