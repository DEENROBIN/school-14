from odoo import models, fields, api, _
from odoo.exceptions import UserError

class HrApplicant(models.Model):
    _inherit = 'hr.applicant'

    def create_employee_with_popup(self):
        """ Open the popup wizard """
        return {
            'type': 'ir.actions.act_window',
            'name': _('Create Employee and Teacher'),
            'res_model': 'applicant.create.teacher.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_applicant_id': self.id},
        }

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    @api.model
    def create(self, vals):
        if 'work_email' not in vals and 'email_from' in self.env.context:
            vals['work_email'] = self.env.context.get('email_from')
        return super(HrEmployee, self).create(vals)

    faculty_id = fields.Many2one('op.faculty', string="Faculty")

class HrFaculty(models.Model):
    _inherit = 'op.faculty'

    employee_id = fields.Many2one(
        'hr.employee',
        'Employee',
        help="Link to the corresponding employee.",
        ondelete='cascade'  # Deletes the faculty record when the employee record is deleted
    )

    last_name = fields.Char('Last Name', size=128, required=False)
    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female')
    ], 'Gender', required=False)
