from odoo import _, models
from odoo.tools import float_compare


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def _dsm_is_fully_received(self):
        """Vrai si le bon est confirmé, sans réception ouverte, et que chaque
        ligne d'article (hors services, sections et notes) a été reçue en
        totalité ou au-delà."""
        self.ensure_one()
        if self.state != 'purchase':
            return False
        if any(p.state not in ('done', 'cancel') for p in self.picking_ids):
            return False
        goods_lines = self.order_line.filtered(
            lambda l: not l.display_type
            and l.product_id.type == 'consu'
            and l.product_qty > 0
        )
        if not goods_lines:
            return False
        return all(
            float_compare(
                line.qty_received, line.product_qty,
                precision_rounding=line.product_uom.rounding,
            ) >= 0
            for line in goods_lines
        )

    def _dsm_autolock_received(self):
        """Verrouille les bons de self entièrement reçus et renvoie ceux-là."""
        to_lock = self.filtered(lambda po: po._dsm_is_fully_received())
        if to_lock:
            to_lock.button_done()
            for po in to_lock:
                po.message_post(body=_(
                    "Bon verrouillé automatiquement : toutes les quantités "
                    "ont été reçues."
                ))
        return to_lock

    def action_dsm_lock_fully_received(self):
        """Action en masse. Sans sélection, traite tous les bons confirmés."""
        orders = self or self.search([('state', '=', 'purchase')])
        locked = orders._dsm_autolock_received()
        if locked:
            message = _("%(count)s bon(s) verrouillé(s) : %(names)s",
                        count=len(locked),
                        names=", ".join(locked.mapped('name')))
        else:
            message = _("Aucun bon entièrement reçu à verrouiller.")
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _("Verrouillage des bons reçus"),
                'message': message,
                'type': 'success' if locked else 'info',
                'sticky': bool(locked),
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
