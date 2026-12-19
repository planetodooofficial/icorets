# -*- coding: utf-8 -*-
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pos_enable_pos_sale_api = fields.Boolean(
        related='pos_config_id.enable_pos_sale_api',
        readonly=False,
    )
    pos_sale_api_token = fields.Char(
        related='pos_config_id.pos_sale_api_token',
        readonly=False,
    )
