from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ConfigEinvLogins(models.TransientModel):
    _name = 'config.einv.logins'
    _description = "Configure E-Invoice Logins"

    def _get_invoices(self):
        if self.env.context.get('active_model') != 'account.move':
            return self.env['account.move']
        return self.env['account.move'].sudo().browse(self.env.context.get('active_ids') or [])

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        invoices = self._get_invoices()
        if invoices:
            journals = invoices.journal_id
            if len(journals) > 1:
                raise UserError(_("Please select all the invoices of same journal"))
            if 'partner_id' in fields_list and journals.l10n_in_gstin_partner_id:
                res['partner_id'] = journals.l10n_in_gstin_partner_id.id
        return res

    partner_id = fields.Many2one('res.partner', 'GSTN Partner', domain=[('vat', '!=', False)])
    gstn_username = fields.Char('Username')
    gstn_password = fields.Char('Password')
    save_password = fields.Boolean('Save Password')
    hide_cred = fields.Boolean(compute='compute_hide_cred')
    hide_cred_group = fields.Boolean("Hide Cred Group")

    @api.depends('partner_id')
    def compute_hide_cred(self):
        invoices = self._get_invoices()
        gstin_partner = invoices[:1].journal_id.l10n_in_gstin_partner_id
        service = gstin_partner and self.env['po.einvoice.service'].search([('partner_id', '=', gstin_partner.id)], limit=1)
        for rec in self:
            rec.hide_cred = bool(service)
            rec.hide_cred_group = bool(service)

    @api.onchange('partner_id')
    def onchange_gstin(self):
        if self.partner_id:
            service = self.env['po.einvoice.service'].search([('partner_id', '=', self.partner_id.id)], limit=1)
            if service:
                self.gstn_username = service.gstn_username
                self.gstn_password = service.gstn_password

    def push_to_post_einv(self):
        invoices = self._get_invoices()
        message = ""
        to_send = self.env['account.move']
        for inv in invoices:
            if inv.l10n_in_edi_status in ('sent', 'cancelled'):
                message += "\n%s : %s," % (inv.name, inv.l10n_in_edi_status)
            else:
                self.register_service(inv)
                to_send |= inv
        if to_send:
            to_send._po_submit_einvoice()
        if message:
            raise UserError(_("Submitted/Cancelled are discarded from E-Invoice processing, "
                              "below are the discarded invoices with status:") + message)
        return True

    def register_service(self, invoice):
        if self.hide_cred:
            invoice.service_id = invoice._po_get_einvoice_service()
            return
        service = self.env['po.einvoice.service'].search([
            ('partner_id', '=', self.partner_id.id),
            ('gstn_username', '=', self.gstn_username),
        ], limit=1)
        if not service:
            service = self.env['po.einvoice.service'].create({
                'partner_id': self.partner_id.id,
                'gstn_username': self.gstn_username,
                'gstin': self.partner_id.vat,
                'company_id': invoice.company_id.id,
            })
        if self.save_password:
            service.setup(self.gstn_password)
        else:
            # use the password for this session only
            service._authenticate(self.gstn_password)
        invoice.service_id = service.id
