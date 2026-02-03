from odoo import models, api

class WSMAssignment(models.Model):
    _inherit = 'wsm.assignment'

    @api.model
    def create(self, vals):
        assignment = super().create(vals)

        helper = self.env['ems.notification.helper']
        students = self.env['op.student'].search([
            ('class_id', '=', assignment.class_id.id)
        ])

        for student in students:
            helper.notify_user(
                student.user_id,
                "New Assignment",
                assignment.name,
                {
                    "type": "assignment",
                    "assignment_id": assignment.id
                }
            )
        return assignment
