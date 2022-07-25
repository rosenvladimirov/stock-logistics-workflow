# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    raw_picking_id = fields.Many2one('stock.picking', 'Raw material picking')
    final_picking_id = fields.Many2one('stock.picking', 'Final product picking')
