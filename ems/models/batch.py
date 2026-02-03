from odoo import models, fields, api


class Batch(models.Model):
    _inherit = 'op.batch'

    faculty_id = fields.Many2one('op.faculty', 'Faculty', required=False)
    department_id = fields.Many2one('op.department', 'Department', required=False)
    sequence = fields.Char('Sequence', required=True)
    start_date = fields.Date(
        'Start Date', required=False, default=fields.Date.today())
    end_date = fields.Date('End Date', required=False)
    course_id = fields.Many2one('op.course', 'Course', required=False)


    @api.constrains('start_date', 'end_date')
    def check_dates(self):
        pass
# domain = "[('standard_ids','in',standard_id)]"
