from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
# op student inherit

class OpStudentSubject(models.Model):
    _inherit = "op.student"

    allowed_for_user = fields.Boolean(
        string="Allowed for Current User",
        compute="_compute_allowed_for_user",
        search="_search_allowed_for_user"
    )

    def _compute_allowed_for_user(self):
        user = self.env.user
        # School Admins: see all students
        if getattr(user, 'is_school_admin', False):
            for student in self:
                student.allowed_for_user = True
            return

        Line = self.env['ems.subject.teacher.line']
        user_lines = Line.search([('faculty_id.user_id', '=', user.id)])
        coord_lines = user_lines.filtered(lambda l: l.is_coordinator)
        subj_lines = user_lines.filtered(lambda l: not l.is_coordinator)

        for student in self:
            allowed = False
            if student.class_id and getattr(student.class_id, "teacher_user_id", False) == user:
                allowed = True
            else:
                if coord_lines.filtered(lambda l: student.class_id in l.class_ids):
                    allowed = True
                else:
                    for l in subj_lines:
                        if l.class_id == student.class_id and l.subject_id and l.subject_id in student.subjects:
                            allowed = True
                            break
            student.allowed_for_user = allowed


    def _search_allowed_for_user(self, operator, value):
        user = self.env.user

        # School Admins: no extra filter
        if getattr(user, 'is_school_admin', False):
            return []

        # (optional EMS Admin bypass)
        # if user.has_group('ems_access_rule.group_ems_super_admin'):
        #     return []

        lines = self.env['ems.subject.teacher.line'].search([('faculty_id.user_id', '=', user.id)])

        coord_class_ids = lines.filtered(lambda l: l.is_coordinator).mapped('class_ids').ids
        subj_class_ids = lines.filtered(lambda l: not l.is_coordinator).mapped('class_id').ids
        subject_ids = lines.mapped('subject_id').ids

        return ['|',
                ('class_id.teacher_user_id', '=', user.id),
                '|',
                ('class_id', 'in', coord_class_ids),
                '&',
                ('class_id', 'in', subj_class_ids),
                ('subjects', 'in', subject_ids)
                ]

