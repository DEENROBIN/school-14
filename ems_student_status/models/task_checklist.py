# models/task_checklist.py
# -*- coding: utf-8 -*-
from odoo import models, fields

class ProjectTaskChecklist(models.Model):
    _name = 'project.task.checklist'
    _description = 'Task Checklist Item'
    _order = 'sequence, id'

    name = fields.Char(required=True)
    is_done = fields.Boolean(string="Done")
    sequence = fields.Integer(default=10)
    task_id = fields.Many2one('project.task', required=True, ondelete='cascade')
