from datetime import datetime

from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class Admission(models.Model):
    # _inherit = {'op.admission': {'exclude': ['is_student', 'prev_result']}}
    _inherit = 'op.admission'

    BLOOD_GROUP_CHOICES = [
        ('A+', 'A+ve'),
        ('B+', 'B+ve'),
        ('O+', 'O+ve'),
        ('AB+', 'AB+ve'),
        ('A-', 'A-ve'),
        ('B-', 'B-ve'),
        ('O-', 'O-ve'),
        ('AB-', 'AB-ve')
    ]
    GROUP_CHOICES = [
        ('science', 'Science'),
        ('business_studies', 'Business Studies'),
        ('humanities', 'Humanities')
    ]
    year = fields.Many2one('academic.year', 'Academic Year')
    faculty_id = fields.Many2one('op.faculty', 'Faculty', required=False)
    medium_id = fields.Many2one('op.department', 'Medium', required=True)
    division_id = fields.Many2one('op.batch', 'Division', required=True, )
    standard_id = fields.Many2one('op.class', 'Class', )
    course_id = fields.Many2one('op.course', 'Course', required=False)
    nationality = fields.Many2one('res.country', 'Nationality')
    blood_group = fields.Selection(BLOOD_GROUP_CHOICES, string='Blood Group')
    year = fields.Many2one('academic.year', 'Academic Year')
    guardians_mobile = fields.Char(string='Guardian\'s Mobile', size=16, )
    p_street = fields.Char(
        'Street', size=256, states={'done': [('readonly', True)]})
    p_street2 = fields.Char(
        'Street2', size=256, states={'done': [('readonly', True)]})
    p_city = fields.Char('City', size=64, states={'done': [('readonly', True)]})
    p_zip = fields.Char('Zip', size=8, states={'done': [('readonly', True)]})
    p_state_id = fields.Many2one(
        'res.country.state', 'States', states={'done': [('readonly', True)]})
    p_country_id = fields.Many2one(
        'res.country', 'Country', states={'done': [('readonly', True)]})
    class_id = fields.Many2one('op.class', 'Class', required=True)
    pre_class = fields.Char('Previous Class')
    pre_school = fields.Char('Previous School')
    pre_address = fields.Char('Address')
    pid = fields.Char('Student ID', required=True,
                      default=lambda self: _('New'),
                      help='Personal IDentification Number')
    roll_no = fields.Integer('Roll No.')

    register_id = fields.Many2one('op.admission.register', 'Admission Register', required=False,
                                  states={'done': [('readonly', True)]})
    prev_edu_info_ids = fields.One2many('edu.admission.previous.educational.info', 'admission_id',
                                        string='Previous Educational Details',
                                        copy=True)
    department_id = fields.Many2one('op.department')
    parent_ids = fields.Many2many('op.parent', string='Parent')
    last_name = fields.Char(
        'Last Name', size=128, required=False, translate=True)
    remark = fields.Text()
    mobile = fields.Char('Mobile', size=16, required=True)

    def get_student_vals(self):
        for student in self:
            student_user = self.env['res.users'].create({
                'name': student.name,
                'login': student.email,
                'image_1920': self.image or False,
                'is_student': True,
                'company_id': self.env.ref('base.main_company').id,
                'groups_id': [
                    (6, 0,
                     [self.env.ref('base.group_portal').id])]
            })
            details = {
                'phone': student.phone,
                'mobile': student.mobile,
                'email': student.email,
                'street': student.street,
                'street2': student.street2,
                'city': student.city,
                'country_id':
                    student.country_id and student.country_id.id or False,
                'state_id': student.state_id and student.state_id.id or False,
                'image_1920': student.image,
                'zip': student.zip,

            }
            student_user.partner_id.write(details)
            details.update({
                'first_name': student.first_name,
                'middle_name': student.middle_name,
                'last_name': student.last_name,
                'birth_date': student.birth_date,
                'gender': student.gender,
                'gender': student.gender,
                'image_1920': student.image,
                'course_detail_ids': [[0, False, {
                    'faculty_id':
                        student.faculty_id and student.faculty_id.id or False,
                    'department_id':
                        student.department_id and student.department_id.id or False,
                    'course_id':
                        student.course_id and student.course_id.id or False,
                    'batch_id':
                        student.batch_id and student.batch_id.id or False,
                }]],
                'user_id': student_user.id,
                'partner_id': student_user.partner_id.id,
                'blood_group': student.blood_group,
                'nationality': student.nationality and student.nationality.id or False,
                'p_street': student.p_street,
                'p_street2': student.p_street2,
                'p_city': student.p_city,
                'p_country_id': student.p_country_id and student.p_country_id.id or False,
                'p_state_id': student.p_state_id and student.p_state_id.id or False,
                'p_zip': student.p_zip,
                'family_business': student.family_business,
                'family_income': student.family_income,
                'guardians_mobile': student.guardians_mobile,
                'year': student.year.id,
                'admission_date': student.admission_date,
                'class_id': student.class_id.id,
                'medium_id': student.medium_id.id,
                'division_id': student.division_id.id,

                'parent_ids': student.parent_ids.id,
                'remark': student.remark,
                'pre_school': student.pre_school,
                'pre_class': student.pre_class,
                'pre_address': student.pre_address,
                'pid': student.pid,
                'roll_no': student.roll_no,
                'waiver_ems_id': [(6, 0, student.waiver_ems_id.ids)],
            })
            return details

    def _check_admission_register(self):
        pass

    @api.model
    def create(self, vals):
        '''Method to create user when student is created'''
        if vals.get('pid', _('New')) == _('New'):
            vals['pid'] = self.env['ir.sequence'
                          ].next_by_code('new.op.admission'
                                         ) or _('New')
        else:
            raise UserError(_('Error!'),
                            _('''PID not valid
                                         so record will not be saved.'''))
        return super(Admission, self).create(vals)

    @api.onchange('register_id')
    def onchange_register(self):
        self.course_id = self.register_id.course_id

    @api.onchange('first_name')
    def _onchange_name(self):
        if self.first_name:
            self.name = str(self.first_name)

    def enroll_student(self):
        for record in self:
            number = 1
            for rec_std in record:
                rec_std.roll_no = number
                number += 1
            if record.register_id.max_count:
                total_admission = self.env['op.admission'].search_count(
                    [('register_id', '=', record.register_id.id),
                     ('state', '=', 'done')])
                if not total_admission < record.register_id.max_count:
                    msg = 'Max Admission In Admission Register :- (%s)' % (
                        record.register_id.max_count)
                    raise ValidationError(_(msg))
            if not record.student_id:
                vals = record.get_student_vals()
                record.partner_id = vals.get('partner_id')
                record.student_id = student_id = self.env[
                    'op.student'].create(vals).id
            else:
                student_id = record.student_id.id
                record.student_id.write({
                    'course_detail_ids': [[0, False, {
                        'course_id':
                            record.course_id and record.course_id.id or False,
                        'batch_id':
                            record.batch_id and record.batch_id.id or False,
                    }]],
                })
            record.write({
                'nbr': 1,
                'state': 'done',
                'admission_date': fields.Date.today(),
                'student_id': student_id,
                'is_student': True,
            })

    def confirm_rejected(self):
        self.state = 'reject'

    def confirm_pending(self):
        self.state = 'pending'

    def confirm_to_draft(self):
        self.state = 'draft'

    def confirm_cancel(self):
        self.state = 'cancel'

    def open_student(self):
        form_view = self.env.ref('openeducat_core.view_op_student_form')
        tree_view = self.env.ref('openeducat_core.view_op_student_tree')
        value = {
            'domain': str([('id', '=', self.student_id.id)]),
            'view_type': 'form',
            'view_mode': 'tree, form',
            'res_model': 'op.student',
            'view_id': False,
            'views': [(form_view and form_view.id or False, 'form'),
                      (tree_view and tree_view.id or False, 'tree')],
            'type': 'ir.actions.act_window',
            'res_id': self.student_id.id,
            'target': 'current',
            'nodestroy': True
        }
        self.state = 'done'
        return value

    def create_invoice(self):
        """ Create invoice for fee payment process of student """
        pass


class AdmissionPreviousEducationalInfo(models.Model):
    _name = 'edu.admission.previous.educational.info'
    _description = 'Admission Previous Educational Info'

    admission_id = fields.Many2one('op.admission', 'Application', ondelete="cascade")
    qualification_id = fields.Many2one('edu.qualification', 'Qualification')
    board_id = fields.Many2one('edu.board', 'Board')
    group_id = fields.Many2one('edu.group', 'Group')
    passing_year = fields.Integer('Passing Year', size=4)
    roll_no = fields.Integer('Roll No', size=20)
    result = fields.Float('Result', digits=(2, 2), default=0.0)


class AdmissionAnalysis(models.TransientModel):
    """ Admission Analysis Wizard """
    _inherit = "admission.analysis"
    _description = "Admission Analysis Wizard"

    course_id = fields.Many2one('op.course', 'Course', required=False)


class ReportAdmissionAnalysis(models.AbstractModel):
    _inherit = "report.openeducat_admission.report_admission_analysis"

    def get_total_student(self, data):
        student_search = self.env['op.admission'].search_count(
            [('state', '=', 'done'),
             ('admission_date', '>=', data['start_date']),
             ('admission_date', '<=', data['end_date'])])
        return student_search

    def get_data(self, data):
        lst = []
        student_search = self.env['op.admission'].search(
            [('state', '=', 'done'),
             ('admission_date', '>=', data['start_date']),
             ('admission_date', '<=', data['end_date'])],
            order='admission_date desc')
        res = {}
        # self.total_student = 0
        total_student = 0
        for student in student_search:
            # self.total_student += 1
            total_student += 1
            res = {
                'name': student.name,
                'application_no': student.application_number,
            }
            lst.append(res)
        return lst
