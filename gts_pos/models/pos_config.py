# -*- coding: utf-8 -*-
from odoo import fields, models


class PosConfig(models.Model):
    _inherit = 'pos.config'

    enable_pos_sale_api = fields.Boolean(
        string='Enable POS Sale Details API',
        default=False,
        help='Allow fetching POS sale details by date via the /api/pos/sales HTTP API.',
    )
    pos_sale_api_token = fields.Char(
        string='POS Sale API Key',
        help='Optional API key. If set, callers must pass it via X-API-Key header or api_key parameter.',
    )
