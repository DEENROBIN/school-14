from odoo.exceptions import ValidationError

from odoo import models, fields, api


class Board(models.Model):
    _name = 'edu.board'
    _description = 'Education Board'
    _rec_name = 'name'

    name = fields.Char('Name', size=200)
    technical_name = fields.Char('Technical Name', size=50)

    @api.constrains('name')
    def _check_duplicate(self):
        boards = self.search([])
        for b in boards:
            if self.name.lower() == b.name.lower() and self.id != b.id:
                raise ValidationError("Error: Your entered board already exists!!")


class Qualification(models.Model):
    _name = 'edu.qualification'
    _description = 'Educational Qualification'
    _rec_name = 'name'

    name = fields.Char('Name', size=200)
    technical_name = fields.Char('Technical Name', size=50)
    is_required_validation = fields.Boolean('Required For Check Validity', default=True)

    @api.constrains('name')
    def _check_duplicate(self):
        qualifications = self.search([])
        for q in qualifications:
            if self.name.lower() == q.name.lower() and self.id != q.id:
                raise ValidationError("Error: Your entered qualification already exists!!")


class Group(models.Model):
    _name = 'edu.group'
    _description = 'Educational Group'
    _rec_name = 'name'

    name = fields.Char('Name', size=200)

    @api.constrains('name')
    def _check_duplicate(self):
        groups = self.search([])
        for g in groups:
            if self.name.lower() == g.name.lower() and self.id != g.id:
                raise ValidationError("Error: Your entered group already exists!!")




