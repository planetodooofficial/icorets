from odoo import fields, models


class AccountFiscalPosition(models.Model):
    _inherit = 'account.fiscal.position'

    # only fields of po_accounting_v16 not already defined in gts_account / multiunit_accounting
    state = fields.Selection([('inter', 'Inter'), ('intra', 'Intra')], string='state')
    gstin_unit = fields.Many2one('res.partner', string='GSTIN Unit')
