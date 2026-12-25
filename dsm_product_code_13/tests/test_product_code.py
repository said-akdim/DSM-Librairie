from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

CODE = '2990000000017'
OTHER_CODE = '2990000000024'


@tagged('post_install', '-at_install')
class TestProductCode(TransactionCase):

    def _create(self, model='product.template', **vals):
        return self.env[model].create({'name': "Article test", 'type': 'consu', **vals})

    def _old_product(self, **codes):
        """Article enregistré avant le contrôle, avec un code non conforme."""
        product = self._create('product.product')
        for field, code in codes.items():
            self.env.cr.execute(
                f'UPDATE product_product SET {field} = %s WHERE id = %s', (code, product.id))
        product.invalidate_recordset()
        return product

    def test_accept_13_digits_and_empty(self):
        for model in ('product.template', 'product.product'):
            product = self._create(model, barcode=CODE, default_code=CODE)
            self.assertEqual((product.barcode, product.default_code), (CODE, CODE))
            product.write({'barcode': False, 'default_code': False})
            self.assertFalse(product.barcode)
        self._create(barcode='', default_code=False)

    def test_refuse_on_create(self):
        bad_codes = ('36192103104878', '195439950061', '12345678', '978-2-01-627099-8',
                     'A280', ' ' + CODE, '٢٩٩٠٠٠٠٠٠٠٠١٧')
        for model in ('product.template', 'product.product'):
            for field in ('barcode', 'default_code'):
                for code in bad_codes:
                    with self.subTest(model=model, field=field, code=code), \
                            self.assertRaises(ValidationError), self.cr.savepoint():
                        self._create(model, **{field: code})

    def test_refuse_on_write(self):
        for model in ('product.template', 'product.product'):
            product = self._create(model)
            for field in ('barcode', 'default_code'):
                with self.subTest(model=model, field=field), \
                        self.assertRaises(ValidationError), self.cr.savepoint():
                    product.write({field: '123'})

    def test_refuse_on_file_import(self):
        result = self.env['product.template'].load(
            ['name', 'barcode'], [["Bon", CODE], ["Mauvais", '36192103104878']])
        self.assertFalse(result['ids'])
        self.assertIn('36192103104878', result['messages'][0]['message'])

    def test_message_for_12_digits(self):
        with self.assertRaisesRegex(ValidationError, "ajoutez un 0 devant"):
            self._create(barcode='195439950061')

    def test_old_product_stays_editable(self):
        product = self._old_product(barcode='978-2-01-627099-8', default_code='-99998')
        product.write({'name': "Nouveau nom", 'list_price': 12})
        product.write({'barcode': '978-2-01-627099-8', 'default_code': '-99998'})
        product.product_tmpl_id.write({'list_price': 15, 'default_code': '-99998'})
        self.assertEqual(product.default_code, '-99998')
        with self.assertRaises(ValidationError), self.cr.savepoint():
            product.barcode = '978-2-01-627099-9'
        product.barcode = OTHER_CODE
        self.assertEqual(product.barcode, OTHER_CODE)

    def test_services_are_not_checked(self):
        service = self._create(type='service', default_code='REMISE')
        service.default_code = 'REMISE 2'
        self.assertEqual(service.default_code, 'REMISE 2')

    def test_short_reference_becomes_barcode(self):
        for model in ('product.template', 'product.product'):
            product = self._create(model, barcode=CODE, default_code='-00017')
            self.assertEqual(product.default_code, CODE)
            product.default_code = False
            product.default_code = '-00017'
            self.assertEqual(product.default_code, CODE)
            product.write({'barcode': False, 'default_code': False})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self._create(default_code='-00017')
