# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

from odoo.exceptions import AccessError, UserError, RedirectWarning, ValidationError, Warning


class Picking(models.Model):
    _inherit = "stock.picking"

    @api.multi
    def action_done(self):
        ret = super(Picking, self).action_done()
        message = ''
        for picking in self:
            if picking.date_done > picking.scheduled_date:
                message += _('Your are late (%s). Scheduled date/Done date: %s/%s.' % (picking.name, picking.scheduled_date, picking.date_done))
        if message:
            raise Warning(message)
        return ret
