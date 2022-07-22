# Copyright 2022 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    'name': 'Stock Picking Lot Series',
    'summary': """
        Auto generate lines in stock details by series and put in package.""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/stock-logistics-workflow',
    'depends': [
        'base',
        'stock',
    ],
    'data': [
        'wizard/stock_picking_series.xml',
        'views/stock_picking_views.xml'
    ],
    'demo': [
    ],
}
