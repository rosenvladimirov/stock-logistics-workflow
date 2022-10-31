# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, tools, fields, api, _

import logging

_logger = logging.getLogger(__name__)


class StockPickingReportVariantProduct(models.TransientModel):
    _inherit = 'stock.picking.report.variant.product'

    def get_html(self, given_context=None):
        _logger.info("CONTEXT %s:%s" % (self._context, given_context))
        if not self._context.get('block_follow', False) and self._context.get('model') == 'stock.picking.packing.list':
            package_list_id = self.env['stock.picking.packing.list'].browse(self._context['active_ids'])
            picking_ids = package_list_id.picking_ids
            return super(StockPickingReportVariantProduct, self).\
                with_context(dict(self._context, active_ids=picking_ids.ids, block_follow=True)).get_html(given_context=given_context)
        return super(StockPickingReportVariantProduct, self).get_html(given_context=given_context)

    @api.multi
    def print_report(self, report_type='qweb-pdf', given_context=None):
        if not self._context.get('block_follow', False) and self._context.get('model') == 'stock.picking.packing.list':
            package_list_id = self.env['stock.picking.packing.list'].browse(self._context['active_ids'])
            picking_ids = package_list_id.picking_ids
            return super(StockPickingReportVariantProduct, self).\
                with_context(dict(self._context, active_ids=picking_ids.ids, block_follow=True)).\
                print_report(report_type=report_type, given_context=given_context)
        return super(StockPickingReportVariantProduct, self).\
            print_report(report_type=report_type, given_context=given_context)
