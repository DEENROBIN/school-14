# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)



class WsmAssignment(models.Model):
    _name = 'wsm.assignment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'WSM Class Assignment'
    _order = 'id desc'

    name = fields.Char(required=True, tracking=True)

    state = fields.Selection([
        ('new', 'New'),
        ('progress', 'In Progress'),
        ('complete', 'Completed'),
    ], default='new', tracking=True)

    grade_id = fields.Many2one('op.standard', string='Grade', tracking=True)
    section_id = fields.Many2one('op.section', string='Section')
    class_id = fields.Many2one('op.class', string='Class')

    # students you choose on the form
    student_ids = fields.Many2many(
        'op.student', 'wsm_assignment_student_rel',
        'assignment_id', 'student_id', string='Students'
    )

    subject_id = fields.Many2one('op.subject', string='Subject', required=True)
    teacher_id = fields.Many2one('op.faculty', string='Teacher', required=True)
    assignment_id = fields.Many2one('op.assignment', string='Assignment Template')
    type_id = fields.Selection([('manual', 'Manual'), ('online', 'Online')], string='Type')
    scale_id = fields.Many2one('op.scale', string='Scale', readonly=True)
    student_in_class = fields.Integer(compute='_compute_counts', store=False)
    assignment_students = fields.Integer(compute='_compute_counts', store=False)
    assignment_file = fields.Binary(string="Assignment File")
    assignment_file_ids = fields.Many2many(
        'ir.attachment',
        'wsm_assignment_file_rel',  # rel table
        'assignment_id', 'attachment_id',
        string='Assignment Files',
        help="Files attached specifically as assignment files (students will see them).",
    )

# student count
    @api.depends('grade_id', 'section_id', 'class_id', 'student_assignment_ids')
    def _compute_counts(self):
        for rec in self:
            # NOTE: tweak the domain to match your student<->grade/section/class relations
            domain = []
            if rec.grade_id:
                domain.append(('standard_id', '=', rec.grade_id.id))
            if rec.section_id:
                domain.append(('section_id', '=', rec.section_id.id))
            if rec.class_id:
                domain.append(('class_id', '=', rec.class_id.id))
            students = self.env['op.student'].sudo().search(domain)
            rec.student_in_class = len(students)
            rec.assignment_students = len(rec.student_assignment_ids)

    section_visibility = fields.Boolean(compute='_compute_section_visibility')

    @api.depends('grade_id')
    def _compute_section_visibility(self):
        for rec in self:
            rec.section_visibility = bool(rec.grade_id)

    start_date = fields.Datetime()
    end_date = fields.Datetime()
    total_marks = fields.Float()

    description = fields.Text(string="Description")

    # one2many lines
    student_assignment_ids = fields.One2many(
        'wsm.assignment.line', 'wsm_assignment_id', string='Student Assignments', copy=False
    )

    @api.onchange('class_id')
    def _onchange_class_id(self):
        """When class changes, propose the students of that class into student_ids."""
        if not self.class_id:
            self.student_ids = [(5, 0, 0)]
            return
        students = self.env['op.student'].search([('class_id', '=', self.class_id.id)])
        self.student_ids = [(6, 0, students.ids)]

    # ---------- SYNC HELPERS ----------
    def _line_vals_for_student(self, student):
        return {
            'wsm_assignment_id': self.id,
            'student_id': student.id,
            'name': self.name,
            'type_id': False,
            'subject_id': self.subject_id.id,
            'teacher_id': self.teacher_id.id,
            'start_date': self.start_date,
            'end_date': self.end_date,
            'state': 'draft',
        }

    def _sync_lines_with_students(self, allow_remove):
        """Create missing lines for selected students.
        If allow_remove is True, also remove lines of unselected students."""
        for rec in self:
            selected = set(rec.student_ids.ids)
            existing_map = {l.student_id.id: l for l in rec.student_assignment_ids}
            existing = set(existing_map.keys())

            # create for additions
            to_add = selected - existing
            if to_add:
                vals_list = [rec._line_vals_for_student(s)
                             for s in rec.student_ids.browse(list(to_add))]
                rec.env['wsm.assignment.line'].sudo().create(vals_list)

            # remove only if explicitly allowed (i.e., before start)
            if allow_remove:
                to_remove = existing - selected
                if to_remove:
                    rec.student_assignment_ids.filtered(
                        lambda l: l.student_id.id in to_remove
                    ).sudo().unlink()

    # ---------- HOOKS ----------
    @api.model
    def create(self, vals):
        # do NOT create lines on save
        return super().create(vals)

    def write(self, vals):
        res = super().write(vals)

        # After start, if you add more students, create lines for the new ones.
        if 'student_ids' in vals:
            for rec in self:
                if rec.state == 'progress':
                    # add only; never remove when already started
                    rec._sync_lines_with_students(allow_remove=False)

        # Keep parent→line metadata in sync (if you like)
        if any(k in vals for k in ['subject_id', 'teacher_id', 'start_date', 'end_date', 'name']):
            for rec in self:
                if rec.student_assignment_ids:
                    rec.student_assignment_ids.sudo().write({
                        'subject_id': rec.subject_id.id,
                        'teacher_id': rec.teacher_id.id,
                        'start_date': rec.start_date,
                        'end_date': rec.end_date,
                        'name': rec.name,
                    })
        return res


    def start_assignment(self):
        for rec in self:
            if not rec.student_ids:
                raise UserError(_('Add at least one student in Students tab.'))

            # Create lines NOW (on start), based on selected students.
            # Allow removal while state is 'new' (i.e., if some lines were prefilled manually).
            rec._sync_lines_with_students(allow_remove=True)

            rec.state = 'progress'
        return True

    def complete_assignment(self):
        for rec in self:
            if rec.state != 'progress':
                continue
            # Optional: sanity checks (dates, all evaluated, etc.)
            rec.state = 'complete'
        return True

 # wizard open action
    def action_open_start_wizard(self):
        _logger.info("Opening Start Wizard for assignment %s", self.id)
        self.ensure_one()
        return {
            'name': _('Start Assignment'),
            'type': 'ir.actions.act_window',
            'res_model': 'wsm.assignment.start.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'active_id': self.id,
                'active_model': 'wsm.assignment',
            },
        }


# wizard
class WsmAssignmentStartWizard(models.TransientModel):
    _name = 'wsm.assignment.start.wizard'
    _description = 'Start Assignment - Select Students'

    assignment_id = fields.Many2one('wsm.assignment', required=True, readonly=True)
    student_ids = fields.Many2many('op.student', string='Students')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        assignment = self.env['wsm.assignment'].browse(
            self.env.context.get('active_id')
        )
        if not assignment:
            raise UserError(_("No assignment found."))

        res['assignment_id'] = assignment.id

        # Pre-fill with the current selection if set;
        # otherwise propose students of the chosen class.
        if assignment.student_ids:
            res['student_ids'] = [(6, 0, assignment.student_ids.ids)]
        elif assignment.class_id:
            class_students = self.env['op.student'].search([('class_id', '=', assignment.class_id.id)])
            res['student_ids'] = [(6, 0, class_students.ids)]
        else:
            res['student_ids'] = [(6, 0, [])]

        return res

    def action_confirm(self):
        self.ensure_one()
        assignment = self.assignment_id

        if not self.student_ids:
            raise UserError(_("Select at least one student."))

        # Persist the selection on the assignment
        assignment.student_ids = [(6, 0, self.student_ids.ids)]

        # Create lines for selected students, remove others (since still not started)
        assignment._sync_lines_with_students(allow_remove=True)

        # Move to progress
        assignment.state = 'progress'

        # Close wizard
        return {'type': 'ir.actions.act_window_close'}


# class WsmAssignment(models.Model):
#     _name = 'wsm.assignment'
#     _description = 'WSM Class Assignment'
#     _inherit = ['mail.thread', 'mail.activity.mixin']
#     _order = 'id desc'
#
#     name = fields.Char(required=True, tracking=True)
#     state = fields.Selection([
#         ('new', 'New'),
#         ('progress', 'In Progress'),
#         ('complete', 'Completed'),
#     ], default='new', tracking=True)
#
#     # Core relations — adjust comodel_name to match your DB
#     grade_id = fields.Many2one('op.standard', string='Grade', tracking=True)
#     section_id = fields.Many2one('op.section', string='Section')
#     class_id = fields.Many2one('op.class', string='Class')
#     student_ids = fields.Many2many(
#         'op.student',
#         'wsm_assignment_student_rel',  # relation table name
#         'assignment_id',  # this model’s column
#         'student_id',  # op.student’s column
#         string='Students'
#     )
#
#
#
#
#     # @api.onchange('class_id')
#     # def _onchange_class_id(self):
#     #     if not self.class_id:
#     #         self.student_ids = [(5, 0, 0)]
#     #         self.student_assignment_ids = [(5, 0, 0)]
#     #         return
#     #
#     #     students = self.env['op.student'].search([('class_id', '=', self.class_id.id)])
#     #     self.student_ids = [(6, 0, students.ids)]
#     #
#     #     # Pre-fill assignment lines in memory (not saved until record is saved)
#     #     self.student_assignment_ids = [
#     #         (0, 0, {
#     #             'student_id': s.id,
#     #             'name': f'Assignment for {s.name}',
#     #             'submission_status': 'draft',
#     #             'obtained_marks': 0.0,
#     #             'attachment_count': 0,
#     #         }) for s in students
#     #     ]
#
#     @api.onchange('class_id')
#     def _onchange_class_id(self):
#         if not self.class_id:
#             self.student_ids = [(5, 0, 0)]  # clear
#             return
#         # Make sure op.student really has Many2one('op.class', 'class_id')
#         students = self.env['op.student'].search([('class_id', '=', self.class_id.id)])
#         self.student_ids = [(6, 0, students.ids)]
#
#     subject_id = fields.Many2one('op.subject', string='Subject', required=True)
#     teacher_id = fields.Many2one('op.faculty', string='Teacher', required=True)
#
#     assignment_id = fields.Many2one('op.assignment', string='Assignment Template')
#
#     type_id = fields.Selection([
#         ('manual', 'Manual'),
#         ('online', 'Online'),
#     ], string="Type")
#
#     scale_id = fields.Many2one('op.scale', string='Scale', help='Rubrics/Scale used for grading', readonly=True)
#
#     start_date = fields.Datetime()
#     end_date = fields.Datetime()
#     total_marks = fields.Float()
#
#     description = fields.Html()
#
#     # O2M lines
#     student_assignment_ids = fields.One2many(
#         'wsm.assignment.line', 'wsm_assignment_id', string='Student Assignments', copy=False)
#
#     # Invisible helper counters for button visibility logic
#     student_in_class = fields.Integer(compute='_compute_counts', store=False)
#     assignment_students = fields.Integer(compute='_compute_counts', store=False)
#
# attachment_ids = fields.Many2many(
#     'ir.attachment', 'wsm_assignment_ir_attachments_rel', 'assignment_id', 'attachment_id',
#     string='Attachments')
#
# section_visibility = fields.Boolean(compute='_compute_section_visibility')
#
# @api.depends('grade_id')
# def _compute_section_visibility(self):
#     for rec in self:
#         rec.section_visibility = bool(rec.grade_id)
#
# @api.depends('grade_id', 'section_id', 'class_id', 'student_assignment_ids')
# def _compute_counts(self):
#     for rec in self:
#         # NOTE: tweak the domain to match your student<->grade/section/class relations
#         domain = []
#         if rec.grade_id:
#             domain.append(('standard_id', '=', rec.grade_id.id))
#         if rec.section_id:
#             domain.append(('section_id', '=', rec.section_id.id))
#         if rec.class_id:
#             domain.append(('class_id', '=', rec.class_id.id))
#         students = self.env['op.student'].sudo().search(domain)
#         rec.student_in_class = len(students)
#         rec.assignment_students = len(rec.student_assignment_ids)
#
#     # --------------------- Buttons / Workflow ---------------------
#     # def start_assignment(self):
#     #     for rec in self:
#     #         if rec.state != 'new':
#     #             raise UserError(_('Only new assignments can be allocated.'))
#     #         if not rec.grade_id and not rec.class_id and not rec.section_id:
#     #             raise UserError(_('Select at least Grade/Section/Class to allocate students.'))
#     #
#     #         # Collect target students (adjust domain as per your DB)
#     #         domain = []
#     #         if rec.grade_id:
#     #             domain.append(('standard_id', '=', rec.grade_id.id))
#     #         if rec.section_id:
#     #             domain.append(('section_id', '=', rec.section_id.id))
#     #         if rec.class_id:
#     #             domain.append(('class_id', '=', rec.class_id.id))
#     #         students = self.env['op.student'].sudo().search(domain)
#     #         if not students:
#     #             raise UserError(_('No students found for the selected scope.'))
#     #
#     #         existing = set(rec.student_assignment_ids.mapped('student_id').ids)
#     #         to_create = []
#     #         for st in students:
#     #             if st.id in existing:
#     #                 continue
#     #             vals = {
#     #                 'wsm_assignment_id': rec.id,
#     #                 'student_id': st.id,
#     #                 'assignment_id': rec.assignment_id.id,
#     #                 'scale_line_id': False,
#     #                 'start_date': rec.start_date,
#     #                 'end_date': rec.end_date,
#     #                 'total_marks': rec.total_marks,
#     #                 'state': 'draft',
#     #             }
#     #             to_create.append(vals)
#     #         if to_create:
#     #             self.env['wsm.assignment.line'].sudo().create(to_create)
#     #         rec.state = 'progress'
#     #     return True
#
#     def start_assignment(self):
#         for rec in self:
#             if rec.state != 'new':
#                 raise UserError(_('Only new assignments can be allocated.'))
#             if not rec.student_ids:
#                 raise UserError(_('Add at least one student in Students tab.'))
#
#             existing = set(rec.student_assignment_ids.mapped('student_id').ids)
#             to_create = []
#             for st in rec.student_ids.sudo():
#                 if st.id in existing:
#                     continue
#                 to_create.append({
#                     'wsm_assignment_id': rec.id,
#                     'student_id': st.id,
#                     'name': rec.name,  # required
#                     # 'type_id': rec.type_id,
#                     'subject_id': rec.subject_id.id,
#                     'teacher_id': rec.teacher_id.id,
#                     'start_date': rec.start_date,
#                     'end_date': rec.end_date,
#                     # 'total_marks': rec.obtain_marks,
#                     'submission_status': 'pending',  # default status
#                     'obtained_marks': 0.0,
#                     'state': 'draft',
#                 })
#             if to_create:
#                 self.env['wsm.assignment.line'].sudo().create(to_create)
#             rec.state = 'progress'
#         return True
#
#     # def add_new_students(self):
#     #     for rec in self:
#     #         if rec.state != 'progress':
#     #             continue
#     #         # Same logic as start but without touching existing lines
#     #         domain = []
#     #         if rec.grade_id:
#     #             domain.append(('standard_id', '=', rec.grade_id.id))
#     #         if rec.section_id:
#     #             domain.append(('section_id', '=', rec.section_id.id))
#     #         if rec.class_id:
#     #             domain.append(('class_id', '=', rec.class_id.id))
#     #         students = self.env['op.student'].sudo().search(domain)
#     #         existing = set(rec.student_assignment_ids.mapped('student_id').ids)
#     #         to_create = []
#     #         for st in students:
#     #             if st.id in existing:
#     #                 continue
#     #             vals = {
#     #                 'wsm_assignment_id': rec.id,
#     #                 'student_id': st.id,
#     #                 'assignment_id': rec.assignment_id.id,
#     #                 'start_date': rec.start_date,
#     #                 'end_date': rec.end_date,
#     #                 'total_marks': rec.total_marks,
#     #                 'state': 'draft',
#     #             }
#     #             to_create.append(vals)
#     #         if to_create:
#     #             self.env['wsm.assignment.line'].sudo().create(to_create)
#     #     return True
#
#     def evaluate_assignment(self):
#         for rec in self:
#             if rec.state != 'progress':
#                 continue
#             # Mark submitted lines as evaluated; keep draft lines as-is
#             lines = rec.student_assignment_ids.filtered(lambda l: l.state in ('submit',))
#             lines.write({'state': 'evaluate'})
#         return True
#
    # def complete_assignment(self):
    #     for rec in self:
    #         if rec.state != 'progress':
    #             continue
    #         # Optional: sanity checks (dates, all evaluated, etc.)
    #         rec.state = 'complete'
    #     return True
#
#     def reset_assignment(self):
#         for rec in self:
#             if rec.state != 'complete':
#                 continue
#             rec.student_assignment_ids.unlink()
#             rec.state = 'new'
#         return True
