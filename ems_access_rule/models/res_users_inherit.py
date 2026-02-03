from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
class ResUsers(models.Model):
    _inherit = "res.users"

    is_school_admin = fields.Boolean(
        string="EMS Admin",
        help="If checked, this user can see all students across all classes."
    )
