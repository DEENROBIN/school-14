import base64
import json

from odoo import http, api, SUPERUSER_ID
from odoo.http import request, _logger, Response


def _generate_image_path(model, id, field):
    base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
    path = "{}/web/image/path?model={}&id={}&field={}".format(base_url, model, str(id), field)
    return path