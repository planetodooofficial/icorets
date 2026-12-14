from odoo import api, fields, models, _
from datetime import timedelta, date


class AccountMove(models.Model):
    _inherit = "account.move"

    reconciled = fields.Boolean(string='Reconciled')
    cdn_ref = fields.Char(string="Vendor CDN Reference")
    # due_days = fields.Date(compute='compute_due_days',string="180+ Due Days")
    #
    # def compute_due_days(self):
    #     for rec in self:
    #         if rec.date:
    #             rec.due_days = (rec.date + timedelta(days=180))
    #         else:
    #             rec.due_days = False