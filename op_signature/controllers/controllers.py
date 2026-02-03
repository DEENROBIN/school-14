# -*- coding: utf-8 -*-
# from odoo import http


# class Signature(http.Controller):
#     @http.route('/signature/signature/', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/signature/signature/objects/', auth='public')
#     def list(self, **kw):
#         return http.request.render('signature.listing', {
#             'root': '/signature/signature',
#             'objects': http.request.env['signature.signature'].search([]),
#         })

#     @http.route('/signature/signature/objects/<model("signature.signature"):obj>/', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('signature.object', {
#             'object': obj
#         })
