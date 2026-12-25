from markupsafe import Markup

from odoo import _, models

from .product_product import SHORT_REFERENCE_RE, is_code_13


class BookReceptionEntry(models.Model):
    _inherit = 'book.reception.entry'

    def action_validate(self):
        """Ignore les références CSV refusées, pour ne pas bloquer tout le bon."""
        for entry in self.filtered(lambda e: e.state == 'mapped'):
            entry._ignore_bad_csv_references()
        return super().action_validate()

    def _ignore_bad_csv_references(self):
        self.ensure_one()
        ignored = []
        for line in self.entry_line_ids:
            product, reference = line.product_id, line.csv_internal_ref
            if not reference or product.type == 'service' or is_code_13(reference):
                continue
            if SHORT_REFERENCE_RE.fullmatch(reference) and is_code_13(product.barcode):
                continue  # sera remplacée par le code-barres
            if reference != product.default_code:
                ignored.append(_(
                    "%(product)s : référence du fichier « %(reference)s » ignorée, "
                    "référence gardée : %(current)s",
                    product=product.name, reference=reference,
                    current=product.default_code or _("aucune")))
            line.csv_internal_ref = False
        if ignored:
            self.message_post(body=Markup("<p>%s</p><ul>%s</ul>") % (
                _("Références du fichier CSV ignorées, car elles n'ont pas 13 chiffres :"),
                Markup().join(Markup("<li>%s</li>") % text for text in ignored)))
