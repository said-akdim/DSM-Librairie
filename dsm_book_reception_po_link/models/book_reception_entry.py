from odoo import models


class BookReceptionEntry(models.Model):
    _inherit = 'book.reception.entry'

    def _dsm_pending_move(self, product):
        """Même recherche que book_stock._update_stock_move : le mouvement de
        réception en attente le plus ancien pour ce fournisseur et ce livre."""
        return self.env['stock.move'].search([
            ('picking_id.partner_id', '=', self.partner_id.id),
            ('product_id', '=', product.id),
            ('picking_id.picking_type_id.code', '=', 'incoming'),
            ('state', 'in', ['assigned', 'confirmed']),
        ], order='date asc', limit=1)

    def action_validate(self):
        # Avant la validation, noter la ligne de commande que book_stock va
        # utiliser pour chaque livre (après, les mouvements sont terminés).
        po_line_by_entry = {}
        for entry in self:
            mapping = {}
            for line in entry.entry_line_ids:
                if line.product_id and line.product_id.id not in mapping:
                    move = entry._dsm_pending_move(line.product_id)
                    if move.purchase_line_id:
                        mapping[line.product_id.id] = move.purchase_line_id
            po_line_by_entry[entry.id] = mapping

        res = super().action_validate()

        for entry in self:
            mapping = po_line_by_entry.get(entry.id) or {}
            bill = entry.vendor_bill_id
            if not mapping or not bill or bill.state != 'draft':
                continue
            for bill_line in bill.invoice_line_ids:
                if bill_line.purchase_line_id or not bill_line.product_id:
                    continue
                po_line = mapping.get(bill_line.product_id.id)
                if po_line:
                    bill_line.purchase_line_id = po_line.id
        return res
