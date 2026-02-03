# ems_task_manager/models/task.py
# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.tools import format_date
from odoo.tools.misc import html_escape
from datetime import timedelta
from odoo.exceptions import UserError


class ProjectTask(models.Model):
    _inherit = 'project.task'

    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        # show ALL stages (even if there are no tasks in them)
        # If you want to hide folded ones, add ('fold', '=', False) to the domain
        return stages.search([], order=order)

    x_assignee_ids = fields.Many2many(
        'res.users', 'x_task_user_rel', 'task_id', 'user_id',
        string='Additional Assignees')

    # # --- helpers -------------------------------------------------------------
    # notify assigne
    def _notify_assigned_users(self, users):
        """Subscribe assignees, post a rich HTML note (with greeting), and send personalized emails (no template)."""
        if not users:
            return

        partners = users.mapped("partner_id")
        self.message_subscribe(partner_ids=partners.ids)

        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url") or ""
        action = self.env.ref("project.action_view_task", raise_if_not_found=False)
        action_id = action.id if action else False

        # Names for the chatter greeting (all assignees)
        all_names = ", ".join(n for n in users.mapped("name") if n)

        for rec in self:
            due_txt = rec.date_deadline and format_date(self.env, rec.date_deadline) or "-"
            safe_name = html_escape(rec.name or "")

            # URLs
            task_url = f"{base_url}/web#id={rec.id}&model=project.task&view_type=form"
            if action_id:
                task_url += f"&action={action_id}"
            kanban_url = f"{base_url}/web#model=project.task&view_type=kanban"
            if action_id:
                kanban_url = f"{base_url}/web#action={action_id}&model=project.task&view_type=kanban"
            for u in users:
                if not u.email:
                    continue
                person_name = html_escape(u.name or "Assignee")
                self.env["mail.mail"].create({
                    "subject": f"[Task Assigned] {rec.name}",
                    "email_to": u.email,
                    "body_html": (
                        f"<p>Dear {person_name},</p>"
                        f"<p>You have been assigned new Task: <b>{safe_name}</b></p>"
                        f"<p>Deadline: <b>{due_txt}</b></p>"
                        f"<p>"
                        f"<a href='{task_url}' "
                        f"style='display:inline-block;padding:8px 12px;background:#7C7BAD;color:#fff;"
                        f"text-decoration:none;border-radius:4px;margin-right:6px;'>Open Task</a>"
                        f"<a href='{kanban_url}' "
                        f"style='display:inline-block;padding:8px 12px;background:#6c757d;color:#fff;"
                        f"text-decoration:none;border-radius:4px;'>Open Kanban</a>"
                        f"</p>"
                    ),
                }).send()

    @api.model
    def create(self, vals):
        task = super().create(vals)

        assigned = self.env['res.users']

        # Main user
        if vals.get('user_id'):
            assigned |= self.env['res.users'].browse(vals['user_id'])

        # Additional assignees
        if vals.get('x_assignee_ids'):
            ids = []
            for cmd in vals['x_assignee_ids']:
                if cmd[0] == 6:
                    ids += cmd[2]
                elif cmd[0] == 4:
                    ids.append(cmd[1])
            assigned |= self.env['res.users'].browse(ids)

        # Assigned Employees (IMPORTANT FIX)
        if vals.get('assigned_user_ids'):
            ids = []
            for cmd in vals['assigned_user_ids']:
                if cmd[0] == 6:
                    ids += cmd[2]
                elif cmd[0] == 4:
                    ids.append(cmd[1])
            assigned |= self.env['res.users'].browse(ids)

        if assigned:
            task._notify_assigned_users(assigned)

        return task


    def write(self, vals):
        # Store old assigned users before update
        old_assigned = {
            task.id: task.assigned_user_ids
            for task in self
        }

        res = super().write(vals)

        # Notify only newly assigned users
        if 'assigned_user_ids' in vals:
            for task in self:
                new_users = task.assigned_user_ids
                old_users = old_assigned.get(task.id, self.env['res.users'])
                added_users = new_users - old_users

                if added_users:
                    task._notify_assigned_users(added_users)

        return res

    checklist_ids = fields.One2many(
        'project.task.checklist', 'task_id', string='Checklist'
    )
    checklist_progress = fields.Float(
        string='Checklist %', compute='_compute_checklist_progress', store=True
    )
    assignee_log = fields.Html(string='Assignee Log / Notes', sanitize=False)

    @api.depends('checklist_ids.is_done', 'checklist_ids')
    def _compute_checklist_progress(self):
        for t in self:
            total = len(t.checklist_ids)
            done = sum(1 for l in t.checklist_ids if l.is_done)
            t.checklist_progress = (100.0 * done / total) if total else 0.0

    assigned_user_ids = fields.Many2many(
        'res.users',
        'task_assigned_user_rel',  # UNIQUE relation table name
        'task_id', 'user_id',
        string="Assigned Employees"
    )


class ProjectTaskChecklist(models.Model):
    _name = 'project.task.checklist'
    _description = 'Task Checklist Line'
    _order = 'sequence, id'

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    is_done = fields.Boolean(string='Done')
    task_id = fields.Many2one('project.task', required=True, ondelete='cascade')
