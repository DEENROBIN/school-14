from datetime import datetime
from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _


class HomeWork(models.Model):
    _name = 'op.homework'

    register_id = fields.Many2one(
        'op.attendance.register', 'Register', required=True,
        track_visibility="onchange")

    homework_date = fields.Date(
        'Date', required=True, default=lambda self: fields.Date.today(),
        track_visibility="onchange")

    description = fields.Text(string='Description')

    file = fields.Binary(string='File')

    photo = fields.Binary(string='Photo')

    homework_line = fields.One2many(
        "op.homework.line", "homework_id", string="Homework Line")
    class_id = fields.Many2one(
        'op.class',
        string='Class',
        related='register_id.class_id',
        store=True
    )
    subject_id = fields.Many2one('op.subject', string='Subject')

    @api.onchange('class_id')
    def _onchange_class_id(self):
        self.subject_id = False
        if self.class_id:
            self.subject_id = self.class_id.subject_ids and self.class_id.subject_ids[0] or False
            return {'domain': {'subject_id': [('id', 'in', self.class_id.subject_ids.ids)]}}
        else:
            return {'domain': {'subject_id': []}}

    def assign_homework(self):
        # Get the selected class_id from the register_id field
        class_id = self.register_id.class_id.id
        print(class_id)
        # Retrieve the student records based on the selected class_id
        student_ids = self.env['op.student'].search([('class_id', '=', class_id)])

        # Create attendance_line records for each student
        homework_lines = []
        for student_id in student_ids:
            homework_lines.append((0, 0, {
                'student_id': student_id.id,
                'description_id': '',
                'hw_status': False,
                'remarks': ''
            }))
        # Update the attendance_line field with the new records
        self.write({
            'homework_line': homework_lines
        })
        # Redirect the user to the list view of the attendance_line records
        action = self.env.ref('ems_homework.action_op_homework')
        result = action.read()[0]
        # result['domain'] = [('attendance_sheet_id', '=', self.id)]
        return result


class HomeworkLine(models.Model):
    _name = 'op.homework.line'

    homework_id = fields.Many2one('op.homework', string='Homework')
    student_id = fields.Many2one('op.student', string='Student', required=True)
    description_id = fields.Text(string='Description')
    hw_status = fields.Boolean(
        'Home-Work Status', default=True, track_visibility="onchange")
    remarks = fields.Text(string='Remarks')
