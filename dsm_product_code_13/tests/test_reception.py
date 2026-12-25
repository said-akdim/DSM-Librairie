import base64
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import CODE, OLD_CODE, OTHER_CODE, ProductCodeCommon


@tagged('post_install', '-at_install')
class TestReception(ProductCodeCommon):

    def setUp(self):
        super().setUp()
        self.vendor = self.env['res.partner'].create({'name': "Fournisseur test", 'supplier_rank': 1})

    # --- Validation d'un bon ---

    def _entry(self, *lines):
        entry = self.env['book.reception.entry'].create({
            'partner_id': self.vendor.id,
            'entry_line_ids': [(0, 0, {
                'product_id': product.id, 'qty_received': 1, 'price_unit': 10,
                'csv_internal_ref': reference,
            }) for product, reference in lines],
        })
        entry.action_map_lines()
        return entry

    def test_bad_reference_is_ignored_and_noted(self):
        first = self._create('product.product', barcode=CODE, default_code=CODE)
        second = self._create('product.product', name="Stylo <b>", barcode=OTHER_CODE)
        entry = self._entry((first, '03906'), (second, 'REF & 1'))
        entry.action_validate()
        self.assertEqual(entry.state, 'done')
        self.assertEqual(first.default_code, CODE)
        self.assertFalse(second.default_code)
        notes = entry.message_ids.filtered(lambda m: 'ignorées' in (m.body or ''))
        self.assertEqual(len(notes), 1)
        self.assertIn('« 03906 »', notes.body)
        self.assertIn('« REF &amp; 1 »', notes.body)
        self.assertIn('Stylo &lt;b&gt;', notes.body)

    def test_good_references_are_applied_without_note(self):
        first = self._create('product.product', barcode=CODE)
        second = self._create('product.product', barcode=OTHER_CODE)
        old = self._old_product(barcode=OLD_CODE, default_code='A280')
        entry = self._entry((first, OTHER_CODE), (second, '-00024'), (old, 'A280'))
        entry.action_validate()
        self.assertEqual(entry.state, 'done')
        self.assertEqual(first.default_code, OTHER_CODE)
        self.assertEqual(second.default_code, OTHER_CODE)
        self.assertEqual(old.default_code, 'A280')
        self.assertFalse(entry.message_ids.filtered(lambda m: 'ignorées' in (m.body or '')))

    # --- Import CSV ---

    def _import(self, *rows, header="EAN13;QTE RECUE;PRIX D'ACHAT;TITRE"):
        wizard = self.env['stock.reception.import'].create({
            'partner_id': self.vendor.id,
            'csv_file': base64.b64encode('\n'.join([header, *rows]).encode()),
        })
        connector = self.env.registry['dilicom.connector']
        with patch.object(connector, 'fetch_product_data', lambda self, ean: {}):
            return self.env['book.reception.entry'].browse(wizard.action_import()['res_id'])

    def test_csv_lists_every_bad_line_and_creates_nothing(self):
        entries = self.env['book.reception.entry'].search_count([])
        with self.assertRaises(UserError) as error:
            self._import('9789999001205;1;10;A', '978999900122;1;10;B', '',
                         '36192103104878;1;10;C', '9,78E+12;1;10;D')
        message = str(error.exception)
        self.assertIn("3 ligne(s)", message)
        self.assertIn("Ligne 3 : « 978999900122 » (12 chiffres au lieu de 13)", message)
        self.assertIn("Ligne 5 : « 36192103104878 » (14 chiffres au lieu de 13)", message)
        self.assertIn("Ligne 6 : « 9,78E+12 »", message)
        self.assertNotIn('9789999001205', message)
        self.assertEqual(self.env['book.reception.entry'].search_count([]), entries)
        self.assertFalse(self.env['product.product'].search([('barcode', '=', '9789999001205')]))

    def test_csv_with_comma(self):
        with self.assertRaisesRegex(UserError, "Ligne 2 : « 123 »"):
            self._import('123,1,10,A', header="ean,qty,price,title")

    def test_csv_accepts_old_product_and_new_good_code(self):
        old = self._old_product(barcode=OLD_CODE)
        entry = self._import(OLD_CODE + ';1;10;A', '9789999001205;2;10;B')
        self.assertEqual(len(entry.entry_line_ids), 2)
        self.assertIn(old, entry.entry_line_ids.product_id)
