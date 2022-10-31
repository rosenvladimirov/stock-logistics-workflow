# Author: Guewen Baconnier
# Copyright 2015 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Stock Picking Package Preparation',
    'version': '11.0.1.0.0',
    'author': 'Camptocamp, Agile Business Group, '
              'Odoo Community Association (OCA)',
    'license': 'AGPL-3',
    'category': 'Warehouse Management',
    'depends': [
        'stock',
        'delivery',
        'intrastat_product_picking_package',
        'l10n_bg_extend',
        'product_properties',
        'stock_picking_invoice_link',
        'sale_product_set',
        'l10n_bg_sale_product_set',
        'l10n_bg_sale_product_set_product_properties',
        'stock_picking_report_product',
    ],
    'website': 'https://github.com/rosenvladimirov/stock-logistics-workflow/tree/'
               '11.0/stock_picking_package_preparation',
    'data': [
        'data/ir_sequence_data.xml',
        'security/ir.model.access.csv',
        'security/package_preparation_security.xml',
        'views/stock_picking_package_preparation_view.xml',
        'views/stock_picking_package_list.xml',
        'views/report_accepted_delivery.xml',
    ],
    'installable': True,
    'auto_install': False,
}
