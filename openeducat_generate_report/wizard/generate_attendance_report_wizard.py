from odoo import models, fields, api


class GenerateAttendanceReportWizard(models.TransientModel):
    _name = "op.generate.attendance.report.wizard"
    # _inherit = ["op.attendance.sheet"]
    # _inherit = ["op.attendance.register"]
    # _inherit = ["op.session", "op.attendance.sheet", "op.attendance.register", "op.batch"]
    # _inherit = ["op.session", "op.attendance.sheet", "op.attendance.register"]
    # _inherits = {
    #     # 'op.attendance.sheet': 'faculty_id',
    #     # 'op.attendance.sheet': 'percentage',
    #     'op.session': 'percentage',
    # }
    _description = "Transient model to generate attendance report"

    faculty_id = fields.Many2one('op.faculty', 'Faculty')
    course_id = fields.Many2one(
        'op.course', 'Course', required=False, track_visibility='onchange')
    batch_id = fields.Many2one(
        'op.batch', 'Batch', required=False, track_visibility='onchange')
    start_date = fields.Date('Start Date')
    end_date = fields.Date('End Date')

    # session_ids = fields.One2many('op.session', 'faculty_id', string='Sessions')
    # batch_id = fields.One2many('op.session', 'register_id', string='Batches')
    # attendancePercentages = fields.One2many('op.attendance.sheet', 'faculty_id', string='Attendance Percentages')

    # @api.depends('course_id')
    # def onchange_course(self):
    #     if not self.course_id:
    #         self.batch_id = False

    # @api.onchange('course_id')
    # def set_batch_name_course(self):
    #     print('Happening!')
    #     batchModel = self.env['op.batch'].search([])
    #     print(batchModel)
    #     # for rec in self:
    #     #     if rec.course_id:
    #     #         rec.batch_id = batchModel.name
    #
    #     # batchName = batchModel.search(
    #     #     [('course_id', '=', self.course_id)]
    #     # )
    #     # # self.batch_id = books_on_rent.mapped('book_id')
    #     # batchModel.batch_id = batchName.mapped('name')

    # @api.multi
    def print_report(self):
        # attendancesheet = self.env['op.attendance.sheet']
        # attendancesheet_id = attendancesheet.id
        # faculty_rec = self.env['op.attendance.sheet'].search[('faculty_id', '=', self.faculty_id)]
        # print('ffffff----------->', faculty_rec)
        # print("kkkk-------->", self.read()[0])
        # return self.env.ref('openeducat_generate_report.attendance_sheet_report').report_action(self)
        # faculty_rec = self.env['op.attendance.sheet'].browse('faculty_id')
        # faculty_rec = self.env['op.session'].browse('faculty_id')
        # print('kkkkkkkkk------------->', faculty_rec)

        # faculty_rec = self.env['op.attendance.sheet'].search[('faculty_id', '=', self.faculty_id)]
        # print('Attendance Rec',faculty_rec)
        attnd_rec = self.env['op.attendance.sheet'].search([
            # ('faculty_id', 'in', faculty_id),
            # ('faculty_id', 'in', self.faculty_id.ids),
            ('course_id', '=', self.course_id.id),
            # ('batch_id', '=', self.batch_id.id)
            # ('attendance_date', '>=', self.start_date),
            # ('attendance_date', '<=', self.end_date)
        ])

        # record.kpi_pos_total_value = sum(self.env['pos.order'].search([
        #     ('date_order', '>=', start),
        #     ('date_order', '<', end),
        #     ('state', 'not in', ['draft', 'cancel', 'invoiced']),
        #     ('company_id', '=', company.id)
        # ]).mapped('amount_total'))
        # related_leads = self.env['crm.lead'].search([
        #     ('event_lead_rule_id', 'in', rules.ids),
        #     ('registration_ids', 'in', related_registrations.ids)
        # ])
        print('All Attendance Record:', attnd_rec)
