# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging
import json

_logger = logging.getLogger(__name__)


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Firebase configuration fields
    firebase_server_key = fields.Char(string='Firebase Server Key')
    firebase_api_url = fields.Char(string='Firebase API URL', default='https://fcm.googleapis.com/fcm/send')
    firebase_project_id = fields.Char(string='Firebase Project ID')
    firebase_sender_id = fields.Char(string='Firebase Sender ID')
    firebase_service_account = fields.Text(string='Firebase Service Account (JSON)',
                                          help='Paste the content of your service account JSON file here')

    @api.model
    def get_values(self):
        """Load Firebase configuration from system parameters"""
        res = super(ResConfigSettings, self).get_values()
        IrConfigSudo = self.env['ir.config_parameter'].sudo()
        res.update(
            firebase_server_key=IrConfigSudo.get_param('firebase.server_key'),
            firebase_api_url=IrConfigSudo.get_param('firebase.api_url', 'https://fcm.googleapis.com/fcm/send'),
            firebase_project_id=IrConfigSudo.get_param('firebase.project_id'),
            firebase_sender_id=IrConfigSudo.get_param('firebase.sender_id'),
            firebase_service_account=IrConfigSudo.get_param('firebase.service_account'),
        )
        return res

    def set_values(self):
        """Save Firebase configuration to system parameters"""
        super(ResConfigSettings, self).set_values()
        IrConfigSudo = self.env['ir.config_parameter'].sudo()
        IrConfigSudo.set_param('firebase.server_key', self.firebase_server_key or '')
        IrConfigSudo.set_param('firebase.api_url', self.firebase_api_url or 'https://fcm.googleapis.com/fcm/send')
        IrConfigSudo.set_param('firebase.project_id', self.firebase_project_id or '')
        IrConfigSudo.set_param('firebase.sender_id', self.firebase_sender_id or '')
        IrConfigSudo.set_param('firebase.service_account', self.firebase_service_account or '')
