from odoo import models, _


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        """Après la validation d'une réception, détecte les articles qui
        correspondent à des commandes clients en attente et ouvre une alerte
        permettant de les réserver pour les clients concernés.
        """
        res = super().button_validate()

        # Si super() renvoie une action (ex. assistant de reliquat), on la
        # laisse se dérouler : l'alerte sera déclenchée à la validation finale.
        if isinstance(res, dict):
            return res

        incoming_done = self.filtered(
            lambda p: p.picking_type_code == 'incoming' and p.state == 'done'
        )
        if not incoming_done:
            return res

        wizard = incoming_done._dsm_build_reception_alert()
        if wizard:
            return wizard
        return res

    def _dsm_build_reception_alert(self):
        """Construit l'assistant d'alerte si des articles reçus correspondent
        à des commandes clients en attente. Retourne l'action window ou None.
        """
        Line = self.env['dsm.customer.order.line']

        # Quantités reçues par produit sur ces réceptions
        received = {}
        for picking in self:
            for move in picking.move_ids.filtered(lambda m: m.state == 'done'):
                qty = move.quantity
                if qty > 0:
                    received[move.product_id.id] = \
                        received.get(move.product_id.id, 0.0) + qty

        if not received:
            return None

        # Lignes de commandes clients en attente pour ces produits (FIFO)
        pending_lines = Line.search(
            [
                ('product_id', 'in', list(received.keys())),
                ('qty_pending', '>', 0),
                ('order_state', 'in', ('confirmed', 'partial')),
            ],
            order='order_id, id',
        )
        if not pending_lines:
            return None

        # Allocation FIFO : on ne propose que ce qui peut être couvert
        remaining = dict(received)
        wizard_lines = []
        for line in pending_lines:
            avail = remaining.get(line.product_id.id, 0.0)
            if avail <= 0:
                continue
            alloc = min(avail, line.qty_pending)
            remaining[line.product_id.id] = avail - alloc
            wizard_lines.append((0, 0, {
                'order_line_id': line.id,
                'qty_available': alloc,
                'qty_to_reserve': alloc,
            }))

        if not wizard_lines:
            return None

        wizard = self.env['dsm.reception.alert.wizard'].create({
            'picking_ids': [(6, 0, self.ids)],
            'line_ids': wizard_lines,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': _('Articles commandés reçus — réserver pour les clients'),
            'res_model': 'dsm.reception.alert.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }
