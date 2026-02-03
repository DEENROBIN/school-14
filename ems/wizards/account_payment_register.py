from odoo import models, fields


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    def _create_payments(self):
        res = super()._create_payments()
        for rec in self:
            rec.update_student_payslip_payment(res)
        return res

    def update_student_payslip_payment(self, payment):
        curr_date = fields.Date.today()
        vals = {}
        invoice = self.env['account.move'].search([('name', '=', payment.move_id.ref)])[:1]
        #        'invoice_ids' deprecated field instead of this
        #                             used delegation with account_move

        vals.update({"due_amount": invoice.amount_residual})
        if invoice.student_payslip_id:
            if invoice.payment_state == "paid":
                # Calculate paid amount and changes state to paid
                fees_payment = (invoice.student_payslip_id.paid_amount + payment.amount)
                vals.update(
                    {
                        "state": "paid",
                        "payment_date": curr_date,
                        "move_id": invoice.id or False,
                        "paid_amount": fees_payment,
                        "due_amount": invoice.amount_residual,
                    }
                )
            else:
                # Calculate paid amount and due amount and changes state
                # to pending
                fees_payment = (invoice.student_payslip_id.paid_amount + payment.amount)
                vals.update(
                    {
                        "state": "pending",
                        "due_amount": invoice.amount_residual,
                        "paid_amount": fees_payment,
                    }
                )
        invoice.student_payslip_id.write(vals)