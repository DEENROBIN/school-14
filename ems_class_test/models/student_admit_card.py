# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class StudentAdmitCard(models.Model):
    _name = "student.admit.card"
    _description = "Student Admit Card"
    _order = "create_date desc"
    _rec_name = "name"

    name = fields.Char(string="Name", compute="_compute_name", store=True)
    class_id = fields.Many2one("op.class", string="Class", required=True, index=True)
    student_id = fields.Many2one(
        "op.student", string="Student", index=True,
        domain="[('class_id', '=', class_id)]",
    )
    exam_name = fields.Char(string="Exam Name", required=True)
    currency_id = fields.Many2one(
        "res.currency", string="Currency",
        default=lambda self: self.env.company.currency_id.id, readonly=True,
    )
    due_amount = fields.Monetary(
        string="Current Due", compute="_compute_due_amount",
        currency_field="currency_id", store=False,
    )
    due_amount_at_print = fields.Monetary(string="Due At Print", currency_field="currency_id")
    due_override_reason = fields.Text(string="Due Override Reason")

    @api.depends("student_id")
    def _compute_due_amount(self):
        Move = self.env["account.move"].sudo()
        company = self.env.company
        for rec in self:
            due = 0.0
            partner = getattr(rec.student_id, "partner_id", False)
            if partner:
                partner_ids = {partner.id, partner.commercial_partner_id.id}
                moves = Move.search([
                    ("state", "=", "posted"),
                    ("company_id", "=", company.id),
                    ("move_type", "in", ["out_invoice", "out_refund"]),
                    ("commercial_partner_id", "in", list(partner_ids)),
                ])
                due = sum(m.amount_residual_signed for m in moves)
                if due < 0:
                    due = 0.0
            rec.due_amount = due

    @api.depends("class_id", "student_id")
    def _compute_name(self):
        for r in self:
            student = r.student_id.display_name or "All Students"
            r.name = _("Admit | %(class)s | %(student)s") % {
                "class": r.class_id.display_name or "",
                "student": student,
            }

    @api.onchange("class_id")
    def _onchange_class_id(self):
        if self.student_id and self.student_id.class_id != self.class_id:
            self.student_id = False

    def action_print_card(self):
        self.ensure_one()
        if not self.class_id:
            raise UserError(_("Please select a class first."))

        Student = self.env["op.student"]
        Admit = self.env["student.admit.card"]

        # if student selected → print only that one
        if self.student_id:
            docs = self
        else:
            # all students in the selected class
            students = Student.search([("class_id", "=", self.class_id.id)])
            if not students:
                raise UserError(_("No students found in this class."))

            # create real (temporary) records for each student
            docs = Admit
            for stu in students:
                rec = Admit.create({
                    "class_id": self.class_id.id,
                    "student_id": stu.id,
                    "exam_name": self.exam_name,
                })
                docs += rec

        # return PDF report for all those admit cards
        return self.env.ref("ems_class_test.action_report_student_admit_card").report_action(docs)


class StudentAdmitCardOverrideWizard(models.TransientModel):
    _name = "student.admit.card.override.wizard"
    _description = "Admit Card Due Override"

    admit_id = fields.Many2one("student.admit.card", string="Admit Card", required=True, ondelete="cascade")
    currency_id = fields.Many2one(
        "res.currency", string="Currency",
        required=True, default=lambda self: self.env.company.currency_id.id
    )
    due_amount = fields.Monetary(string="Due Amount", currency_field="currency_id", readonly=True)
    reason = fields.Text(string="Reason (shown on admit card)")

    def action_confirm_issue(self):
        self.ensure_one()
        self.admit_id.write({
            "due_amount_at_print": self.due_amount,
            "due_override_reason": (self.reason or "").strip(),
        })
        return self.env.ref("ems_class_test.action_report_student_admit_card").report_action(self.admit_id)

    def action_cancel(self):
        return {"type": "ir.actions.act_window_close"}
