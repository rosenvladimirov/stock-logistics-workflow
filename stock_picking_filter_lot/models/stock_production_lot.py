# Copyright 2018 Simone Rubino - Agile Business Group
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models, fields, api

import logging
_logger = logging.getLogger(__name__)


class StockProductionLot(models.Model):
    _inherit = 'stock.production.lot'

    location_ids = fields.Many2many(
        comodel_name='stock.location', compute='_compute_location_ids',
        store=True)

    @api.depends('quant_ids', 'quant_ids.location_id')
    def _compute_location_ids(self):
        for lot in self:
            _logger.info("FILTER %s" % self._context)
            if self._context.get('picking_type_code') == 'incoming' and self._context.get('picking_location_id'):
                location_id = self.env['stock.location'].browse(self._context['picking_location_id'])
                lot.location_ids = lot.with_context(dict(self._context, company_test=True)).mapped('quant_ids.location_id')
                if location_id:
                    lot.location_ids |= location_id
            else:
                lot.location_ids = lot.mapped('quant_ids.location_id')
