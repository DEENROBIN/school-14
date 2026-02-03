from odoo import models, fields, api


class Qualification(models.Model):
    _name = 'educational.qualification'
    _description = 'Educational Qualification'

    QUALIFICATION_CHOICES = [
        ('ssc', 'SSC/Dakhil or Equivalents'),
        ('hsc', 'HSC/Alim or Equivalents'),
        ('bsc', 'BSc.BBA/B.Com/BBS or Equivalents')
    ]
    name = fields.Selection(QUALIFICATION_CHOICES, 'Qualification Name')
    group = fields.Char(string='Group', size='50')
    result = fields.Float(string='Result', digits=(2, 2))
    passing_year = fields.Integer(string='Year', size=4)
    board = fields.Char(string='Board', size=256)
