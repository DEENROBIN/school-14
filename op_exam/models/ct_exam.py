from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import email_split


class Faculty(models.Model):
    _name = 'ct.exam'

    # class_id = fields.Many2one('op.class', 'Class', required=True)
    # student_id = fields.Many2one('op.student', 'Student', ondelete="cascade")

