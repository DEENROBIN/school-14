from odoo import models, fields, api

class OpStudent(models.Model):
    _inherit = 'op.student'

    subjects = fields.Many2many('op.subject', string='Subjects')
    invoices = fields.One2many('account.move', 'partner_id', string='Invoices', domain=[('move_type', '=', 'out_invoice')])
    class_name = fields.Char(string="Class", compute="_compute_class_name", store=True)

    @api.depends('class_id')  # Correct field dependency
    def _compute_class_name(self):
        for student in self:
            class_record = self.env['op.class'].search([('student_ids', 'in', student.id)], limit=1)
            student.class_name = class_record.standard_id.name if class_record else "N/A"


class StudentPortalNotification(models.Model):
    _name = "student.portal.notification"
    _description = "Student Portal Notifications"

    name = fields.Char(required=True)
    model_name = fields.Char()
    record_id = fields.Integer()
    type = fields.Selection([
        ('announcement', 'Announcement'),
        ('assignment', 'Assignment'),
        ('event', 'Event'),
        ('routine', 'Routine'),
        ('material', 'Material'),
        ('pre_evaluation', 'Pre Evaluation'),
    ], required=True)
    user_id = fields.Many2one('res.users', required=True)
    is_read = fields.Boolean(default=False)
    date_posted = fields.Datetime(default=fields.Datetime.now)

    def send_live_notification(self):
        channel = f"student.notification_{self.user_id.id}"
        self.env['bus.bus'].sendone(
            (self._cr.dbname, channel),
            {
                'title': self.name,
                'type': self.type,
                'record_id': self.record_id,
            }
        )

    @api.model
    def get_unread_notifications(self):
        user = self.env.user
        notifications = self.sudo().search([
            ('user_id', '=', user.id),
            ('is_read', '=', False)
        ], order='create_date desc', limit=5)

        return [{
            'id': n.id,
            'title': n.name,
            'type': n.type,
        } for n in notifications]


class NoticeBoardInherit(models.Model):
    _inherit = 'op.notice.board'

    @api.model
    def create(self, vals):
        rec = super().create(vals)

        for user in rec.user_ids:
            notif = self.env['student.portal.notification'].sudo().create({
                'name': f"New Announcement: {rec.subject}",
                'model_name': 'op.notice.board',
                'record_id': rec.id,
                'type': 'announcement',
                'user_id': user.id,
            })
            notif.send_live_notification()   # ✅ REQUIRED

        return rec


class AssignmentLineInherit(models.Model):
    _inherit = 'wsm.assignment.line'

    @api.model
    def create(self, vals):
        rec = super().create(vals)

        if rec.student_id and rec.student_id.user_id:
            # ✅ PREVENT DUPLICATE
            existing = self.env['student.portal.notification'].sudo().search([
                ('user_id', '=', rec.student_id.user_id.id),
                ('type', '=', 'assignment'),
                ('record_id', '=', rec.id),
            ], limit=1)

            if not existing:
                self.env['student.portal.notification'].sudo().create({
                    'name': f"New Assignment: {rec.name or rec.subject_id.name}",
                    'type': 'assignment',
                    'record_id': rec.id,
                    'user_id': rec.student_id.user_id.id,
                })

        return rec




class EducationEventInherit(models.Model):
    _inherit = 'education.event'

    @api.model
    def create(self, vals):
        rec = super().create(vals)

        if rec.teacher_student == 'student':
            students = self.env['op.student'].sudo().search([])
            for s in students:
                if s.user_id:
                    notif = self.env['student.portal.notification'].sudo().create({
                        'name': f"New Event: {rec.title}",
                        'model_name': 'education.event',
                        'record_id': rec.id,
                        'type': 'event',
                        'user_id': s.user_id.id,
                    })
                    notif.send_live_notification()

        return rec


class ClassRoutineInherit(models.Model):
    _inherit = 'class.routine'

    @api.model
    def create(self, vals):
        rec = super().create(vals)

        students = self.env['op.student'].sudo().search([
            ('class_id', '=', rec.class_id.id)
        ])

        for s in students:
            if s.user_id:
                notif = self.env['student.portal.notification'].sudo().create({
                    'name': f"New Routine Posted for {rec.class_id.name}",
                    'model_name': 'class.routine',
                    'record_id': rec.id,
                    'type': 'routine',
                    'user_id': s.user_id.id,
                })
                notif.send_live_notification()

        return rec

class ClassMaterialInherit(models.Model):
    _inherit = 'class.material'

    @api.model
    def create(self, vals):
        rec = super().create(vals)

        if rec.class_id:
            students = self.env['op.student'].sudo().search([
                ('class_id', '=', rec.class_id.id)
            ])

            material_name = rec.display_name or "New Material"

            for s in students:
                if s.user_id:
                    notif = self.env['student.portal.notification'].sudo().create({
                        'name': f"New Study Material Added: {material_name}",
                        'model_name': 'class.material',
                        'record_id': rec.id,
                        'type': 'material',
                        'user_id': s.user_id.id,
                    })
                    notif.send_live_notification()

        return rec

class SchoolPreEvaluationInherit(models.Model):
    _inherit = 'school.pre.evaluation'

    @api.model
    def create(self, vals):
        rec = super().create(vals)

        # Get all students of this class
        students = self.env['op.student'].sudo().search([
            ('class_id', '=', rec.class_id.id)
        ])

        for s in students:
            if s.user_id:
                notif = self.env['student.portal.notification'].sudo().create({
                    'name': f"New Pre Evaluation: {rec.title}",
                    'model_name': 'school.pre.evaluation',
                    'record_id': rec.id,
                    'type': 'pre_evaluation',
                    'user_id': s.user_id.id,
                })
                notif.send_live_notification()  # 🔴 Live push

        return rec
