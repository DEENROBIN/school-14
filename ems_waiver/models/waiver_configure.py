from odoo import models, fields, api, _


class WaiverEms(models.Model):
    _name = 'waiver.ems'

    name = fields.Text('Name', help="Name of the waiver")
    type = fields.Selection([('percentage', 'Percentage'), ('amount', 'Amount')], string='Waiver Type', required=True,
                            default='percentage')
    percentage = fields.Float('Percentage', help="Percentage of Waiver")
    amount = fields.Float('Amount', help="Amount of Waiver")


class AdmissionWaiver(models.Model):
    _inherit = 'op.admission'

    is_eligible_for_waiver = fields.Boolean(string='Eligible for Waiver')
    waiver_ems_id = fields.Many2many('waiver.ems', string='Waiver EMS',
                                    domain="[('name', '!=', False)]",
                                    help="Select the Waiver EMS")


class WaiverFees(models.Model):
    _inherit = 'student.fees.structure.line'

    is_eligible_for_waiver = fields.Boolean(string='Eligible for Waiver')
    waiver_ems_id = fields.Many2many('waiver.ems', string='Waiver EMS',
                                    domain="[('name', '!=', False)]",
                                    help="Select the Waiver EMS")


class WaiverFees(models.Model):
    _inherit = 'op.student'

    waiver_ems_id = fields.Many2many('waiver.ems', string='Waiver EMS',
                                     help="Select the Waiver EMS")

