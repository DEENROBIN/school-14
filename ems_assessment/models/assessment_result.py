from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class EmsAssessment(models.Model):
    _name = 'assessment.result'

    class_id = fields.Many2one('op.class', string='Class')
    student_id = fields.Many2one('op.student', string='Student', domain="[('class_id', '=', class_id)]")
    assessment_result_ids  = fields.One2many('assessment.result.line', 'assessment_result_id', string='Assessment Result Lines')


class EmsAssessmentLine(models.Model):
    _name = 'assessment.result.line'

    assessment_result_id = fields.Many2one('assessment.result', string='Assessment')
    subject_id = fields.Many2one('op.subject', 'Subject Name', help="Select Subject")
    evaluation_type = fields.Selection([
        ('assessment', 'Assessment'),
    ], string='Evaluation Module', default='Assessment', required=True,)
    remarks = fields.Selection([
        ('outstanding', 'Outstanding'),
        ('excellent', 'Excellent'),
        ('very_good', 'Very Good'),
        ('satisfactory', 'Satisfactory'),
        ('need_improvement', 'Need Improvement'),
    ], string='Remarks', required=True, )





