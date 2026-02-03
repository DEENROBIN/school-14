from datetime import datetime
import calendar
from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class OpAssignment(models.Model):
    '''Inherit op.subject.'''
    _inherit = "op.assignment"

    course_id = fields.Many2one('op.course', 'Course', required=False)
    batch_id = fields.Many2one('op.batch', 'Batch', required=False)
    division_id = fields.Many2one('op.batch', 'Division', required=False, )
    class_id = fields.Many2one('op.class', 'Class', required=True, track_visibility='onchange')

    subject_id = fields.Many2one('op.subject', 'Subject', required=True)