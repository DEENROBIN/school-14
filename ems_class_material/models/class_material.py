from odoo import models, fields, api
from odoo.exceptions import UserError


class WsmAssignment(models.Model):
    _name = 'class.material'
    _description = 'Class Material'
    _order = 'id desc'
    _rec_name = 'subject_id'

    class_id = fields.Many2one('op.class', string='Class', required=True)
    subject_id = fields.Many2one('op.subject', string='Subject', required=True)
    teacher_id = fields.Many2one('op.faculty', string='Instructor', required=True)

    material_lines = fields.One2many('material.line', 'class_material_id', string='Materials')

    def action_open_material_wizard(self):
        return {
            'name': 'Add Material',
            'type': 'ir.actions.act_window',
            'res_model': 'material.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_material_id': self.id},
        }


class MaterialLine(models.Model):
    _name = 'material.line'
    _description = 'Material Line'

    topic = fields.Char(string='Topic', required=True)
    attachment = fields.Binary(string='Attachment')
    file_url = fields.Char(string='URL Link')  # ✅ NEW FIELD
    class_material_id = fields.Many2one('class.material', string='Class Material')
    file_name = fields.Char(string='File', compute='_compute_file_name')

    @api.depends('attachment')
    def _compute_file_name(self):
        for record in self:
            attachment = self.env['ir.attachment'].search([
                ('res_model', '=', 'material.line'),
                ('res_id', '=', record.id)
            ], limit=1)
            record.file_name = attachment.name if attachment else 'No File'

    def view_attachment(self):
        """Open the attachment in a browser."""
        attachment = self.env['ir.attachment'].search([
            ('res_model', '=', 'material.line'),
            ('res_id', '=', self.id)
        ], limit=1)
        if attachment:
            return {
                'type': 'ir.actions.act_url',
                'url': '/web/content/%s?download=true' % attachment.id,
                'target': 'new',
            }
        else:
            raise UserError("No file found for this material.")

    def open_file_url(self):
        if not self.file_url:
            raise UserError("No URL link found.")
        return {
            'type': 'ir.actions.act_url',
            'url': self.file_url,
            'target': 'new',
        }

class MaterialWizard(models.TransientModel):
    _name = 'material.wizard'
    _description = 'Material Wizard'

    topic = fields.Char(string='Topic', required=True)
    attachment = fields.Binary(string='Attachment')
    filename = fields.Char(string="File Name")  # ✅ Captures the real uploaded name
    file_url = fields.Char(string='URL Link')  # ✅ NEW FIELD
    material_id = fields.Many2one('class.material', string='Class Material')

    def action_save_material(self):
        material_line = self.env['material.line'].create({
            'topic': self.topic,
            'attachment': self.attachment,
            'file_url': self.file_url,    # ✅ SAVE URL
            'class_material_id': self.material_id.id,
        })

        if self.attachment:
            self.env['ir.attachment'].create({
                'name': self.filename or (self.topic + '.file'),
                'type': 'binary',
                'datas': self.attachment,
                'res_model': 'material.line',
                'res_id': material_line.id,
            })

        return {'type': 'ir.actions.act_window_close'}
