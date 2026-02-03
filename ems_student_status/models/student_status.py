from odoo import api, fields, models, _


class OpStudent(models.Model):
    _inherit = 'op.student'

    state = fields.Selection([
        ('active', 'Active'),
        ('alumni', 'Alumni'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='active', track_visibility='onchange')

    def action_change_state_dropout(self):
        if self.env.context.get('dropout_button_clicked'):
            self.write({'state': 'alumni'})
        else:
            return super(OpStudent, self).action_change_state_dropout()

    def action_change_state_done_to_active(self):
        for student in self:
            if student.state == 'done':
                student.write({'state': 'active'})


class StudentPay(models.Model):
    _inherit = 'student.payslip'

    def _ensure_payslip_number(self):
        """Assign our own sequential number once per payslip."""
        seq = self.env["ir.sequence"]
        for rec in self:
            if not rec.number or rec.number in ("/", "New"):
                rec.number = seq.next_by_code("student.payslip.seq") or _("New")

    def student_pay_fees(self):
        self.ensure_one()
        rec = self

        # ensure payslip number
        if not rec.number or rec.number in ("/", "New"):
            rec.number = self.env["ir.sequence"].next_by_code("student.payslip.seq") or _("New")

        # create invoice (note: do NOT set 'name')
        partner = rec.student_id and rec.student_id.partner_id
        vals = {
            "partner_id": partner.id,
            "invoice_date": rec.date,
            "journal_id": rec.journal_id.id,
            "move_type": "out_invoice",
            "ref": rec.number,
            "student_payslip_id": rec.id,
            "invoice_line_ids": [
                (0, 0, {
                    "name": line.name or rec.number,
                    "account_id": line.account_id.id or rec.journal_id.default_account_id.id,
                    "quantity": 1.0,
                    "price_unit": line.amount,
                }) for line in rec.line_ids
            ],
        }
        move = self.env["account.move"].create(vals)
        move.action_post()

        # ✅ link + advance state
        rec.write({
            "move_id": move.id,
            "state": "confirm",
            "total": move.amount_total,
            "paid_amount": 0.0,
            "due_amount": move.amount_total,
        })

        view = self.env.ref("account.view_move_form")
        return {
            "name": _("Pay Fees"),
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "view_mode": "form",
            "view_id": view.id,
            "target": "current",
            "res_id": move.id,
        }

    def action_invoice(self):
        selected = self.env['student.payslip'].browse(self._context.get('active_ids', []))
        moves = self.env['account.move']

        for student in selected:
            # skip if already linked to a (not cancelled) invoice
            if student.move_id and student.move_id.state != 'cancel':
                continue

            if not student.number or student.number in ("/", "New"):
                student.number = self.env["ir.sequence"].next_by_code("student.payslip.seq") or _("New")

            partner = student.student_id and student.student_id.partner_id
            vals = {
                "partner_id": partner.id,
                "invoice_date": student.date,
                "journal_id": student.journal_id.id,
                "move_type": "out_invoice",
                "ref": student.number,
                "student_payslip_id": student.id,
                "invoice_line_ids": [
                    (0, 0, {
                        "name": line.name or student.number,
                        "account_id": line.account_id.id or student.journal_id.default_account_id.id,
                        "quantity": 1.0,
                        "price_unit": line.amount,
                    }) for line in student.line_ids
                ],
            }
            move = self.env["account.move"].create(vals)
            move.action_post()
            moves |= move

            # ✅ link + advance state
            student.write({
                "move_id": move.id,
                "state": "confirm",
                "total": move.amount_total,
                "paid_amount": 0.0,
                "due_amount": move.amount_total,
            })

        return {
            "name": _("Invoices"),
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "view_mode": "tree,form",
            "domain": [("id", "in", moves.ids)],
            "target": "current",
        }


class AccountMove(models.Model):
    _inherit = 'account.move'


class StudentPortal(models.Model):
    _inherit = 'res.partner'

    student_pid = fields.Char(
        string="Student PID",
        compute="_compute_student_pid",
        store=True,
        help="Displays the PID from the op.student model if the partner is a student."
    )
    pid = fields.Char(string="PID")

    @api.depends('is_student')
    def _compute_student_pid(self):
        for record in self:
            if record.is_student:
                # Fetch the student record related to this partner
                student = self.env['op.student'].search([('partner_id', '=', record.id)], limit=1)
                record.student_pid = student.pid if student else False
            else:
                record.student_pid = False
