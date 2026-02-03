from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class OpStudent(models.Model):
    _inherit = "op.student"

    student_id = fields.Many2one('op.student', 'Student', ondelete="cascade")
    class_id = fields.Many2one('op.class', string='Class')
    admission_id = fields.Many2one('op.admission', 'Application', ondelete="cascade")
    guardians_mobile = fields.Char(string='Guardian\'s Mobile', size=16)
    father_name = fields.Char('Father\'s Name', size=16)
    mother_name = fields.Char('Mother\'s Name', size=16)
    family_business = fields.Char('Family Business', size=256)
    family_income = fields.Float('Family Income')
    p_street = fields.Char('Street', size=256)
    p_street2 = fields.Char('Street2', size=256)
    p_city = fields.Char('City', size=64)
    p_zip = fields.Char('Zip', size=8)
    p_state_id = fields.Many2one('res.country.state', 'State')
    p_country_id = fields.Many2one('res.country', 'Country')
    roll_no = fields.Integer('Roll No.')
    state = fields.Selection([('draft', 'Draft'),
                              ('done', 'Done'),
                              ('cancel', 'Cancel'),
                              ],
                             'Status', readonly=True, default="done")
    medium_id = fields.Many2one('op.department', 'Medium')
    division_id = fields.Many2one('op.batch', 'Division')
    standard_id = fields.Many2one('op.class', 'Class')
    year = fields.Many2one('academic.year', 'Academic Year', readonly=False)
    last_name = fields.Char(
        'Last Name', size=128, required=False, translate=True)
    admission_date = fields.Date('Admission Date', copy=False)
    medium_id = fields.Many2one('op.department', 'Medium', required=True)
    division_id = fields.Many2one('op.batch', 'Division', required=True)
    class_id = fields.Many2one('op.class', 'Class', required=True)
    remark = fields.Text()
    pre_class = fields.Char('Previous Class')
    pre_school = fields.Char('Previous School')
    pre_address = fields.Char('Address')
    pid = fields.Char('Student ID', required=True)
    roll_no = fields.Integer('Roll No.')
    subjects = fields.Many2many(comodel_name='op.subject', string='Subjects')

    @api.onchange('class_id')
    def _onchange_class_id(self):
        if self.class_id:
            subjects = self.class_id.subject_ids
            self.subjects = subjects

    # homework_id = fields.Many2one('op.homework')
    @api.onchange('first_name')
    def _onchange_name(self):
        if self.first_name:
            self.name = str(self.first_name)



class OpStudentCourse(models.Model):
    _inherit = "op.student.course"

    faculty_id = fields.Many2one('edu.faculty', 'Faculty')
    department_id = fields.Many2one('op.department', 'Department')
    batch_id = fields.Many2one('op.batch', 'Batch', required=False)
    course_id = fields.Many2one('op.course', 'Course', required=False)


class StudentPreviousEducationalInfo(models.Model):
    _name = 'edu.student.previous.educational.info'
    _description = 'Student Previous Educational Info'

    student_id = fields.Many2one('op.student', 'Student', ondelete="cascade")
    qualification_id = fields.Many2one('edu.qualification', 'Qualification')
    board_id = fields.Many2one('edu.board', 'Board')
    group_id = fields.Many2one('edu.group', 'Group')
    passing_year = fields.Integer('Passing Year', size=4)
    roll_no = fields.Integer('Roll No', size=20)
    result = fields.Float('Result', digits=(2, 2), default=0.0)
