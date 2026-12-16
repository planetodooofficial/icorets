# -*- coding: utf-8 -*-
from odoo import api, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    @api.model
    def _get_pos_source_location_stock(self, config, product_tmpl_ids=None):
        """Return {product_tmpl_id: available_qty} for the POS config's source location via single SQL query."""
        source_location = config.picking_type_id.default_location_src_id
        if not source_location:
            return {}

        location_ids = self.env['stock.location'].sudo().search([
            ('id', 'child_of', source_location.id),
        ]).ids
        if not location_ids:
            return {}

        if product_tmpl_ids is not None:
            product_tmpl_ids = list(product_tmpl_ids)
            if not product_tmpl_ids:
                return {}
            self.env.cr.execute(
                """
                SELECT pp.product_tmpl_id,
                       SUM(sq.quantity - sq.reserved_quantity) AS avail
                FROM stock_quant sq
                JOIN product_product pp ON pp.id = sq.product_id
                WHERE sq.location_id IN %s
                  AND pp.product_tmpl_id IN %s
                GROUP BY pp.product_tmpl_id
                HAVING SUM(sq.quantity - sq.reserved_quantity) > 0
                """,
                (tuple(location_ids), tuple(product_tmpl_ids)),
            )
        else:
            self.env.cr.execute(
                """
                SELECT pp.product_tmpl_id,
                       SUM(sq.quantity - sq.reserved_quantity) AS avail
                FROM stock_quant sq
                JOIN product_product pp ON pp.id = sq.product_id
                JOIN product_template pt ON pt.id = pp.product_tmpl_id
                WHERE sq.location_id IN %s
                  AND pt.available_in_pos = TRUE
                GROUP BY pp.product_tmpl_id
                HAVING SUM(sq.quantity - sq.reserved_quantity) > 0
                """,
                (tuple(location_ids),),
            )

        qty_by_tmpl = {tmpl_id: float(avail) for tmpl_id, avail in self.env.cr.fetchall()}

        # If stock is updated at session closing, deduct paid orders from the
        # current open session whose pickings have not yet been created.
        session = config.current_session_id
        if qty_by_tmpl and session and session.state != 'closed' and session.update_stock_at_closing:
            self.env.cr.execute(
                """
                SELECT pp.product_tmpl_id, SUM(pol.qty)
                FROM pos_order_line pol
                JOIN pos_order po ON po.id = pol.order_id
                JOIN product_product pp ON pp.id = pol.product_id
                WHERE po.session_id = %s
                  AND po.state IN ('paid', 'done', 'invoiced')
                  AND NOT EXISTS (
                      SELECT 1 FROM stock_picking sp WHERE sp.pos_order_id = po.id
                  )
                  AND pp.product_tmpl_id IN %s
                GROUP BY pp.product_tmpl_id
                """,
                (session.id, tuple(qty_by_tmpl.keys())),
            )
            for tmpl_id, sold_qty in self.env.cr.fetchall():
                remaining = qty_by_tmpl[tmpl_id] - float(sold_qty or 0.0)
                if remaining > 0:
                    qty_by_tmpl[tmpl_id] = remaining
                else:
                    del qty_by_tmpl[tmpl_id]

        return qty_by_tmpl

    @api.model
    def _load_pos_data_domain(self, data, config):
        domain = super()._load_pos_data_domain(data, config)
        if config.picking_type_id.default_location_src_id:
            qty_by_tmpl = self._get_pos_source_location_stock(config)
            domain = [*domain, ('id', 'in', list(qty_by_tmpl.keys()))]
        return domain

    @api.model
    def get_pos_source_location_stock(self, config_id, product_tmpl_ids=None):
        """RPC endpoint for POS frontend to refresh live source-location stock."""
        config = self.env['pos.config'].browse(config_id)
        if not config.exists() or not config.picking_type_id.default_location_src_id:
            return {}
        qty_by_tmpl = self._get_pos_source_location_stock(config, product_tmpl_ids=product_tmpl_ids)
        if product_tmpl_ids is not None:
            return {tmpl_id: qty_by_tmpl.get(tmpl_id, 0.0) for tmpl_id in product_tmpl_ids}
        return qty_by_tmpl

    @api.model
    def _load_pos_data_read(self, records, config):
        read_records = super()._load_pos_data_read(records, config)
        if read_records and config.picking_type_id.default_location_src_id:
            tmpl_ids = [rec['id'] for rec in read_records]
            qty_by_tmpl = self._get_pos_source_location_stock(config, product_tmpl_ids=tmpl_ids)
            for rec in read_records:
                rec['_pos_available_qty'] = qty_by_tmpl.get(rec['id'], 0.0)
        return read_records
