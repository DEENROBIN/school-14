from odoo import http
from odoo.http import request

class StudentFeesController(http.Controller):

    @http.route('/api/fees/invoices/<string:pid>', type='json', auth='public')
    def get_all_invoices(self, pid):
        """Fetch both paid and unpaid invoices based on student PID."""

        # Find student by PID
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

        # Fetch invoices (paid + unpaid) except canceled
        invoices = request.env['account.move'].sudo().search([
            ('partner_id', '=', student.partner_id.id),
            ('move_type', '=', 'out_invoice'),
            ('state', '!=', 'cancel'),
        ])

        invoice_data = []

        # Totals
        total_amount = 0.0
        total_paid_amount = 0.0
        total_due_amount = 0.0

        for invoice in invoices:
            year = invoice.invoice_date.strftime("%Y") if invoice.invoice_date else ''
            month = invoice.invoice_date.strftime("%B") if invoice.invoice_date else ''
            date_str = invoice.invoice_date.strftime("%d %B") if invoice.invoice_date else ''

            is_paid = invoice.amount_residual == 0.0
            paid_amount = invoice.amount_total - invoice.amount_residual
            due_amount = invoice.amount_residual

            # ---- Add to Totals ----
            total_amount += invoice.amount_total
            total_paid_amount += paid_amount
            total_due_amount += due_amount
            # ------------------------

            invoice_data.append({
                'invoice_id': invoice.name,
                'student_name': student.name,
                'email': student.email,
                'partner_id': student.partner_id.id,
                'pid': student.pid,
                'phone': student.mobile,
                'description': invoice.invoice_origin or invoice.name,
                'year': year,
                'month': month,
                'date': date_str,
                'state': invoice.state,
                'total': invoice.amount_total,
                'paid_amount': paid_amount,
                'due_amount': due_amount,
                'status': 'paid' if is_paid else 'unpaid',
            })

        return {
            'pid': pid,
            'invoice_data': invoice_data,

            # ✅ NEW TOTALS ADDED HERE
            'total_amount': total_amount,
            'total_paid_amount': total_paid_amount,
            'total_due_amount': total_due_amount,
        }

