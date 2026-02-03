from odoo import models, fields, api


class OpAttendanceSheetPercentage(models.Model):
    _inherit = ["op.attendance.sheet"]
    _description = "Attendance Sheet with Daily Percentage"

    batch_name = fields.Char(
        string='Batch Name',
        related='batch_id.name',
        store=True,
        readonly=True
    )

    faculty_full_name = fields.Char(
        string='Facutly Name',
        compute='firstname_surname_merge',
        store=True
    )

    faculty_first_name = fields.Char(
        string='Facutly First Name',
        related='session_id.faculty_id.first_name',
        store=True,
        readonly=True
    )
    faculty_last_name = fields.Char(
        string='Facutly Last Name',
        related='session_id.faculty_id.last_name',
        store=True,
        readonly=True
    )

    percentage = fields.Float(
        'Attendance Percentage (%)',
        compute='_compute_percentage',
        digits=(14, 1),  # Optional precision decimals,
        store=True,
        group_operator='avg'
    )

    # percentage_avg = fields.Float(
    #     'Attendance Percentage Avg. (%)',
    #     compute='_compute_percentage_avg',
    #     digits=(14, 1),
    # )

    # percentage_avg = fields.Float(
    #     'Attendance Percentage Avg. (%)',
    #     compute='_get_attendance_percentage_average',
    #     digits=(14, 1),
    # )

    @api.depends('percentage', 'total_absent')
    def _compute_percentage(self):
        for tp in self:
            if tp.total_present:
                totalStud = tp.total_present + tp.total_absent
                tp.percentage = (tp.total_present * 100) / totalStud
            else:
                tp.percentage = 0

    # @api.depends('percentage')
    # def _compute_percentage_avg(self):
    #     for tpv in self:
    #         if tpv.percentage:
    #             totalpercentageval = totalpercentageval + tpv.percentage
    #             tpv.percentage_avg = (totalpercentageval * 100) / len(tpv.percentage)
    #         else:
    #             tpv.percentage_avg = 0

    @api.depends("faculty_first_name", "faculty_last_name")
    def firstname_surname_merge(self):
        # frstName = self.faculty_first_name.first_name or ''
        # lstName = self.faculty_last_name.last_name or ''
        for nm in self:
            frstName = nm.faculty_first_name
            lstName = nm.faculty_last_name
            # fullname = frstName + lstName
            nm.faculty_full_name = str(frstName) + " " + str(lstName)

    # @api.model
    # def _get_attendance_percentage_average(self):
    #     grouped_result = self.read_group(
    #         [('percentage', "!=", False)],  # Domain
    #         ['percentage'],  # Fields to access
    #         ['faculty_full_name']  # group_by
    #     )
    #
    #     return grouped_result
