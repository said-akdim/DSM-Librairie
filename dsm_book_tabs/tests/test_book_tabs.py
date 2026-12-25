from datetime import timedelta

from odoo import Command, fields
from odoo.tests import Form, TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestBookTabs(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.nationale, cls.diwan, cls.sochepress = cls.env['res.partner'].create([
            {'name': 'Test Nationale'}, {'name': 'Test Diwan'}, {'name': 'Test Sochepress'}])
        cls.book = cls.env['product.template'].create({
            'name': 'Matilda test', 'is_storable': True,
            'seller_ids': [
                Command.create({'partner_id': cls.nationale.id, 'sequence': 1, 'delay': 3}),
                Command.create({'partner_id': cls.nationale.id, 'sequence': 2, 'min_qty': 10}),
                Command.create({'partner_id': cls.diwan.id, 'sequence': 3}),
                Command.create({'partner_id': cls.sochepress.id, 'sequence': 4}),
            ],
        })

    def _stock_report(self, partner, qty, price, days_ago=0):
        self.env['supplier.stock.report'].create({
            'partner_id': partner.id,
            'date_report': fields.Date.today() - timedelta(days=days_ago),
            'line_ids': [Command.create({
                'product_id': self.book.product_variant_id.id,
                'qty_available': qty, 'price': price})],
        })

    def test_availability(self):
        self._stock_report(self.nationale, 2, 50, days_ago=10)
        self._stock_report(self.nationale, 12, 58)
        self._stock_report(self.sochepress, 0, 60)
        lines = self.book.availability_line_ids
        self.assertEqual(lines.partner_id, self.nationale | self.diwan | self.sochepress)
        self.assertEqual(len(lines), 3, "Un distributeur à deux tarifs n'a qu'une ligne")
        by_partner = {line.partner_id: line for line in lines}
        self.assertEqual(by_partner[self.nationale].dsm_stock_state, 'available')
        self.assertEqual(by_partner[self.nationale].dsm_stock_qty, 12)
        self.assertEqual(by_partner[self.nationale].dsm_stock_price, 58)
        self.assertEqual(by_partner[self.nationale].dsm_stock_date, fields.Date.today())
        self.assertEqual(by_partner[self.diwan].dsm_stock_state, 'unknown')
        self.assertEqual(by_partner[self.sochepress].dsm_stock_state, 'out')

    def test_pending_purchases(self):
        orders = self.env['purchase.order'].create([{
            'partner_id': partner.id,
            'order_line': [Command.create({
                'product_id': self.book.product_variant_id.id,
                'product_qty': 5, 'price_unit': 40})],
        } for partner in (self.nationale, self.diwan)])
        orders[0].button_confirm()
        picking = orders[0].picking_ids
        picking.move_ids.quantity = 2
        picking.move_ids.picked = True
        picking._action_done()  # réception partielle : le reliquat reste ouvert
        orders[0].button_done()
        self.book.invalidate_recordset()
        lines = self.book.pending_purchase_line_ids
        self.assertEqual(lines, orders[0].order_line, "Une demande de prix ne compte pas")
        self.assertEqual(lines.dsm_qty_to_receive, 3)
        self.assertEqual(self.book.pending_purchase_qty, 3)
        self.assertEqual(self.book.pending_purchase_count, 1)

        # Reliquat annulé : plus rien n'est attendu.
        orders[0].picking_ids.filtered(lambda p: p.state != 'done').action_cancel()
        self.book.invalidate_recordset()
        self.assertFalse(self.book.pending_purchase_line_ids)
        self.assertEqual(self.book.pending_purchase_qty, 0)

    def test_form_saves_without_changing_sellers(self):
        before = self.book.seller_ids.ids
        with Form(self.book) as form:
            form.name = 'Matilda modifié'
        self.assertEqual(self.book.seller_ids.ids, before)

    def test_new_book_form(self):
        with Form(self.env['product.template']) as form:
            form.name = 'Nouveau livre'
        self.assertFalse(form.record.availability_line_ids)
        self.assertFalse(form.record.pending_purchase_line_ids)

    def test_archived_book_without_active_variant(self):
        self.book.action_archive()
        self.book.invalidate_recordset()
        self.assertFalse(self.book.product_variant_id)
        self.assertFalse(self.book.pending_purchase_line_ids)
        self.assertEqual(len(self.book.availability_line_ids), 3)
