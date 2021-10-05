# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import re
from itertools import *
from operator import itemgetter

from odoo import api, fields, models, tools, _

import logging
_logger = logging.getLogger(__name__)


class StockQuant(models.Model):
    _inherit = 'stock.quant'

    move_ids = fields.Many2many("stock.move", "Ref stock move")
