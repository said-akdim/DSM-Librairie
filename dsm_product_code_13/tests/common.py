from odoo.tests import TransactionCase

CODE = '2990000000017'
OTHER_CODE = '2990000000024'
OLD_CODE = '999-9-99-999999-1'


class ProductCodeCommon(TransactionCase):

    def _create(self, model='product.template', **vals):
        defaults = {'name': "Article test", 'type': 'consu'}
        if 'is_supply' in self.env['product.template']._fields:
            defaults['is_supply'] = True  # classement Livre ou Papeterie obligatoire chez DSM
        return self.env[model].create({**defaults, **vals})

    def _old_product(self, **codes):
        """Article enregistré avant le contrôle, avec un code non conforme."""
        product = self._create('product.product')
        for field, code in codes.items():
            self.env.cr.execute(
                f'UPDATE product_product SET {field} = %s WHERE id = %s', (code, product.id))
        product.invalidate_recordset()
        return product
