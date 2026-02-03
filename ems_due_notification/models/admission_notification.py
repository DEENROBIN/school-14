from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class Admission(models.Model):
    _inherit = 'op.admission'
 # admission inherit
    def enroll_student(self):
        # Call Original Function
        result = super(Admission, self).enroll_student()

        # Send Mail After Enrollment
        template = self.env.ref('ems_due_notification.admission_confirmation_mail')

        for record in self:
            if record.state == 'done':   # ensure student was actually admitted
                template.send_mail(record.id, force_send=True)

        return result
