from odoo import models, fields,api

class EducationEvent(models.Model):
    _name = 'education.event'
    _description = 'Education Event'
    _rec_name = 'title'

    title = fields.Char(string="Title", required=True)
    teacher_student = fields.Selection([
        ('teacher', 'Teacher'),
        ('student', 'Student'),
    ], string="Teacher/Student",)
    start_date = fields.Datetime(string="Start Date", required=True)
    end_date = fields.Datetime(string="End Date", required=True)
    academic_year_id = fields.Many2one(
        "academic.year",
        string="Academic Year",
        index=True,
        help="Select Academic Year",
    )
    agenda = fields.Html(string="Agenda")

    event_type = fields.Selection([
        ('exam', 'Exams'),
        ('assignment', 'Assignments / Project Deadlines'),
        ('parent_teacher_meeting', 'Parent-Teacher Meetings'),
        ('school_holiday', 'School Holidays / Breaks'),
        ('competition', 'Competitions / Sports Events'),
        ('graduation', 'Graduation / Convocation'),
        ('cultural_event', 'Cultural Events / School Functions'),
        ('workshop', 'Workshops / Seminars'),
        ('teacher_meeting', 'Teacher Meetings / Staff Briefings'),
        ('submission_deadline', 'Submission Deadlines'),
        ('reminder', 'Reminders / Alerts'),
    ], string="Event Type", required=True)

    priority = fields.Selection([
        ('high', 'High Priority'),
        ('medium', 'Medium Priority'),
        ('low', 'Low Priority'),
        ('mandatory', '❗ Mandatory Attendance'),
        ('optional', 'Optional'),
    ], string="Priority / Importance", default='medium', required=True)

    state = fields.Selection([
        ('draft', 'Upcoming'),
        ('done', 'Completed'),
        ('cancel', 'Cancelled'),
        ('preparation', 'Preparation'),
        ('reschedule', 'Rescheduled'),
    ], default='draft', tracking=True)

    def action_done(self):
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    def action_reschedule(self):
        self.write({'state': 'reschedule'})

    def action_preparation(self):
        self.write({'state': 'preparation'})

    @api.model
    def search(self, args, offset=0, limit=None, order=None, count=False):
        # Get the current logged-in user
        user = self.env.user

        # If 'teacher_student' is set to 'teacher', allow only teachers to see the records
        if self.teacher_student == 'teacher':
            # Check if the current user has a faculty profile (Teacher)
            teacher_ids = self.env['op.faculty'].search([('user_id', '=', user.id)]).ids
            args.append(('teacher_student', '=', 'teacher'))
            args.append(('user_id', 'in', teacher_ids))

        # If 'teacher_student' is set to 'student', allow only students to see the records
        elif self.teacher_student == 'student':
            # Check if the current user has a student profile (Student)
            student_ids = self.env['op.student'].search([('user_id', '=', user.id)]).ids
            args.append(('teacher_student', '=', 'student'))
            args.append(('user_id', 'in', student_ids))

        return super(EducationEvent, self).search(args, offset, limit, order, count)

class NoticeBoardInherit(models.Model):
    _inherit = 'op.notice.board'
    _order = 'date asc'   # 👈 sorts records ascending by date

    class_ids = fields.Many2many(
        'op.class',
        'notice_board_class_rel',
        'notice_id',
        'class_id',
        string='Classes',
        track_visibility='onchange'
    )

    @api.onchange('class_ids', 'general')
    def onchange_class_ids(self):
        users = self.env['res.users']

        if self.general:
            students = self.env['op.student'].search([])
            users = students.mapped('user_id').filtered(lambda u: u.exists())

        elif self.class_ids:
            students = self.env['op.student'].search([
                ('class_id', 'in', self.class_ids.ids)
            ])
            users = students.mapped('user_id').filtered(lambda u: u.exists())

        self.user_ids = [(6, 0, users.ids)]

    def send_notification_emails(self):
        email_to = []

        if self.general:
            email_to = self.env['res.users'].search([
                ('email', '!=', False)
            ]).mapped('email')

        elif self.class_ids:
            students = self.env['op.student'].search([
                ('class_id', 'in', self.class_ids.ids)
            ])
            email_to = students.mapped('user_id.email')

        else:
            raise UserError(_('Please select at least one class or enable General option.'))

        if not email_to:
            raise UserError(_('No recipients found with valid email addresses.'))

        template = self.env.ref('ems.email_template_op_notice_board')

        template.send_mail(
            self.id,
            email_values={'email_to': ','.join(email_to)},
            force_send=True
        )

