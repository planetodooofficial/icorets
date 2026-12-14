# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    tax_amount_by_lines = fields.Binary(
        string="Tax amount for lines",
        compute="_compute_invoice_taxes_by_line_by_group",
        help="Tax amount by group for the invoice line.",
    )

    tax_rate_by_lines = fields.Binary(
        string="Tax rate for lines",
        compute="_compute_invoice_taxes_rate_by_line_by_group",
        help="Tax rate by group for the invoice line.",
    )

    dispatch_partner_id = fields.Many2one(
        "res.partner",
        string="Dispatch Address",
        help="Dispatch address for current invoice/bill.",
    )

    def _compute_invoice_taxes_rate_by_line_by_group(self):
        for invoice in self:
            taxes = dict()
            for line in invoice.invoice_line_ids:
                taxes[line.id] = line.tax_rate_by_tax_group
            invoice.tax_rate_by_lines = taxes

    def _compute_invoice_taxes_by_line_by_group(self):
        for invoice in self:
            taxes = dict()
            for line in invoice.invoice_line_ids:
                taxes[line.id] = line.tax_amount_by_tax_group
            invoice.tax_amount_by_lines = taxes


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    # it would be good to use the many2one fields instead of char, but required
    # framework fix for onchnage/create, we just need the referance to search the
    # related tax lines so char field would be ok as of now.
    base_line_ref = fields.Char(
        "Matching Ref",
        help="Technical field to map invoice base line with its tax lines.",
    )

    tax_amount_by_tax_group = fields.Binary(
        string="Tax amount by group",
        compute="_compute_invoice_line_taxes_by_group",
        help="Tax amount by group for the line.",
    )

    tax_rate_by_tax_group = fields.Binary(
        string="Tax rate by group",
        compute="_compute_invoice_line_taxes_by_group",
        help="Tax rate by group for the line.",
    )

    def _compute_invoice_line_taxes_by_group(self):
        # prepare the dict of tax values by tax group
        # line.tax_amount_by_tax_group = {'SGST': 9.0, 'CGST': 9.0, 'CESS': 2.0}
        # line.tax_rate_by_tax_group = {'SGST': 5, 'CGST': 5, 'CESS': 1}
        # Odoo 17+ no longer creates one tax line per base line, so the amounts are
        # computed from the line's taxes directly.
        known_groups = (
            "SGST", "CGST", "IGST", "CESS", "UTGST", "CESS-NON-ADVOL",
            "STATE CESS", "STATE CESS-NON-ADVOL",
        )
        for line in self:
            taxes = dict()
            taxes_rate = dict()
            move_id = line.move_id
            if line.display_type == 'product' and line.tax_ids and move_id:
                in_company_currency = self.env.context.get("in_company_currency") or (
                    not move_id.currency_id or move_id.company_id.currency_id == move_id.currency_id
                )
                currency = move_id.company_id.currency_id if in_company_currency else move_id.currency_id
                price_unit = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
                res = line.tax_ids.compute_all(
                    price_unit,
                    currency=move_id.currency_id,
                    quantity=line.quantity,
                    product=line.product_id,
                    partner=move_id.partner_id,
                    is_refund=move_id.move_type in ("out_refund", "in_refund"),
                )
                rate = 1.0
                if in_company_currency and move_id.currency_id and move_id.currency_id != move_id.company_id.currency_id:
                    rate = abs(line.balance / line.amount_currency) if line.amount_currency else 1.0
                for tax_res in res.get("taxes", []):
                    tax = self.env["account.tax"].browse(tax_res["id"])
                    tax_group_name = (tax.tax_group_id.name or "").upper()
                    if tax_group_name not in known_groups:
                        tax_group_name = "OTHER"
                    taxes.setdefault(tax_group_name, 0.0)
                    taxes[tax_group_name] += currency.round(tax_res["amount"] * rate)
                    taxes_rate.setdefault(tax_group_name, 0.0)
                    taxes_rate[tax_group_name] += tax.amount
            line.tax_amount_by_tax_group = taxes
            line.tax_rate_by_tax_group = taxes_rate

    def _update_base_line_ref(self):
        # search for the invoice lines on which the taxes applied
        base_lines = self.filtered(lambda ln: ln.tax_ids)
        for line in base_lines:
            # filters the tax lines related to the base lines and replace virtual_id with the database id
            tax_lines = self.filtered(
                lambda ln: ln.tax_line_id
                and not ln.tax_ids
            )
            tax_lines += line
            tax_lines.write(
                {
                    "base_line_ref": line.id,
                }
            )

    # @api.model_create_multi
    # def create(self, vals_list):
    #     lines = super().create(vals_list)
    #     lines._update_base_line_ref()
    #     return lines


class AccountJournal(models.Model):
    _inherit = "account.journal"

    # Removed from standard l10n_in in Odoo 17+; still used by eWaybill / multi-GSTIN setup.
    l10n_in_gstin_partner_id = fields.Many2one("res.partner", string="GSTIN Unit", ondelete="restrict")
