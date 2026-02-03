from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError

class SchoolPreEvaluation(models.Model):
    _name = "school.pre.evaluation"
    _description = "Pre Evaluation"

    name = fields.Char(default="Pre Evaluation")
    class_id = fields.Many2one('op.class', required=True)
    subject_id = fields.Many2one('op.subject', required=True)
    academic_year_id = fields.Many2one('academic.year', required=True)
    title = fields.Char(
        string="Title",
        required=True
    )

    teacher_id = fields.Many2one(
        'op.faculty',
        string="Teacher",
        required=True
    )

    line_ids = fields.One2many(
        'school.pre.evaluation.line',
        'pre_eval_id',
        string="Students"
    )

    def action_get_students(self):
        for rec in self:
            if not rec.class_id:
                raise ValidationError(_("Please select a Class first."))

            students = self.env['op.student'].search([
                ('class_id', '=', rec.class_id.id)
            ])

            if not students:
                raise ValidationError(_("No students found for this class."))

            lines = [(5, 0, 0)]
            for student in students:
                lines.append((0, 0, {
                    'student_id': student.id,
                }))

            rec.write({'line_ids': lines})

class SchoolPreEvaluationLine(models.Model):
    _name = "school.pre.evaluation.line"
    _description = "Pre Evaluation Line"

    pre_eval_id = fields.Many2one(
        'school.pre.evaluation',
        ondelete='cascade'
    )

    student_id = fields.Many2one(
        'op.student',
        required=True,
        readonly=True
    )

    attachment_id = fields.Many2one(
        'ir.attachment',
        string="File"
    )

    # ---------- Buttons ----------

    def action_open_upload_wizard(self):
        self.ensure_one()
        return {
            'name': 'Upload File',
            'type': 'ir.actions.act_window',
            'res_model': 'pre.eval.upload.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_line_id': self.id},
        }

    def action_view_attachment(self):
        self.ensure_one()
        if not self.attachment_id:
            raise UserError(_("No file uploaded."))
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self.attachment_id.id}?download=false',
            'target': 'new',
        }

    def action_download_attachment(self):
        self.ensure_one()
        if not self.attachment_id:
            raise UserError(_("No file uploaded."))
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self.attachment_id.id}?download=true',
            'target': 'self',
        }

class PreEvaluationUploadWizard(models.TransientModel):
    _name = 'pre.eval.upload.wizard'
    _description = 'Pre Evaluation Upload Wizard'

    line_id = fields.Many2one(
        'school.pre.evaluation.line',
        required=True
    )

    attachment = fields.Binary(
        string="File",
        required=True
    )

    filename = fields.Char(
        string="Filename"
    )

    def action_upload(self):
        self.ensure_one()

        if not self.filename:
            raise UserError(_("File name is missing."))

        attachment = self.env['ir.attachment'].create({
            'name': self.filename,          # ✅ REAL filename
            'type': 'binary',
            'datas': self.attachment,
            'res_model': 'school.pre.evaluation.line',
            'res_id': self.line_id.id,
        })

        self.line_id.attachment_id = attachment.id
        return {'type': 'ir.actions.act_window_close'}


