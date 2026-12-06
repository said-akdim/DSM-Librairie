from odoo import api, fields, models

TYPES_INSTITUTIONNELS = ('ecole', 'entreprise', 'administration')


class ResPartner(models.Model):
    _inherit = 'res.partner'

    dsm_type_client = fields.Selection(
        [
            ('particulier', 'Particulier'),
            ('ecole', 'École'),
            ('entreprise', 'Entreprise'),
            ('administration', 'Administration'),
        ],
        string='Type de client', default='particulier', tracking=True,
    )
    dsm_est_institutionnel = fields.Boolean(
        'Client institutionnel', compute='_compute_dsm_est_institutionnel',
        store=True,
    )
    dsm_ice = fields.Char('ICE', size=15, help="Identifiant Commun de l'Entreprise (15 chiffres)")
    dsm_contact_referent_id = fields.Many2one(
        'res.partner', string='Contact référent',
        domain="[('parent_id', '=', id), ('is_company', '=', False)]",
        help="Personne à contacter pour les commandes (économe, intendant, acheteur…)",
    )
    dsm_bc_obligatoire = fields.Boolean(
        'BC obligatoire',
        help="Le N° de bon de commande de l'établissement est exigé "
             "pour confirmer une commande.",
    )
    dsm_sale_order_count = fields.Integer(
        'Commandes clients', compute='_compute_dsm_sale_order_count',
    )

    @api.depends('dsm_type_client', 'parent_id.dsm_type_client')
    def _compute_dsm_est_institutionnel(self):
        for partner in self:
            type_client = partner.commercial_partner_id.dsm_type_client or partner.dsm_type_client
            partner.dsm_est_institutionnel = type_client in TYPES_INSTITUTIONNELS

    def _compute_dsm_sale_order_count(self):
        data = self.env['sale.order']._read_group(
            [('partner_id', 'child_of', self.commercial_partner_id.ids),
             ('dsm_canal', '=', 'institutionnel')],
            ['partner_id'], ['__count'],
        )
        counts = {}
        for partner, count in data:
            commercial = partner.commercial_partner_id
            counts[commercial.id] = counts.get(commercial.id, 0) + count
        for partner in self:
            partner.dsm_sale_order_count = counts.get(partner.commercial_partner_id.id, 0)

    def action_dsm_view_commandes(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'dsm_commande_client.action_dsm_commandes_institutionnelles')
        action['domain'] = [('partner_id', 'child_of', self.commercial_partner_id.id)]
        action['context'] = {
            'default_partner_id': self.id,
            'default_dsm_canal': 'institutionnel',
        }
        return action
