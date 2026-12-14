
from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    is_composition = fields.Boolean(
        string="Composition Product",
        help="Check this if product is under comosition for GSTR3B"
    )
