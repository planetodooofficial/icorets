# -*- coding: utf-8 -*-
# Odoo 19 compatibility shell.
# Functionality and all its fields were merged into gts_account for Odoo 19.
# Kept under the same technical name so the upgraded database keeps the module
# installed (no "inconsistent states" error) and its records/columns are preserved.
# Original v16 code: icorets_v16/gts_accounting
{
    'name': 'gts_accounting (v19 compatibility)',
    'version': '19.0.1.0.0',
    'author': 'Planet Odoo',
    'category': 'Hidden',
    'depends': ['gts_account'],
    'data': [],
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
