from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ListeCommandeWizard(models.TransientModel):
    _name = 'dsm.liste.commande.wizard'
    _description = 'Créer une commande client depuis une liste scolaire'

    liste_id = fields.Many2one('dsm.liste.scolaire', string='Liste scolaire', required=True)
    partner_id = fields.Many2one(
        'res.partner', string='Client', required=True,
        compute='_compute_partner_id', store=True, readonly=False, precompute=True,
    )
    nb_eleves = fields.Integer(
        "Coefficient (nb d'élèves)", default=1,
        help="Les quantités de la liste sont multipliées par ce nombre. "
             "Laissez 1 si la liste contient déjà les quantités totales.",
    )
    dsm_bc_numero = fields.Char('N° BC client')
    dsm_bc_date = fields.Date('Date BC client')
    commitment_date = fields.Datetime('Date de livraison souhaitée')
    ligne_ids = fields.One2many(
        'dsm.liste.commande.wizard.line', 'wizard_id', string='Articles',
        compute='_compute_ligne_ids', store=True, readonly=False,
    )

    @api.depends('liste_id')
    def _compute_partner_id(self):
        for wiz in self:
            wiz.partner_id = wiz.liste_id.ecole_id or wiz.partner_id

    @api.depends('liste_id')
    def _compute_ligne_ids(self):
        for wiz in self:
            commands = [(5, 0, 0)]
            for titre in wiz.liste_id.ligne_ids.filtered('product_id'):
                commands.append((0, 0, {
                    'product_id': titre.product_id.id,
                    'qty_liste': titre.qty_besoin,
                }))
            wiz.ligne_ids = commands

    def action_creer(self):
        self.ensure_one()
        lignes = self.ligne_ids.filtered(lambda l: l.product_id and l.quantite > 0)
        if not lignes:
            raise UserError(_('Aucun article avec une quantité supérieure à 0.'))
        order = self.env['sale.order'].create({
            'partner_id': self.partner_id.id,
            'dsm_canal': 'institutionnel',
            'dsm_liste_id': self.liste_id.id,
            'dsm_bc_numero': self.dsm_bc_numero,
            'dsm_bc_date': self.dsm_bc_date,
            'commitment_date': self.commitment_date,
            'origin': self.liste_id.name,
            'order_line': [(0, 0, {
                'product_id': line.product_id.id,
                'product_uom_qty': line.quantite,
            }) for line in lignes],
        })
        if self.partner_id and not self.liste_id.ecole_id \
                and self.partner_id.commercial_partner_id.dsm_type_client == 'ecole':
            self.liste_id.ecole_id = self.partner_id.commercial_partner_id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Commande client'),
            'res_model': 'sale.order',
            'view_mode': 'form',
            'res_id': order.id,
        }


class ListeCommandeWizardLine(models.TransientModel):
    _name = 'dsm.liste.commande.wizard.line'
    _description = 'Ligne de commande client depuis liste scolaire'

    wizard_id = fields.Many2one('dsm.liste.commande.wizard', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Article', required=True)
    qty_liste = fields.Float('Qté liste', digits=(16, 0), readonly=True)
    quantite = fields.Float(
        'Qté à commander', digits=(16, 0),
        compute='_compute_quantite', store=True, readonly=False,
    )
    qty_disponible = fields.Float(
        'Disponible', related='product_id.free_qty', digits=(16, 0),
    )

    @api.depends('qty_liste', 'wizard_id.nb_eleves')
    def _compute_quantite(self):
        for line in self:
            line.quantite = line.qty_liste * max(line.wizard_id.nb_eleves, 0)
