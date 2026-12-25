from odoo import api, models

from .product_product import expand_short_reference


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # Odoo transmet ensuite chaque code séparément à la variante, où il est
    # contrôlé. La référence courte se corrige donc ici, tant que les deux
    # codes sont connus ensemble.

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([expand_short_reference(vals) for vals in vals_list])

    def write(self, vals):
        if vals.get('default_code') and len(self) == 1:
            vals = expand_short_reference(vals, self.barcode)
        return super().write(vals)
