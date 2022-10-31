# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _

import logging

_logger = logging.getLogger(__name__)


class StockPickingSeries(models.TransientModel):
    _name = 'stock.picking.series'
    _description = 'Generate SN/Lot by series'
    # _inherit = ['barcodes.barcode_events_mixin']

    picking_id = fields.Many2one('stock.picking', 'Stock picking')
    stock_move_id = fields.Many2one('stock.move', 'Stock move')
    package_id = fields.Many2one('stock.quant.package', 'Package', help='The package containing this quant')
    lot_ids = fields.Many2many('stock.production.lot', string='SN/Lots')
    range_start = fields.Char('Range start')
    range_stop = fields.Char('Range stop')
    bulk = fields.Integer('Bulk')
    product_id = fields.Many2one('product.product')

    @api.onchange('range_start')
    def _onchange_range_start(self):
        _logger.info("START %s STOP %s (%s)" % (self.range_start, self.range_stop, self.bulk))
        if int(self.range_start) != 0:
            self.range_stop = str(int(self.range_start) + self.bulk)

    @api.onchange('bulk')
    @api.depends('range_stop', 'range_start')
    def _onchange_bulk(self):
        _logger.info("START %s STOP %s (%s)" % (self.range_start, self.range_stop, self.bulk))
        if int(self.range_start) != 0:
            self.range_stop = str(int(self.range_start) + self.bulk)

    @api.onchange('range_stop')
    @api.depends('lot_ids')
    def _onchange_range_stop(self):
        _logger.info("START1 %s STOP1 %s" % (self.range_start, self.range_stop))
        lot_obj = self.env['stock.production.lot']
        product_id = self.product_id
        force_company = self.picking_id.company_id.id
        if int(self.range_start) != 0 and int(self.range_stop) != 0:
            seq_id = self.env['ir.sequence'].search([('code', '=', 'stock.lot.serial'),
                                                     ('company_id', 'in', [force_company, False])],
                                                    order='company_id', limit=1)
            for item in range(int(self.range_start), int(self.range_stop)+1):
                lot_name = seq_id.get_next_char(item)
                _logger.info("%s = START %s STOP %s" % (lot_name, self.range_start, self.range_stop))
                lot_id = self.env['stock.production.lot'].search([
                    ('product_id', '=', product_id.id),
                    ('name', '=', lot_name)
                ])
                if not lot_id:
                    lot_id = lot_obj.create({
                        'name': lot_name,
                        'product_id': product_id.id,
                        'product_uom_id': product_id.product_tmpl_id.uom_id.id,
                    })
                self.lot_ids |= lot_id

    # def on_barcode_scanned(self, barcode):
    #     lot_obj = self.env['stock.production.lot']
    #     picking_type_id = self.picking_id.picking_type_id
    #     message = _('The barcode "%(barcode)s" doesn\'t correspond to a proper product, package or location.')
    #
    #     if not picking_type_id.barcode_nomenclature_id:
    #         return
    #
    #     if self.picking_id:
    #         parsed_result = picking_type_id.barcode_nomenclature_id.parse_barcode(barcode)
    #         if parsed_result['type'] in ['lot']:
    #             product_id = self.product_id
    #             lot = parsed_result['lot']
    #             code = parsed_result['code']
    #             if parsed_result['encoding'] == 'any':
    #                 lot = code
    #             if lot:
    #                 if code:
    #                     lot_id = lot_obj.search(
    #                         [('product_id', '=', product_id.id), '|', ('name', '=', lot), ('ref', '=', code)])
    #                 else:
    #                     lot_id = lot_obj.search([('product_id', '=', product_id.id), ('name', '=', lot)])
    #             else:
    #                 lot = self.env['ir.sequence'].next_by_code('stock.lot.serial')
    #                 lot_id = lot_obj.create({
    #                     'name': lot,
    #                     'product_id': product_id.id,
    #                 })
    #             if lot_id:
    #                 self.lot_ids |= lot_id
    #                 return
    #     return {'warning': {
    #         'title': _('Wrong barcode'),
    #         'message': message % {
    #             'barcode': barcode}
    #     }}

    @api.multi
    def generate_series(self):
        """ Add package, multiplied by quantity in piking line """
        # packing_id = self._context['active_id']
        stock_move_id = self.stock_move_id
        if self._context.get('active_model') == 'stock.picking' and self._context.get('active_ids'):
            picking = self.env['stock.picking'].browse(self._context['active_ids'])
        else:
            picking = self.picking_id

        if picking:
            is_locked = picking.is_locked
            if picking.is_locked:
                picking.action_toggle_is_locked()
                picking.move_lines = picking.prepare_stock_move_line_series_data(stock_move_id,
                                                                                 self.lot_ids,
                                                                                 self.product_id,
                                                                                 picking_id=picking.id,
                                                                                 package_id=self.package_id)
            if is_locked:
                picking.action_toggle_is_locked()
        else:
            return {'type': 'ir.actions.act_window_close'}
