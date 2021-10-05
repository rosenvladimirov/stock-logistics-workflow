# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.addons import decimal_precision as dp
from odoo.exceptions import UserError

import logging

_logger = logging.getLogger(__name__)


class PickingAccountInvoice(models.TransientModel):
    _name = "picking.account.invoice"
    _description = "Transfer picking to invoice"

    picking_lines = fields.One2many("picking.account.invoice.line", "picking_invoice_id", string="Picking lines")
    picking_id = fields.Many2one("stock.picking", string="Picking")
    date = fields.Date('Date', default=fields.Date.context_today)
    partner_id = fields.Many2one('res.partner', string='Partner')
    partner_invoice_id = fields.Many2one('res.partner', string='Invoice partner')
    partner_shipping_id = fields.Many2one('res.partner', string='Shipping address')
    journal_id = fields.Many2one('account.journal', string='Journal')
    company_id = fields.Many2one('res.company', string='Company')
    currency_id = fields.Many2one('res.currency', string='Currency')
    type = fields.Selection([
        ('out_invoice', 'Customer Invoice'),
        ('in_invoice', 'Vendor Bill'),
        ('out_refund', 'Customer Credit Note'),
        ('in_refund', 'Vendor Credit Note'),
    ], readonly=True, string='Invoice type')

    @api.model
    def default_get(self, fields_list):
        res = super(PickingAccountInvoice, self).default_get(fields_list)
        picking = False
        if self._context.get('active_id'):
            picking = self.env['stock.picking'].browse(self._context['active_id'])
        if not picking and self._context.get('default_picking_id'):
            picking = self.env['stock.picking'].browse(self._context['default_picking_id'])
        picking_lines = []
        type = 'out_invoice'
        sequence = 0
        addr = False
        company_id = self.env.user.company_id.id

        for move in picking.move_lines:
            sequence += 10
            type = move._is_in() and 'in_invoice' or 'out_invoice'
            if move.origin_returned_move_id:
                type = move._is_in() and 'in_refund' or 'out_refund'
            picking_lines.append(
                (0, False, {
                    'name': move.product_id.display_name,
                    'sequence': sequence,
                    'product_id': move.product_id.id,
                    'uom_id': move.product_uom.id,
                    'price_unit': move.price_unit,
                    'origin': move.origin and "%s-%s" % (move.origin, move.picking_id.name) or move.picking_id.name,
                    'quantity': move.quantity_done,
                    'move_id': move.id,
                    'categ_id': move.product_id.categ_id.id,
                    'company_id': company_id,
                })
            )
        journal_id = (self.env['account.invoice'].with_context(default_type=type,
                                                               company_id=company_id or self.env.user.company_id.id)
            .default_get(['journal_id'])['journal_id'])
        if picking.partner_id:
            addr = picking.partner_id.address_get(['delivery', 'invoice'])
        res.update({
            'company_id': company_id,
            'picking_id': picking and picking.id or False,
            'journal_id': journal_id,
            'type': type,
            'picking_lines': picking_lines,
            'partner_id': picking.partner_id.id,
            'partner_invoice_id': addr and addr['invoice'],
            'partner_shipping_id': addr and addr['delivery'],
        })
        return res

    @api.multi
    @api.onchange('type')
    def onchange_type(self):
        for record in self:
            if record.type:
                journal_id = (self.env['account.invoice'].with_context(default_type=record.type,
                                                                       company_id=record.company_id.id or self.env.user.company_id.id)
                    .default_get(['journal_id'])['journal_id'])
                # journal = self.env['account.journal'].browse(journal_id)
                record.update({
                    'journal_id': journal_id,
                })

    @api.multi
    @api.onchange('partner_id')
    def onchange_partner_id(self):
        for record in self:
            if not record.partner_id:
                record.update({
                    'partner_invoice_id': False,
                })
                return
            addr = record.partner_id.address_get(['delivery', 'invoice'])
            values = {
                'partner_invoice_id': addr['invoice'],
                'partner_shipping_id': addr['delivery'],
                'currency_id': record.partner_id.property_purchase_currency_id.id,
            }
            record.update(values)
            # record.write(record._convert_to_write(record._cache))
            # for line in record.picking_lines:
            #     _logger.info("SAVE %s:%s" % (line, record.id))
            #     line.update({
            #         'picking_invoice_id':  record.id
            #     })
            #     line._compute_tax_id()

    @api.multi
    def _prepare_invoice(self, lines):
        self.ensure_one()
        if self.type in ('out_invoice', 'out_refund'):
            account_id = self.partner_invoice_id.property_account_receivable_id.id
            payment_term_id = self.partner_id.property_payment_term_id.id
        else:
            account_id = self.partner_invoice_id.property_account_payable_id.id
            payment_term_id = self.partner_id.property_supplier_payment_term_id.id

        return {
            'name': 'Picking %s' % self.picking_id.name,
            'origin': '%s' % self.picking_id.name,
            'type': self.type,
            'account_id': account_id,
            'partner_id': self.partner_invoice_id.id,
            'partner_shipping_id': self.partner_shipping_id.id,
            'journal_id': self.journal_id.id,
            'currency_id': self.currency_id.id,
            'payment_term_id': payment_term_id,
            'fiscal_position_id': self.partner_invoice_id.property_account_position_id.id,
            'company_id': self.company_id.id,
            'user_id': self.env.user.id,
            'invoice_line_ids': lines,
            'date_invoice': self.date,
            'date': self.date,
        }

    def _account_invoice(self):
        invoices = []
        references = {}

        for record in self:
            references[record] = record.picking_id
            lines = []
            for line in record.picking_lines:
                res = line._prepare_invoice_line()
                # _logger.info("INV %s" % res)
                lines.append((0, False, res))
            values = self._prepare_invoice(lines)
            invoice = self.env['account.invoice'].create(values)
            for line in invoice.invoice_line_ids:
                line._set_additional_fields(invoice)
                if line.invoice_id.type in ('out_invoice', 'out_refund'):
                    taxes = line.product_id.taxes_id or line.account_id.tax_ids
                else:
                    taxes = line.product_id.supplier_taxes_id or line.account_id.tax_ids
                company_id = line.company_id or line.env.user.company_id
                taxes = taxes.filtered(lambda r: r.company_id == company_id)
                line.invoice_line_tax_ids = line.invoice_id.fiscal_position_id.map_tax(taxes, line.product_id,
                                                                                       line.invoice_id.partner_id)
            invoice._onchange_payment_term_date_invoice()
            invoice._onchange_cash_rounding()
            invoice.compute_taxes()
            invoice.message_post_with_view('mail.message_origin_link',
                                           values={'self': invoice, 'origin': references[record]},
                                           subtype_id=self.env.ref('mail.mt_note').id)
            invoices.append(invoice.id)

        if record.type == 'out_invoice':
            action = self.env.ref('account.action_invoice_tree1').read()[0]
        elif record.type == 'out_refund':
            action = self.env.ref('account.action_invoice_out_refund').read()[0]
        elif record.type == 'in_invoice':
            action = self.env.ref('account.action_invoice_tree2').read()[0]
        elif record.type == 'in_refund':
            action = self.env.ref('account.action_invoice_in_refund').read()[0]

        if len(invoices) > 1:
            action['domain'] = [('id', 'in', invoices)]
        elif len(invoices) == 1:
            if record.type in ['out_invoice', 'out_refund']:
                action['views'] = [(self.env.ref('account.invoice_form').id, 'form')]
            elif record.type in ['in_invoice', 'in_refund']:
                action['views'] = [(self.env.ref('account.invoice_supplier_form').id, 'form')]
            action['res_id'] = invoices[0]
        else:
            action = {'type': 'ir.actions.act_window_close'}
        return action

    @api.multi
    def action_supplier_invoice(self):
        return self._account_invoice()

    @api.multi
    def action_account_invoice(self):
        return self._account_invoice()


class AccountInvoicePickingLine(models.TransientModel):
    _name = "picking.account.invoice.line"
    _description = "Transfer Picking lines to invoice"

    picking_invoice_id = fields.Many2one('picking.account.invoice', 'Wizard picking to invoice',
                                         required=True, index=True)
    name = fields.Text(string='Description', required=True)
    origin = fields.Char(string='Source Document',
                         help="Reference of the document that produced this invoice.")
    sequence = fields.Integer(default=10,
                              help="Gives the sequence of this line when displaying the invoice.")
    uom_id = fields.Many2one('product.uom', string='Unit of Measure')
    product_id = fields.Many2one('product.product', string='Product', ondelete='restrict')
    product_image = fields.Binary('Product Image', related="product_id.image", store=False, readonly=True)
    price_unit = fields.Float(string='Unit Price', required=True, digits=dp.get_precision('Product Price'))
    quantity = fields.Float(string='Quantity', digits=dp.get_precision('Product Unit of Measure'),
                            required=True, default=1)
    company_id = fields.Many2one('res.company', 'Company', related='picking_invoice_id.company_id')
    categ_id = fields.Many2one('product.category', 'Product Category', related="product_id.categ_id")
    tax_id = fields.Many2many('account.tax', string='Taxes',
                              domain=['|', ('active', '=', False), ('active', '=', True)])
    move_id = fields.Many2one('stock.move', 'Stock move')

    @api.multi
    def _compute_tax_id(self):
        for line in self:
            fpos = line.picking_invoice_id.partner_id.property_account_position_id
            # If company_id is set, always filter taxes by the company
            taxes = line.product_id.taxes_id.filtered(lambda r: not line.company_id or r.company_id == line.company_id)
            line.tax_id = fpos.map_tax(taxes, line.product_id,
                                       line.picking_invoice_id.partner_shipping_id) if fpos else taxes

    @api.multi
    def _prepare_invoice_line(self):
        self.ensure_one()
        # _logger.info("LINE %s:%s:%s" % (self, self.move_id, self.product_id))
        move = self.move_id
        self.product_id = move.product_id
        self.uom_id = move.product_uom
        self.categ_id = move.product_id.categ_id
        self.name = move.product_id.with_context(lang=self.picking_invoice_id.partner_id.lang).display_name
        self._compute_tax_id()
        product = self.product_id.with_context(force_company=self.company_id.id)
        account = product.property_account_income_id or product.categ_id.property_account_income_categ_id
        if not account:
            raise UserError(
                _('Please define income account for this product: "%s" (id:%d) - or for its category: "%s".') %
                (self.product_id.name, self.product_id.id, self.product_id.categ_id.name))

        fpos = self.picking_invoice_id.partner_id.property_account_position_id
        if fpos:
            account = fpos.map_account(account)
        price_unit = self.company_id.currency_id.with_context({'date': self.picking_invoice_id.date}).compute(
            abs(self.price_unit),
            self.picking_invoice_id.currency_id)
        return {
            'name': self.name,
            'sequence': self.sequence,
            'origin': self.origin,
            'account_id': account.id,
            'price_unit': price_unit,
            'quantity': self.quantity,
            'uom_id': self.uom_id.id,
            'product_id': self.product_id.id or False,
            'move_line_ids': [(4, self.move_id.id)],
            'move_lines': [(4, r) for r in self.move_id.move_line_ids.ids],
        }
