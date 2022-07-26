# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class StockMove(models.Model):
    _inherit = "stock.move"

    def _get_new_picking_values_backport(self, picking_type_id, vals=False):
        if not vals:
            values = self._get_new_picking_values()
            values['picking_type_id'] = picking_type_id.id
            return values
        else:
            return {
                'origin': vals.get('origin', False),
                'company_id': vals.get('company_id', self.env.user.company_id.id),
                'move_type': vals.get('move_type', 'direct'),
                'partner_id': vals.get('partner_id', False),
                'picking_type_id': picking_type_id.id,
                'location_id': vals.get('location_id'),
                'location_dest_id': vals.get('location_dest_id'),
            }

    @api.model
    def create(self, vals):
        if 'state' in vals and vals['state'] == 'done' \
                and 'raw_material_production_id' in vals \
                and 'picking_id' not in vals:
            production_id = self.env['mrp.production'].browse(vals['raw_material_production_id'])
            location_dest_id = self.env['stock.location'].browse(vals['location_dest_id'])
            warehouse_id = location_dest_id.get_warehouse()
            picking_type_id = warehouse_id.in_type_id
            if production_id.raw_picking_id:
                vals['picking_id'] = production_id.raw_picking_id.id
            else:
                picking_vals = self._get_new_picking_values_backport(picking_type_id, vals=vals)
                vals['picking_id'] = (0, False, picking_vals)
        if 'state' in vals and vals['state'] == 'done' \
                and 'production_id' in vals \
                and 'picking_id' not in vals:
            production_id = self.env['mrp.production'].browse(vals['production_id'])
            location_dest_id = self.env['stock.location'].browse(vals['location_dest_id'])
            warehouse_id = location_dest_id.get_warehouse()
            picking_type_id = warehouse_id.out_type_id
            if production_id.final_picking_id:
                vals['picking_id'] = production_id.final_picking_id.id
            else:
                picking_vals = self._get_new_picking_values_backport(picking_type_id, vals=vals)
                vals['picking_id'] = (0, False, picking_vals)
        res = super(StockMove, self).create(vals)
        if res.production_id and res.production_id.product_id.id == res.product_id.id:
            res.production_id.write({
                'final_picking_id': res.picking_id.id,
            })
        if res.raw_material_production_id:
            res.raw_material_production_id.write({
                'raw_picking_id': res.picking_id.id
            })
        return res

    @api.multi
    def write(self, vals):
        res = super(StockMove, self).write(vals)
        for record in self:
            if 'state' in vals and vals['state'] == 'done' \
                    and 'raw_material_production_id' in vals \
                    and not record.picking_id:
                production_id = self.env['mrp.production'].browse(vals['raw_material_production_id'])
                if 'location_dest_id' in vals:
                    location_dest_id = self.env['stock.location'].browse(vals['location_dest_id'])
                else:
                    location_dest_id = record.location_dest_id
                warehouse_id = location_dest_id.get_warehouse()
                picking_type_id = warehouse_id.in_type_id
                if production_id.raw_picking_id:
                    record.picking_id = production_id.raw_picking_id
                else:
                    picking_vals = record._get_new_picking_values_backport(picking_type_id)
                    record.picking_id = (0, False, picking_vals)
            if 'state' in vals and vals['state'] == 'done' \
                    and 'production_id' in vals \
                    and not record.picking_id \
                    and record.production_id.product_id.id == record.product_id.id:
                production_id = self.env['mrp.production'].browse(vals['production_id'])
                location_dest_id = self.env['stock.location'].browse(vals['location_dest_id'])
                warehouse_id = location_dest_id.get_warehouse()
                picking_type_id = warehouse_id.out_type_id
                if production_id.final_picking_id:
                    record.picking_id = production_id.final_picking_id.id
                else:
                    picking_vals = self._get_new_picking_values_backport(picking_type_id, vals=vals)
                    record.picking_id = (0, False, picking_vals)
        return res
