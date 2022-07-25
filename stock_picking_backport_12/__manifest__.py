# Copyright 2022 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    'name': 'Stock Picking Backport 12',
    'summary': """
        Add picking to stock move for manufacture, scrabe and more wihout pickings documents.""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/stock-logistics-workflow',
    'depends': [
        'stock',
        'mrp',
    ],
    'data': [
    ],
    'demo': [
    ],
    'post_init_hook': 'post_init_hook',
}
