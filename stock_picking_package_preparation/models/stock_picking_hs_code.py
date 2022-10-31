# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models

import logging

_logger = logging.getLogger(__name__)


class AccountInvoiceListLine(models.Model):
    _name = 'stock.picking.list.intrastat'
    _description = 'Picking intrastat information'
    _order = "hs_code"

    package_list_id = fields.Many2one('stock.picking.packing.list', string='Package list', required=True,
                                      index=True, ondelete='cascade')
    hs_code_id = fields.Many2one('hs.code', string='Intrastat Code', ondelete='restrict')
    hs_code = fields.Char('H.S. Local code', related='hs_code_id.local_code', store=True)
    weight = fields.Float('Net Weight')
    gross_weight = fields.Float('Gross Weight')


class StockPickingIntrastat(models.Model):
    _inherit = 'stock.picking.intrastat'

    def get_hs_code(self):
        # _logger.info("CONTEXT %s" % self._context)
        if self._context.get('active_model') == 'stock.picking.packing.list' and self._context.get('picking_id'):
            packing_list_id = self.env['stock.picking.packing.list'].browse(self._context['picking_id'])
            picking_id = packing_list_id.mapped('picking_ids')
            return super(StockPickingIntrastat, self). \
                with_context(dict(self._context,
                                  picking_id=picking_id.ids,
                                  active_model='stock.picking')).get_hs_code()
        return super(StockPickingIntrastat, self).get_hs_code()
