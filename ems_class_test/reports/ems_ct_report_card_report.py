from odoo import api, models
import time
import logging

_logger = logging.getLogger(__name__)


class EmsCtReportCardReport(models.AbstractModel):
    _name = 'report.ems_class_test.report_ems_ct_report_card'
    _description = 'CT Report Card Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['ems.ct.report.card.wizard'].browse(docids)
        return {
            'docs': docs,
            'company_name': data.get('company_name'),
            'all_students_data': data.get('all_students_data', []),
            'time': time,
        }


    # @api.model
    # def _get_report_values(self, docids, data=None):
    #     docs = self.env['ems.ct.report.card.wizard'].browse(docids)
    #     return {
    #         'docs': docs,
    #         'company_name': data.get('company_name'),
    #         'all_students_data': data.get('all_students_data', []),
    #         'time': time,
    #     }



    # @api.model
    # def _get_report_values(self, docids, data=None):
    #     docs = self.env['ems.ct.report.card.wizard'].browse(docids)
    #
    #     class_name = data.get('class_name') if data else (docs.class_id.standard_id.name if docs.class_id else '')
    #     student_name = data.get('student_name') if data else (docs.student_id.name if docs.student_id else '')
    #     company_name = self.env.user.company_id.name  # Get the company name
    #     subjects_data = data.get('subjects_data') if data else []
    #
    #     return {
    #         'docs': docs,
    #         'class_name': class_name,
    #         'student_name': student_name,
    #         'company_name': company_name,  # Pass the company name to the report
    #         'subjects_data': subjects_data,  # List of all subjects
    #     }
