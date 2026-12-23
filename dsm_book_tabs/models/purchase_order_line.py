from odoo import api, fields, models


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    dsm_qty_to_receive = fields.Float(
        string="Reste à recevoir", digits='Product Unit of Measure',
        compute='_compute_dsm_qty_to_receive',
    )

    @api.depends('move_ids.state', 'move_ids.product_uom_qty')
    def _compute_dsm_qty_to_receive(self):
        # Même règle que « PO actifs » (dsm_book_supplier) : les réceptions ouvertes.
        for line in self:
            line.dsm_qty_to_receive = sum(line.move_ids.filtered(
                lambda m: m.picking_type_id.code == 'incoming'
                and m.state not in ('done', 'cancel')).mapped('product_uom_qty'))
