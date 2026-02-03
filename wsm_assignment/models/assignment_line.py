# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.tools import html2plaintext
from odoo.exceptions import UserError
from werkzeug.urls import url_quote
import mimetypes



class WsmAssignmentLine(models.Model):
    _name = 'wsm.assignment.line'
    _description = 'Per-Student Assignment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'end_date asc, id desc'

    wsm_assignment_id = fields.Many2one('wsm.assignment', required=True, ondelete='cascade')
    student_id = fields.Many2one('op.student', required=True, index=True)

    # store the main fields for easy portal rendering / filtering
    name = fields.Char(required=True)  # copy of parent name
    type_id = fields.Many2one('op.assignment.type', string='Type')
    subject_id = fields.Many2one('op.subject', string='Subject')
    teacher_id = fields.Many2one('op.faculty', string='Teacher')

    start_date = fields.Datetime()
    end_date = fields.Datetime()

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submit', 'Submitted'),
        ('evaluate', 'Evaluated'),
    ], default='draft', tracking=True)

    # submission
    submission_text = fields.Text(string='Submission Notes')
    submitted_at = fields.Datetime()
    description_clean = fields.Text(
        compute="_compute_description_clean",
        string="Clean Description"
    )
    obtained_marks = fields.Float(string="Obtained Marks", tracking=True)
    remarks = fields.Text(string="Remarks")

    def _compute_description_clean(self):
        for rec in self:
            raw = rec.submission_text or (rec.wsm_assignment_id and rec.wsm_assignment_id.description) or '-'
            rec.description_clean = html2plaintext(raw).strip()

    submitted_at = fields.Datetime()
    attachment_ids = fields.One2many(
        'ir.attachment', 'res_id',
        domain="[('res_model','=','wsm.assignment.line')]",
        string='Submitted Files'
    )
    attachment_count = fields.Integer(
        compute="_compute_attachment_count", string="Files"
    )

    def _compute_attachment_count(self):
        for rec in self:
            rec.attachment_count = self.env['ir.attachment'].sudo().search_count([
                ('res_model', '=', 'wsm.assignment.line'),
                ('res_id', '=', rec.id)
            ])

        # NEW: friendly status for grid

    submission_status = fields.Char(compute="_compute_submission_status", string="Submission")

    @api.depends('state')
    def _compute_submission_status(self):
        mapping = {'draft': 'Not submitted yet', 'submit': 'Submitted', 'evaluate': 'Evaluated'}
        for rec in self:
            rec.submission_status = mapping.get(rec.state, '—')

    def _compute_attachment_count(self):
        for rec in self:
            rec.attachment_count = self.env['ir.attachment'].sudo().search_count([
                ('res_model', '=', 'wsm.assignment.line'),
                ('res_id', '=', rec.id)
            ])

    def _first_attachment(self):
        self.ensure_one()
        return self.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'wsm.assignment.line'),
            ('res_id', '=', self.id),
        ], order='id desc', limit=1)

    # def action_open_line_attachments(self):
    #     """Open ALL attachments for this line (best for multiple images/files)."""
    #     self.ensure_one()
    #     action = self.env.ref('base.action_attachment').sudo().read()[0]
    #     action['domain'] = [
    #         ('res_model', '=', 'wsm.assignment.line'),
    #         ('res_id', '=', self.id),
    #     ]
    #     action['context'] = {
    #         'default_res_model': 'wsm.assignment.line',
    #         'default_res_id': self.id,
    #     }
    #     # open as modal on top of the assignment form
    #     action['target'] = 'new'
    #     return action


    def action_view_first_attachment(self):
        """Open the newest/first attachment inline in a new tab."""
        self.ensure_one()
        att = self._first_attachment()
        if not att:
            raise UserError("No attachments to view.")
        return {
            'type': 'ir.actions.act_url',
            'url': f"/attachment/view/{att.id}",  # custom inline route
            'target': 'new',
        }

    def action_download_first_attachment(self):
        """Download the newest/first attachment."""
        self.ensure_one()
        att = self._first_attachment()
        if not att:
            raise UserError("No attachments to download.")
        return {
            'type': 'ir.actions.act_url',
            'url': f"/web/content/{att.id}?download=1",
            'target': 'self',
        }

    def action_open_line_attachments(self):
        self.ensure_one()
        tree_id = self.env.ref('wsm_assignment.view_ir_attachment_tree_for_line').id
        kanban_id = self.env.ref('wsm_assignment.view_ir_attachment_kanban_for_line').id
        form_id = self.env.ref('base.view_attachment_form').id

        return {
            'name': 'Submitted Files',
            'type': 'ir.actions.act_window',
            'res_model': 'ir.attachment',
            'view_mode': 'kanban,tree,form',
            'views': [(kanban_id, 'kanban'), (tree_id, 'tree'), (form_id, 'form')],
            'domain': [('res_model', '=', 'wsm.assignment.line'), ('res_id', '=', self.id)],
            'context': {
                'default_res_model': 'wsm.assignment.line',
                'default_res_id': self.id,
            },
            'target': 'current',
        }

    attachment = fields.Binary(string='File Attachment')



# class WsmAssignmentLine(models.Model):
#     _name = 'wsm.assignment.line'
#     _description = 'WSM Student Assignment'
#
#     wsm_assignment_id = fields.Many2one('wsm.assignment', string='Assignment', ondelete='cascade', required=True)
#
#     student_id = fields.Many2one('op.student', string='Student', required=True)
#     assignment_id = fields.Many2one('op.assignment', string='Assignment Template')
#     scale_line_id = fields.Many2one('op.scale.line', string='Scale Line')
#
#     marks_obtained = fields.Float()
#     percent_obtained = fields.Float(compute='_compute_percent', store=True)
#     point_obtained = fields.Float()
#
#     description = fields.Text()
#     exempted = fields.Boolean()
#
#     state = fields.Selection([
#         ('draft', 'Draft'),
#         ('submit', 'Submitted'),
#         ('evaluate', 'Evaluated'),
#     ], default='draft')
#
#     start_date = fields.Datetime()
#     end_date = fields.Datetime()
#     total_marks = fields.Float()
#
#     create_date = fields.Datetime(readonly=True)
#
#     @api.depends('marks_obtained', 'total_marks')
#     def _compute_percent(self):
#         for rec in self:
#             if rec.total_marks:
#                 rec.percent_obtained = (rec.marks_obtained or 0.0) * 100.0 / rec.total_marks
#             else:
#                 rec.percent_obtained = 0.0


class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    def action_view_inline(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f"/attachment/view/{self.id}",
            'target': 'new',
        }

    def action_download_file(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f"/web/content/{self.id}?download=1",
            'target': 'self',
        }
