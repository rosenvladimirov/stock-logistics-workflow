# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import re
from itertools import groupby
from operator import itemgetter

from odoo import api, fields, models, _
from odoo.tools.float_utils import float_compare, float_is_zero, float_round

import logging
_logger = logging.getLogger(__name__)


class Picking(models.Model):
    _inherit = "stock.picking"

    def prepare_stock_move_line_series_data(self, stock_move_id, lot_ids, product_id, picking_id=False, package_id=False):
        res = []
        res_stock_move_line = {}
        stock_move_line_ids = self.env['stock.move.line']

        curr_picking = self.env['stock.picking']
        if picking_id:
            curr_picking = self.env['stock.picking'].browse([picking_id])
        elif stock_move_id:
            curr_picking = stock_move_id.picking_id

        location_id = curr_picking.location_id
        location_dest_id = curr_picking.location_dest_id
        origin = curr_picking.origin

        for line in curr_picking.move_lines:
            res_stock_move_line[line.product_id] = []

        for lot_id in lot_ids:
            if not res_stock_move_line.get(product_id):
                res_stock_move_line[product_id] = []

            ml_compared = curr_picking.move_line_ids.\
                filtered(lambda r: r.product_id.id == product_id.id and r.lot_id == lot_id)
            if ml_compared:
                for ml in ml_compared:
                    ml.write({
                        'ordered_qty': 1.0,
                        'qty_done': 1.0,
                    })
            else:
                stock_move_line = self.env['stock.move.line'].new({
                    'picking_id': curr_picking.id,
                    'product_id': product_id.id,
                    'product_uom_id': product_id.product_tmpl_id.uom_id.id,
                    'lot_id': lot_id and lot_id.id or False,
                    'result_package_id': package_id and package_id.id,
                    'location_id': location_id and location_id.id,
                    'location_dest_id': location_dest_id and location_dest_id.id,
                    'qty_done': 1.0,
                    'ordered_qty': 1.0,
                    'date': fields.datetime.now(),
                    # 'product_set_id': 'product_set_id' in quant._fields and quant.product_set_id and quant.product_set_id.id or False or False,
                })
                stock_move_line_ids |= stock_move_line
                res_stock_move_line[product_id].append((0, 0, stock_move_line._convert_to_write(stock_move_line._cache)))

        for product, lines in groupby(stock_move_line_ids | stock_move_id.move_line_ids, lambda l: l.product_id):
            qty = sum([x.qty_done for x in lines])
            mv = curr_picking.move_lines.filtered(lambda r: r.product_id.id == product.id)
            if stock_move_id and res_stock_move_line.get(product):
                res.append((1, stock_move_id[-1].id, {'move_line_ids': res_stock_move_line[product]}))
            elif not stock_move_id and mv and res_stock_move_line.get(product):
                res.append((1, mv[-1].id, {'move_line_ids': res_stock_move_line[product]}))
            else:
                name = '%s%s/%s>%s' % (
                    origin,
                    product.code and '/%s: ' % product.code or '/',
                    location_id and location_id.name or self.location_id.name, self.location_dest_id.name)
                move = self.env['stock.move'].new({
                    'picking_id': picking_id,
                    'name': name,
                    'origin': origin,
                    'location_id': location_id and location_id.id or self.location_id.id,
                    'location_dest_id': location_dest_id and location_dest_id.id or self.location_dest_id.id,
                    'product_id': product.id,
                    'ordered_qty': qty,
                    'product_uom_qty': qty,
                    'product_uom': product.product_tmpl_id.uom_id.id,
                })
                move = move._convert_to_write(move._cache)
                if res_stock_move_line.get(product, False):
                    move['move_line_ids'] = res_stock_move_line[product]
                res.append((0, 0, move))
        return res
