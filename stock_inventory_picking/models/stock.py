# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class StockMove(models.Model):
        _inherit = "stock.move"

        inventory_line_id = fields.Many2one('stock.inventory.line', 'Stock Inventory Line', index=True)

        @api.model
        def _prepare_merge_moves_distinct_fields(self):
                distinct_fields = super(StockMove, self)._prepare_merge_moves_distinct_fields()
                distinct_fields.append('inventory_line_id')
                return distinct_fields

        @api.model
        def _prepare_merge_move_sort_method(self, move):
                move.ensure_one()
                keys_sorted = super(StockMove, self)._prepare_merge_move_sort_method(move)
                keys_sorted.append(move.inventory_line_id.id)
                return keys_sorted

        def _assign_picking_post_process(self, new=False):
                super(StockMove, self)._assign_picking_post_process(new=new)
                if new and self.inventory_line_id and self.inventory_line_id.inventory_id:
                    self.picking_id.message_post_with_view(
                        'mail.message_origin_link',
                        values={'self': self.picking_id, 'origin': self.inventory_line_id.inventory_id},
                        subtype_id=self.env.ref('mail.mt_note').id)


class StockMoveLine(models.Model):
        _inherit = "stock.move.line"

        inventory_line_id = fields.Many2one('stock.inventory.line', 'Stock Inventory Line', index=True)


class ProcurementGroup(models.Model):
        _inherit = 'procurement.group'

        inventory_id = fields.Many2one('stock.inventory', 'Stock inventory')


class ProcurementRule(models.Model):
    _inherit = 'procurement.rule'

    def _get_stock_move_values(self, product_id, product_qty, product_uom, location_id, name, origin, values, group_id):
        result = super(ProcurementRule, self)._get_stock_move_values(product_id, product_qty, product_uom, location_id, name, origin, values, group_id)
        if values.get('inventory_line_id', False):
            result['inventory_line_id'] = values['inventory_line_id']
        return result


class StockPicking(models.Model):
        _inherit = 'stock.picking'

        inventory_id = fields.Many2one(related="group_id.inventory_id", string="Stock Inventory", store=True)