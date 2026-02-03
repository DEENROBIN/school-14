# -*- coding: utf-8 -*-
from odoo import api, fields, models


# ------------------------------------------------
# Custom Crm & admission inherited Class
# ------------------------------------------------
class CustomCrmLead(models.Model):
    _inherit = 'crm.lead'

    admission_count = fields.Integer(
        'Admission', compute='_compute_admission',
        help='Number of admission created by user')

    register_id = fields.Many2one(
        'op.admission.register', string='Admission Register',

    )

    class_id = fields.Many2one(
        'op.class', string='Class',

    )

    def _compute_admission(self):
        self.admission_count = 0
        for admission in self:
            admission.admission_count = self.env['op.admission'].search_count(
                [('strm_id', '=', admission.id)])

    def action_new_op_admission(self):
        self.ensure_one()  # Ensure we are working with a single lead
        action = self.env["ir.actions.actions"]._for_xml_id("custom_crm_ems.action_op_admission_form")

        partner_name = self.partner_id.name if self.partner_id else ''
        return {
            **action,
            'context': {
                'default_strm_id': self.id,
                'default_first_name': self.partner_id.name or '',
                'default_email': self.email_from or '',
                'default_mobile': self.phone or '',
                'default_register_id': self.register_id.id if self.register_id else False,
                'default_class_id': self.class_id.id if self.class_id else False,
            }

        }

    # def action_new_op_admission(self):
    #     action = self.env["ir.actions.actions"]._for_xml_id("custom_crm_ems.action_op_admission_form")
    #     return action


class OpAdmission(models.Model):
    _inherit = 'op.admission'

    strm_id = fields.Many2one(
        'crm.lead', string='STRM No',
        readonly=False)
