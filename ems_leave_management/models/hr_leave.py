# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError

# Leave management

class HrLeave(models.Model):
    _inherit = 'hr.leave'

    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_leave_ir_attachment_rel',  # m2m table name
        'leave_id',
        'attachment_id',
        string='Supporting Documents',
        help='Attach PDF or PNG documents related to this leave request.'
    )

    @api.constrains('attachment_ids')
    def _check_attachments_mimetype(self):
        allowed = {'application/pdf', 'image/png'}
        for rec in self:
            wrong = rec.attachment_ids.filtered(lambda a: a.mimetype and a.mimetype not in allowed)
            if wrong:
                raise ValidationError(_("Only PDF or PNG files are allowed."))

    refuse_reason = fields.Text(string="Rejection Remarks", help="Reason provided when this leave was rejected.")

    def action_refuse(self):
        """Extend: save reason from context (if provided) then perform normal refuse."""
        reason = self.env.context.get('refuse_reason') or self.env.context.get('reject_reason')
        res = super(HrLeave, self).action_refuse()
        if reason:
            for rec in self:
                rec.refuse_reason = reason
        return res

    def action_open_refuse_wizard(self):
        """Open the rejection wizard instead of direct refusal."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reject Leave'),
            'res_model': 'hr.leave.refuse.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_leave_id': self.id,
            },
        }

# hr leave wizard
class HrLeaveRefuseWizard(models.TransientModel):
    _name = 'hr.leave.refuse.wizard'
    _description = 'Leave Refusal Wizard'

    leave_id = fields.Many2one('hr.leave', string='Leave', required=True, ondelete='cascade')

    reason = fields.Text(
        string='Rejection Remarks',
        required=True,
        help="Explain why this request is being rejected."
    )

    def action_confirm_refuse(self):
        self.ensure_one()
        if not self.reason:
            raise UserError(_("Please provide the rejection remarks."))
        # pass the reason via context, then call the original action
        self.leave_id.with_context(refuse_reason=self.reason).action_refuse()
        return {'type': 'ir.actions.act_window_close'}

