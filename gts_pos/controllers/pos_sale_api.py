# -*- coding: utf-8 -*-
import json
from datetime import datetime

from odoo import http
from odoo.http import request, Response


class GtsPosSaleApiController(http.Controller):

    def _json_response(self, payload, status=200):
        return Response(
            json.dumps(payload, default=str),
            status=status,
            content_type='application/json',
        )

    @http.route(
        '/api/pos/sales',
        type='http',
        auth='public',
        methods=['GET', 'POST'],
        csrf=False,
    )
    def get_pos_sales_by_date(self, **kwargs):
        params = dict(kwargs)
        if request.httprequest.method == 'POST' and request.httprequest.data:
            try:
                body = json.loads(request.httprequest.data.decode('utf-8'))
                if isinstance(body, dict):
                    params.update(body)
            except (ValueError, UnicodeDecodeError):
                return self._json_response(
                    {'status': 'error', 'message': 'Invalid JSON request body.'},
                    status=400,
                )

        date_str = (params.get('date') or '').strip()
        if not date_str:
            return self._json_response(
                {'status': 'error', 'message': "Missing required parameter 'date' (format: YYYY-MM-DD)."},
                status=400,
            )

        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return self._json_response(
                {'status': 'error', 'message': "Invalid 'date' format. Expected YYYY-MM-DD."},
                status=400,
            )

        doc_type_filter = (params.get('doc_type') or params.get('DocType') or '').strip().upper()
        if doc_type_filter and doc_type_filter not in ('INV', 'CN'):
            return self._json_response(
                {'status': 'error', 'message': "Invalid 'doc_type'. Allowed values: 'INV' or 'CN'."},
                status=400,
            )

        PosConfig = request.env['pos.config'].sudo()
        config_domain = [('enable_pos_sale_api', '=', True)]
        pos_config_id = params.get('pos_config_id')
        if pos_config_id:
            try:
                config_domain.append(('id', '=', int(pos_config_id)))
            except (TypeError, ValueError):
                return self._json_response(
                    {'status': 'error', 'message': "Invalid 'pos_config_id'. Must be an integer."},
                    status=400,
                )

        enabled_configs = PosConfig.search(config_domain)
        if not enabled_configs:
            return self._json_response(
                {'status': 'error', 'message': 'POS Sale API is disabled in POS Settings.'},
                status=403,
            )

        provided_key = (
            request.httprequest.headers.get('X-API-Key')
            or params.get('api_key')
            or ''
        ).strip()
        tokens = [c.pos_sale_api_token.strip() for c in enabled_configs if c.pos_sale_api_token]
        if tokens and provided_key not in tokens:
            return self._json_response(
                {'status': 'error', 'message': 'Unauthorized: invalid or missing API key.'},
                status=401,
            )

        move_types = ('out_invoice', 'out_refund')
        if doc_type_filter == 'INV':
            move_types = ('out_invoice',)
        elif doc_type_filter == 'CN':
            move_types = ('out_refund',)

        # 1. Invoices & credit notes directly linked to POS orders
        pos_orders = request.env['pos.order'].sudo().search([
            ('config_id', 'in', enabled_configs.ids),
            ('account_move', '!=', False),
            ('account_move.state', '=', 'posted'),
            ('account_move.move_type', 'in', move_types),
            ('account_move.invoice_date', '=', target_date),
        ])
        invoices = pos_orders.mapped('account_move')

        # 2. Credit notes created as reversals of POS invoices (if CN included)
        if 'out_refund' in move_types:
            cn_moves = request.env['account.move'].sudo().search([
                ('state', '=', 'posted'),
                ('move_type', '=', 'out_refund'),
                ('invoice_date', '=', target_date),
                ('reversed_entry_id', '!=', False),
                ('reversed_entry_id.pos_order_ids.config_id', 'in', enabled_configs.ids),
            ])
            invoices |= cn_moves

        invoices = invoices.sorted(key=lambda m: (m.invoice_date, m.id))

        invoice_rows = []
        for inv in invoices:
            is_cn = inv.move_type == 'out_refund'
            sign = -1 if is_cn else 1
            discount_amt = sum(
                (line.price_unit * line.quantity) * ((line.discount or 0.0) / 100.0)
                for line in inv.invoice_line_ids
                if line.display_type == 'product' and line.discount
            )
            invoice_rows.append({
                'doc_type': 'CN' if is_cn else 'INV',
                'invoice_no': inv.name or '',
                'untaxed_amount': round(sign * abs(inv.amount_untaxed or 0.0), 2),
                'discount': round(sign * abs(discount_amt), 2),
                'tax': round(sign * abs(inv.amount_tax or 0.0), 2),
                'total': round(sign * abs(inv.amount_total or 0.0), 2),
            })

        return self._json_response({
            'status': 'success',
            'date': date_str,
            'invoices': invoice_rows,
        })
