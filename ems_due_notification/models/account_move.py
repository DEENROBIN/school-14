from odoo import models, fields, api
from datetime import datetime

class AccountMove(models.Model):
    _inherit = 'account.move'

# student remainder
    @api.model
    def _send_monthly_due_invoice_reminder(self):
        invoices = self.search([
            ('move_type', '=', 'out_invoice'),
            ('state', '=', 'posted'),
            ('amount_residual', '>', 0),
        ])

        mail_template = self.env.ref('ems_due_notification.mail_template_due_invoice_reminder')
        internal_group = self.env.ref('base.group_user')

        for invoice in invoices:

            # -------------------------
            # SEND EMAIL
            # -------------------------
            if invoice.partner_id.email:
                mail_template.send_mail(invoice.id, force_send=True)

            # -------------------------
            # GET LINKED USER
            # -------------------------
            user = invoice.partner_id.user_ids[:1]

            # -------------------------
            # ONLY FOR EXTERNAL USERS
            # -------------------------
            if user and internal_group not in user.groups_id:
                # Get month name + year
                invoice_date = invoice.invoice_date or fields.Date.today()
                month_year = invoice_date.strftime("%B %Y")

                # Create Notice Board Entry
                self.env['op.notice.board'].create({
                    'subject': f'Payment Reminder for {month_year}',
                    'description_id': (
                        f'Your Payment of {month_year} is still due. '
                        f'Remaining amount is {invoice.amount_residual}.'
                    ),
                    'date': fields.Datetime.now(),
                    'user_ids': [(6, 0, [user.id])],  # ONLY the invoice customer user
                    # class_id NOT SET
                    # general NOT SET
                })

# auto sent mail
    def action_post(self):
        """Ensure default behaviour of posting invoices."""
        return super(AccountMove, self).action_post()

    def _compute_amount(self):
        """Always call original compute."""
        super(AccountMove, self)._compute_amount()

    def action_register_payment(self):
        """After payment is registered, send confirmation mail."""
        res = super(AccountMove, self).action_register_payment()

        for move in self:
            if move.payment_state == 'paid' and move.partner_id.email:
                template = self.env.ref(
                    'ems_due_notification.invoice_payment_confirmation_mail',
                    raise_if_not_found=False
                )
                if template:
                    template.send_mail(move.id, force_send=True)
        return res

    def write(self, vals):
        # Track previous payment state
        previous_states = {move.id: move.payment_state for move in self}

        res = super(AccountMove, self).write(vals)

        for move in self:
            # Detect transition to PAID
            if (
                    previous_states.get(move.id) != 'paid'
                    and move.payment_state == 'paid'
                    and move.move_type == 'out_invoice'
                    and move.partner_id.email
            ):
                template = self.env.ref(
                    'ems_due_notification.invoice_payment_confirmation_mail',
                    raise_if_not_found=False
                )
                if template:
                    template.send_mail(move.id, force_send=True)

        return res


# auto employee create off
class ResUsers(models.Model):
    _inherit = 'res.users'

    @api.model
    def create(self, vals):
        user = super().create(vals)

        # REMOVE auto-created employee for students
        if vals.get('is_student'):
            employee = self.env['hr.employee'].search(
                [('user_id', '=', user.id)], limit=1
            )
            if employee:
                employee.unlink()

        return user
