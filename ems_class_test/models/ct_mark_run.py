# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class EmsCtMarkRun(models.Model):
    _name = "ems.ct.mark.run"
    _description = "CT Marks Generation Run"
    _order = "create_date desc"

    name = fields.Char(string="Name", compute="_compute_name", store=True)
    start_date = fields.Date(required=True)
    end_date = fields.Date(required=True)
    academic_year_id = fields.Many2one("academic.year", string="Academic Year", required=True, index=True)
    class_id = fields.Many2one("op.class", string="Class", required=True, index=True)
    subject_id = fields.Many2one("op.subject", string="Subject", required=True, index=True)
    method = fields.Selection([("best", "Best"), ("average", "Average")], required=True, index=True)

    entry_ids = fields.One2many("ems.ct.mark.entry", "run_id", string="Entries")
    entry_count = fields.Integer(string="Students", compute="_compute_counts", store=False)

    @api.depends("academic_year_id", "class_id", "subject_id", "start_date", "end_date", "method")
    def _compute_name(self):
        for r in self:
            ay = r.academic_year_id.display_name or ""
            cl = r.class_id.display_name or ""
            sb = r.subject_id.display_name or ""
            md = dict(self._fields["method"].selection).get(r.method, r.method or "")
            r.name = _("CT | %(class)s | %(subject)s | %(start)s - %(end)s | %(ay)s | %(method)s") % {
                "class": cl, "subject": sb, "start": r.start_date or "", "end": r.end_date or "",
                "ay": ay, "method": md,
            }

    def _compute_counts(self):
        for r in self:
            r.entry_count = len(r.entry_ids)

    export_file = fields.Binary(readonly=True)
    export_filename = fields.Char(readonly=True)

    def action_export_xlsx(self):
        """Generate an Excel sheet listing the run header and all entries."""
        self.ensure_one()
        try:
            import xlsxwriter
        except Exception:
            raise UserError(_("XLSX export requires 'XlsxWriter' (pip install XlsxWriter)."))

        from io import BytesIO
        import base64

        out = BytesIO()
        wb = xlsxwriter.Workbook(out, {'in_memory': True})
        ws = wb.add_worksheet('CT Marks')

        title = wb.add_format({'bold': True, 'font_size': 14})
        bold = wb.add_format({'bold': True})
        num = wb.add_format({'num_format': '0.00'})

        # Title
        ws.merge_range(0, 0, 0, 4, 'CT Marks Report', title)

        # Header block
        ws.write(2, 0, 'Start Date', bold);
        ws.write(2, 1, str(self.start_date or ''))
        ws.write(3, 0, 'End Date', bold);
        ws.write(3, 1, str(self.end_date or ''))
        ws.write(4, 0, 'Academic Year', bold);
        ws.write(4, 1, self.academic_year_id.display_name or '')
        ws.write(5, 0, 'Class', bold);
        ws.write(5, 1, self.class_id.display_name or '')
        ws.write(6, 0, 'Subject', bold);
        ws.write(6, 1, self.subject_id.display_name or '')
        ws.write(7, 0, 'Method', bold);
        ws.write(7, 1, dict(self._fields['method'].selection).get(self.method, ''))

        # Table header
        row = 9
        ws.write(row, 0, 'Student PID', bold)
        ws.write(row, 1, 'Student', bold)
        ws.write(row, 2, 'Mark', bold)
        row += 1

        for line in self.entry_ids.sorted(lambda l: (l.student_id.name or '').lower()):
            ws.write(row, 0, line.student_id.pid or '')
            ws.write(row, 1, line.student_id.display_name or '')
            ws.write_number(row, 2, float(line.mark or 0.0), num)
            row += 1

        ws.set_column(0, 0, 16)
        ws.set_column(1, 1, 32)
        ws.set_column(2, 2, 10)

        wb.close()
        data = out.getvalue()
        out.close()

        filename = "CT_Marks_%s_%s_%s_%s.xlsx" % (
            self.class_id.display_name or '',
            self.subject_id.display_name or '',
            self.start_date or '',
            self.end_date or '',
        )
        self.write({
            "export_file": base64.b64encode(data),
            "export_filename": filename,
        })
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content?model=%s&id=%s&field=export_file&filename=%s&download=true"
                   % (self._name, self.id, filename),
            "target": "self",
        }

    def action_print_pdf(self):
        self.ensure_one()
        return self.env.ref("ems_class_test.action_report_ct_mark_run_pdf").report_action(self)
