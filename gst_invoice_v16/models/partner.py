from odoo import api, fields, models, _


class Partner(models.Model):
    _inherit = "res.partner"

    @api.depends('vat')
    def _compute_partner_type(self):
        for rec in self:
            if rec.country_id.code == 'IN':
                if rec.vat:
                    rec.partner_type = 'B2B'
                else:
                    rec.partner_type = 'B2BUR'
            else:
                rec.partner_type = 'IMPORT'

    partner_type = fields.Selection([('B2B', 'B2B'), ('B2BUR', 'B2BUR'), ('IMPORT', 'IMPS/IMPG')],
                                    string='Partner Type', copy=False,
                                    compute='_compute_partner_type',
                                    help="""
                                        * B2B : B2B Supplies.
                                        * B2BUR : Inward supplies from unregistered Supplier.
                                        * IMPORT : Import of Services/Goods.
                                    """)
