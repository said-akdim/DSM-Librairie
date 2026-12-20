from odoo import models, fields, api, _
from odoo.exceptions import UserError


class DsmCustomerOrder(models.Model):
    _name = 'dsm.customer.order'
    _description = 'Commande client (librairie)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'
    _rec_name = 'name'

    name = fields.Char(
        'N° commande', required=True, copy=False, readonly=True, index=True,
        default=lambda self: _('Nouvelle'),
    )
    partner_id = fields.Many2one(
        'res.partner', string='Client', required=True, tracking=True,
        index=True, domain=[('customer_rank', '>', 0)],
    )
    partner_phone = fields.Char(
        related='partner_id.phone', string='Téléphone', readonly=True,
    )
    partner_mobile = fields.Char(
        related='partner_id.mobile', string='Mobile', readonly=True,
    )
    date_order = fields.Datetime(
        'Date de commande', default=fields.Datetime.now, tracking=True,
    )
    user_id = fields.Many2one(
        'res.users', string='Vendeur', default=lambda self: self.env.user,
    )
    company_id = fields.Many2one(
        'res.company', string='Société',
        default=lambda self: self.env.company, required=True,
    )
    note = fields.Text('Notes internes')

    state = fields.Selection(
        [
            ('draft', 'Brouillon'),
            ('confirmed', 'Confirmée'),
            ('partial', 'Partiellement reçue'),
            ('ready', 'Prête (à retirer)'),
            ('done', 'Livrée'),
            ('cancel', 'Annulée'),
        ],
        default='draft', string='État', readonly=True, tracking=True, copy=False,
    )

    line_ids = fields.One2many(
        'dsm.customer.order.line', 'order_id', string='Articles',
        copy=True,
    )

    # ── Statistiques ───────────────────────────────────────────────────
    line_count = fields.Integer('Nb articles', compute='_compute_counts')
    qty_ordered_total = fields.Float('Qté commandée', compute='_compute_counts')
    qty_reserved_total = fields.Float('Qté réservée', compute='_compute_counts')
    qty_pending_total = fields.Float('Qté en attente', compute='_compute_counts')
    whatsapp_count = fields.Integer('WhatsApp', compute='_compute_whatsapp_count')

    @api.depends('line_ids', 'line_ids.qty_ordered',
                 'line_ids.qty_reserved', 'line_ids.qty_pending')
    def _compute_counts(self):
        for order in self:
            order.line_count = len(order.line_ids)
            order.qty_ordered_total = sum(order.line_ids.mapped('qty_ordered'))
            order.qty_reserved_total = sum(order.line_ids.mapped('qty_reserved'))
            order.qty_pending_total = sum(order.line_ids.mapped('qty_pending'))

    def _compute_whatsapp_count(self):
        data = self.env['dsm.whatsapp.message']._read_group(
            [('order_id', 'in', self.ids)],
            groupby=['order_id'], aggregates=['__count'],
        )
        mapped = {order.id: count for order, count in data}
        for order in self:
            order.whatsapp_count = mapped.get(order.id, 0)

    # ── Création / séquence ────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals['name'] == _('Nouvelle'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'dsm.customer.order') or _('Nouvelle')
        return super().create(vals_list)

    # ── Recalcul de l'état selon les lignes ────────────────────────────
    def _recompute_state(self):
        """Met à jour l'état selon l'avancement des réservations/livraisons."""
        for order in self:
            if order.state in ('draft', 'cancel'):
                continue
            lines = order.line_ids.filtered(lambda l: l.state != 'cancel')
            if not lines:
                continue
            if all(l.state == 'delivered' for l in lines):
                order.state = 'done'
            elif all(l.qty_reserved >= l.qty_ordered for l in lines):
                order.state = 'ready'
            elif any(l.qty_reserved > 0 for l in lines):
                order.state = 'partial'
            else:
                order.state = 'confirmed'

    # ── Actions ────────────────────────────────────────────────────────
    def action_confirm(self):
        for order in self:
            if order.state != 'draft':
                raise UserError(_("Seule une commande en brouillon peut être confirmée."))
            if not order.line_ids:
                raise UserError(_("Impossible de confirmer une commande sans article."))
            order.state = 'confirmed'
            order._send_confirmation_whatsapp()
        return True

    def action_cancel(self):
        self.write({'state': 'cancel'})
        self.line_ids.write({'state': 'cancel'})
        return True

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})
        return True

    def action_set_done(self):
        """Marque la commande comme livrée (articles retirés par le client)."""
        for order in self:
            order.line_ids.filtered(
                lambda l: l.state == 'reserved'
            ).write({'state': 'delivered'})
            order._recompute_state()
        return True

    def action_view_whatsapp(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Messages WhatsApp'),
            'res_model': 'dsm.whatsapp.message',
            'view_mode': 'list,form',
            'domain': [('order_id', '=', self.id)],
            'context': {'default_order_id': self.id,
                        'default_partner_id': self.partner_id.id},
        }

    # ── WhatsApp ───────────────────────────────────────────────────────
    def _send_confirmation_whatsapp(self):
        """Envoie au client le récapitulatif de sa commande après validation."""
        self.ensure_one()
        articles = "\n".join(
            f"• {line.product_id.display_name} x {int(line.qty_ordered)}"
            for line in self.line_ids
        )
        body = _(
            "Bonjour %(client)s,\n"
            "Votre commande n° %(ref)s a bien été enregistrée auprès de la "
            "librairie DSM.\n\n"
            "Articles commandés :\n%(articles)s\n\n"
            "Nous vous préviendrons dès réception de vos articles. Merci !"
        ) % {
            'client': self.partner_id.name,
            'ref': self.name,
            'articles': articles,
        }
        self.env['dsm.whatsapp.message'].send_message(
            partner=self.partner_id, body=body, order=self,
        )


class DsmCustomerOrderLine(models.Model):
    _name = 'dsm.customer.order.line'
    _description = 'Article de commande client'
    _order = 'order_id, sequence, id'

    order_id = fields.Many2one(
        'dsm.customer.order', string='Commande', required=True,
        ondelete='cascade', index=True,
    )
    sequence = fields.Integer('Séquence', default=10)
    partner_id = fields.Many2one(
        related='order_id.partner_id', string='Client', store=True,
    )
    order_state = fields.Selection(
        related='order_id.state', string='État commande', store=True,
    )
    product_id = fields.Many2one(
        'product.product', string='Article', required=True, index=True,
    )
    product_barcode = fields.Char(
        related='product_id.barcode', string='Code-barres', readonly=True,
    )
    qty_ordered = fields.Float(
        'Qté commandée', default=1.0, digits='Product Unit of Measure',
        required=True,
    )
    qty_reserved = fields.Float(
        'Qté réservée', default=0.0, digits='Product Unit of Measure',
        readonly=True, copy=False,
    )
    qty_pending = fields.Float(
        'Qté en attente', compute='_compute_qty_pending', store=True,
        digits='Product Unit of Measure',
    )
    price_unit = fields.Float('Prix unitaire', digits='Product Price')

    delivery_picking_id = fields.Many2one(
        'stock.picking', string='Picking de réservation', readonly=True,
        copy=False,
    )

    state = fields.Selection(
        [
            ('pending', 'En attente'),
            ('reserved', 'Reçu / réservé'),
            ('delivered', 'Livré'),
            ('cancel', 'Annulé'),
        ],
        default='pending', string='État', copy=False,
    )

    @api.depends('qty_ordered', 'qty_reserved')
    def _compute_qty_pending(self):
        for line in self:
            line.qty_pending = max(0.0, line.qty_ordered - line.qty_reserved)

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.price_unit = self.product_id.list_price
