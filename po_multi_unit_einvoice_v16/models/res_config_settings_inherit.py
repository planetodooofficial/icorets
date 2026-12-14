from odoo import models, _
from odoo.exceptions import UserError


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    def l10n_in_edi_test(self):
        # Also register the company login as a service (kept from v16 behaviour), then run standard check.
        if self.l10n_in_edi_username:
            service = self.env['po.einvoice.service'].search([('gstn_username', '=', self.l10n_in_edi_username)], limit=1)
            if not service:
                self.env['po.einvoice.service'].create({
                    'partner_id': self.company_id.partner_id.id,
                    'gstin': self.company_id.vat,
                    'gstn_username': self.l10n_in_edi_username,
                    'gstn_password': self.l10n_in_edi_password,
                })
        return super().l10n_in_edi_test()
