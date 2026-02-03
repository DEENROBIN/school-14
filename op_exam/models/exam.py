# See LICENSE file for full copyright and licensing details.

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class StudentStudent(models.Model):
    _inherit = "op.student"
    _description = "Student Information"

    exam_results_ids = fields.One2many(
        "exam.result",
        "student_id",
        "Exam History",
        readonly=True,
        help="Student exam history",
    )

    def set_alumni(self):
        """Override method to make exam results of student active false
        when student is alumni"""
        addexam_result_obj = self.env["additional.exam.result"]
        regular_examresult_obj = self.env["exam.result"]
        for rec in self:
            addexam_result_rec = addexam_result_obj.search(
                [("student_id", "=", rec.id)]
            )
            regular_examresult_rec = regular_examresult_obj.search(
                [("student_id", "=", rec.id)]
            )
            if addexam_result_rec:
                addexam_result_rec.active = False
            if regular_examresult_rec:
                regular_examresult_rec.active = False
        return super(StudentStudent, self).set_alumni()

    @api.model
    def _search(
            self,
            args,
            offset=0,
            limit=None,
            order=None,
            count=False,
            access_rights_uid=None,
    ):
        """Override method to get exam of student selected."""
        if self._context.get("exam"):
            exam_obj = self.env["exam.exam"]
            exam_rec = exam_obj.browse(self._context.get("exam"))
            std_ids = [std_id.id for std_id in exam_rec.standard_id]
            args.append(("standard_id", "in", std_ids))
        return super(StudentStudent, self)._search(
            args=args,
            offset=offset,
            limit=limit,
            order=order,
            count=count,
            access_rights_uid=access_rights_uid,
        )


class ExtendedTimeTable(models.Model):
    _inherit = "time.table"

    exam_timetable_line_ids = fields.One2many(
        "time.table.line", "table_id", "TimeTable Lines", help="Timetable"
    )
    exam_id = fields.Many2one(
        "exam.exam", "Exam", help="Select exam for a respective timetable"
    )

    class_subject_ids = fields.Many2many(
        comodel_name='op.subject',
        string='Class Subjects',
        related='standard_id.subject_ids',
        readonly=True
    )
    used_subject_ids = fields.Many2many(
        'op.subject',
        string='Used Subjects',
        compute='_compute_used_subjects',
        readonly=True,
        store=False,
    )

    @api.depends('timetable_type',
                 'exam_timetable_line_ids.subject_id',
                 'timetable_ids.subject_id')
    def _compute_used_subjects(self):
        for rec in self:
            lines = rec.exam_timetable_line_ids if rec.timetable_type == 'exam' else rec.timetable_ids
            rec.used_subject_ids = [(6, 0, [sid for sid in {l.subject_id.id for l in lines if l.subject_id}])]

    def unlink(self):
        """Inherited unlink method to check the state at record deletion."""
        exam_search_rec = self.env["exam.exam"].search(
            [("state", "=", "running")]
        )
        schedule_line_obj = self.env["exam.schedule.line"]
        for rec in self:
            for data in exam_search_rec:
                schedule_line_search_rec = schedule_line_obj.search(
                    [("exam_id", "=", data.id), ("timetable_id", "=", rec.id)]
                )
                if schedule_line_search_rec:
                    raise ValidationError(
                        _(
                            """
                You cannot delete schedule of exam which is in running!"""
                        )
                    )
        return super(ExtendedTimeTable, self).unlink()

    @api.constrains("exam_timetable_line_ids")
    def _check_exam(self):
        """Method to check same exam is not assigned on same day."""
        if self.timetable_type == "exam":
            if not self.exam_timetable_line_ids:
                raise ValidationError(_(""" Please Enter Exam Timetable!"""))
            domain = [("table_id", "in", self.ids)]
            line_ids = self.env["time.table.line"].search(domain)
            for rec in line_ids:
                records = [
                    rec_check.id
                    for rec_check in line_ids
                    if (
                            rec.day_of_week == rec_check.day_of_week
                            and rec.start_time == rec_check.start_time
                            and rec.end_time == rec_check.end_time
                            and rec.teacher_id.id == rec_check.teacher_id.id
                            and rec.exm_date == rec_check.exm_date
                    )
                ]
                if len(records) > 1:
                    raise ValidationError(
                        _(
                            """
    You cannot set exam at same time %s  at same day %s for teacher %s!"""
                        )
                        % (
                            rec.start_time,
                            rec.day_of_week,
                            rec.teacher_id.name,
                        )
                    )


class ExtendedTimeTableLine(models.Model):
    _inherit = "time.table.line"

    exm_date = fields.Date("Exam Date", help="Enter exam date")
    day_of_week = fields.Char("Week Day", help="Enter week day")
    class_room_id = fields.Many2one(
        "op.classroom", "Classroom", help="Enter class room"
    )

    @api.constrains('table_id', 'subject_id')
    def _check_unique_subject_in_timetable(self):
        for rec in self:
            if rec.table_id and rec.subject_id:
                if self.search_count([
                    ('table_id', '=', rec.table_id.id),
                    ('subject_id', '=', rec.subject_id.id),
                    ('id', '!=', rec.id),
                ]):
                    raise ValidationError(
                        _("Subject '%s' is already selected for this timetable.")
                        % rec.subject_id.display_name
                    )

    @api.onchange("exm_date")
    def onchange_date_day(self):
        """Method to get weekday from date"""
        for rec in self:
            rec.day_of_week = False
            if rec.exm_date:
                rec.day_of_week = rec.exm_date.strftime("%A")

    @api.constrains("exm_date")
    def check_date(self):
        """Method to check constraint of start date and end date"""
        for line in self:
            if line.exm_date:
                exam_date = line.exm_date
                if line.day_of_week != exam_date.strftime("%A"):
                    return False
                elif exam_date < fields.Date.today():
                    raise ValidationError(
                        _(
                            """Invalid Date Error !
Either you have selected wrong day for the date
or you have selected invalid date!"""
                        )
                    )

    @api.constrains("teacher_id")
    def check_supervisior_exam(self):
        """Method to check supervisor in exam."""
        for rec in self:
            if rec.table_id.timetable_type == "exam" and not rec.teacher_id:
                raise ValidationError(_("""PLease Enter Supervisior!"""))

    @api.constrains("start_time", "end_time")
    def check_time(self):
        """Method to check constraint of start time and end time."""
        for rec in self:
            if rec.start_time >= rec.end_time:
                raise ValidationError(
                    _(
                        """
                        Start time should be less than end time!"""
                    )
                )

    @api.constrains("subject_id", "class_room_id")
    def check_exam_date(self):
        """Method to Check Exam Date."""
        for rc in self:
            for rec in rc.table_id.exam_timetable_line_ids:
                record = rc.table_id
                if rec.id not in rc.ids:
                    if (
                            record.timetable_type == "exam"
                            and rc.exm_date == rec.exm_date
                            and rc.start_time == rec.start_time
                    ):
                        raise ValidationError(
                            _(
                                """
                                There is already Exam at same Date and Time!"""
                            )
                        )
                    if (
                            record.timetable_type == "exam"
                            and rc.table_id.timetable_type == "exam"
                            and rc.subject_id == rec.subject_id
                    ):
                        raise ValidationError(
                            _(
                                """
                                %s Subject Exam Already Taken
                                """
                            )
                            % (rc.subject_id.name)
                        )
                    if (
                            record.timetable_type == "exam"
                            and rc.table_id.timetable_type == "exam"
                            and rc.exm_date == rec.exm_date
                            and rc.class_room_id == rec.class_room_id
                            and rc.start_time == rec.start_time
                    ):
                        raise ValidationError(
                            _(
                                """
                            %s is occupied by '%s' for %s class!
                        """
                            )
                            % (
                                rc.class_room_id.name,
                                record.name,
                                record.standard_id.standard_id.name,
                            )
                        )


class ExamExam(models.Model):
    """Defining model for Exam."""

    _name = "exam.exam"
    _description = "Exam Information"

    @api.constrains("start_date", "end_date")
    def check_date_exam(self):
        """Method to check constraint of exam start date and end date."""
        for rec in self:
            if rec.end_date < rec.start_date:
                raise ValidationError(
                    _(
                        """
                    Exam end date should be greater than start date!"""
                    )
                )
            for line in rec.exam_schedule_ids:
                if line.timetable_id:
                    for tt in line.timetable_id.exam_timetable_line_ids:
                        if not rec.start_date <= tt.exm_date <= rec.end_date:
                            raise ValidationError(
                                _(
                                    """Invalid Exam Schedule!
                \n\nExam Dates must be in between Start date and End date !
                """
                                )
                            )

    @api.constrains("active")
    def check_active(self):
        """if exam results is not in done state then raise an
        validation Warning"""
        result_obj = self.env["exam.result"]
        if not self.active:
            for result in result_obj.search([("s_exam_ids", "=", self.id)]):
                if result.state != "done":
                    raise ValidationError(
                        _(
                            """
                        Kindly,mark as done %s examination results!
                    """
                        )
                        % (self.name)
                    )

    active = fields.Boolean(
        "Active", default="True", help="Activate/Deactivate record"
    )

    name = fields.Char("Exam Name", required=True, help="Name of Exam")
    exam_code = fields.Char(
        "Exam Code",
        required=True,
        readonly=True,
        help="Code of exam",
        default=lambda obj: obj.env["ir.sequence"].next_by_code("exam.exam"),
    )
    standard_id = fields.Many2many(
        "standard.standard",
        "standard_standard_exam_rel",
        "standard_id",
        help="Select Standard",
    )
    start_date = fields.Date(
        "Exam Start Date", help="Exam will start from this date"
    )
    end_date = fields.Date("Exam End date", help="Exam will end at this date")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("running", "Running"),
            ("finished", "Finished"),
            ("cancelled", "Cancelled"),
        ],
        "State",
        readonly=True,
        default="draft",
        help="State of the exam",
    )
    grade_system = fields.Many2one(
        "grade.master", "Grade System", help="Select Grade System"
    )
    academic_year = fields.Many2one(
        "academic.year", "Academic Year", help="Select Academic Year"
    )
    student_class = fields.Many2one(
        "op.class", "Class", help="Select Class", required=True
    )
    exam_schedule_ids = fields.One2many(
        "exam.schedule.line",
        "exam_id",
        "Exam Schedule",
        help="Enter exam schedule",
    )

    def set_to_draft(self):
        """Method to set state to draft"""
        self.state = "draft"

    def set_running(self):
        """Method to set state to running"""
        for rec in self:
            if not rec.standard_id:
                raise ValidationError(_("Please Select Standard!"))
            if rec.exam_schedule_ids:
                rec.state = "running"
            else:
                raise ValidationError(_("You must add one Exam Schedule!"))

    def set_finish(self):
        """Method to set state to finish"""
        self.state = "finished"

    def set_cancel(self):
        """Method to set state to cancel"""
        self.state = "cancelled"

    def generate_result(self):
        result_obj = self.env["exam.result"]
        student_obj = self.env["op.student"]
        result_list = []
        for rec in self:
            for exam_schedule in rec.exam_schedule_ids:
                students_rec = student_obj.search([("class_id", "=", rec.student_class.id)])
                for student in students_rec:
                    # duplicate check WITHOUT standard_id
                    exam_result_rec = result_obj.search([
                        ("student_id", "=", student.id),
                        ("s_exam_ids", "=", rec.id),
                    ])
                    if exam_result_rec:
                        result_list += exam_result_rec.ids
                        continue

                    rs_dict = {
                        "s_exam_ids": rec.id,
                        "student_id": student.id,
                        "roll_no_id": student.roll_no,
                        "grade_system": rec.grade_system.id,
                        # standard_id comes automatically from related field
                    }

                    exam_line = []
                    timetable = exam_schedule.sudo().timetable_id
                    for line in timetable.sudo().timetable_ids:  # keep if your subjects live here
                        subject = line.subject_id
                        if subject in student.subjects:
                            exam_line.append((0, 0, {
                                "subject_id": subject.id,
                                "minimum_marks": subject.minimum_marks,
                                "maximum_marks": subject.maximum_marks,
                            }))
                    rs_dict["result_ids"] = exam_line
                    result_rec = result_obj.create(rs_dict)
                    result_list.append(result_rec.id)

        return {
            "name": _("Result Info"),
            "type": "ir.actions.act_window",
            "res_model": "exam.result",
            "view_mode": "tree,form",
            "domain": [("id", "in", result_list)],
        }

    # def generate_result(self):
    #     """Method to generate result"""
    #     result_obj = self.env["exam.result"]
    #     student_obj = self.env["op.student"]
    #     result_list = []
    #     for rec in self:
    #         for exam_schedule in rec.exam_schedule_ids:
    #             string = [
    #                 ("class_id", "=", rec.student_class.id)
    #             ]
    #             students_rec = student_obj.search(string)
    #             for student in students_rec:
    #                 string = [
    #                     ("standard_id", "=", student.standard_id.id),
    #                     ("student_id", "=", student.id),
    #                     ("s_exam_ids", "=", rec.id),
    #                 ]
    #                 exam_result_rec = result_obj.search(string)
    #                 if exam_result_rec:
    #                     [result_list.append(res.id) for res in exam_result_rec]
    #                 else:
    #                     rs_dict = {
    #                         "s_exam_ids": rec.id,
    #                         "student_id": student.id,
    #                         "standard_id": student.standard_id.id,
    #                         "roll_no_id": student.roll_no,
    #                         "grade_system": rec.grade_system.id,
    #                     }
    #                     exam_line = []
    #                     timetable = exam_schedule.sudo().timetable_id
    #                     for line in timetable.sudo().timetable_ids:
    #                         subject = line.subject_id
    #                         subject_vals = {
    #                             "subject_id": subject.id,
    #                             "minimum_marks": subject.minimum_marks,
    #                             "maximum_marks": subject.maximum_marks,
    #                         }
    #                         if subject in student.subjects:
    #                             exam_line.append((0, 0, subject_vals))
    #                     rs_dict.update({"result_ids": exam_line})
    #                     result_rec = result_obj.create(rs_dict)
    #                     result_list.append(result_rec.id)
    #     return {
    #         "name": _("Result Info"),
    #         "view_mode": "tree,form",
    #         "res_model": "exam.result",
    #         "type": "ir.actions.act_window",
    #         "string": [("id", "in", result_list)],
    #     }


class ExamScheduleLine(models.Model):
    """Defining model for exam schedule line details."""

    _name = "exam.schedule.line"
    _description = "Exam Schedule Line Details"

    standard_id = fields.Many2one(
        "op.class", "Standard", help="Select Standard"
    )
    timetable_id = fields.Many2one(
        "time.table", "Exam Schedule", help="Enter exam time table"
    )
    exam_id = fields.Many2one("exam.exam", "Exam", help="Enter exam")
    standard_ids = fields.Many2many(
        "standard.standard",
        string="Participant Standards",
        help="Enter standards for the exams",
    )

    @api.onchange("standard_ids")
    def onchange_standard(self):
        """Method to get standard according to the standard selected"""
        standard_ids = []
        for rec in self:
            standard_ids = [std.id for std in rec.standard_ids]
        return {
            "string": {"standard_id": [("standard_id", "in", standard_ids)]}
        }


class AdditionalExam(models.Model):
    """Defining model for additional exam."""

    _name = "additional.exam"
    _description = "additional Exam Information"

    def _compute_color_name(self):
        """Compute method to assign color name"""
        for rec in self:
            rec.color_name = rec.subject_id.id

    name = fields.Char(
        "Additional Exam Name", required=True, help="Name of Exam"
    )
    addtional_exam_code = fields.Char(
        "Exam Code",
        required=True,
        help="Exam Code",
        readonly=True,
        default=lambda obj: obj.env["ir.sequence"].next_by_code(
            "additional.exam"
        ),
    )
    standard_id = fields.Many2one(
        "op.class", "Standard", help="Select standard for exam"
    )
    subject_id = fields.Many2one(
        "op.subject", "Subject Name", help="Select subject for exam"
    )
    exam_date = fields.Date("Exam Date", help="Select exam date")
    maximum_marks = fields.Integer(
        "Maximum Mark", help="Minimum Marks of exam"
    )
    minimum_marks = fields.Integer(
        "Minimum Mark", help="Maximum Marks of Exam"
    )
    weightage = fields.Char("WEIGHTAGE", help="Enter weightage of exam")
    color_name = fields.Integer(
        "Color index of creator",
        compute="_compute_color_name",
        store=False,
        help="Select color",
    )

    @api.constrains("maximum_marks", "minimum_marks")
    def check_marks(self):
        """Method to check marks."""
        if self.minimum_marks > self.maximum_marks:
            raise ValidationError(
                _(
                    """
                    Configure Maximum marks greater than minimum marks!"""
                )
            )


class ExamResult(models.Model):
    """Defining Exam Result."""

    _name = "exam.result"
    _inherit = ["mail.thread", "resource.mixin"]
    _rec_name = "roll_no_id"
    _description = "exam result Information"

    @api.depends(
        "result_ids", "result_ids.obtain_marks", "result_ids.marks_reeval"
    )
    def _compute_total(self):
        """Method to compute total"""
        for rec in self:
            total = 0.0
            if rec.result_ids:
                for line in rec.result_ids:
                    obtain_marks = line.obtain_marks
                    if line.state == "re-evaluation":
                        obtain_marks = line.marks_reeval
                    total += obtain_marks
            rec.total = total

    @api.depends("total")
    def _compute_per(self):
        """Method to compute percentage"""
        total = 0.0
        obtained_total = 0.0
        obtain_marks = 0.0
        per = 0.0
        for result in self:
            for sub_line in result.result_ids:
                if sub_line.state == "re-evaluation":
                    obtain_marks = sub_line.marks_reeval
                else:
                    obtain_marks = sub_line.obtain_marks
                total += sub_line.maximum_marks or 0
                obtained_total += obtain_marks
            if total > 1.0:
                per = (obtained_total / total) * 100
                # if result.grade_system:
                #     for grade_id in result.grade_system.grade_ids:
                #         if (
                #                     per >= grade_id.from_mark
                #             and per <= grade_id.to_mark
                #         ):
                #             result.grade = grade_id.grade or ""
            result.percentage = per

    @api.depends("percentage")
    def _compute_result(self):
        """Method to compute result"""
        for rec in self:
            flag = False
            for grade in rec.result_ids:
                if not grade.grade_line_id.fail:
                    rec.result = "Pass"
                else:
                    flag = True
            if flag:
                rec.result = "Fail"

    @api.depends('result_ids', 'grade_system')
    def _compute_gpa(self):
        '''Method to compute gpa'''
        for rec in self:
            if rec.result_ids:
                nos = len(rec.result_ids)
                total_points = 0
                for r in rec.result_ids:
                    grade = r.grade_line_id.grade
                    for g in rec.grade_system.grade_ids:
                        if grade == g.grade:
                            total_points += g.grade_point
                if total_points > 0:
                    gpa = total_points / nos
                    rec.gpa = round(gpa, 2)
                else:
                    rec.gpa = 0

    s_exam_ids = fields.Many2one(
        "exam.exam", "Examination", required=True, help="Select Exam"
    )
    student_id = fields.Many2one(
        "op.student", "Student Name", required=True, help="Select Student"
    )
    roll_no_id = fields.Integer(
        string="Roll No", readonly=True, help="Enter student roll no."
    )

    # pid = fields.Char(
    #     related="student_id.pid",
    #     string="Student ID",
    #     readonly=True,
    #     help="Student Personal ID No.",
    # )

    # standard_id = fields.Many2one(
    #     "op.class", "Standard", help="Select Standard"
    # )

    standard_id = fields.Many2one(
        'op.class', string='Standard',
        related='s_exam_ids.student_class', store=True, readonly=True
    )

    result_ids = fields.One2many(
        "exam.subject", "exam_id", "Exam Subjects", help="Select exam subjects",
    )

    total = fields.Float(
        compute="_compute_total",
        string="Obtain Total",
        store=True,
        help="Total of marks",
    )
    percentage = fields.Float(
        "Percentage",
        compute="_compute_per",
        store=True,
        help="Percentage Obtained",
    )
    result = fields.Char(
        compute="_compute_result",
        string="Result",
        store=True,
        help="Result Obtained",
    )
    grade = fields.Char(
        "Grade", store=True, help="Grade Obtained"
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirm", "Confirm"),
            ("re-evaluation", "Re-Evaluation"),
            ("re-evaluation_confirm", "Re-Evaluation Confirm"),
            ("done", "Done"),
        ],
        "State",
        readonly=True,
        tracking=True,
        default="draft",
        help="State of the exam",
    )
    color = fields.Integer("Color", help="Color")
    active = fields.Boolean(
        "Active", default=True, help="Activate/Deactivate record"
    )
    grade_system = fields.Many2one(
        "grade.master", "Grade System", help="Grade System selected"
    )
    message_ids = fields.One2many(
        "mail.message",
        "res_id",
        "Messages",
        domain=lambda self: [("model", "=", self._name)],
        auto_join=True,
        help="Messages can entered",
    )
    message_follower_ids = fields.One2many(
        "mail.followers",
        "res_id",
        "Followers",
        domain=lambda self: [("res_model", "=", self._name)],
        help="Select message followers",
    )
    total_attendance = fields.Integer(string="Total Attendance (Days)", default=0)
    present = fields.Integer(string="Present (Days)", default=0)
    remarks = fields.Text(string="Remarks", required=False)
    gpa = fields.Float(string="GPA", compute='_compute_gpa')

    def get_evaluation(self, student_id):
        evaluation_obj = self.env["school.evaluation"]
        evaluations = evaluation_obj.search([("student_id", "=", student_id)])
        return evaluations

    def get_assessment(self, student_id):
        evaluation_obj = self.env["ems.assessment"]
        evaluations = evaluation_obj.search([("student_id", "=", student_id)])
        return evaluations

    def get_assessment_result(self, student_id):
        evaluation_obj = self.env["assessment.result"]
        evaluations = evaluation_obj.search([("student_id", "=", student_id)])
        return evaluations

    def get_signature_data(self):
        signature_obj = self.env["signature.signature"].search([])
        return signature_obj

    @api.model
    def create(self, vals):
        """Inherited the create method to assign the roll no and std"""
        if vals.get("student_id"):
            student_rec = self.env["op.student"].browse(
                vals.get("student_id")
            )
            vals.update(
                {
                    "roll_no_id": student_rec.roll_no,
                    "standard_id": student_rec.standard_id.id,
                }
            )
        return super(ExamResult, self).create(vals)

    def write(self, vals):
        """Inherited the write method to update the roll no and std"""
        if vals.get("student_id"):
            student_rec = self.env["op.student"].browse(
                vals.get("student_id")
            )
            vals.update(
                {
                    "roll_no_id": student_rec.roll_no,
                    "standard_id": student_rec.standard_id.id,
                }
            )
        return super(ExamResult, self).write(vals)

    def unlink(self):
        """Inherited the unlink method to check the state at the deletion."""
        for rec in self:
            if rec.state != "draft":
                raise ValidationError(
                    _(
                        """
                    You can delete record in unconfirm state only!"""
                    )
                )
        return super(ExamResult, self).unlink()

    @api.onchange("student_id")
    def onchange_student(self):
        """Method to get standard and roll no of student selected"""
        if self.student_id:
            self.standard_id = self.student_id.standard_id.id or False
            self.roll_no_id = self.student_id.roll_no or False

    def result_confirm(self):
        """Method to confirm result"""
        for rec in self:
            for line in rec.result_ids:
                if line.maximum_marks == 0:
                    # Check subject marks not greater than maximum marks
                    raise ValidationError(
                        _(
                            """
                        Kindly add maximum marks of subject "%s".
                    """
                        )
                        % (line.subject_id.name)
                    )
                elif line.minimum_marks == 0:
                    raise ValidationError(
                        _(
                            """
                        Kindly add minimum marks of subject "%s".
                    """
                        )
                        % (line.subject_id.name)
                    )
                elif (
                        line.maximum_marks == 0 or line.minimum_marks == 0
                ) and line.obtain_marks:
                    raise ValidationError(
                        _(
                            """
                        Kindly add marks details of subject "%s"!
                    """
                        )
                        % (line.subject_id.name)
                    )
            vals = {
                "grade": rec.grade,
                "percentage": rec.percentage,
                "state": "confirm",
            }
            rec.write(vals)

    def re_evaluation_confirm(self):
        """Method to change state to re_evaluation_confirm"""
        self.state = "re-evaluation_confirm"

    def result_re_evaluation(self):
        """Method to set state to re-evaluation"""
        for rec in self:
            for line in rec.result_ids:
                line.marks_reeval = line.obtain_marks
            rec.state = "re-evaluation"

    def set_done(self):
        """Method to obtain history of student"""
        history_obj = self.env["student.history"]
        for rec in self:
            vals = {
                "student_id": rec.student_id.id,
                "academice_year_id": rec.student_id.year.id,
                "standard_id": rec.standard_id.id,
                "percentage": rec.percentage,
                "result": rec.result,
            }
            history_rec = history_obj.search(
                [
                    ("student_id", "=", rec.student_id.id),
                    ("academice_year_id", "=", rec.student_id.year.id),
                    ("standard_id", "=", rec.standard_id.id),
                ]
            )
            if history_rec:
                history_obj.write(vals)
            elif not history_rec:
                history_obj.create(vals)
            rec.state = "done"


class ExamGradeLine(models.Model):
    """Defining model for Exam Grade Line."""

    _name = "exam.grade.line"
    _description = "Exam Subject Information"
    _rec_name = "standard_id"

    standard_id = fields.Many2one(
        "standard.standard", "Standard", help="Select student standard"
    )
    exam_id = fields.Many2one("exam.result", "Result", help="Select exam")
    grade = fields.Char("Grade", help="Enter grade")


class ExamSubject(models.Model):
    """Defining model for Exam Subject Information."""

    _name = "exam.subject"
    _description = 'Exam Subject Information'
    _rec_name = 'subject_id'

    @api.constrains('subject_id', 'terms', 'obtain_marks', 'marks_reeval')
    def _validate_marks(self):
        for rec in self:
            terms_max = rec.subject_id.terms_maximum_marks
            sba_max = ct_max = (rec.subject_id.maximum_marks * 20) / 100
            ct_max = (rec.subject_id.maximum_marks * 20) / 100
            if rec.obtain_marks > rec.maximum_marks:
                raise ValidationError(_('''The obtained marks
                should not exceed maximum marks!'''))
            if (rec.marks_reeval > rec.maximum_marks):
                raise ValidationError(_('''The revaluation marks
                should not exceed maximum marks!'''))
            if (rec.terms > terms_max):
                raise ValidationError(_('''The terms marks
                should not exceed terms maximum marks!
                N.B: The Terms Maximum Marks is %d''' % terms_max))
            if (rec.ct_marks > ct_max):
                raise ValidationError(_('''The CT marks
                                should not exceed 20%% of maximum marks!
                                N.B: The 20%% of Maximum Marks is %d''' % ct_max))
            if (rec.sba_marks > sba_max):
                raise ValidationError(_('''The S.B.A marks
                                should not exceed 20%% of maximum marks!
                                N.B: The 20%% of Maximum Marks is %d''' % sba_max))

    @api.depends('subject_id')
    def _compute_maximum_marks(self):
        '''Method to compute con total exam marks'''
        for rec in self:
            rec.maximum_marks = rec.subject_id.maximum_marks

    @api.depends('subject_id')
    def _compute_minimum_marks(self):
        '''Method to compute con total exam marks'''
        for rec in self:
            rec.minimum_marks = rec.subject_id.minimum_marks

    @api.depends('total_exam_marks')
    def _compute_con_total_exam_marks(self):
        '''Method to compute con total exam marks'''
        for rec in self:
            rec.con_total_marks = rec.total_exam_marks * .8 if rec.total_exam_marks > 0 else 0

    @api.depends('sba_marks', 'ct_marks', 'terms')
    def _compute_obtain_marks(self):
        '''Method to compute obtain marks'''
        for rec in self:
            additional_marks = rec.sba_marks + rec.ct_marks
            rec.obtain_marks = round(rec.terms + additional_marks)

    # @api.depends('sba_marks', 'ct_marks', 'con_total_marks')
    # def _compute_obtain_marks(self):
    #     '''Method to compute obtain marks'''
    #     for rec in self:
    #         additional_marks = rec.sba_marks + rec.ct_marks
    #         rec.obtain_marks = round(rec.con_total_marks + additional_marks)
    #         rec.obtain_marks = round(rec.con_total_marks + additional_marks)

    def highest_mark(self, exam_id, subject_id):
        s_exam_ids = self.exam_id.s_exam_ids.id
        standard_id = self.exam_id.standard_id.id
        se_obj = self.env['exam.result'].search([('s_exam_ids', '=', s_exam_ids), ('standard_id', '=', standard_id)])
        marks = []
        obj = self.env['exam.subject'].search(
            [('subject_id', '=', subject_id), ('exam_id', 'in', [a.id for a in se_obj])])
        for o in obj:
            marks.append(o.obtain_marks)
        return max(marks) if len(marks) > 0 else 0

    @api.depends('exam_id', 'subject_id')
    def _compute_highest_marks(self):
        for rec in self:
            marks = []
            exam_id = rec.exam_id.id
            subject_id = rec.subject_id.id
            rec.highest_marks = self.highest_mark(exam_id, subject_id)
            # obj = rec.env['exam.subject'].search([('exam_id', '=', exam_id)])
            # # print(obj)
            # for o in obj:
            #     marks.append(o.obtain_marks)
            # rec.highest_marks = max(marks) if len(marks) > 0 else 0

    @api.depends('obtain_marks', 'maximum_marks')
    def _compute_total_per(self):
        for rec in self:
            max_marks = rec.maximum_marks
            obtain_marks = rec.obtain_marks
            if max_marks != 0:
                rec.total_percentage = (100 * obtain_marks) / max_marks
            else:
                rec.total_percentage = 0

    # def _compute_total_per(self):
    #     for rec in self:
    #         max_marks = rec.maximum_marks
    #         obtain_marks = rec.obtain_marks
    #         rec.total_percentage = (100 * obtain_marks) / max_marks

    # @api.depends('exam_id', 'total_percentage', 'marks_reeval')
    # def _compute_grade(self):
    #     '''Method to compute grade after re-evaluation'''
    #     for rec in self:
    #         marks_per = rec.total_percentage
    #         marks_reeval = rec.marks_reeval
    #         grade_lines = rec.exam_id.grade_system.grade_ids
    #         if (rec.exam_id and rec.exam_id.student_id and grade_lines):
    #             flag = False
    #             for grade_id in grade_lines:
    #                 if not marks_reeval:
    #                     if marks_per >= grade_id.from_mark and marks_per <= grade_id.to_mark:
    #                         rec.grade_line_id = grade_id
    #                         flag = True
    #                 if marks_reeval:
    #                     if marks_reeval >= grade_id.from_mark and marks_reeval <= grade_id.to_mark:
    #                         rec.grade_line_id = grade_id
    #                         flag = True
    #             if not flag:
    #                 raise ValidationError(_('''Obtain marks percentage is
    #                 out of range according to
    #                 selected grading system.
    #                 Please ensure the marks or grading system'''))
    # if rec.total_percentage and rec.marks_reeval <= 0.0:
    #     b_id = rec.total_percentage <= grade_id.to_mark
    #     if (rec.total_percentage >= grade_id.from_mark and b_id):
    #         rec.grade_line_id = grade_id
    # if not rec.total_percentage and rec.marks_reeval <= 0.0:
    #     b_id = rec.total_percentage <= grade_id.to_mark
    #     if (rec.total_percentage >= grade_id.from_mark and b_id):
    #         rec.grade_line_id = grade_id
    # if rec.marks_reeval and rec.total_percentage >= 0.0:
    #     r_id = rec.marks_reeval <= grade_id.to_mark
    #     if (rec.marks_reeval >= grade_id.from_mark and r_id):
    #         rec.grade_line_id = grade_id

    # @api.depends('exam_id', 'obtain_marks', 'marks_reeval')
    # def _compute_grade(self):
    #     '''Method to compute grade after re-evaluation'''
    #     for rec in self:
    #         grade_lines = rec.exam_id.grade_system.grade_ids
    #         if (rec.exam_id and rec.exam_id.student_id and grade_lines):
    #             for grade_id in grade_lines:
    #                 if rec.obtain_marks and rec.marks_reeval <= 0.0:
    #                     b_id = rec.obtain_marks <= grade_id.to_mark
    #                     if (rec.obtain_marks >= grade_id.from_mark and b_id):
    #                         rec.grade_line_id = grade_id
    #                 if not rec.obtain_marks and rec.marks_reeval <= 0.0:
    #                     b_id = rec.obtain_marks <= grade_id.to_mark
    #                     if (rec.obtain_marks >= grade_id.from_mark and b_id):
    #                         rec.grade_line_id = grade_id
    #                 if rec.marks_reeval and rec.obtain_marks >= 0.0:
    #                     r_id = rec.marks_reeval <= grade_id.to_mark
    #                     if (rec.marks_reeval >= grade_id.from_mark and r_id):
    #                         rec.grade_line_id = grade_id

    exam_id = fields.Many2one('exam.result', 'Result')
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirm'),
                              ('re-evaluation', 'Re-Evaluation'),
                              ('re-evaluation_confirm',
                               'Re-Evaluation Confirm')],
                             related='exam_id.state', string="State")
    subject_id = fields.Many2one("op.subject", "Subject Name")
    obtain_marks = fields.Float("Obtain Marks", compute='_compute_obtain_marks', store=True)
    minimum_marks = fields.Float("Minimum Marks",
                                 help="Minimum Marks of subject", compute='_compute_minimum_marks')
    maximum_marks = fields.Float("Maximum Marks",
                                 help="Maximum Marks of subject", compute='_compute_maximum_marks')
    # cq_marks = fields.Float("CQ Marks")
    # mcq_marks = fields.Float("MCQ Marks")
    # practical_marks = fields.Float("Practical Marks")
    # total_exam_marks = fields.Float("Total", compute='_compute_total_exam_marks', store=True)
    # con_total_marks = fields.Float("Con. Total", compute='_compute_con_total_exam_marks', store=True)
    # total_obtain_marks = fields.Float("Total Marks", group_operator="avg")
    sba_marks = fields.Float("S.B.A")
    ct_marks = fields.Float("CT")
    terms = fields.Float("Terms")
    c_assessment = fields.Float("Continuous Assessment")
    s_assessment = fields.Float("Summative Assessment")
    total_percentage = fields.Float("Percentage", compute='_compute_total_per', store=True)
    marks_reeval = fields.Float("Marks After Re-evaluation",
                                help="Marks Obtain after Re-evaluation")
    highest_marks = fields.Float("Highest Marks", compute='_compute_highest_marks')
    grade_line_id = fields.Many2one('grade.line', "Grade")


class AdditionalExamResult(models.Model):
    """Defining model for Additional Exam Result."""

    _name = "additional.exam.result"
    _description = "subject result Information"
    _rec_name = "roll_no_id"

    @api.depends("a_exam_id", "obtain_marks")
    def _compute_student_result(self):
        """Method to compute result of student"""
        for rec in self:
            if rec.a_exam_id and rec.a_exam_id:
                if rec.a_exam_id.minimum_marks < rec.obtain_marks:
                    rec.result = "Pass"
                else:
                    rec.result = "Fail"

    a_exam_id = fields.Many2one(
        "additional.exam",
        "Additional Examination",
        required=True,
        help="Select Additional Exam",
    )
    student_id = fields.Many2one(
        "op.student", "Student Name", required=True, help="Select Student"
    )
    roll_no_id = fields.Integer(
        "Roll No", readonly=True, help="Student rol no."
    )

    standard_id = fields.Many2one(
        "op.class", "Standard", readonly=True, help="School Standard"
    )
    obtain_marks = fields.Float("Obtain Marks", help="Marks obtain in exam")
    result = fields.Char(
        compute="_compute_student_result",
        string="Result",
        help="Result Obtained",
        store=True,
    )
    active = fields.Boolean(
        "Active", default=True, help="Activate/Deactivate record"
    )

    def _update_student_vals(self, vals):
        """This is the common method to update student
        record at creation and updation of the exam record"""
        student_rec = self.env["op.student"].browse(
            vals.get("student_id")
        )
        vals.update(
            {
                "roll_no_id": student_rec.roll_no,
                "standard_id": student_rec.standard_id.id,
                # "teacher_id": student_rec.standard_id.user_id.id,
            }
        )

    @api.model
    def create(self, vals):
        """Override create method to get roll no and standard"""
        if vals.get("student_id"):
            self._update_student_vals(vals)
        return super(AdditionalExamResult, self).create(vals)

    def write(self, vals):
        """Override write method to get roll no and standard"""
        if vals.get("student_id"):
            self._update_student_vals(vals)
        return super(AdditionalExamResult, self).write(vals)

    @api.onchange("student_id")
    def onchange_student(self):
        """ Method to get student roll no and standard by selecting student"""
        self.standard_id = self.student_id.standard_id.id
        self.roll_no_id = self.student_id.roll_no

    @api.constrains("obtain_marks")
    def _validate_obtain_marks(self):
        """Constraint to check obtain marks respective maximum marks"""
        if self.obtain_marks > self.a_exam_id.subject_id.maximum_marks:
            raise ValidationError(
                _(
                    """
                The obtained marks should not extend maximum marks!"""
                )
            )
