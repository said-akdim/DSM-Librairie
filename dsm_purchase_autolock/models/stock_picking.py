from odoo import models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def _action_done(self):
        res = super()._action_done()
        # Une réception peut regrouper plusieurs bons : on part des lignes.
        orders = self.move_ids.purchase_line_id.order_id | self.purchase_id
        if orders:
            orders._dsm_autolock_received()
        return res
