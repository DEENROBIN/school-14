# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
from odoo.tools import html2plaintext
import base64
import mimetypes


class NoticeBoardAPIController(http.Controller):

    # ---------------------------------------------------------
    # 📄 PUBLIC: View notice attachment (PDF/Image)
    # ---------------------------------------------------------
    @http.route(
        '/public/notices/view/<int:notice_id>',
        type='http', auth='public', csrf=False
    )
    def public_notice_view(self, notice_id, **kw):
        notice = request.env['op.notice.board'].sudo().browse(notice_id)
        if not notice.exists() or not notice.attachment:
            return request.not_found()

        file_data = base64.b64decode(notice.attachment)

        mimetype = 'application/octet-stream'
        filename = 'notice.file'

        ir_att = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'op.notice.board'),
            ('res_id', '=', notice.id),
            ('res_field', '=', 'attachment')
        ], limit=1)

        if ir_att:
            mimetype = ir_att.mimetype or mimetypes.guess_type(ir_att.name)[0]
            filename = ir_att.name

        headers = [
            ('Content-Type', mimetype),
            ('Content-Disposition', f'inline; filename="{filename}"')
        ]
        return request.make_response(file_data, headers)

    # ---------------------------------------------------------
    # 📥 PUBLIC: Download notice attachment
    # ---------------------------------------------------------
    @http.route(
        '/public/notices/download/<int:notice_id>',
        type='http', auth='public', csrf=False
    )
    def public_notice_download(self, notice_id, **kw):
        notice = request.env['op.notice.board'].sudo().browse(notice_id)
        if not notice.exists() or not notice.attachment:
            return request.not_found()

        file_data = base64.b64decode(notice.attachment)

        filename = 'notice.file'
        mimetype = 'application/octet-stream'

        ir_att = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'op.notice.board'),
            ('res_id', '=', notice.id),
            ('res_field', '=', 'attachment')
        ], limit=1)

        if ir_att:
            filename = ir_att.name
            mimetype = ir_att.mimetype or mimetypes.guess_type(filename)[0]

        headers = [
            ('Content-Type', mimetype),
            ('Content-Disposition', f'attachment; filename="{filename}"')
        ]
        return request.make_response(file_data, headers)

    # ---------------------------------------------------------
    # 📘 JSON API: Notice Board by Student PID
    # ---------------------------------------------------------
    @http.route(
        '/api/notice_board/<string:pid>',
        type='json', auth='public', methods=['GET'], csrf=False
    )
    def get_notice_board_by_pid(self, pid, **kw):

        student = request.env['op.student'].sudo().search(
            [('pid', '=', pid)], limit=1
        )
        if not student:
            return {'success': False, 'error': 'No student found'}

        domain = [
            '|',
            ('class_id', '=', student.class_id.id if student.class_id else False),
            ('general', '=', True),
        ]

        notices = request.env['op.notice.board'].sudo().search(
            domain, order='date desc, id desc'
        )

        base_url = request.env['ir.config_parameter'].sudo() \
            .get_param('web.base.url').rstrip('/')

        def fmt_date(d):
            if not d:
                return {}
            return {
                'iso': d.strftime('%Y-%m-%d'),
                'label': d.strftime('%d %B'),
                'month': d.strftime('%B'),
                'year': d.strftime('%Y')
            }

        data = []
        for n in notices:
            date_info = fmt_date(n.date)
            has_attachment = bool(n.attachment)

            data.append({
                'id': n.id,
                'subject': n.subject or '',
                'description': html2plaintext(n.description_id or ''),
                'date': date_info.get('iso'),
                'date_label': date_info.get('label'),
                'month': date_info.get('month'),
                'year': date_info.get('year'),

                'general': bool(n.general),
                'class_id': n.class_id.id if n.class_id else False,
                'class_name': n.class_id.name if n.class_id else '',

                # ✅ Material-style attachment URLs
                'has_attachment': has_attachment,
                'view_url': (
                    f'{base_url}/public/notices/view/{n.id}'
                    if has_attachment else ''
                ),
                'download_url': (
                    f'{base_url}/public/notices/download/{n.id}'
                    if has_attachment else ''
                ),
            })

        return {
            'success': True,
            'pid': pid,
            'student': {
                'id': student.id,
                'name': student.name,
                'class': student.class_id.name if student.class_id else '',
            },
            'total_notices': len(data),
            'notice_board': data,
        }
