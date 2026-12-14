from odoo import api, fields, models
import io, base64
from tempfile import TemporaryFile
import pandas as pd
import numpy as np
import datetime
from stdnum.exceptions import ValidationError
import json

gstr_keys = {
            'b2b': {'type':'inv','num':'inum','date':'idt','val':'val'},
            'b2ba': {'type':'inv','num':'inum','date':'idt','val':'val'},
            'exp': {'type':'inv','num':'inum','date':'idt','val':'val'},
            'b2bur': {'type':'inv','num':'inum','date':'idt','val':'val'},
            'imp_s': {'num':'inum','date':'idt','val':'val'},
            'imp_g': {'num':'boe_num','date':'boe_dt','val':'boe_val'},
            'cdnr': {'type':'nt','num':'nt_num','date':'nt_dt','val':'val'},
            'cdn': {'type':'nt','num':'nt_num','date':'nt_dt','val':'val'},
            'cdnur': {'num':'nt_num','date':'nt_dt','val':'val'},
            'tcs': {'num':'inum','date':'idt','val':'val'}
            }


class UploadReconciliation(models.TransientModel):
    _name = "upload.gstr.reco"
    _description = "Upload Reconciliation"

    file_data = fields.Binary("File")

    def upload_file_data(self):
        json_file = base64.decodebytes(self.file_data)
        json_data = json.loads(json_file)
        active_id = self.env.context.get('active_id')
        reco_id = self.env['gstr.reconciliation'].sudo().search([('id', '=', active_id)])

        reco_id.b2b_reconciled_moves.unlink()
        reco_id.b2ba_reconciled_moves.unlink()
        reco_id.cdn_reconciled_moves.unlink()


        reco_id.b2b_odoo_missing_moves.unlink()
        reco_id.b2ba_odoo_missing_moves.unlink()
        reco_id.cdn_odoo_missing_moves.unlink()


        reco_id.b2b_file_missing_moves.unlink()
        reco_id.b2ba_file_missing_moves.unlink()
        reco_id.cdn_file_missing_moves.unlink()

        if reco_id.reco_type == 'gstr1':
            self.sync_gstr_data(json_data, 'b2b', reco_id)

        if reco_id.reco_type == 'gstr2':
            if json_data.get('b2b'):
                self.sync_gstr_data(json_data, 'b2b', reco_id)
            if json_data.get('b2ba'):
                self.sync_gstr_data(json_data, 'b2ba', reco_id)
            if json_data.get('cdn'):
                self.sync_gstr_data(json_data,'cdn',reco_id)
            if json_data.get('cdnr'):
                self.sync_gstr_data(json_data,'cdnr',reco_id)
            # if json_data.get('exp'):
            #     self.sync_gstr_data(json_data,'exp',reco_id)

    def sync_gstr_data(self, json_data,type,reco_id):
        json_moves = json_data[type]
        keys = gstr_keys[type]
        reconciled_moves = []
        odoo_missing_moves = []
        file_missing_moves = []
        domain = [('invoice_date', '>=', reco_id.from_period_id.date_start),
                  ('invoice_date', '<=', reco_id.to_period_id.date_stop),
                  ('journal_id', 'in', reco_id.journal_ids.ids),
                  ('company_id', '=', reco_id.company_id.id), ('state', '=', 'posted'), ('reconciled', '=', False)]
        if type in ('b2b','b2ba'):
            domain.append(('move_type','=','in_invoice'))
        if type in ('cdn','cdnr'):
            domain.append(('move_type','=','in_refund'))

        moves = self.env['account.move'].sudo().search(domain)
        for rec in json_moves:
            if keys.get('type'):
                invoices = rec.get(keys.get('type'))
            else:
                invoices = rec

            if invoices:
                for inv in invoices:
                    #########################################################
                    file_inum = inv.get(keys.get('num'))
                    file_idate = datetime.datetime.strptime(str(inv.get(keys.get('date'))), '%d-%m-%Y').strftime('%Y-%m-%d')
                    file_amount = float(inv.get(keys.get('val')))
                    partner_id = self.env['res.partner'].sudo().search([('vat', '=', rec.get('ctin'))], limit=1)
                    reco_domain=[('id','in',moves.ids)]
                    if reco_id.reco_type == 'gstr1':
                        reco_domain.append(('name', '=', file_inum))

                    if reco_id.reco_type == 'gstr2':
                        if type in ('cdn','cdnr'):
                            reco_domain.append('|')
                            reco_domain.append(('cdn_ref', '=', file_inum))
                        reco_domain.append(('ref', '=', file_inum))

                    reco_domain.append(('partner_id.vat','=',rec.get('ctin')))
                    reconciled_move = self.env['account.move'].sudo().search(reco_domain)
                    # reconciled_move =reconciled_move.filtered(lambda i: i.ref == file_inum)

                    tds_total = sum(reconciled_move.line_ids.filtered(lambda line: line.tax_line_id and line.price_subtotal < 0).mapped('price_subtotal'))
                    # tds_total = sum(self.env['account.move.line'].search([('move_id','=',reconciled_move.id),('tax_line_id','!=',False),('price_subtotal','<',0)]).price_subtotal)
                    amount_to_add = tds_total or 0
                    amount_to_compare = reconciled_move.amount_total + abs(amount_to_add)
                    if reconciled_move and ((amount_to_compare - file_amount) <=2 and ((amount_to_compare - file_amount) >= 0)):
                        moves = moves.filtered(lambda i: i.id != reconciled_move.id)

                        ######## To avoid duplications in Odoo missing and File Missing tab ##################
                        odoo_missing_to_remove = self.env['odoo.missing.move.line'].sudo().search(['|','|',('b2b_gstr_reco_id','=',reco_id.id),('b2ba_gstr_reco_id','=',reco_id.id),('cdn_gstr_reco_id','=',reco_id.id),('file_invoice','=',file_inum)])
                        file_missing_to_remove = self.env['file.missing.move.line'].sudo().search(['|','|',('b2b_gstr_reco_id','=',reco_id.id),('b2ba_gstr_reco_id','=',reco_id.id),('cdn_gstr_reco_id','=',reco_id.id),('move_id.id','=',reconciled_move.id)])

                        if odoo_missing_to_remove:
                            for om in odoo_missing_to_remove:
                                om.unlink()

                        if file_missing_to_remove:
                            for fm in file_missing_to_remove:
                                fm.unlink()
                        reconciled_dict={
                            'inv_date': reconciled_move.invoice_date,
                            'move_id': reconciled_move.id,
                            'partner_id': reconciled_move.partner_id.id,
                            'inv_amt': reconciled_move.amount_total,
                            'state': reconciled_move.state,
                            'move_type': reconciled_move.move_type,
                            'invoice_type': reconciled_move.invoice_type,
                            'currency_id': reconciled_move.currency_id.id,
                            'file_date': file_idate,
                            'file_vendor': rec.get('ctin'),
                            'file_invoice':file_inum,
                            'file_amt': file_amount,
                            'diff_amt': reconciled_move.amount_total - file_amount
                        }
                        if type == 'b2b':
                            reconciled_dict.update({'b2b_gstr_reco_id': reco_id.id})
                        if type == 'b2ba':
                            reconciled_dict.update({'b2ba_gstr_reco_id': reco_id.id})
                        if type == 'cdn':
                            reconciled_dict.update({'cdn_gstr_reco_id': reco_id.id})

                        reconciled_moves.append((4,self.env['reconciled.move.line'].sudo().create(reconciled_dict).id))
                        reconciled_move.reconciled = True
                    else:
                        odoo_missing_dict = {
                            'partner_id': partner_id.id,
                            'file_vendor': rec.get('ctin'),
                            'file_invoice': file_inum,
                            'file_date': file_idate,
                            'file_amt': file_amount,
                        }
                        if type == 'b2b':
                            odoo_missing_dict.update({'b2b_gstr_reco_id': reco_id.id})
                        if type == 'b2ba':
                            odoo_missing_dict.update({'b2ba_gstr_reco_id': reco_id.id})
                        if type == 'cdn':
                            odoo_missing_dict.update({'cdn_gstr_reco_id': reco_id.id})

                        odoo_missing_moves.append((0,0,odoo_missing_dict))

        for move in moves:
            file_missing_dict ={
                'inv_date': move.invoice_date,
                'move_id': move.id,
                'partner_id': move.partner_id.id,
                'inv_amt': move.amount_total,
                'state': move.state,
                'move_type': move.move_type,
                'invoice_type': move.invoice_type,
                'currency_id': move.currency_id.id,
            }
            if type == 'b2b':
                file_missing_dict.update({'b2b_gstr_reco_id':reco_id.id})
            if type == 'b2ba':
                file_missing_dict.update({'b2ba_gstr_reco_id':reco_id.id})
            if type == 'cdn':
                file_missing_dict.update({'cdn_gstr_reco_id':reco_id.id})

            file_missing_moves.append((0, 0, file_missing_dict))

        if reconciled_moves:
            if type == 'b2b':
                reco_id.b2b_reconciled_moves = reconciled_moves
            if type == 'b2ba':
                reco_id.b2ba_reconciled_moves = reconciled_moves
            if type == 'cdn':
                reco_id.cdn_reconciled_moves = reconciled_moves

        if odoo_missing_moves:
            if type == 'b2b':
                reco_id.b2b_odoo_missing_moves = odoo_missing_moves
            if type == 'b2ba':
                reco_id.b2ba_odoo_missing_moves = odoo_missing_moves
            if type == 'cdn':
                reco_id.cdn_odoo_missing_moves = odoo_missing_moves

        if file_missing_moves:
            if type == 'b2b':
                reco_id.b2b_file_missing_moves = file_missing_moves
            if type == 'b2ba':
                reco_id.b2ba_file_missing_moves = file_missing_moves
            if type == 'cdn':
                reco_id.cdn_file_missing_moves = file_missing_moves
