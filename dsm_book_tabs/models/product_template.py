from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    availability_line_ids = fields.Many2many(
        'product.supplierinfo', string="Disponibilité par distributeur",
        compute='_compute_availability_line_ids',
        help="Un distributeur par ligne, dans l'ordre de priorité.",
    )
    pending_purchase_line_ids = fields.Many2many(
        'purchase.order.line', string="Détail des commandes en cours",
        compute='_compute_pending_purchase_line_ids',
    )

    def _compute_availability_line_ids(self):
        for product in self:
            # Un distributeur peut avoir plusieurs tarifs : une seule ligne suffit.
            first_by_partner = {}
            for seller in product.seller_ids.sorted('sequence'):
                first_by_partner.setdefault(seller.partner_id.id, seller.id)
            product.availability_line_ids = list(first_by_partner.values())

    def _compute_pending_purchase_line_ids(self):
        for product in self:
            # Mêmes lignes que le compteur « PO actifs » (dsm_book_supplier).
            # Une fiche archivée peut n'avoir aucune variante active.
            product.pending_purchase_line_ids = (
                product._pending_purchase_moves().purchase_line_id
                if product.product_variant_id else False)
