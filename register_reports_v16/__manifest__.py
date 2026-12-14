# -*- coding: utf-8 -*-
# Odoo 19 compatibility shell.
# Report wizards only (no stored business data).
# Kept under the same technical name so the upgraded database keeps the module
# installed (no "inconsistent states" error) and its records/columns are preserved.
# Original v16 code: icorets_v16/register_reports_v16
{
    'name': 'register_reports_v16 (v19 compatibility)',
    'version': '19.0.1.0.0',
    'author': 'Planet Odoo',
    'category': 'Hidden',
    'depends': ['account', 'stock', 'po_accounting_v16'],
    'data': [],
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
