# -*- coding: utf-8 -*-
"""Move v16 POD documents into attachments.

In v16 ``account.move.pod_document_id`` was a Binary with attachment=False, so
the files live in the ``account_move.pod_document_id`` column. In v19 the field
is attachment=True and Odoo only reads ir.attachment, so the old PODs were not
visible. This copies every column value that has no attachment yet.
"""
import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)
BATCH = 200


def migrate(cr, version):
    cr.execute("""
        SELECT data_type FROM information_schema.columns
         WHERE table_name = 'account_move' AND column_name = 'pod_document_id'
    """)
    if not cr.fetchone():
        _logger.info("POD migration: no legacy column, nothing to do")
        return

    cr.execute("""
        SELECT m.id FROM account_move m
         WHERE m.pod_document_id IS NOT NULL
           AND NOT EXISTS (
               SELECT 1 FROM ir_attachment a
                WHERE a.res_model = 'account.move'
                  AND a.res_field = 'pod_document_id'
                  AND a.res_id = m.id)
         ORDER BY m.id
    """)
    move_ids = [r[0] for r in cr.fetchall()]
    _logger.info("POD migration: %s legacy POD documents to move", len(move_ids))
    if not move_ids:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    Attachment = env['ir.attachment']
    done = 0
    for start in range(0, len(move_ids), BATCH):
        chunk = move_ids[start:start + BATCH]
        cr.execute("""
            SELECT id, pod_document_id, pod_document_name, company_id
              FROM account_move WHERE id IN %s
        """, [tuple(chunk)])
        vals_list = []
        for move_id, data, name, company_id in cr.fetchall():
            if not data:
                continue
            # attachment=False Binary columns hold the base64 text as bytea
            datas = bytes(data)
            vals_list.append({
                'name': name or 'POD Document',
                'res_model': 'account.move',
                'res_field': 'pod_document_id',
                'res_id': move_id,
                'type': 'binary',
                'datas': datas,
                'company_id': company_id,
            })
        if vals_list:
            Attachment.create(vals_list)
        done += len(vals_list)
        env.invalidate_all()
        _logger.info("POD migration: %s/%s moved", done, len(move_ids))

    # The legacy column is left untouched as a backup.
    _logger.info("POD migration finished: %s documents moved", done)
