from odoo import api, fields, models


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    dsm_qty_to_receive = fields.Float(
        string="Reste à recevoir", digits='Product Unit of Measure',
        compute='_compute_dsm_qty_to_receive',
    )

    @api.depends('product_qty', 'qty_received')
    def _compute_dsm_qty_to_receive(self):
        for line in self:
            line.dsm_qty_to_receive = max(0.0, line.product_qty - line.qty_received)
