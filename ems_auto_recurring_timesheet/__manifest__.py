# -*- coding: utf-8 -*-

{
    "name": "Ems Auto Recurrent Timesheet",
    # ------------------------------
    "version": "14.0",
    # ------------------------------
    "author": "Deen Islam Robin",
    # ------------------------------
    "depends": ["base", "analytic","hr_timesheet"],
    # ------------------------------
    "data": [
        'views/timesheet_tree_inherit.xml',
        'data/ir_cron.xml',
    ],
}
