from odoo import fields, models


class AccountJournal(models.Model):
    _inherit = "account.journal"

    # Field existed in Odoo 16 l10n_in; removed from standard in 17+. Kept for the multi-GSTIN setup.
    l10n_in_gstin_partner_id = fields.Many2one(
        "res.partner",
        string="GSTIN Unit",
        ondelete="restrict",
        help="GSTIN related to this journal. If empty then consider as company GSTIN.",
    )
