# Copyright 2022 Rosen Vladimirov
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import models, fields, api, _
from odoo.addons import decimal_precision as dp
from itertools import groupby
from odoo.osv import expression

import logging

_logger = logging.getLogger(__name__)


class PackingListStockPicking(models.Model):
    _name = 'stock.picking.packing.list'
    _description = 'Packing list by different pickings and packages'

    def _default_uom(self):
        weight_uom_id = self.env.ref('product.product_uom_kgm', raise_if_not_found=False)
        if not weight_uom_id:
            uom_categ_id = self.env.ref('product.product_uom_categ_kgm').id
            weight_uom_id = self.env['product.uom'].search([('category_id', '=', uom_categ_id), ('factor', '=', 1)],
                                                           limit=1)
        return weight_uom_id

    name = fields.Char('Name/Reference', index=True,
                       default=lambda self: self.env['ir.sequence'].next_by_code('stock.picking.packing.list'),
                       copy=False, required=True)
    origin = fields.Char('Source Document', compute='_compute_picking_ids')
    partner_id = fields.Many2one('res.partner', 'Partner')
    date = fields.Date('Date of packing list', default=fields.Datetime.now, copy=False)
    date_done = fields.Datetime('Date of Transfer', copy=False, help="Completion Date of Transfer")
    scheduled_date = fields.Datetime(
        'Scheduled Date', compute='_compute_picking_ids', store=True,
        index=True,
        help="Scheduled time for the first part of the shipment to be processed. Setting manually a value here would set it as expected date for all the stock moves.")
    delivery_type = fields.Selection(related='carrier_id.delivery_type', readonly=True)
    carrier_id = fields.Many2one("delivery.carrier", string="Carrier")
    volume = fields.Float(copy=False)
    weight = fields.Float(compute='_cal_weight', digits=dp.get_precision('Stock Weight'), store=True, compute_sudo=True)
    number_of_packages = fields.Integer(string='Number of Packages', compute='_compute_number_of_packages')
    weight_uom_id = fields.Many2one('product.uom', string='Unit of Measure', required=True, readonly="1",
                                    help="Unit of measurement for Weight", default=_default_uom)
    package_preparation_ids = fields.One2many('stock.picking.packing.list.line', inverse_name='package_list_id',
                                              string='Package Preparation')
    company_id = fields.Many2one('res.company', 'Company', index=True, required=True,
                                 default=lambda self: self.env['res.company']._company_default_get('stock.picking'))
    picking_ids = fields.Many2many('stock.picking', compute='_compute_picking_ids', string='Pickings')
    location_id = fields.Many2one('stock.location', "Source Location", compute='_compute_picking_ids')
    location_dest_id = fields.Many2one('stock.location', "Destination Location", compute='_compute_picking_ids')
    move_line_ids = fields.Many2many('stock.move.line', compute='_compute_picking_ids', string='Stock move line')
    move_lines = fields.Many2many('stock.move', compute='_compute_picking_ids', string='Stock move')
    backorder_id = fields.Many2one('stock.picking', string='Back Order of', compute='_compute_picking_ids')
    package_ids = fields.Many2many('stock.quant.package', compute='_compute_packages', string='Packages')
    weight_bulk = fields.Float('Bulk Weight', compute='_compute_bulk_weight')
    user_id = fields.Many2one('res.users', string='Warehouse person', default=lambda self: self.env.user)

    note = fields.Text('Notes')
    shipping_weight = fields.Float("Weight for Shipping", compute='_compute_shipping_weight')
    intrastat_ids = fields.One2many('stock.picking.list.intrastat', 'package_list_id', 'Intrastat information')
    state = fields.Selection(
        selection=[('draft', 'Draft'),
                   ('cancel', 'Cancelled'),
                   ('in_pack', 'In Pack'),
                   ('done', 'Done'),
                   ],
        default='draft',
        string='State',
        readonly=True,
        copy=False,
        compute='_compute_picking_ids',
    )
    picking_type_code = fields.Selection([
        ('incoming', 'Vendors'),
        ('outgoing', 'Customers'),
        ('internal', 'Internal')],
        default='outgoing',
        readonly=True,
        compute='_compute_picking_ids',
    )

    invoice_count = fields.Integer(string='# of Invoices', compute='_get_invoiced', readonly=True)
    invoice_ids = fields.Many2many("account.invoice", string='Invoices', compute="_get_invoiced", readonly=True,
                                   copy=False)

    print_properties = fields.One2many('product.properties.print', 'packing_list_id', 'Print properties', copy=False)
    category_print_properties = fields.Many2one('product.properties.print.category',
                                                'Default Print properties category')
    use_product_properties = fields.Selection([
        ('description', _('Use descriptions')),
        ('properties', _('Use properties')), ],
        string="Type product description",
        help='Choice type of the view for product description',
        default="description")
    product_prop_static_id = fields.Many2one("product.properties.static", 'Static Product properties', copy=False)
    invoice_sub_type = fields.Many2one("product.properties.static.dropdown",
                                       related="product_prop_static_id.invoice_sub_type")

    has_sets = fields.Boolean(string="Has sets", compute="_compute_has_sets")
    print_sets = fields.Boolean("Ungroup by sets")
    print_lots = fields.Boolean("Print Lots")
    sets_line = fields.One2many('product.set', compute="_compute_sets_line", string='Picking Sets Lines')

    # static_template_id = fields.Many2one('base.comment.template', 'Comment Template', related="product_prop_static_id.comment_template_id",
    #                                       domain="[('position', '=', 'prints')]")
    # static_note = fields.Html(string='Comment summary', related="product_prop_static_id.comment_template_id.text", store=True)

    @api.multi
    def _compute_has_sets(self):
        for record in self:
            record.has_sets = len([x.id for x in record.move_line_ids if x.product_set_id]) > 0

    @api.multi
    def _compute_sets_line(self):
        for record in self:
            record.sets_line = False
            sets_line = False
            for line in record.move_line_ids:
                if not sets_line:
                    sets_line = line.product_set_id
                else:
                    sets_line |= line.product_set_id
            if sets_line:
                record.sets_line = sets_line

    @api.multi
    def _get_invoiced(self):
        for record in self:
            invoice_ids = self.env['account.invoice']
            for move_id in record.move_lines:
                invoice_ids |= move_id.invoice_line_id.invoice_id
            record.update({
                'invoice_count': len(set(invoice_ids.ids)),
                'invoice_ids': invoice_ids.ids,
            })

    @api.multi
    def _compute_number_of_packages(self):
        for record in self:
            record.number_of_packages = len(record.package_preparation_ids.ids)

    @api.multi
    @api.depends('package_preparation_ids')
    def _compute_picking_ids(self):
        for record in self:
            # picking_ids = self.env['stock.picking']
            # stock_move_ids = self.env['stock.move']
            # stock_move_line_ids = self.env['stock.move.line']
            origin = []
            scheduled_date = []
            state = set([])
            picking_type_code = set([])
            for line in record.package_preparation_ids:
                state.update([line.state])
                for picking_id in line.picking_ids:
                    if picking_id.backorder_id:
                        record.backorder_id = picking_id.backorder_id
                    record.picking_ids |= picking_id
                    record.location_id = picking_id.location_id
                    record.location_dest_id = picking_id.location_dest_id
                    record.move_lines |= picking_id.mapped('move_lines')
                    record.move_line_ids |= picking_id.mapped('move_line_ids')
                    origin.append(picking_id.origin)
                    scheduled_date.append(picking_id.scheduled_date)
                    picking_type_code.update([picking_id.picking_type_code])

            if origin:
                record.origin = '-'.join(origin)
            if scheduled_date:
                record.scheduled_date = min(scheduled_date)
            if len(state) > 1:
                record.state = 'draft'
            elif len(state) > 0:
                record.state = list(state)[0]
            if len(picking_type_code) > 0:
                record.picking_type_code = list(picking_type_code)[-1]

    @api.depends('move_lines')
    def _cal_weight(self):
        for package_list in self:
            package_list.weight = sum(move.weight for move in package_list.move_lines if move.state != 'cancel')

    @api.one
    @api.depends('move_line_ids', 'move_line_ids.result_package_id')
    def _compute_packages(self):
        self.ensure_one()
        packs = set()
        for move_line in self.move_line_ids:
            if move_line.result_package_id:
                packs.add(move_line.result_package_id.id)
        self.package_ids = list(packs)

    @api.one
    @api.depends('move_line_ids', 'move_line_ids.result_package_id', 'move_line_ids.product_uom_id',
                 'move_line_ids.qty_done')
    def _compute_bulk_weight(self):
        weight = 0.0
        for move_line in self.move_line_ids:
            if move_line.product_id and not move_line.result_package_id:
                weight += move_line.product_uom_id._compute_quantity(move_line.qty_done,
                                                                     move_line.product_id.uom_id) * move_line.product_id.weight
        self.weight_bulk = weight

    @api.one
    @api.depends('package_ids', 'weight_bulk')
    def _compute_shipping_weight(self):
        self.shipping_weight = self.weight_bulk + sum([pack.shipping_weight for pack in self.package_ids])

    @api.model
    def _get_intrastat_value(self, intrastat_ids, vals):
        vals['intrastat_ids'] = []
        for group_id, lines in groupby(intrastat_ids.sorted(lambda r: r.hs_code_id.local_code),
                                       lambda r: r.hs_code_id):
            group_lines = list(lines)
            weight = gross_weight = 0.0
            for line in group_lines:
                weight += line.weight
                gross_weight += line.gross_weight
            vals['intrastat_ids'].append((0, False, {
                'hs_code_id': group_id.id,
                'hs_code': group_id.local_code,
                'weight': weight,
                'gross_weight': gross_weight,
            }))
        return vals

    @api.multi
    def remove_all_print_properties(self):
        for record in self:
            record.print_properties =  False

    @api.multi
    def set_all_print_properties(self):
        for record in self:
            record.print_properties = self.env['product.properties'].\
                set_all_print_properties(record, record.move_lines, default_res_model_id='packing_list_id')

    @api.multi
    def toggle_use_product_properties(self):
        self.ensure_one()
        use_product_properties = ['description', 'properties']
        use_product_properties_inx = [1, 0]
        self.use_product_properties = use_product_properties[use_product_properties_inx[use_product_properties.index(self.use_product_properties)]]

    @api.multi
    def action_view_invoice(self):
        self.ensure_one()
        invoices = self.mapped('invoice_ids')
        action = self.env.ref('account.action_invoice_tree1').read()[0]
        if len(invoices) > 1:
            action['domain'] = [('id', 'in', invoices.ids)]
        elif len(invoices) == 1:
            action['views'] = [(self.env.ref('account.invoice_form').id, 'form')]
            action['res_id'] = invoices.ids[0]
        else:
            action = {'type': 'ir.actions.act_window_close'}
        return action

    @api.multi
    def create_invoices(self):
        sale_order_ids = self.env['sale.order']
        vals = False
        for record in self:
            for line in record.move_lines:
                if line.sale_line_id:
                    sale_order_ids |= line.sale_line_id.order_id
        if sale_order_ids:
            res = self.env['sale.advance.payment.inv']. \
                with_context(dict(self._context, active_model='sale.order',
                                  active_ids=sale_order_ids.ids,
                                  open_invoices=True)).create({})
            vals = res.create_invoices()
        return vals

    @api.multi
    def order_lines_sets_layouted(self):
        picking_ids = self.env['stock.picking']
        for record in self:
            for picking_id in record.picking_ids:
                picking_ids |= picking_id
        return picking_ids.order_lines_sets_layouted()

    @api.model
    def create(self, vals):
        _logger.info("RES 2 %s" % vals)
        # if 'product_prop_static_id' not in vals:
        #     vals = self.env['product.properties.static'].static_property_data(self, vals, force_backport=False)
        # if 'package_preparation_ids' in vals:
        #     _logger.info("VALS %s" % vals)
        #     picking_ids = [x[2]['picking_id'] for x in vals['package_preparation_ids']]
        #     intrastat_ids = self.env['stock.picking.intrastat']
        #     for picking_id in self.env['stock.picking'].browse(picking_ids):
        #         intrastat_ids |= picking_id.intrastat_ids
        #     vals = self._get_intrastat_value(intrastat_ids, vals)
        _logger.info("RES 1 %s" % vals)
        res = super(PackingListStockPicking, self).create(vals)
        res.product_prop_static_id.write({'object_id': "%s,%d" % ("%s" % res._name, res.id)})
        _logger.info("RES %s" % res)
        intrastat_ids = self.env['stock.picking.intrastat']
        for picking_id in res.picking_ids:
            intrastat_ids |= picking_id.intrastat_ids
        intrastat_values = res._get_intrastat_value(intrastat_ids, vals)
        if intrastat_values.get('intrastat_ids'):
            res.update({'intrastat_ids': intrastat_values['intrastat_ids']})
        return res

    @api.multi
    def write(self, vals):
        self.ensure_one()
        if 'user_id' not in vals:
            self.user_id = self.env.user
        if 'product_prop_static_id' not in vals and not self.product_prop_static_id:
            vals = self.env['product.properties.static'].static_property_data(self, vals, force_backport=True)
        _logger.info("RES 3 %s" % vals)
        res = super(PackingListStockPicking, self).write(vals)
        if 'package_preparation_ids' in vals:
            self._cr.execute("DELETE FROM stock_picking_list_intrastat WHERE package_list_id=%s", (self.id,))
            if self._cr.rowcount:
                self.invalidate_cache()
            intrastat_ids = self.env['stock.picking.intrastat']
            for picking_id in self.picking_ids:
                intrastat_ids |= picking_id.intrastat_ids
            intrastat_values = self._get_intrastat_value(intrastat_ids, vals)
            if intrastat_values.get('intrastat_ids'):
                self.update({'intrastat_ids': intrastat_values['intrastat_ids']})
        return res


class PackingListStockPickingLine(models.Model):
    _name = 'stock.picking.packing.list.line'
    _description = 'Packing list by different pickings and packages details'

    package_list_id = fields.Many2one('stock.picking.packing.list', string='Package list', required=True,
                                      index=True, ondelete='cascade')
    package_prepare_id = fields.Many2one('stock.picking.package.preparation', 'Stock picking package preparation')
    state = fields.Selection(related='package_prepare_id.state')
    name = fields.Char(related='package_prepare_id.name')
    date = fields.Datetime(related='package_prepare_id.date')
    partner_id = fields.Many2one('res.partner', related='package_prepare_id.partner_id')
    package_id = fields.Many2one('stock.quant.package', related='package_prepare_id.package_id')
    date_done = fields.Datetime(related='package_prepare_id.date_done')
    picking_ids = fields.Many2many('stock.picking', related='package_prepare_id.picking_ids')


class ProductPropertiesPrint(models.Model):
    _inherit = "product.properties.print"

    packing_list_id = fields.Many2one('stock.picking.packing.list', 'Packing list', index=True, ondelete='cascade')
