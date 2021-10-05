# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': "Stock quant add reservation refs",
    'version': '11.0.1.0.0',
    'category': 'Warehouse',
    "author": "Rosen Vladimirov <vladimirov.rosen@gmail.com>, "
              "dXFactory Ltd. <http://www.dxfactory.eu>",
    'website': 'https://github.com/rosenvladimirov/stock-logistics-workflow',
    'license': 'AGPL-3',
    "depends": [
            'stock'
            ],
    'data': [
            'views/stock_picking_views.xml'
            ],
    'installable': True,
}
