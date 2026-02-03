# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

# ------------------------------------
# Custom Exam Result Class
# ------------------------------------

class CustomExamResult(models.Model):
    _inherit = 'exam.result'

    class_name = fields.Char(string='Class')

class ExamSubject(models.Model):
    _inherit = "exam.subject"

    term_eighty = fields.Float("Term Calculator")