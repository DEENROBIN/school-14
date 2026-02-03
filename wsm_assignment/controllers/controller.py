import base64
from odoo import http
from odoo.http import request

class AttachmentController(http.Controller):


    @http.route('/attachment/view/<int:attachment_id>', type='http', auth='user')
    def attachment_view_inline(self, attachment_id, **kwargs):
        attachment = request.env['ir.attachment'].browse(attachment_id).exists()
        if not attachment:
            return request.not_found()

        file_content = base64.b64decode(attachment.datas or b"")
        headers = [
            ('Content-Type', attachment.mimetype or 'application/octet-stream'),
            ('Content-Disposition', f'inline; filename="{attachment.name}"')
        ]
        return request.make_response(file_content, headers=headers)
