from odoo import http
from odoo.http import request
import json

class FNEAPIController(http.Controller):

    @http.route('/fne/api/invoice/status', type='json', auth='none', methods=['GET'])
    def get_system_status(self):
        """Retourne le statut du système FNE"""
        config = request.env['fne.config'].sudo().get_fne_config()
        return {
            'configured': bool(config),
            'environment': config.environment if config else None,
            'sticker_balance': config.sticker_balance if config else 0
        }