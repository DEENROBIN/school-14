# See LICENSE file for full copyright and licensing details.

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class TimeTable(models.Model):
    """Defining model for time table."""

    _description = 'Time Table'
    _name = 'time.table'

    # @api.depends('timetable_ids')
    # def _compute_user(self):
    #     '''Method to compute user.'''
    #     for rec in self:
    #         rec.user_ids = [teacher.teacher_id.user_id.id
    #                         for teacher in rec.timetable_ids
    #                         ]
    # exam_timetable_line_ids = fields.One2many(
    #     "time.table.line", "table_id", "TimeTable Lines", help="Timetable"
    # )
    name = fields.Char('Description', help='Enter description of timetable')
    standard_id = fields.Many2one('op.class', 'Academic Class',
                                  required=True,
                                  help="Select Standard")
    year_id = fields.Many2one('academic.year', 'Year', required=True,
                              help="Select academic year")
    timetable_ids = fields.One2many('time.table.line', 'table_id', 'TimeTable',
                                    help='Enter the timetable pattern')

    timetable_type = fields.Selection([("exam", "Exam")],
                                      string="Time Table Type",
                                      required=True,
                                      ondelete={"exam": "set default"},
                                      inivisible=False,
                                      readonly=True,
                                      help="Select timetable type",
                                      )
    user_ids = fields.Many2many('res.users', string="Users",
                                compute="_compute_user", store=True,
                                help='Teachers following this timetable')
    class_room_id = fields.Many2one('op.classroom', 'Room Number',
                                    help='''Class room in which time table
                                    would be followed''')

    @api.constrains('timetable_ids')
    def _check_lecture(self):
        '''Method to check same lecture is not assigned on same day.'''
        if self.timetable_type == 'regular':
            domain = [('table_id', 'in', self.ids)]
            line_ids = self.env['time.table.line'].search(domain)
            for rec in line_ids:
                records = [rec_check.id for rec_check in line_ids
                           if (rec.week_day == rec_check.week_day and
                               rec.start_time == rec_check.start_time and
                               rec.end_time == rec_check.end_time and
                               rec.teacher_id.id == rec.teacher_id.id)]
                if len(records) > 1:
                    raise ValidationError(_('''
    You cannot set lecture at same time %s  at same day %s for teacher %s..!
    ''') % (rec.start_time, rec.week_day, rec.teacher_id.name))
                # Checks if time is greater than 24 hours than raise error
                if rec.start_time > 24 or rec.end_time > 24:
                    raise ValidationError(_('''
                        Start and End Time should be less than 24 hours!'''))


class TimeTableLine(models.Model):
    """Defining model for time table."""

    _description = 'Time Table Line'
    _name = 'time.table.line'
    _rec_name = 'table_id'

    @api.constrains('teacher_id', 'subject_id')
    def check_teacher(self):
        for rec in self:
            '''Check if lecture is not related to teacher than raise error.'''
            if (rec.teacher_id.id not in rec.subject_id.teacher_ids.ids and
                    rec.table_id.timetable_type == 'regular'):
                raise ValidationError(_('''
                    The subject %s is not assigned to teacher %s.'''
                                        ) % (rec.subject_id.name, rec.teacher_id.name))

    # exm_date = fields.Date("Exam Date", help="Enter exam date")
    # day_of_week = fields.Char("Week Day", help="Enter week day")
    # class_room_id = fields.Many2one(
    #     "op.classroom", "Classroom", help="Enter class room"
    # )

    teacher_id = fields.Many2one('op.faculty', 'Faculty Name',
                                 help="Select Teacher")
    subject_id = fields.Many2one('op.subject', 'Subject Name',
                                 help="Select Subject")
    table_id = fields.Many2one('time.table', 'TimeTable')
    start_time = fields.Float('Start Time', required=True,
                              help="Time according to timeformat of 24 hours")
    end_time = fields.Float('End Time', required=True,
                            help="Time according to timeformat of 24 hours")
    week_day = fields.Selection([('monday', 'Monday'),
                                 ('tuesday', 'Tuesday'),
                                 ('wednesday', 'Wednesday'),
                                 ('thursday', 'Thursday'),
                                 ('friday', 'Friday'),
                                 ('saturday', 'Saturday'),
                                 ('sunday', 'Sunday')], "Week day",
                                help='Select weekday for timetable')
    class_room_id = fields.Many2one('op.classroom', 'Room Number',
                                    help='''Class room in which time
                                    table would be followed''')

    @api.constrains('teacher_id', 'class_room_id')
    def check_teacher_room(self):
        """Check available room for teacher."""
        for line in self:
            timetable_rec = self.env['time.table'].search([
                ('id', '!=', line.table_id.id)])
            for data in timetable_rec:
                for record in data.timetable_ids:
                    if (data.timetable_type == 'regular' and
                            line.table_id.timetable_type == 'regular' and
                            line.teacher_id == record.teacher_id and
                            line.week_day == record.week_day and
                            line.start_time == record.start_time):
                        raise ValidationError(_(
                            'There is a lecture of Lecturer at same time!'))
                    if (data.timetable_type == 'regular' and
                            line.table_id.timetable_type == 'regular' and
                            line.class_room_id == record.class_room_id and
                            line.start_time == record.start_time):
                        raise ValidationError(_("The room is occupied."))




class SubjectSubject(models.Model):
    _inherit = "op.subject"

    @api.model
    def _search(self, args, offset=0, limit=None, order=None, count=False,
                access_rights_uid=None):
        '''Override method to get subject related to teacher.'''
        teacher_id = self._context.get('teacher_id')
        if teacher_id:
            for teacher_data in self.env['op.faculty'].browse(teacher_id):
                args.append(('teacher_ids', 'in', [teacher_data.id]))
        return super(SubjectSubject, self)._search(
            args=args, offset=offset, limit=limit, order=order, count=count,
            access_rights_uid=access_rights_uid)




# See LICENSE file for full copyright and licensing details.

from odoo import api, models

#
# class ReportTimetableInfo(models.AbstractModel):
#     _name = 'report.timetable.timetable'
#     _description = "Timetable details"
#
#     def _get_timetable(self, timetable_id):
#         """Method to combain values for timetable"""
#         timetable_detail = []
#         self._cr.execute('''select t.start_time,t.end_time,s.name,week_day,
#                         st.employee_id, hr.name as
#                         teacher from time_table_line t,
#                         subject_subject s, resource_resource r, school_teacher
#                         st, hr_employee
#                         hr where t.subject_id= s.id and t.teacher_id=st.id and
#                         st.employee_id= hr.id
#                         and  t.table_id = %s
#                         group by start_time,end_time,s.name,week_day,
#                         st.employee_id,hr.name
#                         order by start_time''', tuple([timetable_id.id]))
#         res = self._cr.dictfetchall()
#         self._cr.execute('''select start_time,end_time from time_table_line
#                         where table_id=%s group by start_time,end_time
#                         order by start_time''', tuple([timetable_id.id]))
#         time_data = self._cr.dictfetchall()
#         for time_detail in time_data:
#             for data in res:
#                 if ((time_detail.get('start_time') == data.get('start_time'))
#                     and (time_detail.get('end_time') == data.get('end_time'))):
#                     if (data.get('name') == 'Recess'):
#                         time_detail[data['week_day']] = data.get('name')
#                     else:
#                         td = data.get('name') + '\n(' + data.get(
#                                                             'teacher') + ')'
#                         time_detail[data['week_day']] = td
#             timetable_detail.append(time_detail)
#         return timetable_detail
#
#     @api.model
#     def _get_report_values(self, docids, data=None):
#         """Inherited method to get report data"""
#         timetable_report = self.env['ir.actions.report']._get_report_from_name(
#             'timetable.timetable')
#         docs = self.env['time.table'].browse(docids)
#         return {
#             'doc_ids': docids,
#             'docs': docs,
#             'doc_model': timetable_report.model,
#             'data': data,
#             'get_timetable': self._get_timetable
#         }
