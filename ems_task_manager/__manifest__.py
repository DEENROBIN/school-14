# ems_task_manager/__manifest__.py
{
    "name": "EMS Task Manager",
    "version": "14.0.1.0",
    "depends": ["base", "mail", "hr", "hr_timesheet"],
    'author': "Deen Islam Robin",  # hr_timesheet optional but included
    "data": [
        "security/ir.model.access.csv",
        "views/email_template.xml",
        "views/project_task_views.xml",
    ],

    "application": True,
}
