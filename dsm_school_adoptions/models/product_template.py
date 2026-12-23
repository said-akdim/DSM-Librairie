from datetime import date

from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    adoption_line_ids = fields.Many2many(
        'school.list.line', string='Adoptions par année',
        compute='_compute_adoption_line_ids',
        help="Listes scolaires contenant ce titre, de l'année la plus récente "
             "à la plus ancienne.",
    )

    def _compute_adoption_line_ids(self):
        # Mêmes lignes que « Nb écoles adoptantes » (listes_scolaires_odoo).
        lines = self.env['school.list.line'].sudo().search(
            [('product_id', 'in', self.product_variant_ids.ids)])
        lines = lines.sorted(lambda l: (l.school.name or '', l.school_level.name or ''))
        lines = lines.sorted(lambda l: l.school_year.date_start or date.min, reverse=True)
        for template in self:
            template.adoption_line_ids = lines.filtered(
                lambda l: l.product_id in template.product_variant_ids).ids
