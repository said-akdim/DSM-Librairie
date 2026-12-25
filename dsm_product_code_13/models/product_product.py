import re

from odoo import _, api, models
from odoo.exceptions import ValidationError

CODE_FIELDS = ('barcode', 'default_code')
CODE_13_RE = re.compile(r'[0-9]{13}')
# Référence fabriquée par les imports de livres : tiret + fin du code-barres.
SHORT_REFERENCE_RE = re.compile(r'-[0-9]+')


def is_code_13(code):
    return isinstance(code, str) and bool(CODE_13_RE.fullmatch(code))


def expand_short_reference(vals, barcode=None):
    """Remplace une référence « -12345 » par le code-barres, s'il a 13 chiffres."""
    reference = vals.get('default_code')
    barcode = vals.get('barcode') or barcode
    if (isinstance(reference, str) and SHORT_REFERENCE_RE.fullmatch(reference)
            and is_code_13(barcode)):
        return dict(vals, default_code=barcode)
    return vals


class ProductProduct(models.Model):
    _inherit = 'product.product'

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [expand_short_reference(vals) for vals in vals_list]
        products = super().create(vals_list)
        for product, vals in zip(products, vals_list):
            product._check_code_13(vals)
        return products

    def write(self, vals):
        if not any(vals.get(field) for field in CODE_FIELDS):
            return super().write(vals)
        if len(self) == 1:
            vals = expand_short_reference(vals, self.barcode)
        for product in self:
            # Un ancien code non conforme peut être réenregistré à l'identique.
            product._check_code_13({
                field: vals[field] for field in CODE_FIELDS
                if field in vals and vals[field] != product[field]
            })
        return super().write(vals)

    def _check_code_13(self, vals):
        self.ensure_one()
        # Pendant l'installation d'un module, ses propres articles sont acceptés.
        if self.type == 'service' or not self.env.registry.ready:
            return
        labels = {
            'barcode': _("Le code-barres"),
            'default_code': _("La référence interne"),
        }
        errors = []
        for field in CODE_FIELDS:
            code = vals.get(field)
            if not code or is_code_13(code):
                continue
            code = str(code)
            if re.fullmatch(r'[0-9]+', code):
                reason = _("%s chiffres au lieu de 13", len(code))
            else:
                reason = _("seuls 13 chiffres sont acceptés, sans lettre, espace ni tiret")
            error = _("%(field)s « %(code)s » est refusé(e) : %(reason)s.",
                      field=labels[field], code=code, reason=reason)
            if re.fullmatch(r'[0-9]{12}', code):
                error += " " + _("Si l'article porte un code à 12 chiffres, ajoutez un 0 devant.")
            errors.append(error)
        if errors:
            raise ValidationError("\n".join([
                _("Article : %s", self.name or ''),
                *errors,
                _("Corrigez le code ou laissez le champ vide."),
            ]))
