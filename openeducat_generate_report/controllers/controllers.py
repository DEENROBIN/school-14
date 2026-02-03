# -*- coding: utf-8 -*-
# from odoo import http


# class OpeneducatGenerateReport(http.Controller):
#     @http.route('/openeducat_generate_report/openeducat_generate_report/', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/openeducat_generate_report/openeducat_generate_report/objects/', auth='public')
#     def list(self, **kw):
#         return http.request.render('openeducat_generate_report.listing', {
#             'root': '/openeducat_generate_report/openeducat_generate_report',
#             'objects': http.request.env['openeducat_generate_report.openeducat_generate_report'].search([]),
#         })

#     @http.route('/openeducat_generate_report/openeducat_generate_report/objects/<model("openeducat_generate_report.openeducat_generate_report"):obj>/', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('openeducat_generate_report.object', {
#             'object': obj
#         })
