# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Multi-Unit Accounting',
    'version': '19.0.1.0.0',
    'summary': 'Taxes & Ledgers',
    'description': """
    Create Taxes,Fiscal Positions and Ledgers for each GSTIN Unit
    """,
    'sequence': 10,
    'category': 'Accounting/Accounting',
    'author': 'Planet Odoo',
    'website': 'https://planet-odoo.com/',
    'depends': ['base', 'account', 'account_accountant', 'l10n_in', 'gts_account'],
    'license': 'LGPL-3',
    'data': [
        'security/ir.model.access.csv',
        'wizard/gstin_data_views.xml',
        'views/account_views.xml'
    ],
    "application": True,
    "installable": True,
}
