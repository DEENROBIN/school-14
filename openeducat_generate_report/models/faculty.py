from odoo import models, fields, api


class OpFaculty(models.Model):
    _inherit = ["op.faculty"]
    _description = "Generate Student Attendance Report Inside Faculty Profile"

    def generate_attendance_report_wiz_open(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'op.generate.attendance.report.wizard',
            'view_mode': 'form',
            'target': 'new',
        }

    def print_report(self):
        return self.env.ref('openeducat_generate_report.attendance_sheet_report').report_action(self)