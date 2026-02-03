# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError

# bearer card
class StudentAdmitCard(models.Model):
    _name = "student.bearer.card"
    _description = "Student Admit Card"
    _order = "create_date desc"
    _rec_name = "student_id"


    class_id = fields.Many2one("op.class", string="Class", required=True, index=True)

    student_id = fields.Many2one(
        "op.student", string="Student", index=True,
        domain="[('class_id', '=', class_id)]", required=True,
    )

    class_name = fields.Char(string="Class Name", compute="_compute_class_name")

    @api.depends("class_id", "student_id")
    def _compute_class_name(self):
        for rec in self:
            rec.class_name = rec.class_id.name or (rec.student_id.class_id.name if rec.student_id else "")


    guardian_name= fields.Char(string="Guardian Name")
    guardian_mobile = fields.Char(string="Guardian Mobile")
    address = fields.Char(string="Address")
    guardian_photo = fields.Binary("Guardian Photo")
    name_one= fields.Char(string="Name")
    name_two= fields.Char(string="Name")
    relation_one = fields.Char(string="Relation")
    relation_two = fields.Char(string="Relation")
    name_one_photo = fields.Binary("Photo")
    name_two_photo = fields.Binary("Photo")

    @api.onchange("class_id")
    def _onchange_class_id(self):
        if self.student_id and self.student_id.class_id != self.class_id:
            self.student_id = False


class OpStudents(models.Model):
    _inherit = "op.student"