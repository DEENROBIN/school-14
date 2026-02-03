from odoo import models, api

class OpNoticeBoard(models.Model):
    _inherit = 'op.notice.board'

    @api.model
    def create(self, vals):
        notice = super().create(vals)

        helper = self.env['ems.notification.helper']

        if notice.general:
            students = self.env['op.student'].search([])
        else:
            students = self.env['op.student'].search([
                ('class_id', '=', notice.class_id.id)
            ])

        for student in students:
            helper.notify_user(
                student.user_id,
                "New Notice",
                notice.subject or "New notice published",
                {
                    "type": "notice",
                    "notice_id": notice.id
                }
            )
        return notice
