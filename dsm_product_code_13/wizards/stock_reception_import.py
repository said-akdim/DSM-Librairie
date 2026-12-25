import base64
import csv
import io

from odoo import _, models
from odoo.exceptions import UserError

from ..models.product_product import is_code_13

EAN_COLUMNS = ('EAN13', 'ean', 'EAN')


class StockReceptionImport(models.TransientModel):
    _inherit = 'stock.reception.import'

    def _parse_csv(self):
        """Contrôle tous les codes du fichier avant la moindre création."""
        data = super()._parse_csv()
        codes = {line['ean'] for line in data if line.get('ean') and not is_code_13(line['ean'])}
        if not codes:
            return data
        # Un ancien article garde son code : il doit rester réceptionnable.
        known = self.env['product.product'].search([('barcode', 'in', list(codes))])
        codes -= set(known.mapped('barcode'))
        if not codes:
            return data
        Product = self.env['product.product']
        errors = [
            _("Ligne %(line)s : « %(code)s » (%(reason)s)",
              line=number, code=code, reason=Product._code_13_problem(code))
            for number, code in self._csv_line_numbers() if code in codes
        ]
        raise UserError("\n".join([
            _("Fichier refusé : %s ligne(s) avec un code non conforme. Rien n'a été créé.", len(errors)),
            *errors,
            _("Corrigez ces codes dans le fichier, puis importez-le à nouveau."),
        ]))

    def _csv_line_numbers(self):
        """Liste (numéro de ligne du fichier, code) ; la lecture d'origine perd ces numéros."""
        text = base64.b64decode(self.csv_file).decode('utf-8-sig')
        for delimiter in ';,':
            reader = csv.reader(io.StringIO(text), delimiter=delimiter)
            header = [name.strip() for name in next(reader, [])]
            columns = [header.index(name) for name in EAN_COLUMNS if name in header]
            if columns:
                return [
                    (reader.line_num, next(
                        (row[i].strip() for i in columns if i < len(row) and row[i]), ''))
                    for row in reader
                ]
        return []
