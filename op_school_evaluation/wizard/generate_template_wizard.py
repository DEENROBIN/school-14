from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class GenerateTemplateWizard(models.TransientModel):
    _name = 'generate.template.wizard'
    _description = 'Generate Template Wizard'

    exam_name = fields.Char(string="Exam Name", required=True)
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today)
    class_id = fields.Many2one('op.class', string='Class', required=True)
    academic_year_id = fields.Many2one('academic.year', string='Academic Year', required=True, index=True)
    teacher_id = fields.Many2one('op.faculty', string='Teacher', required=True)

    def action_generate_template(self):
        """Generate School Evaluations for all students in the selected class"""
        if not self.class_id:
            raise ValidationError(_("Please select a Class first!"))

        if not self.teacher_id:
            raise ValidationError(_("Please select a Teacher!"))

        # Fetch all students from the selected class
        students = self.env['op.student'].search([('class_id', '=', self.class_id.id)])
        if not students:
            raise ValidationError(_("No students found in this class!"))

        # Find the evaluation template(s) for this class
        eval_templates = self.env['school.evaluation.template'].search([
            ('class_id', '=', self.class_id.id),
            ('type', '=', 'student')
        ])
        if not eval_templates:
            raise ValidationError(_("No evaluation templates found for this class!"))

        # Create evaluations for each student
        created_evaluations = self.env['school.evaluation']
        for student in students:
            eval_lines = [(0, 0, {'stu_eval_id': tmpl.id}) for tmpl in eval_templates]

            # Skip duplicates (optional but useful)
            existing_eval = self.env['school.evaluation'].search([
                ('student_id', '=', student.id),
                ('exam_name', '=', self.exam_name)
            ])
            if existing_eval:
                continue

            new_eval = self.env['school.evaluation'].create({
                'c_name': self.exam_name,
                'exam_name': self.exam_name,
                'teacher_id': self.teacher_id.id,
                'academic_year_id': self.academic_year_id.id,
                'class_id': self.class_id.id,
                'student_id': student.id,
                'type': 'student',
                'date': self.date,
                'state': 'draft',
                'eval_line_ids': eval_lines,
            })
            created_evaluations |= new_eval

        # After creation...
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Evaluation templates generated successfully!'),
                'sticky': False,
                'type': 'success',
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }
