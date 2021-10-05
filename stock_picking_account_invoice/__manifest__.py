# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': "Invoice From Stock Picking",
    'version': '11.0.1.0.0',
    'summary': """Customer/Supplier Invoice From Stock Picking""",
    'description': """This Module Enables To Create Customer/Supplier Invoice from Stocks Picking directly""",
    'author': "Rosen Vladimirov",
    'company': 'BioPrint Ltd',
    "website": "https://github.com/rosenvladimirov/stock-logistics-warehouse",
    'category': 'Accounting',
    'depends': [
        'base',
        'account',
        'stock',
        'sale',
        'purchase',
    ],
    'data': [
        'wizard/picking_to_invoice.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
}
