from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class EventEvent(models.Model):
    _inherit = "event.event"

    academic_year_id = fields.Many2one(
        "academic.year",
        string="Academic Year",
        required=False,  # <-- optional
        index=True,
        help="Select Academic Year",
    )

    event_category = fields.Selection(
        [
            ("exam", "Exams"),
            ("assignment", "Assignments / Project Deadlines"),
            ("pt_meeting", "Parent-Teacher Meetings"),
            ("holiday", "School Holidays / Breaks"),
            ("competition", "Competitions / Sports Events"),
            ("graduation", "Graduation / Convocation"),
            ("cultural", "Cultural Events / School Functions"),
            ("workshop", "Workshops / Seminars"),
            ("staff_meeting", "Teacher Meetings / Staff Briefings"),
            ("submission", "Submission Deadlines"),
            ("reminder", "Reminders / Alerts"),
        ],
        string="Event Category",
        default=None,  # <-- None (or set to one of the keys, e.g. "reminder")
        help="Categorize the event for academic scheduling and reporting.",
    )

    priority_level = fields.Selection(
        [
            ("high", "High Priority"),
            ("medium", "Medium Priority"),
            ("low", "Low Priority"),
            ("mandatory", "Mandatory Attendance"),
            ("optional", "Optional"),
        ],
        string="Priority / Importance",
        default="optional",
        help="Visual priority indicator shown as a ribbon on the form.",
    )

    progress_state = fields.Selection(
        [
            ("upcoming", "Upcoming"),
            ("completed", "Completed"),
            ("in_preparation", "In Preparation"),
            ("cancelled", "Cancelled"),
            ("rescheduled", "Rescheduled"),
        ],
        string="Status / Progress",
        default="upcoming",
        help="Track event readiness or completion.",
    )

class EventRegistration(models.Model):
    _inherit = "event.registration"

    audience_role = fields.Selection(
        [
            ("student", "Students"),
            ("teacher", "Teachers"),
            ("parent", "Parents"),
            ("staff", "Admin / Staff"),
            ("management", "Principal / Management"),
            ("it_support", "IT / Support"),
        ],
        string="Audience / Role",
        default=None,
        help="Classify the registrant’s role for reporting and communication.",
    )


