from datetime import datetime
import calendar
from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import email_split


class Faculty(models.Model):
    _name = 'standard.standard'
    _description = 'Standards'
    _order = "sequence"

    sequence = fields.Integer('Sequence', required=True,
                              help='Sequence of the record')
    name = fields.Char('Name', required=True,
                       help='Standard name')
    code = fields.Char('Code', required=True,
                       help='Code of standard')
    description = fields.Text('Description', help='Description')

    @api.model
    def next_standard(self, sequence):
        '''This method check sequence of standard'''
        stand_rec = self.search([('sequence', '>', sequence)], order='id',
                                limit=1)
        return stand_rec.id or False


class OpClass(models.Model):
    _name = 'op.class'
    _description = 'Class'
    _rec_name = "standard_id"

    roll_no = fields.Integer('Roll No', size=20)
    student_ids = fields.One2many('op.student', 'class_id', string='Students')
    student_list = fields.Char(compute='_compute_student_list', string='Student List')
    branch = fields.Char('Branch', required=True)
    teacher_user_id = fields.Many2one(
        'res.users',
        string='Teacher User',
        related='user_id.user_id',
        store=True,
        index=True,
        readonly=True,
    )

    @api.depends('student_ids')
    def _compute_student_list(self):
        for record in self:
            students = []
            for student in record.student_ids:
                students.append({'name': student.name, 'roll_no': student.roll_no})
            record.student_list = students

    @api.depends('standard_id', 'division_id', 'medium_id')
    def _compute_student(self):
        '''Compute student of done state'''
        student_obj = self.env['op.student']
        for rec in self:
            rec.student_ids = student_obj. \
                search([('standard_id', '=', rec.id),
                        ('division_id', '=', rec.division_id.id),
                        ('medium_id', '=', rec.medium_id.id),
                        ('state', '=', 'done')])

    @api.depends('subject_ids')
    def _compute_subject(self):
        '''Method to compute subjects.'''
        for rec in self:
            rec.total_no_subjects = len(rec.subject_ids)

    @api.depends('student_ids')
    def _compute_total_student(self):
        '''Method to compute total student.'''
        for rec in self:
            rec.total_students = len(rec.student_ids)

    @api.depends("capacity", "total_students")
    def _compute_remain_seats(self):
        '''Method to compute remaining seats.'''
        for rec in self:
            rec.remaining_seats = rec.capacity - rec.total_students

    # school_id = fields.Char('Daffodil International School')
    standard_id = fields.Many2one('standard.standard', 'Standard',
                                  help='Standard')
    division_id = fields.Many2one('op.batch', 'Division',
                                  )
    medium_id = fields.Many2one('op.department', 'Medium',
                                help='Medium of the standard')
    subject_ids = fields.Many2many('op.subject', 'subject_standards_rel',
                                   'subject_id', 'standard_id', 'Subject',
                                   help='Subjects of the standard')
    user_id = fields.Many2one('op.faculty', 'Class Teacher',
                              help='Teacher of the standard')

    color = fields.Integer('Color Index', help='Index of color')
    #     # cmp_id = fields.Many2one('res.company', 'Company Name',
    #     #                          related='school_id.company_id', store=True,
    #     #                          help='Company_id of the institute')
    syllabus_ids = fields.Many2one('subject.syllabus', 'Syllabus',
                                   help='Syllabus of the following standard')
    total_no_subjects = fields.Integer('Total No of Subject',
                                       compute="_compute_subject",
                                       help='Total subjects in the standard')
    name = fields.Char('Name', help='Standard name')
    capacity = fields.Integer("Total Seats", help='Standard capacity')
    total_students = fields.Integer("Total Students",
                                    compute="_compute_total_student",
                                    store=True,
                                    help='Total students of the standard')
    remaining_seats = fields.Integer("Available Seats",
                                     compute="_compute_remain_seats",
                                     store=True,
                                     help='Remaining seats of the standard')
    class_room_id = fields.Many2one('op.classroom', 'Room Number',
                                    help='Class room of the standard')

    @api.onchange('standard_id', 'division_id')
    def onchange_combine(self):
        '''Onchange to assign name respective of it's standard and division'''
        self.name = str(self.standard_id.name
                        ) + '-' + str(self.division_id.name)

    @api.constrains('standard_id', 'division_id')
    def check_standard_unique(self):
        """Method to check unique standard."""
        standard_search = self.env['op.class'].search([
            ('standard_id', '=', self.standard_id.id),
            ('division_id', '=', self.division_id.id),
            ('id', 'not in', self.ids)])
        if standard_search:
            raise ValidationError(_(
                '''Division and class should be unique!'''))

    def unlink(self):
        """Method to check unique standard."""
        for rec in self:
            if rec.student_ids or rec.subject_ids or rec.syllabus_ids:
                raise ValidationError(_('''You cannot delete this standard
                    because it has reference with student or subject or
                    syllabus!'''))
        return super(OpClass, self).unlink()

    @api.constrains('capacity')
    def check_seats(self):
        """Method to check seats."""
        if self.capacity <= 0:
            raise ValidationError(_('''Total seats should be greater than 0!
                '''))

    # def name_get(self):
    #     '''Method to display standard and division'''
    #     return [(rec.id, rec.standard_id.name + '[' + rec.division_id.name +
    #              ']') for rec in self]

    def name_get(self):
        '''Method to display standard and division'''
        return [(rec.id, rec.standard_id.name
                 ) for rec in self]



    @api.constrains('standard_id', 'division_id', 'medium_id', 'user_id')
    def _check_required_fields(self):
        """Method to check required fields."""
        for rec in self:
            if not rec.standard_id or not rec.division_id or not rec.medium_id or not rec.user_id:
                raise models.ValidationError(
                    "Required fields (Standard, Division, Medium, User) must have valid values.")


class SubjectSyllabus(models.Model):
    '''Defining a  syllabus'''
    _name = "subject.syllabus"
    _description = "Syllabus"

    standard_id = fields.Many2one('standard.standard', 'Standard',
                                  help='Standard which had this subject')
    subject_id = fields.Many2one('op.subject', 'Subject', help='Subject')
    syllabus_doc = fields.Binary("Syllabus Doc",
                                 help="Attach syllabus related to Subject")


class AcademicYear(models.Model):
    '''Defines an academic year.'''

    _name = "academic.year"
    _description = "Academic Year"
    _order = "sequence"

    sequence = fields.Integer('Sequence', required=True,
                              help="Sequence order you want to see this year.")
    name = fields.Char('Name', required=True, help='Name of academic year')
    code = fields.Char('Code', required=True, help='Code of academic year')
    date_start = fields.Date('Start Date', required=True,
                             help='Starting date of academic year')
    date_stop = fields.Date('End Date', required=True,
                            help='Ending of academic year')
    month_ids = fields.One2many('academic.month', 'year_id', 'Months',
                                help="Related Academic months")
    grade_id = fields.Many2one('grade.master', "Grade", help='Grade')
    current = fields.Boolean('Current', help="Set Active Current Year")
    description = fields.Text('Description', help='Description')

    # year_id = fields.Many2one('Academic Year', required=True,
    #                           help="Related academic year ")

    @api.model
    def next_year(self, sequence):
        '''This method assign sequence to years'''
        year_rec = self.search([('sequence', '>', sequence)], order='id',
                               limit=1)
        if year_rec:
            return year_rec.id or False

    def name_get(self):
        '''Method to display name and code'''
        return [(rec.id, ' [' + rec.code + ']' + rec.name) for rec in self]

    def generate_academicmonth(self):
        """Generate academic months."""
        interval = 1
        month_obj = self.env['academic.month']
        for data in self:
            start_date = data.date_start
            while start_date < data.date_stop:
                end_date = start_date + relativedelta(months=interval, days=-1)
                if end_date > data.date_stop:
                    end_date = data.date_stop
                month_obj.create({
                    'name': start_date.strftime('%B'),
                    'code': start_date.strftime('%m/%Y'),
                    'date_start': start_date,
                    'date_stop': end_date,
                    'year_id': data.id,
                })
                start_date = start_date + relativedelta(months=interval)

    @api.constrains('date_start', 'date_stop')
    def _check_academic_year(self):
        '''Method to check start date should be greater than end date
           also check that dates are not overlapped with existing academic
           year'''
        new_start_date = self.date_start
        new_stop_date = self.date_stop
        delta = new_stop_date - new_start_date
        if delta.days > 365 and not calendar.isleap(new_start_date.year):
            raise ValidationError(_('''Error! The duration of the academic year
                                      is invalid.'''))
        if (self.date_stop and self.date_start and
                self.date_stop < self.date_start):
            raise ValidationError(_('''The start date of the academic year
                                      should be less than end date.'''))
        for old_ac in self.search([('id', 'not in', self.ids)]):
            # Check start date should be less than stop date
            if (old_ac.date_start <= self.date_start <= old_ac.date_stop or
                    old_ac.date_start <= self.date_stop <= old_ac.date_stop):
                raise ValidationError(_('''Error! You cannot define overlapping
                                          academic years.'''))

    @api.constrains('current')
    def check_current_year(self):
        '''Constraint on active current year'''
        current_year_rec = self.search_count([('current', '=', True)])
        if current_year_rec >= 2:
            raise ValidationError(_('''
                    Error! You cannot set two current year active!'''))


class AcademicMonth(models.Model):
    '''Defining a month of an academic year.'''

    _name = "academic.month"
    _description = "Academic Month"
    _order = "date_start"

    name = fields.Char('Name', required=True, help='Name of Academic month')
    code = fields.Char('Code', required=True, help='Code of Academic month')
    date_start = fields.Date('Start of Period', required=True,
                             help='Starting of academic month')
    date_stop = fields.Date('End of Period', required=True,
                            help='Ending of academic month')
    year_id = fields.Many2one('academic.year', 'Academic Year', required=True,
                              help="Related academic year ")
    description = fields.Text('Description', help='Description')

    _sql_constraints = [
        ('month_unique', 'unique(date_start, date_stop, year_id)',
         'Academic Month should be unique!'),
    ]

    @api.constrains('date_start', 'date_stop')
    def _check_duration(self):
        '''Method to check duration of date'''
        if (self.date_stop and self.date_start and
                self.date_stop < self.date_start):
            raise ValidationError(_(''' End of Period date should be greater
                                    than Start of Peroid Date!'''))

    @api.constrains('year_id', 'date_start', 'date_stop')
    def _check_year_limit(self):
        '''Method to check year limit'''
        if self.year_id and self.date_start and self.date_stop:
            if (self.year_id.date_stop < self.date_stop or
                    self.year_id.date_stop < self.date_start or
                    self.year_id.date_start > self.date_start or
                    self.year_id.date_start > self.date_stop):
                raise ValidationError(_('''Invalid Months ! Some months overlap
                                    or the date period is not in the scope
                                    of the academic year!'''))

    @api.constrains('date_start', 'date_stop')
    def check_months(self):
        """Check start date should be less than stop date."""
        exist_month_rec = self.search([('id', 'not in', self.ids)])
        for old_month in exist_month_rec:
            if old_month.date_start <= \
                    self.date_start <= old_month.date_stop \
                    or old_month.date_start <= \
                    self.date_stop <= old_month.date_stop:
                raise ValidationError(_('''Error! You cannot define
                    overlapping months!'''))


# class SchoolSchool(models.Model):
#     ''' Defining School Information'''
#
#     _name = 'school.school'
#     _description = 'Institute Information'
#     _rec_name = "com_name"
#
#     @api.model
#     def _lang_get(self):
#         '''Method to get language'''
#         languages = self.env['res.lang'].search([])
#         return [(language.code, language.name) for language in languages]
#
#     company_id = fields.Many2one('res.company', 'Company', ondelete="cascade",
#                                  required=True, delegate=True,
#                                  help='Company_id of the institute')
#     com_name = fields.Char('Institute Name', related='company_id.name',
#                            store=True, help='Institute name')
#     code = fields.Char('Code', required=True, help='Institute code')
#     standards = fields.One2many('school.standard', 'school_id',
#                                 'Standards', help='Institute standard')
#     lang = fields.Selection(_lang_get, 'Language',
#                             help='''If the selected language is loaded in the
#                                 system, all documents related to this partner
#                                 will be printed in this language.
#                                 If not, it will be English.''')
#     required_age = fields.Integer("Student Admission Age Required", default=6,
#                                   help='''Minimum required age for
#                                   student admission''')
#
#     @api.model
#     def create(self, vals):
#         '''Inherited create method to assign company_id to school'''
#         res = super(SchoolSchool, self).create(vals)
#         if not "company_id" in vals:
#             main_company = self.env.ref('base.main_company')
#             res.company_id.parent_id = main_company.id
#         return res


class OpSubject(models.Model):
    '''Inherit op.subject.'''
    _inherit = "op.subject"

    @api.depends('maximum_marks')
    def _compute_terms_max(self):
        for rec in self:
            max_marks = rec.maximum_marks
            sixty_percent_of_max_marks = (max_marks * 60) / 100
            rec.terms_maximum_marks = sixty_percent_of_max_marks

    standard_ids = fields.Many2many('standard.standard',
                                    string='Standards')
    standard_id = fields.Many2one('standard.standard', 'Class')
    type = fields.Selection(
        [('theory', 'Theory'), ('practical', 'Practical'),
         ('both', 'Both'), ('other', 'Other')],
        'Type', default="theory", required=False)
    subject_type = fields.Selection(
        [('compulsory', 'Compulsory'), ('elective', 'Elective')],
        'Subject Type', default="compulsory", required=False)
    maximum_marks = fields.Integer("Maximum marks")
    minimum_marks = fields.Integer("Minimum marks")
    weightage = fields.Integer("WeightAge")
    teacher_ids = fields.Many2one('op.faculty', 'Teachers')
    class_id = fields.Many2many('op.class',
                                    string='Standards')
    standard_id = fields.Many2one('standard.standard', 'Class')
    terms_maximum_marks = fields.Integer("Term Maximum marks", compute=_compute_terms_max)
    terms_minimum_marks = fields.Integer("Term Minimum marks")
    elective_id = fields.Many2one('op.subject.elective')
    student_ids = fields.Many2many('op.student',
                                   'subject_id', 'student_id', 'Students')

    @api.constrains('minimum_marks', 'maximum_marks', 'terms_minimum_marks', 'terms_maximum_marks')
    def _validate_marks(self):
        min_marks = self.minimum_marks
        max_marks = self.maximum_marks
        if max_marks <= 0:
            raise ValidationError(_('''Please enter a valid maximum mark!'''))
        terms_min_marks = self.terms_minimum_marks
        terms_max_marks = self.terms_maximum_marks
        sixty_percent_of_max_marks = (max_marks * 60) / 100
        if min_marks > max_marks:
            raise ValidationError(_('''The minimum marks
                                   should not exceed maximum marks!'''))
        if terms_max_marks > sixty_percent_of_max_marks:
            raise ValidationError(_('''The maximum marks
                                               should not exceed the 60%% of maximum marks!
                                               N.B: 60%% of maximum marks is %d''' % sixty_percent_of_max_marks))
        if terms_min_marks > terms_max_marks:
            raise ValidationError(_('''The terms minimum marks
                                   should not exceed terms maximum marks!'''))




class OpSubjectElective(models.Model):
    ''' Defining Subject Elective '''
    _name = 'op.subject.elective'
    _description = "Elective Subject"

    name = fields.Char("Name", help='Elective subject name')
    subject_ids = fields.One2many('op.subject', 'elective_id',
                                  'Elective Subjects', help='''Subjects of the
                                  respective elective subject''')

class OpSession(models.Model):
    '''Inherit op.subject.'''
    _inherit = "op.session"
    batch_id = fields.Many2one('op.batch', 'Batch', required=False)
    course_id = fields.Many2one('op.course', 'Course', required=False)
    division_id = fields.Many2one('op.batch', 'Division', required=False, )
    class_id = fields.Many2one('op.class', 'Class', required=False,)

    # time_table_type = fields.Selection([('class', 'Class'), ('exam', 'Exam')], string='Time Table Type',
    #                                    required=True, default='class')

    # course_id = fields.Many2one(
    #     'op.course', 'Course', required=False)
    # subject_id = fields.Many2one('op.subject', 'Subject')
    # timetable_ids = fields.One2many('op.session.line', 'table_id', 'TimeTable',
    #                                 help='Enter the timetable pattern')
    #
    # timetable_type = fields.Selection([('regular', 'Regular')],
    #                                   'Time Table Type', default="regular",
    #                                   inivisible=True,
    #                                   help='Select time table type')
    #
    # @api.constrains('timetable_ids')
    # def _check_lecture(self):
    #     '''Method to check same lecture is not assigned on same day.'''
    #     if self.timetable_type == 'regular':
    #         domain = [('table_id', 'in', self.ids)]
    #         line_ids = self.env['time.table.line'].search(domain)
    #         for rec in line_ids:
    #             records = [rec_check.id for rec_check in line_ids
    #                        if (rec.week_day == rec_check.week_day and
    #                            rec.start_time == rec_check.start_time and
    #                            rec.end_time == rec_check.end_time and
    #                            rec.teacher_id.id == rec.teacher_id.id)]
    #             if len(records) > 1:
    #                 raise ValidationError(_('''
    #    You cannot set lecture at same time %s  at same day %s for teacher %s..!
    #    ''') % (rec.start_time, rec.week_day, rec.teacher_id.name))
    #             # Checks if time is greater than 24 hours than raise error
    #             if rec.start_time > 24 or rec.end_time > 24:
    #                 raise ValidationError(_('''
    #                        Start and End Time should be less than 24 hours!'''))


class OpAssignment(models.Model):
    '''Inherit op.subject.'''
    _inherit = "op.assignment"

    course_id = fields.Many2one(
        'op.course', 'Course', required=False)

    # subject_id = fields.Many2one('op.subject', 'Subject', required=True)


class OpAssignment(models.Model):
    '''Inherit op.subject.'''
    _inherit = "grading.assignment"

    course_id = fields.Many2one(
        'op.course', 'Course', required=False)


# class OpAttendance(models.Model):
#     '''Inherit op.subject.'''
#     _inherit = "op.attendance.register"
#
#     course_id = fields.Many2one('op.course', 'Course', required=False)
#     batch_id = fields.Many2one('op.batch', 'Batch', readonly=False)
#     division_id = fields.Many2one('op.batch', 'Division', required=False,)
#     class_id = fields.Many2one('op.class', 'Class', required=True)

class OpAttendanceRegisterInherit(models.Model):
    _inherit = "op.attendance.register"

    class_id = fields.Many2one(
        'op.class', 'Class', required=True, track_visibility='onchange')
    batch_id = fields.Many2one(
        'op.batch', 'Batch', required=False, track_visibility='onchange')
    course_id = fields.Many2one(
        'op.course', 'Course', required=False, track_visibility='onchange')

    # @api.depends('class_id')
    # def onchange_course(self):
    #     if not self.class_id:
    #         self.class_id = False


class OpAttendanceSheetInherit(models.Model):
    _inherit = "op.attendance.sheet"

    class_id = fields.Many2one('op.class', string='Class', related='register_id.class_id', store=True, readonly=True)
    batch_id = fields.Many2one('op.batch', 'Batch', required=False)
    course_id = fields.Many2one('op.course', 'Course', required=False)

    student_ids = fields.Many2many('op.student', string='Add Student(s)')

    def attendance_import(self):
        # Get the selected class_id from the register_id field
        class_id = self.register_id.class_id.id
        print(class_id)
        # Retrieve the student records based on the selected class_id
        student_ids = self.env['op.student'].search([('class_id', '=', class_id)])

        # Create attendance_line records for each student
        attendance_lines = []
        for student_id in student_ids:
            attendance_lines.append((0, 0, {
                'student_id': student_id.id,
                'present': False,
                'remark': ''
            }))

        # Update the attendance_line field with the new records
        self.write({
            'attendance_line': attendance_lines
        })

        # Redirect the user to the list view of the attendance_line records
        action = self.env.ref('openeducat_attendance.act_open_op_attendance_line_view')
        result = action.read()[0]
        # result['domain'] = [('attendance_sheet_id', '=', self.id)]
        return result


class GenerateTimeTable(models.TransientModel):
    '''Inherit op.subject.'''
    _inherit = "generate.time.table"

    course_id = fields.Many2one(
        'op.course', 'Course', required=False)
    batch_id = fields.Many2one('op.batch', 'Batch', required=False)
    class_id = fields.Many2one('op.class', 'Class', required=True, track_visibility='onchange')
    # start_datetime = fields.Datetime(
    #     'Start Time', required=True,
    #     default=lambda self: fields.Datetime.now())
    # end_datetime = fields.Datetime(
    #     'End Time', required=True)
    # start_date = fields.Date(
    #     'Start Date', required=False, )
    # end_date = fields.Date('End Date', required=False)



class CustomFaculty(models.Model):
    _inherit = 'op.faculty'

    department = fields.Many2one('op.department', 'Academic Department')
    birth_date = fields.Date('Birth Date', required=False)

    user_id = fields.Many2one(
        'res.users',
        string='Related User',
        required=True,
        help='Internal user account for this faculty (used for access rules).'
    )

    @api.constrains('birth_date')
    def _check_birthdate(self):
        pass


class HomeWork(models.Model):
    _name = 'op.attendance.sheet.homework'


class GradeMaster(models.Model):
    """Defining grade master."""

    _name = 'grade.master'
    _description = "Grade Master"

    name = fields.Char('Grade', required=True, help='Grade name')
    grade_ids = fields.One2many('grade.line', 'grade_id', 'Grade Lines',
                                help='Grade which are consider in this.')


class GradeLine(models.Model):
    """Defining grade line."""
    _name = 'grade.line'
    _description = "Grades"
    _rec_name = 'grade'

    from_mark = fields.Integer('From Marks %', required=True,
                               help='The grade will starts from this marks.')
    to_mark = fields.Integer('To Marks %', required=True,
                             help='The grade will ends to this marks.')
    grade = fields.Char('Grade', required=True, help="Grade")
    sequence = fields.Integer('Sequence', help="Sequence order of the grade.")
    fail = fields.Boolean('Fail', help='''If fail field is set to True,
                                it will allow you to set the grade as fail.''')
    grade_point = fields.Float('Grade Point', required=True)
    grade_id = fields.Many2one("grade.master", 'Grade Ref.',
                               help='Related grade')
    name = fields.Char('Name', help='Grade name')


class TimeType(models.Model):
    _name = 'op.session.line'

class OpTiming(models.Model):
    _inherit = "op.timing"

    hour = fields.Selection(
        [('0', '0'),('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'),
         ('6', '6'), ('7', '7'), ('8', '8'), ('9', '9'), ('10', '10'),
         ('11', '11'), ('12', '12')], 'Hours', required=True)




class NoticeBoard(models.Model):
    """Defining studen news."""
    _name ='op.notice.board'
    _description = 'Student Notice Board'
    _rec_name = 'subject'

    subject = fields.Char('Notice Title', required=True)
    description_id = fields.Char('Description', help="Description")
    date = fields.Datetime('Date', help='Date of the notice')
    class_id = fields.Many2one('op.class', 'Class', track_visibility='onchange')

    general = fields.Boolean('General', help="Notice For All The Student")
    attachment = fields.Binary(string='File Attachment')
    title = fields.Char('Pre-header', help='Title of the email.')

    user_ids = fields.Many2many('res.users', 'user_news_rel', 'id', 'user_ids',
                                'User News',
                                help='Name to whom this news is related.')
    color = fields.Integer('Color Index', default=0, help='Color index')

    def get_attachment_link(self):
        """Construct and return the attachment link."""
        base_url = '/web/content/op.notice/{}/attachment'.format(self.id)
        return base_url

    @api.onchange('class_id', 'general')
    def onchange_class_id(self):
        if self.class_id:
            # get all the students of the selected class
            students = self.class_id.student_ids
            # filter out user IDs that don't exist or have been deleted
            user_ids = students.mapped('user_id').filtered(lambda u: u.exists())
            self.user_ids = [(6, 0, user_ids.ids)]
        elif self.general:
            # get all the students of all classes
            students = self.env['op.student'].search([])
            # filter out user IDs that don't exist or have been deleted
            user_ids = students.mapped('user_id').filtered(lambda u: u.exists())
            self.user_ids = [(6, 0, user_ids.ids)]
        else:
            # clear the user_ids field if neither class nor general is selected
            self.user_ids = [(5,)]

    # def send_notification_emails(self):
    #     # Get email addresses based on selection
    #     email_to = []
    #     if self.general:
    #         # Get all user email addresses
    #         email_to = self.env['res.users'].search([('email', '!=', False)]).mapped('email')
    #     elif self.class_id:
    #         # Get email addresses of users in the selected class
    #         email_to = self.class_id.student_ids.filtered(lambda user: user.email).mapped('email')
    #     else:
    #         # No selection made
    #         raise UserError(_('Please select either a class or the "General" option.'))
    #
    #     # Get email template
    #     template = self.env.ref('ems.email_template_op_notice_board')
    #
    #     # Send email to selected recipients
    #     mail_sent = False
    #     for email in email_split(','.join(email_to)):
    #         mail = template.send_mail(self.id, email_values={'email_to': email})
    #         if mail:
    #             mail_sent = True
    #
    #     # Notify the user about the email status
    #     if mail_sent:
    #         message = 'Mail has been sent to the following recipients: {}'.format(', '.join(email_to))
    #     else:
    #         message = 'No email has been sent'
    #
    #     self.env['mail.message'].create({
    #         'message_type': 'notification',
    #         'subtype_id' : self.env.ref('mail.mt_comment').id,
    #         'body': _(message),
    #         'partner_ids': [(4, self.env.user.partner_id.id)]
    #     })

    def send_notification_emails(self):
        # Get email addresses based on selection
        email_to = []
        if self.general:
            # Get all user email addresses
            email_to = self.env['res.users'].search([('email', '!=', False)]).mapped('email')
        elif self.class_id:
            # Get email addresses of users in the selected class
            email_to = self.class_id.student_ids.filtered(lambda user: user.email).mapped('email')
        else:
            # No selection made
            raise UserError(_('Please select either a "class" or the "General" option.'))

        # Get email template
        template = self.env.ref('ems.email_template_op_notice_board')

        # Construct email values
        email_values = {
            'email_to': ','.join(email_to),
        }

        # Send email to selected recipients
        template.send_mail(self.id, email_values=email_values)


class StudentHistory(models.Model):
    """Defining Student History."""

    _name = "student.history"
    _description = "Student History"

    student_id = fields.Many2one('op.student', 'Student',
                                 help='Related Student')
    academice_year_id = fields.Many2one('year', 'Academic Year',
                                        help='Academice Year')
    standard_id = fields.Many2one('standard.standard', 'Standard',
                                  help='Standard of the following student')
    percentage = fields.Float("Percentage", readonly=True,
                              help='Percentage of the student')
    result = fields.Char('Result', readonly=True,
                         help='Result of the student')

