from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class HrApplicant(models.Model):
    _inherit = 'hr.applicant'

    is_teacher_needed = fields.Boolean(string="Is Teacher Profile Needed?", required=True)
    emp_id = fields.Many2one('hr.employee', string="Employee")

    def create_employee_from_applicant(self, confirmed=False):
        """Override to create an hr.employee, res.users, and optionally a teacher profile (op.faculty)."""
        for applicant in self:
            if not applicant.is_teacher_needed and not confirmed:
                # Show confirmation wizard if teacher profile is not needed
                return {
                    'type': 'ir.actions.act_window',
                    'res_model': 'confirmation.wizard',
                    'view_mode': 'form',
                    'view_id': self.env.ref('custom_hr_extension.confirmation_wizard_view').id,
                    'target': 'new',
                    'context': {
                        'default_message': _(
                            "You have not selected 'Is Teacher Profile Needed?'. A teacher profile will not be created. Do you wish to proceed?"),
                        'applicant_id': applicant.id,
                    },
                }

            # Proceed with employee creation
            contact_name = False
            if applicant.partner_id:
                address_id = applicant.partner_id.address_get(['contact'])['contact']
                contact_name = applicant.partner_id.display_name
            else:
                if not applicant.partner_name:
                    raise UserError(_('You must define a Contact Name for this applicant.'))
                new_partner_id = self.env['res.partner'].create({
                    'is_company': False,
                    'type': 'private',
                    'name': applicant.partner_name,
                    'email': applicant.email_from,
                    'phone': applicant.partner_phone,
                    'mobile': applicant.partner_mobile
                })
                applicant.partner_id = new_partner_id
                address_id = new_partner_id.address_get(['contact'])['contact']

            if applicant.partner_name or contact_name:
                # Employee data
                employee = self.env['hr.employee'].create({
                    'name': applicant.partner_name or contact_name,
                    'job_id': applicant.job_id.id,
                    'job_title': applicant.job_id.name,
                    'address_home_id': address_id,
                    'department_id': applicant.department_id.id or False,
                    'address_id': applicant.company_id.partner_id.id if applicant.company_id else False,
                    'work_email': applicant.email_from,
                    'work_phone': applicant.partner_phone,
                })
                applicant.emp_id = employee.id  # Link the employee to the applicant

                # User data
                if applicant.email_from:
                    user_data = {
                        'name': applicant.partner_name or contact_name,
                        'login': applicant.email_from,
                        'password': 'default_password',
                        'partner_id': applicant.partner_id.id,
                        'groups_id': [(6, 0, [self.env.ref('base.group_user').id])],
                    }
                    self.env['res.users'].create(user_data)

                # Teacher profile creation (if needed)
                if applicant.is_teacher_needed:
                    self.env['op.faculty'].create({
                        'name': applicant.partner_name or contact_name,
                        'last_name': applicant.partner_name,
                        'email': applicant.email_from,
                        'phone': applicant.partner_phone,
                    })

        dict_act_window = self.env['ir.actions.act_window']._for_xml_id('hr.open_view_employee_list')
        return dict_act_window

    # def create_employee_from_applicant(self, confirmed=False):
    #     """Override to create an hr.employee, res.users, and optionally a teacher profile (op.faculty)."""
    #     for applicant in self:
    #         if not applicant.is_teacher_needed and not confirmed:
    #             # Show confirmation wizard if teacher profile is not needed
    #             return {
    #                 'type': 'ir.actions.act_window',
    #                 'res_model': 'confirmation.wizard',
    #                 'view_mode': 'form',
    #                 'view_id': self.env.ref('custom_hr_extension.confirmation_wizard_view').id,
    #                 'target': 'new',
    #                 'context': {
    #                     'default_message': _(
    #                         "You have not selected 'Is Teacher Profile Needed?'. A teacher profile will not be created. Do you wish to proceed?"),
    #                     'applicant_id': applicant.id,
    #                 },
    #             }
    #
    #         # Proceed with employee creation
    #         contact_name = False
    #         if applicant.partner_id:
    #             address_id = applicant.partner_id.address_get(['contact'])['contact']
    #             contact_name = applicant.partner_id.display_name
    #         else:
    #             if not applicant.partner_name:
    #                 raise UserError(_('You must define a Contact Name for this applicant.'))
    #             new_partner_id = self.env['res.partner'].create({
    #                 'is_company': False,
    #                 'type': 'private',
    #                 'name': applicant.partner_name,
    #                 'email': applicant.email_from,
    #                 'phone': applicant.partner_phone,
    #                 'mobile': applicant.partner_mobile
    #             })
    #             applicant.partner_id = new_partner_id
    #             address_id = new_partner_id.address_get(['contact'])['contact']
    #
    #         if applicant.partner_name or contact_name:
    #             employee_data = {
    #                 'default_name': applicant.partner_name or contact_name,
    #                 'default_job_id': applicant.job_id.id,
    #                 'default_job_title': applicant.job_id.name,
    #                 'default_address_home_id': address_id,
    #                 'default_department_id': applicant.department_id.id or False,
    #                 'default_address_id': applicant.company_id.partner_id.id if applicant.company_id else False,
    #                 'default_work_email': applicant.email_from,
    #                 'default_work_phone': applicant.partner_phone,
    #                 'form_view_initial_mode': 'edit',
    #                 'default_applicant_id': applicant.ids,
    #             }
    #
    #             if applicant.email_from:
    #                 user_data = {
    #                     'name': applicant.partner_name or contact_name,
    #                     'login': applicant.email_from,
    #                     'password': 'default_password',
    #                     'partner_id': applicant.partner_id.id,
    #                     'groups_id': [(6, 0, [self.env.ref('base.group_user').id])],
    #                 }
    #                 self.env['res.users'].create(user_data)
    #
    #             if applicant.is_teacher_needed:
    #                 self.env['op.faculty'].create({
    #                     'name': applicant.partner_name or contact_name,
    #                     'last_name': applicant.partner_name,
    #                     'email': applicant.email_from,
    #                     'phone': applicant.partner_phone,
    #                 })
    #
    #     dict_act_window = self.env['ir.actions.act_window']._for_xml_id('hr.open_view_employee_list')
    #     dict_act_window['context'] = employee_data
    #     return dict_act_window


