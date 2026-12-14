from odoo import fields, models


class AccountJournal(models.Model):
    _inherit = "account.journal"

    # Removed from standard l10n_in in Odoo 17+; still used by the multi-GSTIN setup.
    l10n_in_gstin_partner_id = fields.Many2one("res.partner", string="GSTIN Unit", ondelete="restrict")
    interbranch = fields.Boolean("Inter Branch", copy=False)
