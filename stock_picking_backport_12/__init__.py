# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from . import modules

from odoo.api import Environment, SUPERUSER_ID


def post_init_hook(cr, registry):
    env = Environment(cr, SUPERUSER_ID, {})
    stock_move_ids = env['stock.move'].search(['|',
                                        ('raw_material_production_id', '!=', False),
                                        ('production_id', '!=', False),
                                        ])
    for stock_id in stock_move_ids:
        if stock_id.raw_material_production_id:
            warehouse_id = stock_id.location_dest_id.get_warehouse()
            picking_type_id = warehouse_id.in_type_id
            picking_vals = stock_id._get_new_picking_values_backport(picking_type_id)
            picking_id = env['stock.picking'].create(picking_vals)
            stock_id.write({
                'picking_id': picking_id.id,
            })
            stock_line_ids = stock_id.mapped('move_line_ids')
            stock_line_ids.write({
                'picking_id': picking_id.id,
            })
        if stock_id.production_id:
            warehouse_id = stock_id.location_dest_id.get_warehouse()
            picking_type_id = warehouse_id.out_type_id
            picking_vals = stock_id._get_new_picking_values_backport(picking_type_id)
            picking_id = env['stock.picking'].create(picking_vals)
            stock_id.write({
                'picking_id': picking_id.id,
            })
            stock_line_ids = stock_id.mapped('move_line_ids')
            stock_line_ids.write({
                'picking_id': picking_id.id,
            })
