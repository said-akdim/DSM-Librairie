from odoo import _, fields, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    dsm_prepa_state = fields.Selection(
        [
            ('a_preparer', 'À préparer'),
            ('en_cours', 'En préparation'),
            ('prete', 'Prête'),
        ],
        string='Préparation', default='a_preparer', copy=False,
        tracking=True, index=True,
        help="Étape de préparation suivie par le magasin. Un reliquat "
             "repart toujours à « À préparer ».",
    )
    dsm_preparateur_id = fields.Many2one(
        'res.users', string='Préparateur', copy=False, tracking=True,
    )
    dsm_canal = fields.Selection(related='sale_id.dsm_canal', string='Canal', store=True)
    dsm_bc_numero = fields.Char(related='sale_id.dsm_bc_numero', string='N° BC client')
    dsm_bc_date = fields.Date(related='sale_id.dsm_bc_date', string='Date BC client')

    def _dsm_check_preparable(self):
        for picking in self:
            if picking.state in ('done', 'cancel'):
                raise UserError(_("Le transfert %s est déjà terminé ou annulé.", picking.name))

    def action_dsm_commencer_preparation(self):
        self._dsm_check_preparable()
        self.write({
            'dsm_prepa_state': 'en_cours',
            'dsm_preparateur_id': self.env.user.id,
        })

    def action_dsm_marquer_prete(self):
        self._dsm_check_preparable()
        for picking in self:
            vals = {'dsm_prepa_state': 'prete'}
            if not picking.dsm_preparateur_id:
                vals['dsm_preparateur_id'] = self.env.user.id
            picking.write(vals)
            if picking.sale_id:
                picking.sale_id.message_post(body=_(
                    "Commande prête : %(picking)s est préparé et attend le retrait ou la livraison.",
                    picking=picking.name,
                ))

    def action_dsm_reset_preparation(self):
        self._dsm_check_preparable()
        self.write({'dsm_prepa_state': 'a_preparer'})
