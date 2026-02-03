# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

# ------------------------------------
# Custom Exam Result Class
# ------------------------------------

class CustomExamResult(models.Model):
    _inherit = 'exam.result'

    group_subject_gpa = fields.Float('Group Subject GPA', compute="_compute_group_subject_gpa")

    @api.depends('result_ids', 'grade_system', 'gpa')
    def _compute_gpa(self):
        '''Method to compute GPA'''
        for rec in self:
            if rec.result_ids:
                nos = len(rec.result_ids)
                total_points = 0
                group_subject_result_ids = []
                has_zero_or_fail_grade_point = False

                for r in rec.result_ids:
                    # Check if the c_assessment or s_assessment marks are below the threshold
                    if r.c_assessment < 25 or r.s_assessment < 15:
                        grade_point = 0
                        has_zero_or_fail_grade_point = True  # Set flag if any subject has 0 grade_point
                        print(
                            f"Subject {r.subject_id.name} grade point is set to 0 due to low marks in c_assessment or s_assessment")
                    else:
                        grade = r.grade_line_id.grade
                        grade_point = None
                        for g in rec.grade_system.grade_ids:
                            if grade == g.grade:
                                grade_point = g.grade_point
                                break

                    if r.subject_id.is_grouped:
                        nos -= 1
                        group_subject_result_ids.append((r, grade_point))
                    else:
                        if grade_point is not None:
                            total_points += grade_point

                # If any subject has 0 grade_point, set total_points to 0
                if has_zero_or_fail_grade_point:
                    total_points = 0

                print('Total Points Before', total_points)

                for gs, grade_point in group_subject_result_ids:
                    if gs.subject_id.is_grouped:
                        group_subject_total_percentage = gs.total_percentage
                        group_subject = gs.subject_id.group_subject
                        nogs = 1
                        for g, gp in group_subject_result_ids:
                            if g.subject_id == group_subject:
                                nogs += 1
                                group_subject_total_percentage += g.total_percentage
                                group_subject_result_ids.remove((g, gp))
                        group_avg = group_subject_total_percentage / nogs
                        nos += 1

                        for gr in rec.grade_system.grade_ids:
                            if group_avg >= gr.from_mark and group_avg <= gr.to_mark:
                                total_points += gr.grade_point
                                print("inside", total_points)

                        print('Group AVG', group_avg)
                        print('nos', nos)

                if total_points > 0:
                    gpa = total_points / nos
                    rec.gpa = round(gpa, 2)
                else:
                    rec.gpa = 0

    # def _compute_gpa(self):
    #     '''Method to compute GPA'''
    #     for rec in self:
    #         if rec.result_ids:
    #             elective_subjects = self.env['op.subject.elective'].search([]).mapped('subject_ids')
    #             nos = 0  # Initialize nos to zero
    #             total_points = 0
    #             has_fail_subject = False  # Flag to check if there is any subject with a fail GPA
    #             has_group_subject_fail = False  # Flag to check if there is any group subject with a fail GPA
    #
    #             for r in rec.result_ids:
    #                 if r.subject_id in elective_subjects:
    #                     continue
    #                 nos += 1
    #                 if r.subject_id.is_grouped:
    #                     nos -= 1
    #
    #                 if r.subject_id.is_grouped:
    #                     # Check if the subject is part of a group, if yes, skip the GPA calculation for this iteration
    #                     continue
    #
    #                 # Check if cq_marks, mcq_marks, or practical_marks are less than the subject's defined minimums
    #                 if (
    #                         (
    #                                 r.subject_id.cq_minimum_marks is not None and r.cq_marks < r.subject_id.cq_minimum_marks
    #                         ) or
    #                         (
    #                                 r.subject_id.mcq_minimum_marks is not None and r.mcq_marks < r.subject_id.mcq_minimum_marks
    #                         ) or
    #                         (
    #                                 r.subject_id.practical_minimum_marks is not None and r.practical_marks < r.subject_id.practical_minimum_marks
    #                         ) or
    #                         (
    #                                 r.grade_line_id.grade_point == 0  # Check if grade point is 0
    #                         )
    #                 ):
    #                     # Set GPA to fail grade_point
    #                     for g in rec.grade_system.grade_ids:
    #                         if g.fail:
    #                             rec.gpa = 0  # Set final GPA to 0 if any individual subject has a fail GPA
    #                             print(f"Individual Subject - {r.subject_id.name}: GPA set to 0 due to fail grade.")
    #                             has_fail_subject = True
    #                             break  # Exit the loop for this subject
    #                     print(f"has_fail_subject: {has_fail_subject}")
    #
    #                 else:
    #                     grade = r.grade_line_id.grade
    #                     for g in rec.grade_system.grade_ids:
    #                         if grade == g.grade:
    #                             total_points += g.grade_point
    #                             print(f"Individual Subject - {r.subject_id.name}: Grade Point {g.grade_point}")
    #                             print('Total Points Before', total_points)
    #
    #             for gs in rec.result_ids:
    #                 if gs.subject_id.is_grouped:
    #                     group_subject_total_percentage = gs.total_percentage
    #                     group_subject = gs.subject_id.group_subject
    #                     nogs = 1
    #                     for g in rec.result_ids:
    #                         if g.subject_id == group_subject:
    #                             nogs += 1
    #                             group_subject_total_percentage += g.total_percentage
    #
    #                     group_avg = group_subject_total_percentage / nogs
    #                     nos += 1 / 2
    #
    #                     for gr in rec.grade_system.grade_ids:
    #                         if group_avg >= gr.from_mark and group_avg <= gr.to_mark:
    #                             total_points += gr.grade_point / 2
    #                             # print(
    #                             #     f"rouped Subject - {group_subject.name}: Group AVG {group_avg}, Grade Point {gr.grade_point}")
    #
    #                             if gr.fail or total_points == 0:  # Check if grade point is 0
    #                                 has_group_subject_fail = True
    #
    #             # print('Total Points After', total_points)
    #
    #             if has_fail_subject or has_group_subject_fail:
    #                 rec.gpa = 0  # Set final GPA to 0 if any individual subject or group subject has a fail GPA
    #                 # print('Final GPA: Fail (due to at least one subject with a fail GPA)')
    #
    #             elif nos > 0:
    #                 gpa = total_points / nos
    #                 rec.gpa = round(gpa, 2)
    #                 # print('Final GPA:', rec.gpa)
    #             else:
    #                 rec.gpa = 0
                    # print('No subjects to calculate GPA.')


    @api.depends('result_ids', 'grade_system.grade_ids')
    def _compute_group_subject_gpa(self):
        pass

    egpa = fields.Float(string="EGPA", compute='_compute_elective_gpa')

    @api.depends('result_ids', 'grade_system')
    def _compute_elective_gpa(self):
        '''Method to compute with Elective GPA'''
        for rec in self:
            if rec.result_ids:
                elective_subjects = self.env['op.subject.elective'].search([]).mapped('subject_ids')
                nos = 0  # Initialize nos to zero
                total_points = 0
                has_fail_subject = False  # Flag to check if there is any subject with a fail GPA
                has_fail_elective = False  # Flag to check if there is any elective subject with a fail GPA

                for r in rec.result_ids:
                    if r.subject_id in elective_subjects:
                        # Skip elective subjects in the nos count
                        if r.grade_line_id.grade_point >= 3:
                            total_points += max(r.grade_line_id.grade_point - 2, 0)
                        if r.grade_line_id.fail:
                            has_fail_elective = True
                        continue
                    else:
                        nos += 1

                    if r.subject_id.is_grouped:
                        nos -= 1
                    else:
                        # Check if cq_marks, mcq_marks, or practical_marks are less than the subject's defined minimums
                        if (
                                (
                                        r.subject_id.cq_minimum_marks is not None and r.cq_marks < r.subject_id.cq_minimum_marks) or
                                (
                                        r.subject_id.mcq_minimum_marks is not None and r.mcq_marks < r.subject_id.mcq_minimum_marks) or
                                (
                                        r.subject_id.practical_minimum_marks is not None and r.practical_marks < r.subject_id.practical_minimum_marks) or
                                (
                                        r.grade_line_id.grade_point == 0  # Check if grade point is 0
                                )
                        ):
                            for g in rec.grade_system.grade_ids:
                                if g.fail:
                                    r.egpa = g.grade_point
                                    print(
                                        f"Individual Subject - {r.subject_id.name}: GPA set to {g.grade_point} due to fail grade.")
                                    has_fail_subject = True
                                    break  # Exit the loop for this subject
                        else:
                            grade = r.grade_line_id.grade
                            for g in rec.grade_system.grade_ids:
                                if grade == g.grade:
                                    total_points += g.grade_point
                                    print(f"Individual Subject - {r.subject_id.name}: Grade Point {g.grade_point}")
                                    print('Total Points Before', total_points)

                for gs in rec.result_ids:
                    if gs.subject_id.is_grouped:
                        group_subject_total_percentage = gs.total_percentage
                        group_subject = gs.subject_id.group_subject
                        nogs = 1
                        for g in rec.result_ids:
                            if g.subject_id == group_subject:
                                nogs += 1
                                group_subject_total_percentage += g.total_percentage

                        group_avg = group_subject_total_percentage / nogs
                        # print("elective_marks........................", group_avg)
                        nos += 1 / 2

                        for gr in rec.grade_system.grade_ids:
                            if group_avg >= gr.from_mark and group_avg <= gr.to_mark:
                                if gr.grade_point == 0:
                                    rec.egpa = 0  # Set elective GPA to 0 if group subject has a grade point of 0
                                    # print(
                                    #     f"Grouped Subject - {group_subject.name}: Group AVG {group_avg}, Final Elective GPA: Fail (due to group subject with a grade point of 0)")
                                    # return
                                total_points += gr.grade_point / 2

                        #         print(
                        #             f"Grouped Subject - {group_subject.name}: Group AVG {group_avg}, Grade Point {gr.grade_point}")
                        #
                        # print('Group AVG', group_avg)
                        # print('nos', nos)

                # print('Total Points After', total_points)
                if has_fail_subject or (has_fail_elective and rec.egpa == 0):
                    rec.egpa = 0  # Set elective GPA to 0 if any subject has a fail GPA or any elective subject has a fail GPA and the final GPA is 0
                    # print(
                    #     'Final Elective GPA: Fail (due to at least one subject with a fail GPA or an elective subject with a fail GPA)')
                elif nos > 0:
                    egpa = total_points / nos
                    rec.egpa = round(egpa, 2)

                    # Check if the calculated GPA is greater than 5 and cap it at 5
                    if rec.egpa > 5:
                        rec.egpa = 5
                    # print('Final Elective GPA:', rec.egpa)
                else:
                    rec.egpa = 0
                    # print('No subjects to calculate Elective GPA.')

    group_avgs = fields.Float(string="Group Average", compute='_compute_group_avg')

    @api.depends('result_ids')
    def _compute_group_avg(self):
        for rec in self:
            group_subject_result_ids = [r for r in rec.result_ids if r.subject_id.is_grouped]
            group_subject_total_percentage = 0
            group_subject_count = 0

            for gs in group_subject_result_ids:
                group_subject_total_percentage += gs.total_percentage
                group_subject_count += 1

            group_avgs = group_subject_total_percentage / group_subject_count if group_subject_count > 0 else 0
            rec.group_avg = group_avgs
            print('Group AVGr', group_avgs)


    letter_grade = fields.Char(compute='_compute_letter_grade', string="Letter Grade")
    @api.depends('gpa', 'grade_system')
    def _compute_letter_grade(self):
        '''Method to compute letter grade based on GPA'''
        for rec in self:
            if rec.gpa > 0:
                grade_ids = rec.grade_system.grade_ids.sorted(key=lambda g: g.from_mark, reverse=True)
                for grade in grade_ids:
                    if rec.gpa >= grade.grade_point:
                        rec.letter_grade = grade.grade
                        print('Final GPA:', rec.letter_grade)
                        break
            else:
                rec.letter_grade = "F"

    letter_grade_ev = fields.Char(compute='_compute_letter_grade_ev', string="Letter Grade")

    @api.depends('gpa', 'grade_system')
    def _compute_letter_grade_ev(self):
        '''Method to compute letter grade based on GPA'''
        for rec in self:
            if rec.gpa > 0:
                grade_ids = rec.grade_system.grade_ids.sorted(key=lambda g: g.from_mark, reverse=True)
                for grade in grade_ids:
                    if rec.gpa >= grade.grade_point:
                        rec.letter_grade_ev = grade.grade
                        print('Final GPA:', rec.letter_grade_ev)
                        break
            else:
                rec.letter_grade_ev = "NI"


    @api.depends('egpa', 'grade_system')
    def _compute_letter_elective_grade(self):
        '''Method to compute letter grade based on EGPA'''
        for rec in self:
            if rec.egpa > 0:
                grade_ids = rec.grade_system.grade_ids.sorted(key=lambda g: g.from_mark, reverse=True)
                for grade in grade_ids:
                    if rec.egpa >= grade.grade_point:
                        rec.letter_grade_elective = grade.grade
                        break
            else:
                rec.letter_grade_elective = "F"

                print('Final GPA:', rec.letter_grade_elective)

    letter_grade_elective = fields.Char(compute='_compute_letter_elective_grade', string="Letter Grade Elective")

    result_ids = fields.One2many(
        "exam.subject", "exam_id", "Exam Subjects", help="Select exam subjects",
    )
    grade_system = fields.Many2one(
        "grade.master", "Grade System", help="Grade System selected"
    )
    gpa = fields.Float(string="GPA", compute='_compute_gpa')
    board_standard = fields.Boolean(related='standard_id.board_standard',default=False)
    ssc_standard = fields.Boolean(string='Board Wise', default=False)
    without_ct = fields.Boolean(string="Without CT Number", default=False)
    without_sba = fields.Boolean(string="Without SBA Number", default=False)
    without_standard = fields.Boolean(string="Without Board Standard", default=False)
    without_assessment = fields.Boolean(string="Without Assessment", default=False)
    term_percentage = fields.Boolean(string='Term mark 80% calculator', default=False)

# ------------------------------------
# Custom School Standard Class
# ------------------------------------
class CustomSchoolStandard(models.Model):
    _inherit = 'op.class'

    board_standard = fields.Boolean('Board Standard', default=False)
    ssc_standard = fields.Boolean('SSC Board Standard', default=False)


# ------------------------------------
# Custom Exam Subject Class
# ------------------------------------
class CustomExamSubject(models.Model):
    _inherit = "exam.subject"

    board_standard = fields.Boolean(related='exam_id.standard_id.board_standard')
    group_subject_number = fields.Float("Group Subject Number", compute='_compute_subject_number')
    group_subject_grade_line_id = fields.Many2one('grade.line', "Grade", compute='_compute_group_grade')
    group_subject_gpa = fields.Float('Group Subject GPA', compute="_compute_group_subject_gpa")
    egpa = fields.Float(string="EGPA", compute='_compute_elective_gpa')
    group_subject_gpa_E1 = fields.Float(string='Group Subject GPA E1', compute='_compute_group_subject_gpa', store=True)
    group_subject_gpa_B1 = fields.Float(string='Group Subject GPA B1', compute='_compute_group_subject_gpa', store=True)

    @api.depends('exam_id.result_ids', 'exam_id.grade_system.grade_ids')
    def _compute_group_subject_gpa(self):
        for rec in self:
            if rec.exam_id.result_ids:
                total_group_points = 0
                group_subject_result_ids = []

                for r in rec.exam_id.result_ids:
                    if r.subject_id.is_grouped:
                        group_subject_result_ids.append(r)

                for gs in group_subject_result_ids:
                    if gs.subject_id.is_grouped:
                        group_subject_total_percentage = gs.total_percentage
                        group_subject = gs.subject_id.group_subject
                        nogs = 1

                        for g in group_subject_result_ids:
                            if g.subject_id == group_subject:
                                nogs += 1
                                group_subject_total_percentage += g.total_percentage
                                group_subject_result_ids.remove(g)

                        group_avg = group_subject_total_percentage / nogs

                        for gr in rec.exam_id.grade_system.grade_ids:
                            if group_avg >= gr.from_mark and group_avg <= gr.to_mark:
                                total_group_points += gr.grade_point

                if total_group_points > 0:
                    rec.group_subject_gpa = total_group_points / len(group_subject_result_ids)
                else:
                    rec.group_subject_gpa = 0
    @api.depends('subject_id')
    def _compute_subject_number(self):
        for rec in self:
            total_number = 0.0
            group_subject = []
            if rec.subject_id.is_grouped:
                vals = {
                    'code': rec.subject_id.group_code,
                    'sub1': rec.subject_id,
                    'sub2': rec.subject_id.group_subject
                }
                group_subject.append(vals)
                for sub in group_subject:
                    for r in rec.exam_id.result_ids:
                        if sub['sub2'] == r.subject_id:
                            total_number += ((rec.obtain_marks + r.obtain_marks) / 2)
                print(total_number)
            rec.group_subject_number = total_number

    @api.depends('exam_id', 'group_subject_number', 'marks_reeval', 'group_subject_gpa')
    def _compute_group_grade(self):
        for rec in self:
            if rec.subject_id.is_grouped and rec.group_subject_number > 0:
                gpa = rec.group_subject_gpa
                grade_lines = rec.exam_id.grade_system.grade_ids

                if gpa is not None and grade_lines:
                    for grade_id in grade_lines:
                        if gpa <= grade_id.grade_point:
                            rec.group_subject_grade_line_id = grade_id
                            break
                    else:
                        rec.group_subject_grade_line_id = False
            else:
                rec.group_subject_grade_line_id = ""

    @api.constrains('subject_id', 'terms', 'cq_marks', 'ct_marks', 'mcq_marks', 'practical_marks', 'obtain_marks',
                    'marks_reeval', 'sba_marks')
    def _validate_marks(self):
        for rec in self:
            board_standard = rec.exam_id.standard_id.board_standard

            # Maximum marks for each type
            cq_max = rec.subject_id.cq_maximum_marks
            mcq_max = rec.subject_id.mcq_maximum_marks
            practical_max = rec.subject_id.practical_maximum_marks
            terms_max = rec.maximum_marks

            # Calculate the maximum allowable marks for SBA and CT
            sba_max = (rec.subject_id.maximum_marks * 30) / 100
            ct_max = (rec.subject_id.maximum_marks * 20) / 100

            # Check SBA marks
            if not board_standard and (rec.sba_marks > sba_max):
                raise ValidationError(_('''The S.B.A marks should not exceed 30%% of maximum marks!
                                        N.B: The 30%% of Maximum Marks is %d''' % sba_max))

            # Check CT marks
            if rec.ct_marks > ct_max:
                raise ValidationError(_('''The WE marks should not exceed 20%% of maximum marks!
                                        N.B: The 20%% of Maximum Marks is %d''' % ct_max))

            # Check obtained marks
            if rec.obtain_marks > rec.maximum_marks:
                raise ValidationError(_('''The obtained marks should not exceed maximum marks!'''))

            # Check revaluation marks
            if rec.marks_reeval > rec.maximum_marks:
                raise ValidationError(_('''The revaluation marks should not exceed maximum marks!'''))

            # Check terms marks
            if rec.terms > terms_max:
                raise ValidationError(_('''The terms marks should not exceed terms maximum marks!
                                        N.B: The Terms Maximum Marks is %d''' % terms_max))

            # Check CQ marks if the subject has CQ
            if rec.subject_id.is_cq and rec.cq_marks > cq_max:
                raise ValidationError(_('''The CT marks should not exceed CQ of maximum marks!
                                        N.B: The CQ of Maximum Marks is %d''' % cq_max))

            # Check MCQ marks if the subject has MCQ
            if rec.subject_id.is_mcq and rec.mcq_marks > mcq_max:
                raise ValidationError(_('''The CT marks should not exceed MCQ of maximum marks!
                                        N.B: The MCQ of Maximum Marks is %d''' % mcq_max))

            # Check Practical marks if the subject has practical
            if rec.subject_id.is_practical and rec.practical_marks > practical_max:
                raise ValidationError(_('''The CT marks should not exceed practical of maximum marks!
                                        N.B: The practical of Maximum Marks is %d''' % practical_max))

    @api.depends('mcq_marks', 'cq_marks', 'practical_marks')
    def _compute_total_exam_marks(self):
        for rec in self:
            total_exam_marks = 0.0
            if rec.mcq_marks:
                total_exam_marks += rec.mcq_marks
            if rec.cq_marks:
                total_exam_marks += rec.cq_marks
            if rec.practical_marks:
                total_exam_marks += rec.practical_marks
            rec.total_exam_marks = total_exam_marks

    @api.depends('total_exam_marks', 'sba_marks')
    def _convert_term_marks(self):
        for rec in self:
            if rec.exam_id.standard_id.ssc_standard:
                rec.terms = rec.total_exam_marks if rec.total_exam_marks > 0 else 0

    @api.depends('sba_marks', 'ct_marks', 'terms', 'c_assessment', 's_assessment', 'total_80_percent')
    def _compute_obtain_marks(self):
        for rec in self:
            additional_marks = rec.sba_marks + rec.ct_marks + rec.total_80_percent + rec.s_assessment
            if rec.exam_id.standard_id.board_standard or rec.exam_id.standard_id.ssc_standard and rec.exam_id.without_ct:
                rec.obtain_marks = round((rec.terms) + additional_marks)
            elif rec.exam_id.standard_id.board_standard or rec.exam_id.standard_id.ssc_standard:
                rec.obtain_marks = round((rec.terms * .8) + additional_marks)
            else:
                rec.obtain_marks = round((rec.terms * 1) + additional_marks)

    # @api.depends('sba_marks', 'ct_marks', 'terms', 'cq_marks', 'mcq_marks', 'practical_marks','c_assessment', 's_assessment')
    # def _compute_obtain_marks(self):
    #     for rec in self:
    #         additional_marks = rec.sba_marks + rec.ct_marks + rec.cq_marks + rec.mcq_marks + rec.practical_marks + rec.c_assessment + rec.s_assessment
    #         if rec.exam_id.standard_id.board_standard or rec.exam_id.standard_id.ssc_standard and rec.exam_id.without_ct:
    #             rec.obtain_marks = round((rec.terms) + additional_marks)
    #         elif rec.exam_id.standard_id.board_standard or rec.exam_id.standard_id.ssc_standard:
    #             rec.obtain_marks = round((rec.terms * .8) + additional_marks)
    #         else:
    #             rec.obtain_marks = round((rec.terms * 1) + additional_marks)

    @api.depends('exam_id', 'grade_line_id')
    def _compute_gpa(self):
        for rec in self:
            total_points = 0
            grade = rec.grade_line_id.grade
            cq_max = rec.subject_id.cq_minimum_marks
            ct_max = rec.subject_id.ct_minimum_marks
            mcq_max = rec.subject_id.mcq_minimum_marks
            practical_max = rec.subject_id.practical_minimum_marks
            for g in rec.exam_id.grade_system.grade_ids:
                if grade == g.grade:
                    total_points += g.grade_point

            if total_points:
                gpa = total_points
                rec.gpa = round(gpa, 2)
            else:
                rec.gpa = 0

    @api.depends('exam_id', 'c_assessment', 's_assessment')
    def _compute_grade(self):
        for rec in self:
            if rec.c_assessment < 25 or rec.s_assessment < 15:
                # Set grade_line_id to fail grade if c_assessment or s_assessment is below threshold
                fail_grade = rec.env['grade.line'].search([('fail', '=', True)], limit=1)
                if fail_grade:
                    rec.grade_line_id = fail_grade.id
                else:
                    rec.grade_line_id = False  # Or handle the case where no fail grade is defined
                print(f"Subject - {rec.subject_id.name}: Grade set to {fail_grade.name or 'Fail'} due to low c_assessment or s_assessment marks.")

            else:
                # Compute grade based on grading system
                grade_lines = rec.exam_id.grade_system.grade_ids
                marks_per = rec.total_percentage
                marks_reeval = rec.marks_reeval
                flag = False

                for grade_id in grade_lines:
                    if not marks_reeval:
                        if marks_per >= grade_id.from_mark and marks_per <= grade_id.to_mark:
                            rec.grade_line_id = grade_id.id
                            flag = True
                            break
                    else:
                        if marks_reeval >= grade_id.from_mark and marks_reeval <= grade_id.to_mark:
                            rec.grade_line_id = grade_id.id
                            flag = True
                            break

                if not flag:
                    raise ValidationError(
                        _('Obtain marks percentage is out of range according to selected grading system. Please ensure the marks or grading system.'))

    cq_marks = fields.Float("CQ", states={'ssc/hsc': [('readonly', True)]})
    mcq_marks = fields.Float("MCQ", states={'ssc/hsc': [('readonly', True)]})
    practical_marks = fields.Float("Practical", states={'ssc/hsc': [('readonly', True)]})
    total_80_percent = fields.Integer('Total 80% of MCQ,CQ,PR', compute='_compute_total_80_percent')

    @api.depends('mcq_marks', 'cq_marks', 'practical_marks')
    def _compute_total_80_percent(self):
        for rec in self:
            total = rec.mcq_marks + rec.cq_marks + rec.practical_marks
            rec.total_80_percent = total * 0.8

    gpa = fields.Float('GPA', compute="_compute_gpa")
    total_exam_marks = fields.Float("Total", compute='_compute_total_exam_marks', store=True)
    grade_line_id = fields.Many2one('grade.line', "Letter Grade", compute='_compute_grade')
    ct_marks = fields.Float("WE 20")
    terms = fields.Float("Term Exam", compute='_convert_term_marks', store=True)
    obtain_marks = fields.Float("Obtain Marks", compute='_compute_obtain_marks', store=True)



