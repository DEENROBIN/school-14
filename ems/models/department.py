from odoo import models, fields, api


class Department(models.Model):
    _inherit = "op.department"

    faculty_id = fields.Many2one('op.faculty', 'Faculty', required=False)
    sequence = fields.Char('Sequence', required=True)
    name = fields.Char('Name', required=True)
    code = fields.Char('Code', required=True)



