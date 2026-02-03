# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
import base64
import mimetypes


class MaterialAPI(http.Controller):

    # 🧩 Public route to view material file (PDF/Image direct, others via viewer)
    @http.route('/public/materials/view/<int:line_id>', type='http', auth='public', csrf=False)
    def public_material_view(self, line_id, **kw):
        line = request.env['material.line'].sudo().browse(line_id)
        if not line or not line.attachment:
            return request.not_found()

        file_data = base64.b64decode(line.attachment)

        ir_att = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'material.line'),
            ('res_id', '=', line.id)
        ], limit=1)

        mimetype = (
            ir_att.mimetype
            if ir_att and ir_att.mimetype
            else mimetypes.guess_type(ir_att.name if ir_att else line.file_name)[0]
            or 'application/octet-stream'
        )

        headers = [
            ('Content-Type', mimetype),
            ('Content-Disposition', 'inline'),
        ]
        return request.make_response(file_data, headers)

    # 🧩 Public route to DOWNLOAD material file
    @http.route('/public/materials/download/<int:line_id>', type='http', auth='public', csrf=False)
    def public_material_download(self, line_id, **kw):
        line = request.env['material.line'].sudo().browse(line_id)
        if not line or not line.attachment:
            return request.not_found()

        file_data = base64.b64decode(line.attachment)

        ir_att = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'material.line'),
            ('res_id', '=', line.id)
        ], limit=1)

        filename = ir_att.name if ir_att else (line.file_name or "material.file")
        mimetype = ir_att.mimetype if ir_att else "application/octet-stream"

        headers = [
            ('Content-Type', mimetype),
            ('Content-Disposition', f'attachment; filename="{filename}"')
        ]
        return request.make_response(file_data, headers)

    # 📘 API: list all materials for student PID
    @http.route('/api/materials/<string:pid>', type='json', auth='public', csrf=False)
    def get_materials_by_pid(self, pid, **kw):

        student = request.env['op.student'].sudo().search([('pid', '=', pid)], limit=1)
        if not student:
            return {'error': 'No student found for this PID'}

        materials = request.env['class.material'].sudo().search([
            ('class_id', '=', student.class_id.id)
        ], order='subject_id asc')

        base_url = request.env['ir.config_parameter'].sudo().get_param(
            'web.base.url'
        ).rstrip('/')

        grouped_materials = []

        for mat in materials:
            subject = mat.subject_id.name or 'Uncategorized'

            lines = request.env['material.line'].sudo().search([
                ('class_material_id', '=', mat.id)
            ])

            line_list = []
            for line in lines:
                ir_att = request.env['ir.attachment'].sudo().search([
                    ('res_model', '=', 'material.line'),
                    ('res_id', '=', line.id)
                ], limit=1)

                mimetype = (
                    ir_att.mimetype
                    if ir_att and ir_att.mimetype
                    else mimetypes.guess_type(line.file_name)[0]
                    or 'application/octet-stream'
                )

                view_url = f"{base_url}/public/materials/view/{line.id}"
                download_url = f"{base_url}/public/materials/download/{line.id}"

                # ✅ Google Docs Viewer for non-PDF / non-image
                viewer_url = None
                if not mimetype.startswith('image/') and mimetype != 'application/pdf':
                    viewer_url = (
                        "https://docs.google.com/gview?embedded=true&url=" + view_url
                    )

                line_list.append({
                    'id': line.id,
                    'topic': line.topic,
                    'file_name': ir_att.name if ir_att else line.file_name,
                    'mimetype': mimetype,
                    'is_image': mimetype.startswith('image/'),
                    'is_pdf': mimetype == 'application/pdf',
                    'viewer_url': viewer_url,     # ✅ IMPORTANT
                    'view_url': view_url,
                    'download_url': download_url,
                })

            grouped_materials.append({
                'class': mat.class_id.display_name,
                'subject': subject,
                'teacher': mat.teacher_id.name,
                'materials': line_list,
            })

        return {
            'pid': pid,
            'student': {
                'id': student.id,
                'name': student.name,
                'email': student.email or '',
                'phone': student.mobile or '',
                'class': student.class_id.display_name,
            },
            'materials': grouped_materials,
        }
