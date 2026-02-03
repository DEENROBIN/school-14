from odoo import models, fields, api, _

class ConfirmationWizard(models.TransientModel):
    _name = 'confirmation.wizard'
    _description = 'Confirmation Wizard'

    message = fields.Text(string="Message", readonly=True)

    def action_proceed(self):
        """Action to proceed after confirmation."""
        if self.env.context.get('applicant_id'):
            applicant = self.env['hr.applicant'].browse(self.env.context['applicant_id'])
            # Proceed with the employee creation
            applicant.create_employee_from_applicant(confirmed=True)

    def action_cancel(self):
        """Action to cancel the operation."""
        return {'type': 'ir.actions.act_window_close'}
