from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class OpAdmissionRegister(models.Model):
    _inherit = 'op.admission.register'

    product_id = fields.Many2one('product.product', 'Course Fees', required=False)
    year = fields.Many2one('academic.year', 'Academic Year', required=True)
    start_date = fields.Date(
        'Start Date', required=True, readonly=False,
        default=fields.Date.today(), states={'draft': [('readonly', False)]})
    end_date = fields.Date(
        'End Date', required=True, readonly=False,
        default=(fields.Date.today() + relativedelta(days=30)),
        states={'draft': [('readonly', False)]})
    course_id = fields.Many2one(
        'op.course', 'Course', required=False, readonly=False,
        states={'draft': [('readonly', False)]}, track_visibility='onchange')

    def back_to_admission(self):
        """Change the state back to 'Admission Process'"""
        self.state = 'admission'
