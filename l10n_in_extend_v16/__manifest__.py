# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    "name": "Indian - Accounting extend",
    "version": "19.0.1.0.0",
    "author": "Planet Odoo",
    "description": """
Indian Accounting extend.
====================================

This module create tax lines per invoice lines

""",
    "category": "Accounting/Localizations",
    "depends": [
        "l10n_in",
    ],
    "data": [
        "data/account_data.xml",
        # "data/account_tax_template_data.xml",  # account.tax.template removed in Odoo 17+
        # "data/res_country_state_data.xml",  # standard l10n_in now ships l10n_in.state_in_oc (IN_OC)
        "views/account_invoice_views.xml",
        "views/report_invoice.xml",
    ],
    "installable": True,
    'license': 'OEEL-1',
}
