# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class CustomSubjectSubject(models.Model):
    _inherit = 'subject.subject'

    standard_ids = fields.Many2many('standard.standard', 'subject_standards_rel', 'standard_id', 'subject_id',
                                    string='Standards')
