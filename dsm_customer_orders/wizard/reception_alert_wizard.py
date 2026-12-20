from odoo import models, fields, api, _
from odoo.exceptions import UserError


class DsmReceptionAlertWizard(models.TransientModel):
    _name = 'dsm.reception.alert.wizard'
    _description = "Alerte réception — réservation articles commandés"

    picking_ids = fields.Many2many('stock.picking', string='Réceptions')
    line_ids = fields.One2many(
        'dsm.reception.alert.wizard.line', 'wizard_id', string='Articles à réserver',
    )
    client_count = fields.Integer('Clients concernés', compute='_compute_summary')
    line_count = fields.Integer('Lignes', compute='_compute_summary')

    @api.depends('line_ids', 'line_ids.partner_id')
    def _compute_summary(self):
        for wiz in self:
            wiz.line_count = len(wiz.line_ids)
            wiz.client_count = len(wiz.line_ids.mapped('partner_id'))

    # ── Ouverture manuelle depuis le menu (stock disponible) ───────────
    @api.model
    def action_open_from_stock(self):
        """Point d'entrée du menu « Articles reçus à affecter ».

        Calcule, à la demande, les articles actuellement disponibles en stock
        qui correspondent à des commandes clients en attente (allocation FIFO),
        puis ouvre l'assistant de réservation pré-rempli.
        """
        Line = self.env['dsm.customer.order.line']
        pending = Line.search(
            [('qty_pending', '>', 0),
             ('order_state', 'in', ('confirmed', 'partial'))],
            order='order_id, id',
        )
        if not pending:
            return self._dsm_notify(
                _("Aucune commande client en attente de réception."))

        product_ids = pending.mapped('product_id').ids
        # Stock libre (disponible) par produit dans les emplacements internes.
        # Lecture en sudo : un vendeur n'a pas forcément accès au stock.
        quant_data = self.env['stock.quant'].sudo()._read_group(
            [('product_id', 'in', product_ids),
             ('location_id.usage', '=', 'internal')],
            groupby=['product_id'],
            aggregates=['quantity:sum', 'reserved_quantity:sum'],
        )
        available = {
            product.id: (qty or 0.0) - (reserved or 0.0)
            for product, qty, reserved in quant_data
        }

        remaining = dict(available)
        wizard_lines = []
        for line in pending:
            avail = remaining.get(line.product_id.id, 0.0)
            if avail <= 0:
                continue
            alloc = min(avail, line.qty_pending)
            if alloc <= 0:
                continue
            remaining[line.product_id.id] = avail - alloc
            wizard_lines.append((0, 0, {
                'order_line_id': line.id,
                'qty_available': alloc,
                'qty_to_reserve': alloc,
            }))

        if not wizard_lines:
            return self._dsm_notify(_(
                "Aucun article en stock à réserver pour les commandes en "
                "attente."))

        wizard = self.create({'line_ids': wizard_lines})
        return {
            'type': 'ir.actions.act_window',
            'name': _('Articles reçus à affecter aux commandes'),
            'res_model': 'dsm.reception.alert.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }

    @api.model
    def _dsm_notify(self, message):
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _("Rien à réserver"),
                'message': message,
                'type': 'info',
                'sticky': False,
            },
        }

    def action_reserve(self):
        """Réserve les articles reçus pour chaque client, crée les pickings de
        réservation et notifie les clients par WhatsApp.
        """
        self.ensure_one()
        to_process = self.line_ids.filtered(lambda l: l.qty_to_reserve > 0)
        if not to_process:
            raise UserError(_("Aucune quantité à réserver."))

        # Regroupement par commande client. Les écritures sur les commandes
        # sont faites en sudo : la réception est validée par un magasinier qui
        # n'a pas forcément les droits d'écriture sur les commandes de vente.
        orders = to_process.mapped('order_line_id.order_id')
        for order in orders:
            order_wiz_lines = to_process.filtered(
                lambda l: l.order_line_id.order_id == order)
            picking = self._create_reservation_picking(order, order_wiz_lines)

            reserved_details = []
            for wl in order_wiz_lines:
                ol = wl.order_line_id.sudo()
                ol.qty_reserved += wl.qty_to_reserve
                ol.state = 'reserved'
                if picking:
                    ol.delivery_picking_id = picking.id
                reserved_details.append(
                    f"• {ol.product_id.display_name} x {int(wl.qty_to_reserve)}")

            order.sudo()._recompute_state()
            self._notify_client(order, reserved_details, picking)

        return {'type': 'ir.actions.act_window_close'}

    def _create_reservation_picking(self, order, wiz_lines):
        """Crée un bon de livraison réservant les articles reçus pour le client.

        Les opérations de stock sont faites en sudo : l'assistant peut être
        lancé aussi bien par un magasinier (droits stock) que par un vendeur
        (droits ventes), sans exiger les deux jeux de droits.
        """
        Picking = self.env['stock.picking'].sudo()
        warehouse = self.env['stock.warehouse'].sudo().search(
            [('company_id', '=', order.company_id.id)], limit=1)
        if not warehouse or not warehouse.out_type_id:
            return Picking.browse()

        picking_type = warehouse.out_type_id
        src_location = picking_type.default_location_src_id or warehouse.lot_stock_id
        dest_location = (
            order.partner_id.property_stock_customer
            or self.env.ref('stock.stock_location_customers')
        )

        moves = []
        for wl in wiz_lines:
            product = wl.order_line_id.product_id
            moves.append((0, 0, {
                'name': product.display_name,
                'product_id': product.id,
                'product_uom_qty': wl.qty_to_reserve,
                'product_uom': product.uom_id.id,
                'location_id': src_location.id,
                'location_dest_id': dest_location.id,
            }))

        picking = Picking.create({
            'partner_id': order.partner_id.id,
            'picking_type_id': picking_type.id,
            'location_id': src_location.id,
            'location_dest_id': dest_location.id,
            'origin': order.name,
            'move_ids': moves,
        })
        # Confirme puis tente la réservation du stock disponible
        picking.action_confirm()
        picking.action_assign()
        return picking

    def _notify_client(self, order, reserved_details, picking):
        articles = "\n".join(reserved_details)
        ref = picking.name if picking else order.name
        body = _(
            "Bonjour %(client)s,\n"
            "Bonne nouvelle ! Les articles suivants de votre commande "
            "n° %(order)s sont arrivés et ont été réservés pour vous :\n\n"
            "%(articles)s\n\n"
            "Référence de retrait : %(ref)s\n"
            "Vous pouvez passer les récupérer à la librairie DSM. Merci !"
        ) % {
            'client': order.partner_id.name,
            'order': order.name,
            'articles': articles,
            'ref': ref,
        }
        # order.sudo() : le chatter de la commande est écrit alors que le
        # magasinier n'a qu'un accès en lecture sur les commandes de vente.
        self.env['dsm.whatsapp.message'].sudo().send_message(
            partner=order.partner_id, body=body, order=order.sudo())


class DsmReceptionAlertWizardLine(models.TransientModel):
    _name = 'dsm.reception.alert.wizard.line'
    _description = "Ligne d'alerte réception"

    wizard_id = fields.Many2one(
        'dsm.reception.alert.wizard', required=True, ondelete='cascade')
    order_line_id = fields.Many2one(
        'dsm.customer.order.line', string='Ligne de commande', required=True)
    order_id = fields.Many2one(
        related='order_line_id.order_id', string='Commande', readonly=True)
    partner_id = fields.Many2one(
        related='order_line_id.partner_id', string='Client', readonly=True)
    product_id = fields.Many2one(
        related='order_line_id.product_id', string='Article', readonly=True)
    qty_pending = fields.Float(
        related='order_line_id.qty_pending', string='En attente', readonly=True)
    qty_available = fields.Float('Reçu disponible', readonly=True)
    qty_to_reserve = fields.Float('À réserver')
