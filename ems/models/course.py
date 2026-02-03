from odoo import models, fields, api


class Course(models.Model):
    _inherit = 'op.course'

    faculty_id = fields.Many2one('edu.faculty', 'Faculty', required=True)
