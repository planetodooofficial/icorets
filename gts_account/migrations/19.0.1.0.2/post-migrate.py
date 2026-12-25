# -*- coding: utf-8 -*-
"""Move every legacy binary column into the filestore.

Binary fields declared with attachment=True (the Odoo default) are read from
ir.attachment, which lives in the filestore. Data left in physical table
columns by v16 (fields that used attachment=False there, like the POD) is both
invisible in v19 and bloats the database. For every stored attachment=True
binary field whose table still has such a column, this:
  1. creates the missing ir.attachment from the column value, then
  2. empties the column for rows that now have their attachment.
"""
import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)
BATCH = 200


def _column_exists(cr, table, column):
    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_name = %s AND column_name = %s
    """, (table, column))
    return bool(cr.fetchone())


def _move_field(env, model, fname):
    cr = env.cr
    table = model._table
    cr.execute(f"""
        SELECT t.id FROM "{table}" t
         WHERE t."{fname}" IS NOT NULL
           AND NOT EXISTS (
               SELECT 1 FROM ir_attachment a
                WHERE a.res_model = %s AND a.res_field = %s AND a.res_id = t.id)
         ORDER BY t.id
    """, (model._name, fname))
    ids = [r[0] for r in cr.fetchall()]
    has_company = 'company_id' in model._fields and model._fields['company_id'].store \
        and _column_exists(cr, table, 'company_id')
    moved = 0
    for start in range(0, len(ids), BATCH):
        chunk = tuple(ids[start:start + BATCH])
        company_sql = ', company_id' if has_company else ''
        cr.execute(f'SELECT id, "{fname}"{company_sql} FROM "{table}" WHERE id IN %s', [chunk])
        vals_list = []
        for row in cr.fetchall():
            rec_id, data = row[0], row[1]
            if not data:
                continue
            vals = {
                'name': fname,
                'res_model': model._name,
                'res_field': fname,
                'res_id': rec_id,
                'type': 'binary',
                # column holds the base64 text (bytea or text column)
                'datas': data.encode() if isinstance(data, str) else bytes(data),
            }
            if has_company and row[2]:
                vals['company_id'] = row[2]
            vals_list.append(vals)
        if vals_list:
            env['ir.attachment'].create(vals_list)
            moved += len(vals_list)
        env.invalidate_all()

    # Empty the column where the attachment now exists.
    cr.execute(f"""
        UPDATE "{table}" t SET "{fname}" = NULL
         WHERE t."{fname}" IS NOT NULL
           AND EXISTS (
               SELECT 1 FROM ir_attachment a
                WHERE a.res_model = %s AND a.res_field = %s AND a.res_id = t.id)
    """, (model._name, fname))
    cleared = cr.rowcount
    if moved or cleared:
        _logger.info("Binary to filestore: %s.%s moved=%s cleared=%s",
                     model._name, fname, moved, cleared)
    return moved, cleared


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    total_moved = total_cleared = 0
    for model_name in sorted(env.registry):
        model = env[model_name]
        if model._abstract or model._transient or not model._auto:
            continue
        for fname, field in model._fields.items():
            if field.type not in ('binary', 'image') or not field.store \
                    or not field.attachment or field.related:
                continue
            if not _column_exists(cr, model._table, fname):
                continue
            moved, cleared = _move_field(env, model, fname)
            total_moved += moved
            total_cleared += cleared
    _logger.info("Binary to filestore finished: %s attachments created, %s column values cleared",
                 total_moved, total_cleared)
