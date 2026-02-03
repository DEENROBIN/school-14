from odoo import models, fields

class DocumentInherit(models.Model):
    _inherit = "document.document"


    class_id = fields.Many2one('op.class', string='Class')
    faculty_id = fields.Many2one("op.faculty", string="Teacher", help="Select Teacher")
    year = fields.Many2one('academic.year', string='Academic Year')
