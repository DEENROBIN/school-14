from odoo import http
from odoo.http import request
import base64
import hashlib
from datetime import datetime

class StudentPayslipController(http.Controller):
    @http.route('/api/fees/invoice/<int:student_id>', type='json', auth='public')
    def get_student_payslip(self, student_id):
        # Fetch student based on user_id
        student = request.env['op.student'].sudo().search([('user_id', '=', student_id)], limit=1)
        if not student:
            return {'error': 'No student record found for user'}

        # Fetch related invoices from account.move
        invoices = request.env['account.move'].sudo().search([
            ('partner_id', '=', student.partner_id.id),
            ('move_type', '=', 'out_invoice'),  # Customer invoices
            ('state', '!=', 'cancel')  # Exclude cancelled invoices
        ])

        invoice_data = []
        for invoice in invoices:
            year = invoice.invoice_date.strftime("%Y") if invoice.invoice_date else ''
            month = invoice.invoice_date.strftime("%B") if invoice.invoice_date else ''
            date_str = invoice.invoice_date.strftime("%d %B") if invoice.invoice_date else ''

            invoice_data.append({
                'invoice_id': invoice.name,
                'student_name': student.name,
                'email': student.email,
                'partner_id': student.partner_id.id,
                'user_id': student.user_id.id,
                'id': student.pid,
                'phone': student.mobile,
                'description': invoice.invoice_origin or invoice.name,
                'year': year,
                'month': month,
                'date': date_str,
                'state': invoice.state,
                'total': invoice.amount_total,
                'paid_amount': invoice.amount_total - invoice.amount_residual,
                'due_amount': invoice.amount_residual,
            })

        return {
            'id': request.env.user.id,
            'invoice_data': invoice_data,
        }

    @http.route('/api/fees/invoice/<string:pid>', type='json', auth='public', methods=['GET'], csrf=False)
    def get_unpaid_invoices_by_pid(self, pid):
        """Return unpaid invoices for a student found by PID, same structure as /api/fees/unpaid/<pid>."""
        # Find student by PID
        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student record found for this PID'}

        # Unpaid invoices only (amount_residual > 0), exclude cancelled
        invoices = request.env['account.move'].sudo().search([
            ('partner_id', '=', student.partner_id.id),
            ('move_type', '=', 'out_invoice'),
            ('state', '!=', 'cancel'),
            ('amount_residual', '>', 0.0),
        ])

        invoice_data = []
        for inv in invoices:
            d = inv.invoice_date
            invoice_data.append({
                'invoice_id': inv.name,
                'student_name': student.name,
                'email': student.email,
                'partner_id': student.partner_id.id,
                'pid': student.pid,
                'phone': student.mobile,
                'description': inv.invoice_origin or inv.name,
                'year': d.strftime("%Y") if d else '',
                'month': d.strftime("%B") if d else '',
                'date': d.strftime("%d %B") if d else '',
                'state': inv.state,
                'total': inv.amount_total,
                'paid_amount': inv.amount_total - inv.amount_residual,
                'due_amount': inv.amount_residual,
            })

        return {
            'pid': pid,
            'unpaid_invoice_data': invoice_data,
        }

    # @http.route('/api/fees/<int:student_id>', type='json', auth='user')
    # def get_student_payslip(self, student_id):
    #     # Fees data api
    #     user_id = request.env.user.id
    #     student = request.env['op.student'].sudo().search([('user_id', '=', student_id)], limit=1)
    #     if not student:
    #         return {'error': 'No student record found for user'}
    #     student_payslips = request.env['student.payslip'].sudo().search([('student_id', '=', student.id)])
    #
    #     payslip_data = []
    #     for payslip in student_payslips:
    #         year = datetime.strftime(payslip.date, "%Y")
    #         month = datetime.strftime(payslip.date, "%B")
    #         date_str = datetime.strftime(payslip.date, "%d %B")
    #
    #         # Get the account.move reference
    #
    #         payslip_data.append({
    #             'fees_structure_id':payslip.fees_structure_id.name,
    #             'student_name': payslip.student_id.name,
    #             'email': payslip.student_id.email,
    #             'partner_id': payslip.student_id.partner_id.id,
    #             'invoice_id': payslip.number,
    #             'user_id': payslip.student_id.user_id.id,
    #             'id': payslip.student_id.pid,
    #             'phone': payslip.student_id.mobile,
    #             'description': payslip.name,
    #             'year': year,
    #             'month': month,
    #             'date': date_str,
    #             'state': payslip.state,
    #             'total': payslip.total,
    #             'paid_amount': payslip.paid_amount,
    #             'due_amount': payslip.due_amount,
    #         })
    #     return {
    #         'id': user_id,
    #         'payslip_data': payslip_data,
    #     }
