# -*- coding: utf-8 -*-
{
    'name': 'GTS POS Source Location Stock',
    'version': '19.0.1.0.1',
    'category': 'Sales/Point of Sale',
    'summary': 'Show only in-stock products from POS source location with stock ribbon on product cards',
    'description': """
GTS Point of Sale Enhancements:
- Filters POS products to show only products with available stock (> 0) in the POS configuration's source location.
- Displays the available stock quantity in a ribbon on each POS product card.
    """,
    'author': 'GeoTechnosoft',
    'license': 'LGPL-3',
    'depends': ['point_of_sale', 'stock', 'l10n_in_pos'],
    'data': [
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'gts_pos/static/src/**/*',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
}
