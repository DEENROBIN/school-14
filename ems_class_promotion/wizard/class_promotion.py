from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _


class StandardWisePromotion(models.TransientModel):
    _name = 'promotion.class.wise'
    _description = 'Standard Wise Student Promotion'

    academic_year_id = fields.Many2one('academic.year', 'Academic Year', required=True)
    current_class = fields.Many2one('op.class', 'Current Class', required=True)
    promotion_class = fields.Many2one('op.class', 'Promotion Class', required=True)
    message = fields.Text('Message', readonly=True)

    def confirm_action(self):
        """Perform the action on confirmation."""
        context = self.env.context
        if 'promotion_start_action' in context:
            # Call the method passed in context
            self.env[context['active_model']].browse(context['active_id']).execute_promotion()

    def promotion_start(self):
        student_obj = self.env['op.student']

        current_class = self.current_class
        promotion_class = self.promotion_class

        students = student_obj.search([('class_id', '=', current_class.id)])
        if not students:
            raise ValidationError('No students found for the current class!')
        if promotion_class.id == current_class.id:
            raise ValidationError('Promotion class must be different from the current class!')

        for stud in students:
            stud.class_id = promotion_class.id

        return self.env['sh.message.wizard'].show_message(
            title='Success',
            message='Promotion has been done successfully!'
        )