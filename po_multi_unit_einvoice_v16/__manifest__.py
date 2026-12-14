# -*- encoding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    "name": "Multi-Login E-Invoice V16",
    "version": "19.0.1.0.0",
    'author': 'Planet Odoo',
    'website': 'https://planet-odoo.com/',
    "description": """
E-invoice for India
================================

This module allows to submit E-Invoice with multiple GSTIN logins with integration to Odoo's default E-Invoicing module
    """,
    "category": "Accounting/Accounting",
    "depends": ["account", "base", "l10n_in_edi", "l10n_in"],
    "data": [
        "security/ir.model.access.csv",
        "views/einvoice_service_views.xml",
        "views/account_move_views.xml",
        "wizards/generate_token_wizard_views.xml",
        "views/einvoice_transaction_views.xml"
    ],
    "installable": True,
    "license": "OEEL-1",
}
