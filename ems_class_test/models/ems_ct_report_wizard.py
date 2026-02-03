from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)


class EmsCtReportCardWizard(models.TransientModel):
    _name = "ems.ct.report.card.wizard"
    _description = "CT Report Card Wizard"

    class_id = fields.Many2one("op.class", string="Class", required=True)
    student_id = fields.Many2one("op.student", string="Student")
    preview_line_ids = fields.One2many(
        "ems.ct.report.card.preview",
        "wizard_id",
        string="Preview Data"
    )

    # ------------------------------------------------
    # ONCHANGE
    # ------------------------------------------------
    @api.onchange('class_id')
    def _onchange_class_id(self):
        if self.class_id:
            return {
                'domain': {
                    'student_id': [('class_id', '=', self.class_id.id)]
                }
            }
        return {'domain': {'student_id': []}}

    # ------------------------------------------------
    # PREVIEW
    # ------------------------------------------------
    def action_preview_report(self):
        self.ensure_one()

        if not self.class_id:
            raise UserError(_("Please select a Class before previewing."))

        students = self.student_id or self.env['op.student'].search([
            ('class_id', '=', self.class_id.id)
        ])

        mark_runs = self.env['ems.ct.mark.run'].search([
            ('class_id', '=', self.class_id.id)
        ])

        if not mark_runs:
            raise UserError(_("No CT Mark Run found for this class."))

        # --------------------------------------------
        # CALCULATE BEST MARK PER SUBJECT (CLASS-WISE)
        # --------------------------------------------
        best_mark_map = {}
        for run in mark_runs:
            for entry in run.entry_ids:
                subject = entry.subject_id.name
                mark = entry.mark or 0
                best_mark_map[subject] = max(
                    best_mark_map.get(subject, 0),
                    mark
                )

        lines = []

        for student in students:
            subjects_data = []

            for run in mark_runs:
                entries = run.entry_ids.filtered(
                    lambda e: e.student_id == student
                )

                for entry in entries:
                    subject_name = entry.subject_id.name
                    best_mark = best_mark_map.get(subject_name, 0)

                    # FORMAT:
                    # Subject: Mark (Method) | Best: XX
                    subjects_data.append(
                        f"{subject_name}: {entry.mark} ({entry.method}) | Best: {best_mark}"
                    )

            if subjects_data:
                lines.append((0, 0, {
                    'student_id': student.id,
                    'class_name': self.class_id.standard_id.name,
                    'marks_info': ", ".join(subjects_data),
                }))

        self.preview_line_ids = [(5, 0, 0)] + lines

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'ems.ct.report.card.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    # ------------------------------------------------
    # GENERATE REPORT
    # ------------------------------------------------
    def action_generate_report(self):
        self.ensure_one()

        if not self.preview_line_ids:
            raise UserError(_("Please preview the report first."))

        all_students_data = []

        for line in self.preview_line_ids:
            subjects_data = []

            # Expected format:
            # Subject: Mark (Method) | Best: XX
            for part in line.marks_info.split(", "):
                try:
                    subject_part, best_part = part.split("| Best:")
                    subject, rest = subject_part.split(":", 1)

                    mark_part = rest.strip()
                    mark, method = mark_part.split(" (")

                    subjects_data.append({
                        'subject_name': subject.strip(),
                        'method': method.replace(")", "").strip(),
                        'mark': mark.strip(),
                        'best_mark': best_part.strip(),
                    })
                except Exception as e:
                    _logger.warning("Parsing error in marks_info: %s", e)
                    continue

            all_students_data.append({
                'student_name': line.student_id.name,
                'class_name': line.class_name,
                'subjects_data': subjects_data,
                'remark': line.remark,
            })

        data = {
            'company_name': self.env.user.company_id.name,
            'all_students_data': all_students_data,
        }

        return self.env.ref(
            'ems_class_test.action_ems_ct_report_card'
        ).report_action(self, data=data)


# ------------------------------------------------
# PREVIEW LINE MODEL (UNCHANGED)
# ------------------------------------------------
class EmsCtReportCardPreview(models.TransientModel):
    _name = "ems.ct.report.card.preview"
    _description = "CT Report Card Preview Line"

    wizard_id = fields.Many2one(
        "ems.ct.report.card.wizard",
        ondelete="cascade"
    )
    student_id = fields.Many2one(
        "op.student",
        string="Student",
        required=True
    )
    class_name = fields.Char("Class")
    marks_info = fields.Text("Subjects & Marks Summary")
    remark = fields.Text("Remarks")


class EmsCtReportCardLine(models.Model):
    _name = "ems.ct.report.card.line"


# class EmsCtReportCardWizard(models.TransientModel):
#     _name = "ems.ct.report.card.wizard"
#     _description = "CT Report Card Wizard"
#
#     class_id = fields.Many2one("op.class", string="Class", required=True)
#     student_id = fields.Many2one("op.student", string="Student",)
#     preview_line_ids = fields.One2many("ems.ct.report.card.preview", "wizard_id", string="Preview Data")
#
#
#     @api.onchange('class_id')
#     def _onchange_class_id(self):
#         if self.class_id:
#             return {
#                 'domain': {
#                     'student_id': [('class_id', '=', self.class_id.id)]
#                 }
#             }
#         return {'domain': {'student_id': []}}
#
#     def action_preview_report(self):
#         """Prepare preview data for all students"""
#         self.ensure_one()
#         if not self.class_id:
#             raise UserError(_("Please select a Class before previewing."))
#
#         students = self.student_id or self.env['op.student'].search([
#             ('class_id', '=', self.class_id.id)
#         ])
#         mark_runs = self.env['ems.ct.mark.run'].search([
#             ('class_id', '=', self.class_id.id)
#         ])
#         if not mark_runs:
#             raise UserError(_("No CT Mark Run found for this class."))
#
#         # Build all preview lines first
#         lines = []
#         for student in students:
#             subjects_data = []
#             for mark_run in mark_runs:
#                 entries = mark_run.entry_ids.filtered(lambda e: e.student_id == student)
#                 for entry in entries:
#                     subjects_data.append(f"{entry.subject_id.name}: {entry.mark} ({entry.method})")
#
#             if subjects_data:
#                 summary = ", ".join(subjects_data)
#                 lines.append((0, 0, {
#                     'student_id': student.id,
#                     'class_name': self.class_id.standard_id.name,
#                     'marks_info': summary,
#                 }))
#
#         # Assign all preview lines in one go (Odoo-safe way)
#         self.preview_line_ids = [(5, 0, 0)] + lines
#
#         return {
#             'type': 'ir.actions.act_window',
#             'res_model': 'ems.ct.report.card.wizard',
#             'view_mode': 'form',
#             'res_id': self.id,
#             'target': 'new',
#         }
#
#     def action_generate_report(self):
#         """Generate PDF using remarks from preview"""
#         self.ensure_one()
#         if not self.preview_line_ids:
#             raise UserError(_("Please preview the report first."))
#
#         all_students_data = []
#         for line in self.preview_line_ids:
#             # Convert marks_info into structured data
#             subjects_data = []
#             for part in line.marks_info.split(", "):
#                 try:
#                     subject, rest = part.split(":", 1)
#                     mark_part = rest.strip()
#                     mark, method = mark_part.split(" (")
#                     subjects_data.append({
#                         'subject_name': subject.strip(),
#                         'method': method.replace(")", "").strip(),
#                         'mark': mark.strip(),
#                     })
#                 except Exception:
#                     continue
#
#             all_students_data.append({
#                 'student_name': line.student_id.name,
#                 'class_name': line.class_name,
#                 'subjects_data': subjects_data,
#                 'remark': line.remark,
#             })
#
#         data = {
#             'company_name': self.env.user.company_id.name,
#             'all_students_data': all_students_data,
#         }
#
#         return self.env.ref('ems_class_test.action_ems_ct_report_card').report_action(self, data=data)
#
#
#
#
# class EmsCtReportCardPreview(models.TransientModel):
#     _name = "ems.ct.report.card.preview"
#     _description = "CT Report Card Preview Line"
#
#     wizard_id = fields.Many2one("ems.ct.report.card.wizard", ondelete="cascade")
#     student_id = fields.Many2one("op.student", string="Student", required=True)
#     class_name = fields.Char("Class")
#     marks_info = fields.Text("Subjects & Marks Summary")
#     remark = fields.Text("Remarks")
#
#
#
# class EmsCtReportCardLine(models.Model):
#     _name = "ems.ct.report.card.line"
