# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.addons import decimal_precision as dp
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_utils

import logging

_logger = logging.getLogger(__name__)


class StockInventory(models.Model):
        _inherit = 'stock.inventory'

        @api.model
        def _default_warehouse_id(self):
                company_user = self.env.user.company_id
                warehouse = self.env['stock.warehouse'].search([('company_id', '=', company_user.id)], limit=1)
                if warehouse:
                        return warehouse.id
                else:
                        raise UserError(_('You must define a warehouse for the company: %s.') % (company_user.name,))

        picking_ids = fields.One2many('stock.picking', 'inventory_id', string='Pickings')
        picking_id = fields.Many2one('stock.picking', 'picking')
        procurement_group_id = fields.Many2one('procurement.group', 'Procurement Group', copy=False)
        warehouse_id = fields.Many2one(
                'stock.warehouse', string='Warehouse',
                required=True, readonly=True, states={'draft': [('readonly', False)], 'sent': [('readonly', False)]},
                default=_default_warehouse_id)
        picking_type_id = fields.Many2one("stock.picking.type", related="warehouse_id.int_type_id")

        @api.multi
        def write(self, values):
                res = super(StockInventory, self).write(values)
                if 'state' in values and values['state'] == 'confirm':
                        self._action_launch_procurement_rule()
                if 'state' in values and values['state'] == 'draft':
                        self.picking_id.unlink()
                return res

        @api.multi
        def _action_launch_procurement_rule(self):
                Picking = self.env['stock.picking']
                for inventory in self:
                        if len(inventory.picking_ids.ids) == 0:
                                group_id = inventory.procurement_group_id
                                if not group_id:
                                        group_id = self.env['procurement.group'].create({
                                                'name': inventory.name,
                                                'inventory_id': inventory.id,
                                        })
                                        inventory.procurement_group_id = group_id
                                picking = Picking.create(self._get_new_picking_values(inventory))
                                inventory.write({'picking_id': picking.id})
                                break
                return True

        def _get_new_picking_values(self, res):
                return {
                        'origin': _('INV:') + (res.name or ''),
                        'inventory_id': res.id,
                        'company_id': res.company_id.id,
                        'move_type': res.procurement_group_id and res.procurement_group_id.move_type or 'direct',
                        'partner_id': res.partner_id.id,
                        'picking_type_id': res.picking_type_id.id,
                        'location_id': res.location_id.id,
                        'location_dest_id': res.location_id.id,
                }


class stockInventoryLine(models.Model):
        _inherit = "stock.inventory.line"

        #move_ids = fields.One2many('stock.move', 'inventory_line_id', string='Stock Moves')
        move_line_ids = fields.One2many('stock.move.line', 'inventory_line_id', string='Operations')

        def _get_move_line_values(self, qty, location_id, location_dest_id, out):
                return {
                        'product_id': self.product_id.id,
                        'lot_id': self.prod_lot_id.id,
                        'product_uom_qty': 0,  # bypass reservation here
                        'product_uom_id': self.product_uom_id.id,
                        'qty_done': qty,
                        'package_id': out and self.package_id.id or False,
                        'result_package_id': (not out) and self.package_id.id or False,
                        'location_id': location_id,
                        'location_dest_id': location_dest_id,
                        'owner_id': self.partner_id.id,
                        'inventory_line_id': self.id,
                        'picking_id': self.inventory_id.picking_id.id,
                }

        def _get_move_values(self, qty, location_id, location_dest_id, move_line):
                self.ensure_one()
                return {
                        'name': _('INV:') + (self.inventory_id.name or ''),
                        'product_id': self.product_id.id,
                        'product_uom': self.product_uom_id.id,
                        'product_uom_qty': qty,
                        'date': self.inventory_id.date,
                        'company_id': self.inventory_id.company_id.id,
                        'inventory_id': self.inventory_id.id,
                        'state': 'confirmed',
                        'restrict_partner_id': self.partner_id.id,
                        'location_id': location_id,
                        'location_dest_id': location_dest_id,
                        'picking_id': self.inventory_id.picking_id.id,
                        #'inventory_line_id': self.id,
                        'move_line_ids': move_line,
                }

        def _generate_moves(self):
                moves = self.env['stock.move']
                line_vals = []
                vals = {}
                product = False
                line_old = False
                for line in self.sorted(key=lambda r: r.product_id.id):
                        if product:
                                product = line.product_id
                        if float_utils.float_compare(line.theoretical_qty, line.product_qty, precision_rounding=line.product_id.uom_id.rounding) == 0:
                                continue
                        diff = line.theoretical_qty - line.product_qty
                        if diff < 0:  # found more than expected
                                line_vals.append((0, 0, line._get_move_line_values(abs(diff), line.product_id.property_stock_inventory.id, line.location_id.id, False)))
                        else:
                                line_vals.append((0, 0, line._get_move_line_values(abs(diff), line.location_id.id, line.product_id.property_stock_inventory.id, True)))
                        if product != line.product_id:
                                if not line_old:
                                        line_old = line
                                diff = line_old.theoretical_qty - line_old.product_qty
                                vals = line_old._get_move_values(abs(diff), line_old.location_id.id, line_old.product_id.property_stock_inventory.id, line_vals)
                                product = line.product_id
                        else:
                                vals = line._get_move_values(abs(diff), line.location_id.id, line.product_id.property_stock_inventory.id, line_vals)
                        moves |= self.env['stock.move'].create(vals)
                #if moves:
                #        self.inventory_id.picking_id.button_validate()
                #else:
                #        self.inventory_id.picking_id.action_cancel()
                return moves
