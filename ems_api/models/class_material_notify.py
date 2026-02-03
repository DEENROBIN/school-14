from odoo import models, api

class ClassMaterial(models.Model):
    _inherit = 'class.material'

    @api.model
    def create(self, vals):
        material = super().create(vals)

        helper = self.env['ems.notification.helper']
        students = self.env['op.student'].search([
            ('class_id', '=', material.class_id.id)
        ])

        for student in students:
            helper.notify_user(
                student.user_id,
                "New Study Material",
                f"{material.subject_id.name} material uploaded",
                {
                    "type": "material",
                    "material_id": material.id
                }
            )
        return material
