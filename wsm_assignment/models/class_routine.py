# models/class_routine.py
from odoo import api, fields, models


class ClassRoutine(models.Model):
    _name = 'class.routine'
    _description = 'Class Routine'
    _rec_name = 'class_id'

    class_id = fields.Many2one('op.class', string='Class', required=True)
    student_ids = fields.Many2many(
        'op.student', 'class_routine_student_rel', 'assignment_id', 'student_id',
        string='Students'
    )
    routine_type = fields.Selection([
        ('class', 'Class'),
        ('exam', 'Exam'),
    ], string='Routine Type', default='class',)

    # Optional cover image (kept)
    image = fields.Binary(string="Image", attachment=True)

    # NEW: arbitrary attachments (PDF, images, etc.)
    attachment_ids = fields.Many2many(
        'ir.attachment', 'class_routine_ir_attachment_rel',
        'routine_id', 'attachment_id',
        string='PDF Files',
        help='Attach PDFs, images, or any supporting files.'
    )

    @api.onchange('class_id')
    def _onchange_class_id(self):
        if not self.class_id:
            self.student_ids = [(5, 0, 0)]
            return
        students = self.env['op.student'].search([('class_id', '=', self.class_id.id)])
        self.student_ids = [(6, 0, students.ids)]
