from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .res_partner import TYPES_INSTITUTIONNELS

DSM_STATUTS = [
    ('recue', 'Reçue'),
    ('confirmee', 'Confirmée'),
    ('en_preparation', 'En préparation'),
    ('prete', 'Prête'),
    ('partielle', 'Partiellement livrée'),
    ('livree', 'Livrée'),
    ('facturee', 'Facturée'),
    ('annulee', 'Annulée'),
]


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    dsm_canal = fields.Selection(
        [('comptoir', 'Comptoir'), ('institutionnel', 'Institutionnel')],
        string='Canal', compute='_compute_dsm_canal', store=True,
        readonly=False, precompute=True, index=True, tracking=True,
    )
    dsm_bc_numero = fields.Char(
        'N° BC client', copy=False, tracking=True,
        help="Numéro du bon de commande émis par l'établissement.",
    )
    dsm_bc_date = fields.Date('Date BC client', copy=False)
    dsm_liste_id = fields.Many2one(
        'dsm.liste.scolaire', string='Liste scolaire', copy=False, index=True,
    )
    dsm_statut = fields.Selection(
        DSM_STATUTS, string='Suivi', compute='_compute_dsm_statut',
        store=True, index=True, tracking=True, group_expand='_group_expand_dsm_statut',
    )
    dsm_qty_commandee = fields.Float(
        'Qté commandée', compute='_compute_dsm_quantites', store=True,
        digits='Product Unit of Measure',
    )
    dsm_qty_livree = fields.Float(
        'Qté livrée', compute='_compute_dsm_quantites', store=True,
        digits='Product Unit of Measure',
    )
    dsm_taux_livraison = fields.Float(
        'Livré (%)', compute='_compute_dsm_quantites', store=True,
        aggregator='avg',
    )

    # ── Calculs ────────────────────────────────────────────────────────

    @api.depends('partner_id')
    def _compute_dsm_canal(self):
        for order in self:
            type_client = order.partner_id.commercial_partner_id.dsm_type_client
            order.dsm_canal = 'institutionnel' if type_client in TYPES_INSTITUTIONNELS else 'comptoir'

    def _dsm_lignes_physiques(self):
        self.ensure_one()
        return self.order_line.filtered(
            lambda l: not l.display_type and l.product_id.type == 'consu'
        )

    @api.depends('order_line.product_uom_qty', 'order_line.qty_delivered',
                 'order_line.display_type', 'order_line.product_id')
    def _compute_dsm_quantites(self):
        for order in self:
            lignes = order._dsm_lignes_physiques()
            commandee = sum(lignes.mapped('product_uom_qty'))
            livree = sum(min(l.qty_delivered, l.product_uom_qty) for l in lignes)
            order.dsm_qty_commandee = commandee
            order.dsm_qty_livree = livree
            order.dsm_taux_livraison = (livree / commandee * 100.0) if commandee else 0.0

    @api.depends('state', 'invoice_status', 'delivery_status',
                 'picking_ids.state', 'picking_ids.dsm_prepa_state',
                 'picking_ids.picking_type_code',
                 'order_line.qty_delivered', 'order_line.product_uom_qty')
    def _compute_dsm_statut(self):
        for order in self:
            order.dsm_statut = order._dsm_calcul_statut()

    def _dsm_calcul_statut(self):
        self.ensure_one()
        if self.state == 'cancel':
            return 'annulee'
        if self.state in ('draft', 'sent'):
            return 'recue'

        livraisons = self.picking_ids.filtered(lambda p: p.picking_type_code == 'outgoing')
        ouvertes = livraisons.filtered(lambda p: p.state not in ('done', 'cancel'))
        faites = livraisons.filtered(lambda p: p.state == 'done')
        lignes = self._dsm_lignes_physiques()

        if not ouvertes and (faites or not lignes):
            # Tout est livré (ou commande sans article physique)
            return 'facturee' if self.invoice_status == 'invoiced' else 'livree'
        if faites or any(l.qty_delivered for l in lignes):
            return 'partielle'
        if ouvertes and all(p.dsm_prepa_state == 'prete' for p in ouvertes):
            return 'prete'
        if any(p.dsm_prepa_state in ('en_cours', 'prete') for p in ouvertes):
            return 'en_preparation'
        return 'confirmee'

    @api.model
    def _group_expand_dsm_statut(self, values, domain):
        return [key for key, _label in DSM_STATUTS]

    # ── Contraintes métier ─────────────────────────────────────────────

    def action_confirm(self):
        for order in self:
            if (order.partner_id.commercial_partner_id.dsm_bc_obligatoire
                    and not order.dsm_bc_numero):
                raise UserError(_(
                    "Le client %s exige un N° de bon de commande.\n"
                    "Renseignez le champ « N° BC client » avant de confirmer.",
                    order.partner_id.commercial_partner_id.display_name,
                ))
        return super().action_confirm()

    def _prepare_invoice(self):
        vals = super()._prepare_invoice()
        if self.dsm_bc_numero and not vals.get('ref'):
            vals['ref'] = self.dsm_bc_numero
        return vals

    # ── Actions ────────────────────────────────────────────────────────

    def action_dsm_view_preparation(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'dsm_commande_client.action_dsm_a_preparer')
        action['domain'] = [('sale_id', '=', self.id)]
        action['context'] = {}
        return action

    # ── API application mobile ─────────────────────────────────────────

    @api.model
    def dsm_get_suivi_commandes(self, partner_id, limit=20):
        """Renvoie les commandes d'un client avec leur statut de suivi.

        Appelé par l'application mobile (onglet « Mes commandes »).
        """
        partner = self.env['res.partner'].browse(int(partner_id)).exists()
        if not partner:
            return []
        orders = self.search(
            [('partner_id', 'child_of', partner.commercial_partner_id.id)],
            limit=int(limit), order='date_order desc, id desc',
        )
        statuts = dict(DSM_STATUTS)
        resultat = []
        for order in orders:
            resultat.append({
                'id': order.id,
                'name': order.name,
                'date_order': fields.Datetime.to_string(order.date_order) if order.date_order else False,
                'commitment_date': fields.Datetime.to_string(order.commitment_date) if order.commitment_date else False,
                'amount_total': order.amount_total,
                'currency': order.currency_id.symbol or '',
                'state': order.state,
                'dsm_canal': order.dsm_canal,
                'dsm_statut': order.dsm_statut,
                'dsm_statut_label': statuts.get(order.dsm_statut, ''),
                'dsm_bc_numero': order.dsm_bc_numero or '',
                'dsm_qty_commandee': order.dsm_qty_commandee,
                'dsm_qty_livree': order.dsm_qty_livree,
                'dsm_taux_livraison': round(order.dsm_taux_livraison, 1),
                'lignes': [{
                    'produit': line.product_id.display_name,
                    'qty_commandee': line.product_uom_qty,
                    'qty_livree': line.qty_delivered,
                } for line in order.order_line.filtered(lambda l: not l.display_type)],
            })
        return resultat
