# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    "name": "Stock Picking Digitized Signature",
    "version": "11.0.1.0.0",
    "author": "Rosen Vladimirov (BioPrint Ltd.), "
              "Tecnativa, "
               "Odoo Community Association (OCA)",
    "website": "https://github.com/rosenvladimirov/stock-logistics-warehouse",
    "category": "Warehouse",
    "license": "AGPL-3",
    "depends": [
        "stock",
        "web_widget_digitized_signature",
    ],
    "data": [
        "views/stock_views.xml",
    ],
    "installable": True,
}
