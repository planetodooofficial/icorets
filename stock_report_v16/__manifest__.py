# -*- coding: utf-8 -*-
# Odoo 19 compatibility shell.
# Stock register wizard only (no stored business data).
# Kept under the same technical name so the upgraded database keeps the module
# installed (no "inconsistent states" error) and its records/columns are preserved.
# Original v16 code: icorets_v16/stock_report_v16
{
    'name': 'stock_report_v16 (v19 compatibility)',
    'version': '19.0.1.0.0',
    'author': 'Planet Odoo',
    'category': 'Hidden',
    'depends': ['stock'],
    'data': [],
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
