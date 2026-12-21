from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestPurchaseAutolock(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.vendor = cls.env['res.partner'].create({'name': 'Fournisseur test'})
        cls.book_a = cls.env['product.product'].create({
            'name': 'Livre A', 'type': 'consu', 'is_storable': True})
        cls.book_b = cls.env['product.product'].create({
            'name': 'Livre B', 'type': 'consu', 'is_storable': True})
        cls.service = cls.env['product.product'].create({
            'name': 'Frais de port', 'type': 'service'})

    def _make_po(self, lines):
        po = self.env['purchase.order'].create({
            'partner_id': self.vendor.id,
            'order_line': [(0, 0, {
                'product_id': p.id, 'product_qty': q, 'price_unit': 10.0,
            }) for p, q in lines],
        })
        po.button_confirm()
        return po

    def _receive(self, picking, qties, backorder=True):
        for move in picking.move_ids:
            move.quantity = qties.get(move.product_id, 0.0)
            move.picked = True
        res = picking.button_validate()
        if isinstance(res, dict) and res.get('res_model') == 'stock.backorder.confirmation':
            wizard = Form(self.env['stock.backorder.confirmation'].with_context(res['context'])).save()
            if backorder:
                wizard.process()
            else:
                wizard.process_cancel_backorder()

    def test_full_receipt_locks(self):
        po = self._make_po([(self.book_a, 4), (self.book_b, 4), (self.service, 1)])
        self._receive(po.picking_ids, {self.book_a: 4, self.book_b: 4})
        self.assertEqual(po.state, 'done')

    def test_partial_receipt_stays_open_then_locks(self):
        po = self._make_po([(self.book_a, 4)])
        self._receive(po.picking_ids, {self.book_a: 1})
        self.assertEqual(po.state, 'purchase')
        backorder = po.picking_ids.filtered(lambda p: p.state not in ('done', 'cancel'))
        self.assertTrue(backorder)
        self._receive(backorder, {self.book_a: 3})
        self.assertEqual(po.state, 'done')

    def test_partial_receipt_without_backorder_stays_open(self):
        po = self._make_po([(self.book_a, 4)])
        self._receive(po.picking_ids, {self.book_a: 1}, backorder=False)
        self.assertEqual(po.state, 'purchase')

    def test_over_receipt_locks(self):
        po = self._make_po([(self.book_a, 5)])
        self._receive(po.picking_ids, {self.book_a: 9})
        self.assertEqual(po.state, 'done')

    def test_mass_action_on_existing_orders(self):
        po_full = self._make_po([(self.book_a, 2)])
        self._receive(po_full.picking_ids, {self.book_a: 2})
        po_full.button_unlock()  # simule un bon reçu avant le module
        po_open = self._make_po([(self.book_b, 2)])
        self.assertEqual(po_full.state, 'purchase')
        (po_full | po_open).action_dsm_lock_fully_received()
        self.assertEqual(po_full.state, 'done')
        self.assertEqual(po_open.state, 'purchase')
        # Sans sélection (menu) : traite tous les bons confirmés
        po_full.button_unlock()
        self.env['purchase.order'].browse().action_dsm_lock_fully_received()
        self.assertEqual(po_full.state, 'done')
