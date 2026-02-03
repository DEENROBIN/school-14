from odoo import models, fields, api
from datetime import timedelta, date
import logging
_logger = logging.getLogger(__name__)


class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'

    is_recurring = fields.Boolean(string="Recurring", default=False)

    @api.model
    def _cron_create_recurring_lines(self):
        # Skip on Fridays
        if date.today().weekday() == 4:
            _logger.info("Skipping recurring lines for Friday.")
            return

        today = date.today()
        recurring_lines = self.search([('is_recurring', '=', True)])

        for line in recurring_lines:
            # Check if a duplicate for tomorrow already exists
            tomorrow = today + timedelta(days=1)
            existing = self.search([
                ('project_id', '=', line.project_id.id),
                ('task_id', '=', line.task_id.id),
                ('date', '=', tomorrow),
                ('employee_id', '=', line.employee_id.id),
            ], limit=1)
            if existing:
                continue

            # Create a copy WITHOUT recurring flag
            new_line = line.copy({
                'date': tomorrow,
                'is_recurring': False,  # ensure it doesn’t chain duplicate
            })
            _logger.info("Created non-recurring copy for %s", new_line.date)



