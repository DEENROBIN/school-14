# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class CtExamSelectStudentsWizard(models.TransientModel):
    _name = "ems.ct.exam.select.students.wizard"
    _description = "Select Students for CT Exam"

    exam_id = fields.Many2one("ems.ct.exam", string="Exam", required=True)
    class_id = fields.Many2one("op.class", string="Class", readonly=True, compute="_compute_class_id")
    line_ids = fields.One2many("ems.ct.exam.select.students.wizard.line", "wizard_id", string="Students")

    @api.depends("exam_id", "exam_id.class_id")
    def _compute_class_id(self):
        for w in self:
            w.class_id = w.exam_id.class_id.id if (w.exam_id and w.exam_id.class_id) else False

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        exam_id = self.env.context.get('default_exam_id')
        if exam_id:
            exam = self.env['ems.ct.exam'].browse(exam_id)
            if exam.class_id and exam.subject_id:
                # fetch students filtered by class & subject
                students = self.env['op.student'].search([
                    ('class_id', '=', exam.class_id.id),
                    ('subjects', 'in', exam.subject_id.id)
                ])
                # prepopulate line_ids
                res['line_ids'] = [(0, 0, {'student_id': s.id, 'select': True, 'existing_mark': 0.0}) for s in students]
        return res

    def _build_line_payload(self, exam, selects_by_index=None):
        """Return list of dicts for create() on wizard lines."""
        if not exam or not exam.class_id or not exam.subject_id:
            return []

        # Fetch students filtered by class_id AND subject_id
        students = self.env["op.student"].search([
            ("class_id", "=", exam.class_id.id),
            ("subjects", "in", exam.subject_id.id),
        ], order="id asc")

        existing = {l.student_id.id: l for l in exam.line_ids}
        payload = []
        for idx, s in enumerate(students):
            sel = True
            if selects_by_index is not None and idx < len(selects_by_index):
                sel = bool(selects_by_index[idx])
            payload.append({
                "wizard_id": self.id,
                "student_id": s.id,
                "select": sel,
                "existing_mark": existing.get(s.id).mark if existing.get(s.id) else 0.0,
            })
        return payload

    @api.onchange("exam_id")
    def _onchange_exam_id(self):
        for w in self:
            if w.exam_id:
                w.line_ids = [(5, 0, 0)] + [
                    (0, 0, {"student_id": p["student_id"], "select": p["select"], "existing_mark": p["existing_mark"]})
                    for p in w._build_line_payload(w.exam_id)
                ]

    @api.model
    def create(self, vals):
        # ensure we have the exam
        if not vals.get("exam_id"):
            ctx_exam_id = self.env.context.get("default_exam_id") or self.env.context.get("active_id")
            if ctx_exam_id:
                vals["exam_id"] = ctx_exam_id

        clean_cmds = []
        for cmd in (vals.get("line_ids") or []):
            # only accept (0, 0, values) rows
            if not cmd or cmd[0] != 0:
                continue
            data = dict(cmd[2] or {})
            student = data.get("student_id")
            if isinstance(student, (list, tuple)):
                student = student[0] if student else False
            if not student:
                continue  # drop blank/invalid lines

            clean_cmds.append((0, 0, {
                "student_id": student,
                "select": bool(data.get("select", True)),
                "existing_mark": data.get("existing_mark", 0.0),
            }))

        vals["line_ids"] = clean_cmds
        wiz = super().create(vals)
        return wiz

    def action_apply(self):
        self.ensure_one()
        exam = self.exam_id
        if exam.state != "draft":
            raise UserError(_("You can only modify students while in Draft."))
        # ONLY keep checked rows
        selected_student_ids = [l.student_id.id for l in self.line_ids if l.select and l.student_id]

        existing_by_student = {l.student_id.id: l for l in exam.line_ids}
        cmds = [(5, 0, 0)]
        for sid in selected_student_ids:
            if sid in existing_by_student:
                old = existing_by_student[sid]
                cmds.append((0, 0, {"student_id": sid, "mark": old.mark, "remarks": old.remarks}))
            else:
                cmds.append((0, 0, {"student_id": sid, "mark": 0.0}))
        exam.write({"line_ids": cmds})
        return {"type": "ir.actions.act_window_close"}


class CtExamSelectStudentsWizardLine(models.TransientModel):
    _name = "ems.ct.exam.select.students.wizard.line"
    _description = "Select Students Wizard Line"

    wizard_id = fields.Many2one("ems.ct.exam.select.students.wizard", required=True, ondelete="cascade")
    select = fields.Boolean(string="Select", default=True)
    student_id = fields.Many2one("op.student", string="Student", required=True)
    existing_mark = fields.Float(string="Existing Mark", readonly=True)
