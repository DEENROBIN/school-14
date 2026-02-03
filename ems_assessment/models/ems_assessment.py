# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class EmsAssessment(models.Model):
    _name = 'ems.assessment'

    class_id = fields.Many2one('op.class', string='Class')
    student_id = fields.Many2one('op.student', string='Student', domain="[('class_id', '=', class_id)]")
    assessment_ids = fields.One2many('ems.assessment.line', 'assessment_id', string='Assessment Lines')

    # subject_id = fields.Many2one('op.subject', 'Subject Name',
    #                              help="Select Subject")
class EmsAssessmentLine(models.Model):
    _name = 'ems.assessment.line'

    assessment_id = fields.Many2one('ems.assessment', string='Assessment')
    subject_id = fields.Many2one('op.subject', 'Subject Name', help="Select Subject")
    total = fields.Integer('Total Marks')
    gp = fields.Float('Grade Point')
    lg = fields.Char('Letter Grade')

