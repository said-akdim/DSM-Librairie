from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ListeScolaire(models.Model):
    _inherit = 'dsm.liste.scolaire'

    ecole_id = fields.Many2one(
        'res.partner', string='École (client)',
        domain="[('is_company', '=', True), ('dsm_type_client', '=', 'ecole')]",
        help="Fiche client de l'école, utilisée pour les commandes clients.",
    )
    sale_order_ids = fields.One2many('sale.order', 'dsm_liste_id', string='Commandes clients')
    sale_order_count = fields.Integer('Nb commandes clients', compute='_compute_sale_order_count')

    @api.depends('sale_order_ids')
    def _compute_sale_order_count(self):
        for rec in self:
            rec.sale_order_count = len(rec.sale_order_ids)

    @api.onchange('ecole_id')
    def _onchange_ecole_id(self):
        if self.ecole_id:
            self.ecole_nom = self.ecole_id.name

    def action_creer_commande_client(self):
        self.ensure_one()
        if not self.ligne_ids.filtered('product_id'):
            raise UserError(_('La liste ne contient aucun titre adopté.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Créer la commande client'),
            'res_model': 'dsm.liste.commande.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_liste_id': self.id},
        }

    def action_view_sale_orders(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Commandes clients'),
            'res_model': 'sale.order',
            'view_mode': 'list,form',
            'domain': [('dsm_liste_id', '=', self.id)],
            'context': {'default_dsm_liste_id': self.id},
        }
