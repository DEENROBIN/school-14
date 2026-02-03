# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class OpFaculty(models.Model):
    _inherit = "op.faculty"


    subject_teacher_line_ids = fields.One2many(
        "ems.subject.teacher.line",
        "faculty_id",
        string="Subject Assignments"
    )


class OpClassInherit(models.Model):
    _inherit = 'op.class'

    subject_teacher_line_ids = fields.One2many(
        "ems.subject.teacher.line",
        "class_id",
        string="Subject Teacher Lines"
    )


class EmsSubjectTeacherLine(models.Model):
    _name = "ems.subject.teacher.line"
    _description = "Subject Teacher Line"
    _order = "faculty_id, academic_year_id desc, class_id, subject_id"

    faculty_id = fields.Many2one(
        "op.faculty",
        string="Faculty",
        required=True,
        index=True,
        ondelete="cascade",
        help="Faculty (teacher) this line belongs to.",
    )

    # NOTE: not required at field level (coordinator may omit)
    subject_id = fields.Many2one(
        "op.subject",
        string="Subject",
        required=False,
        index=True,
        help="Subject"
    )

    academic_year_id = fields.Many2one(
        "academic.year",
        string="Academic Year",
        required=True,
        index=True,
        help="Select Academic Year"
    )

    class_id = fields.Many2one(
        "op.class",
        string="Class",
        index=True
    )

    # New field: multiple classes when coordinator
    class_ids = fields.Many2many(
        "op.class",
        "ems_subject_teacher_line_class_rel",
        "line_id",
        "class_id",
        string="Classes (Coordinator)"
    )

    is_coordinator = fields.Boolean(
        string="Is Coordinator",
        help="If checked, this faculty coordinates the class for the academic year and can see all students in the class."
    )

    faculty_user_id = fields.Many2one(
        "res.users",
        string="Faculty User",
        related="faculty_id.user_id",
        store=True,
        readonly=True
    )

    @api.constrains("is_coordinator", "class_id", "class_ids", "subject_id")
    def _check_required_fields(self):
        for rec in self:
            if rec.is_coordinator:
                if not rec.class_ids:
                    raise ValidationError(_("Coordinator must select at least one Class."))
            else:
                if not rec.class_id:
                    raise ValidationError(_("Subject Teacher must select one Class."))
                if not rec.subject_id:
                    raise ValidationError(_("Subject is required for Subject Teachers."))

