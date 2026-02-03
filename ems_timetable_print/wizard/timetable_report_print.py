from odoo import models, fields, api, _
from dateutil.relativedelta import relativedelta
import datetime
from pytz import timezone
from datetime import datetime


class OpSessionReportWizard(models.TransientModel):
    _name = 'class.routine.wizard'
    _description = 'Session Report Wizard'

    faculty_id = fields.Many2one('op.faculty', 'Faculty')
    start_date = fields.Date(string="Date From")
    end_date = fields.Date(string="Date To")
    class_id = fields.Many2one('op.class', 'Class')

    def generate_report(self):
        domain = [
            ('start_datetime', '>=', str(self.start_date)),
            ('end_datetime', '<=', str(self.end_date)),
            ('faculty_id', '=', self.faculty_id.id),
        ]

        if self.class_id:
            domain.append(('class_id', '=', self.class_id.id))

        sessions = self.env['op.session'].search(domain)

        report_lines = []
        if sessions:
            for session in sessions:
                invoice_line_item = {
                    'faculty_id': session.faculty_id.name,
                    'timing_id': session.timing_id.name,
                    'class_id': session.class_id.name,
                    'subject_id': session.subject_id.name,
                    'start_datetime': session.start_datetime,
                    'end_datetime': session.end_datetime,
                }
                report_lines.append(dict(invoice_line_item))

        data = {
            'start_date': self.start_date,
            'end_date': self.end_date,
            'faculty_id': self.faculty_id.name,
            'class_id': self.class_id.name if self.class_id else 'All Classes',
        }

        return self.env.ref('ems_timetable_print.action_timetable_report_print') \
            .report_action(self, {'report_lines': report_lines, 'data': data})



    # def generate_report(self):
    #     sessions = self.env['op.session'].search([('start_datetime', '>=', str(self.start_date)),
    #                                               ('end_datetime', '<=', str(self.end_date)),
    #                                               ('faculty_id', '=', self.faculty_id.id)])
    #
    #     report_lines = []
    #     if sessions:
    #         for session in sessions:
    #             invoice_line_item = {
    #                 'faculty_id': session.faculty_id.name,
    #                 'timing_id': session.timing_id.name,
    #                 'class_id': session.class_id.name,
    #                 'subject_id': session.subject_id.name,
    #                 'start_datetime': session.start_datetime,
    #                 'end_datetime': session.end_datetime,
    #             }
    #         report_lines.append(dict(invoice_line_item))
    #         print(sessions)
    #
    #
    #     data = {
    #         'start_date': self.start_date,
    #         'end_date': self.end_date,
    #         'faculty_id': self.faculty_id.name,
    #     }
    #
    #     return self.env.ref('ems_timetable_print.action_timetable_report_print') \
    #         .report_action(self, {'report_lines': report_lines, 'data': data})
