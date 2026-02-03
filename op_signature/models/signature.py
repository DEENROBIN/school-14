from odoo import models, fields, api


class Signature(models.Model):
    _name = 'signature.signature'
    _description = 'Signature'

    SIGNATURE_HOLDER_CHOICES = [
        ('vice_principal', 'Vice Principal\'s Signature'),
        ('founder_principal', 'Founder Principal\'s Signature'),
        ('principal', 'Principal\'s Signature'),
    ]
    # signature_holder = fields.Many2one("signature.holder", string="Signature Holder")
    signature_holder = fields.Selection(SIGNATURE_HOLDER_CHOICES, 'Signature Holder')
    name = fields.Char(string="Name")
    signature = fields.Binary(string="Upload Signature")

    def get_signature(self, id_no):
        signature = (self.env["signature.signature"].search([("id", "=", id_no)])).signature
        return signature
