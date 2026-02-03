from odoo import models, api, _
import logging
import re
_logger = logging.getLogger(__name__)


class WSMAssignment(models.Model):
    _inherit = 'wsm.assignment'

    @api.model
    def create(self, vals):
        # Create the assignment record
        assignment = super().create(vals)

        # Fetch all students in the class of the assignment
        students = self.env['op.student'].search([('class_id', '=', assignment.class_id.id)])

        # Send notification to each student
        for student in students:
            if student.user_id and student.user_id.fcm_token:  # Ensure user has FCM token
                student.user_id.push_notify(
                    title="New Assignment Available",
                    body=f"Assignment: {assignment.name} has been published for your class.",
                    data={
                        "type": "assignment",
                        "assignment_id": assignment.id,
                        "class_id": assignment.class_id.id
                    }
                )

        return assignment

class ExamResult(models.Model):
    _inherit = 'exam.result'

    def write(self, vals):
        # Update the exam result
        res = super().write(vals)

        # Send push notification when exam result is confirmed
        if vals.get('state') == 'confirm':
            for result in self:
                if result.student_id.user_id and result.student_id.user_id.fcm_token:
                    result.student_id.user_id.push_notify(
                        title="Exam Result Published",
                        body="Your exam result is now available",
                        data={
                            "type": "exam_result",
                            "exam_id": result.id
                        }
                    )
        return res

class AttendanceLine(models.Model):
    _inherit = 'dsl.attendance.line'

    @api.model
    def create(self, vals):
        # Create the attendance line
        line = super().create(vals)

        # Send notification to the student when their attendance is marked
        if line.student_id.user_id and line.student_id.user_id.fcm_token:
            line.student_id.user_id.push_notify(
                title="Attendance Update",
                body=f"Your attendance for {line.attendance_date} has been recorded as {line.status}",
                data={
                    "type": "attendance",
                    "date": str(line.attendance_date),
                    "status": line.status
                }
            )
        return line

class OpNoticeBoard(models.Model):
    _inherit = 'op.notice.board'

    @api.model
    def create(self, vals):
        notice = super().create(vals)

        # Get all students related to the selected classes
        if notice.general:
            students = self.env['op.student'].search([])  # All students
        else:
            students = self.env['op.student'].search([
                ('class_id', 'in', notice.class_ids.ids)  # Search for students in multiple classes
            ])

        # Notify each student
        for student in students:
            if student.user_id and student.user_id.fcm_token:
                student.user_id.push_notify(
                    title="New Notice Published",
                    body=notice.subject or "A new notice has been posted for your class",
                    data={
                        "type": "notice",
                        "notice_id": notice.id,
                        "class_ids": notice.class_ids.ids  # Send multiple class ids
                    }
                )

        return notice

# class AccountMove(models.Model):
#     _inherit = 'account.move'
#
#     @api.model
#     def create(self, vals):
#         # Create the invoice record
#         move = super().create(vals)
#
#         # Check if the invoice is for a student and the student has a user associated with them
#         if move.invoice_line_ids:
#             student = move.invoice_line_ids[0].sale_line_id.order_id.student_id
#             if student and student.user_id and student.user_id.fcm_token:
#                 student.user_id.push_notify(
#                     title="New Invoice Generated",
#                     body=f"An invoice ({move.name}) has been generated for your payment.",
#                     data={
#                         "type": "invoice",
#                         "invoice_id": move.id,
#                         "student_id": student.id
#                     }
#                 )
#         return move


class ClassMaterial(models.Model):
    _inherit = 'class.material'

    @api.model
    def create(self, vals):
        # Create the material record
        material = super().create(vals)

        # Notify students of the newly uploaded material
        students = self.env['op.student'].search([('class_id', '=', material.class_id.id)])
        for student in students:
            if student.user_id and student.user_id.fcm_token:
                student.user_id.push_notify(
                    title="New Material Uploaded",
                    body=f"New study material has been uploaded for your class {material.class_id.name}.",
                    data={
                        "type": "class_material",
                        "material_id": material.id,
                        "class_id": material.class_id.id
                    }
                )
        return material

class CtMarkRun(models.Model):
    _inherit = 'ems.ct.mark.run'

    def write(self, vals):
        # Update the CT result record
        res = super().write(vals)

        # Send push notification when the CT result is confirmed
        if vals.get('state') == 'confirm':  # Adjust condition based on your needs
            for ct in self:
                if ct.student_id.user_id and ct.student_id.user_id.fcm_token:
                    ct.student_id.user_id.push_notify(
                        title="CT Exam Result Published",
                        body=f"Your CT result for {ct.exam_name} is now available.",
                        data={
                            "type": "ct_exam_result",
                            "ct_exam_id": ct.id,
                            "student_id": ct.student_id.id
                        }
                    )
        return res

class ClassRoutine(models.Model):
    _inherit = 'class.routine'

    @api.model
    def create(self, vals):
        # Create the routine record
        routine = super().create(vals)

        # Notify students of the updated routine for their class
        students = self.env['op.student'].search([('class_id', '=', routine.class_id.id)])
        for student in students:
            if student.user_id and student.user_id.fcm_token:
                student.user_id.push_notify(
                    title="Class Routine Updated",
                    body=f"The routine for your class {routine.class_id.name} has been updated.",
                    data={
                        "type": "class_routine",
                        "routine_id": routine.id,
                        "class_id": routine.class_id.id
                    }
                )
        return routine
