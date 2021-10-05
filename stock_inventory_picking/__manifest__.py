# -*- coding: utf-8 -*-

{
    'name': "Create picking on Inventory Adjustment",
    'summary': "Always make a picking operations when doing stock inventory adjustment.",
    'category': 'Warehouse',
    'version': '11.0.0.1.0',
    'depends': [
        'stock',
        ],
    'data': [
        'views/stock_inventory_views.xml',
    ],
    'demo': [
    ],
    'installable': True,
    'license': 'AGPL-3',
}
