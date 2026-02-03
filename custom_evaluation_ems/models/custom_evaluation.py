from odoo import api, fields, models


class CustomEvaluation(models.Model):
    _inherit = "school.evaluation"

    report_type = fields.Selection([('mid', 'Midterm Report Card'),
                                    ('final', 'Final Term Report Card')],
                                   default='mid',
                                   string="Report Card Type",
                                   help='Select Report')

    remarks = fields.Char("Teacher's Comment")

    def get_signature_data(self):
        signature_obj = self.env["signature.signature"].search([])
        return signature_obj
