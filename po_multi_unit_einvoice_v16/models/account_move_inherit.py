import json
from datetime import datetime

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AccountMoveInherited(models.Model):
    _inherit = "account.move"

    service_id = fields.Many2one('po.einvoice.service', copy=False)
    transaction_id = fields.Many2one('po.einvoice.transact', "E-Invoice Transaction", copy=False)
    is_submit_einvoice = fields.Boolean("Is Submit E-Invoice", compute="_compute_is_submit_einvoice")

    def _compute_is_submit_einvoice(self):
        for move in self:
            move.is_submit_einvoice = bool(move.l10n_in_edi_status == 'to_send' or (
                move.state == 'posted' and move._l10n_in_check_einvoice_eligible()
                and move.l10n_in_edi_status not in ('sent', 'cancelled')
            ))

    # ------------------------------------------------------------------
    # Multi GSTIN: seller is the GSTIN unit of the journal
    # ------------------------------------------------------------------
    def _get_l10n_in_seller_buyer_party(self):
        res = super()._get_l10n_in_seller_buyer_party()
        gstin_partner = self.journal_id.l10n_in_gstin_partner_id
        if gstin_partner:
            if res.get("dispatch_details") == res.get("seller_details"):
                res["dispatch_details"] = gstin_partner
            res["seller_details"] = gstin_partner
        return res

    def _po_get_einvoice_service(self):
        self.ensure_one()
        if self.service_id:
            return self.service_id
        gstin_partner = self.journal_id.l10n_in_gstin_partner_id
        if not gstin_partner:
            return self.env['po.einvoice.service']
        return self.env['po.einvoice.service'].search([('partner_id', '=', gstin_partner.id)], limit=1)

    def _l10n_in_edi_connect_to_server(self, url_end_point, json_payload=False, params=False):
        service = self._po_get_einvoice_service() if len(self) == 1 else self.env['po.einvoice.service']
        if not service:
            return super()._l10n_in_edi_connect_to_server(url_end_point, json_payload=json_payload, params=params)
        response = service._call(url_end_point, json_payload=json_payload, params=params)
        if response.get("error") and "1005" in [e.get("code") for e in response["error"]]:
            # token invalid: re-authenticate and retry once
            auth = service._authenticate()
            if not auth.get("error"):
                response = service._call(url_end_point, json_payload=json_payload, params=params)
        return response

    def _l10n_in_edi_send_invoice(self):
        res = super()._l10n_in_edi_send_invoice()
        for move in self.filtered(lambda m: m.l10n_in_edi_status == 'sent'):
            move._po_store_einvoice_transaction()
        return res

    def _po_store_einvoice_transaction(self):
        self.ensure_one()
        data = self._get_l10n_in_edi_response_json() or {}
        if not data.get('Irn'):
            return
        ack_date = False
        if data.get('AckDt'):
            try:
                ack_date = datetime.strptime(str(data['AckDt']).split(" ")[0], "%Y-%m-%d").date()
            except ValueError:
                ack_date = False
        vals = {
            'name': data.get('Irn'),
            'ack_no': data.get('AckNo'),
            'ack_date': ack_date,
            'qr_code': data.get('SignedQRCode'),
            'response': json.dumps(data),
            'move_id': self.id,
        }
        transaction = self.env['po.einvoice.transact'].sudo().search([('move_id', '=', self.id)], limit=1)
        if transaction:
            transaction.write(vals)
        else:
            transaction = self.env['po.einvoice.transact'].sudo().create(vals)
        self.transaction_id = transaction.id

    # ------------------------------------------------------------------
    # Buttons
    # ------------------------------------------------------------------
    def cancel_einvoice(self):
        for move in self:
            if not (move.l10n_in_edi_cancel_reason and move.l10n_in_edi_cancel_remarks):
                raise UserError(_("Cancel Reason and Remarks are mandatory to cancel an E-Invoice"))
        return self.button_request_cancel()

    def _po_submit_einvoice(self):
        errors = []
        for move in self:
            res = move._l10n_in_edi_send_invoice()
            if res and res.get('messages'):
                errors.append("%s: %s" % (move.name, "\n".join(str(m) for m in res['messages'])))
        if errors:
            raise UserError("\n\n".join(errors))

    def open_config_wiz(self):
        moves_with_service = self.filtered(lambda m: m._po_get_einvoice_service())
        for move in moves_with_service:
            move.service_id = move._po_get_einvoice_service()
        if moves_with_service == self:
            self._po_submit_einvoice()
            return True
        return {
            'name': _("Configure Logins"),
            'type': 'ir.actions.act_window',
            'res_model': 'config.einv.logins',
            'view_mode': 'form',
            'target': 'new',
            'context': {'active_model': 'account.move', 'active_ids': self.ids},
        }

    def _get_l10n_in_edi_response_json(self):
        try:
            return super()._get_l10n_in_edi_response_json()
        except (ValueError, TypeError, AttributeError):
            return {}
