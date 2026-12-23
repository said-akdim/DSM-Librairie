from odoo import fields, models


class ProductSupplierinfo(models.Model):
    _inherit = 'product.supplierinfo'

    dsm_stock_state = fields.Selection(
        [('available', 'Disponible'),
         ('out', 'Rupture'),
         ('unknown', 'Pas de données')],
        string="État", compute='_compute_dsm_stock',
    )
    dsm_stock_qty = fields.Float(
        string="Stock", digits=(16, 0), compute='_compute_dsm_stock',
        help="Stock annoncé par le distributeur dans son dernier état de stock.",
    )
    dsm_stock_price = fields.Monetary(
        string="Prix annoncé", currency_field='dsm_stock_currency_id',
        compute='_compute_dsm_stock',
    )
    dsm_stock_currency_id = fields.Many2one(
        'res.currency', string="Devise du stock", compute='_compute_dsm_stock',
    )
    dsm_stock_date = fields.Date(
        string="Données du", compute='_compute_dsm_stock',
        help="Date du dernier état de stock reçu pour ce livre.",
    )

    def _compute_dsm_stock(self):
        for seller in self:
            stock = self.env['supplier.stock.line']
            if seller.product_tmpl_id:
                stock = seller.product_tmpl_id._get_supplier_stock(seller.partner_id)
            if not stock:
                seller.dsm_stock_state = 'unknown'
            elif stock.qty_available > 0:
                seller.dsm_stock_state = 'available'
            else:
                seller.dsm_stock_state = 'out'
            seller.dsm_stock_qty = stock.qty_available
            seller.dsm_stock_price = stock.price
            seller.dsm_stock_currency_id = stock.currency_id
            seller.dsm_stock_date = stock.date_report
