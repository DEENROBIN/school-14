from datetime import datetime
import calendar
from dateutil.relativedelta import relativedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import email_split

class NoticeBoard(models.Model):
    """Defining studen news."""

    _name ='op.notice'
    _description = 'Student Notice Board'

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

    def send_notice_emails(self):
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
        template = self.env.ref('ems_notice_board.email_template_op_notice_board')

        # Construct email values
        email_values = {
            'email_to': ','.join(email_to),
        }

        # Send email to selected recipients
        template.send_mail(self.id, email_values=email_values)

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
    #         raise UserError(_('Please select either a "class" or the "General" option.'))
    #
    #     # Construct the body of the email including attachment link
    #     body_html = """
    #         <p><strong>{}</strong></p>
    #         <p>{}</p>
    #         <p>Regards,<br/>{}</p>
    #         """.format(self.title, self.description, self.env.user.company_id.name)
    #
    #     if self.attachment:
    #         attachment_link = '/web/content/op.notice.board/{}/attachment'.format(self.id)
    #         body_html += '<p><a href="{}">Download Attachment</a></p>'.format(attachment_link)
    #
    #     # Get email template
    #     template = self.env.ref('ems_notice_board.email_template_op_notice_board')
    #
    #     # Send email to selected recipients
    #     for email in email_to:
    #         template.with_context(body_html=body_html).send_mail(self.id, email_values={'email_to': email})




