# -*- coding: utf-8 -*-
from odoo import models, _


class ReportCtMarkRunXlsx(models.AbstractModel):
    _name = 'report.ems_class_test.report_ct_mark_run_xlsx'
    _description = 'CT Marks (Excel)'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, runs):
        title = workbook.add_format({'bold': True, 'font_size': 14})
        bold  = workbook.add_format({'bold': True})
        num   = workbook.add_format({'num_format': '0.00'})

        for run in runs:
            sheet_name = (run.class_id.display_name or 'CT')[:31] or 'CT'
            ws = workbook.add_worksheet(sheet_name)

            ws.merge_range(0, 0, 0, 4, _('CT Marks Report'), title)
            ws.write(2, 0, _('Academic Year'), bold); ws.write(2, 1, run.academic_year_id.display_name or '')
            ws.write(3, 0, _('Class'), bold);         ws.write(3, 1, run.class_id.display_name or '')
            ws.write(4, 0, _('Subject'), bold);       ws.write(4, 1, run.subject_id.display_name or '')
            ws.write(5, 0, _('Method'), bold);        ws.write(5, 1, dict(run._fields['method'].selection).get(run.method, ''))
            ws.write(6, 0, _('Start Date'), bold);    ws.write(6, 1, str(run.start_date or ''))
            ws.write(7, 0, _('End Date'), bold);      ws.write(7, 1, str(run.end_date or ''))
            ws.write(8, 0, _('Students'), bold);      ws.write(8, 1, len(run.entry_ids))

            row = 10
            ws.write(row, 0, _('Student PID'), bold)
            ws.write(row, 1, _('Student'), bold)
            ws.write(row, 2, _('Mark'), bold)
            row += 1

            for line in run.entry_ids:
                ws.write(row, 0, line.student_id.pid or '')
                ws.write(row, 1, line.student_id.display_name or '')
                ws.write_number(row, 2, float(line.mark or 0.0), num)
                row += 1

            ws.set_column(0, 0, 18)
            ws.set_column(1, 1, 32)
            ws.set_column(2, 2, 12)
