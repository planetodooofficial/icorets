from odoo import api, fields, models
from io import BytesIO
import xlwt
import base64


class GSTRReconciliation(models.Model):
    _name = "gstr.reconciliation"
    _description = "Reconciliation Tool"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    @api.model
    def _default_company(self):
        return self.env.company.id

    name = fields.Char(string='Reconciliation')
    from_period_id = fields.Many2one(
        'account.period', string='From Period')

    to_period_id = fields.Many2one(
        'account.period', string='To Period')

    journal_id = fields.Many2one('account.journal', required=False)
    journal_ids = fields.Many2many('account.journal', string='Journals', required=True)

    ####   FOR B2B ######################
    b2b_reconciled_moves = fields.One2many('reconciled.move.line', 'b2b_gstr_reco_id', 'b2b_reconciled_rel', copy=False)
    b2b_odoo_missing_moves = fields.One2many('odoo.missing.move.line', 'b2b_gstr_reco_id', 'b2b_odoo_missing_rel',
                                             copy=False)
    b2b_file_missing_moves = fields.One2many('file.missing.move.line', 'b2b_gstr_reco_id', 'b2b_file_missing_rel',
                                             copy=False)
    # partial_matched_moves = fields.One2many('partial.matched.move.line','gstr_reco_id')

    ####FOR B2BA #####################
    b2ba_reconciled_moves = fields.One2many('reconciled.move.line', 'b2ba_gstr_reco_id', 'b2ba_reconciled_rel', copy=False)
    b2ba_odoo_missing_moves = fields.One2many('odoo.missing.move.line', 'b2ba_gstr_reco_id', 'b2ba_odoo_missing_rel',
                                              copy=False)
    b2ba_file_missing_moves = fields.One2many('file.missing.move.line', 'b2ba_gstr_reco_id', 'b2ba_file_missing_rel',
                                              copy=False)

    ####  FOR CDNR ########################
    cdn_reconciled_moves = fields.One2many('reconciled.move.line', 'cdn_gstr_reco_id', 'cdn_reconciled_rel', copy=False)
    cdn_odoo_missing_moves = fields.One2many('odoo.missing.move.line', 'cdn_gstr_reco_id', 'cdn_odoo_missing_rel',
                                             copy=False)
    cdn_file_missing_moves = fields.One2many('file.missing.move.line', 'cdn_gstr_reco_id', 'cdn_file_missing_rel',
                                             copy=False)

    ####  FOR CDNRA ########################
    cdnra_reconciled_moves = fields.One2many('reconciled.move.line', 'cdnra_gstr_reco_id', 'cdnra_reconciled_rel', copy=False)
    cdnra_odoo_missing_moves = fields.One2many('odoo.missing.move.line', 'cdnra_gstr_reco_id', 'cdnra_odoo_missing_rel',
                                               copy=False)
    cdnra_file_missing_moves = fields.One2many('file.missing.move.line', 'cdnra_gstr_reco_id', 'cdnra_file_missing_rel',
                                               copy=False)

    ####  FOR ISD #######
    isd_reconciled_moves = fields.One2many('reconciled.move.line', 'isd_gstr_reco_id', 'isd_reconciled_rel',
                                           copy=False)
    isd_odoo_missing_moves = fields.One2many('odoo.missing.move.line', 'isd_gstr_reco_id', 'isd_odoo_missing_rel',
                                             copy=False)
    isd_file_missing_moves = fields.One2many('file.missing.move.line', 'isd_gstr_reco_id', 'isd_file_missing_rel',
                                             copy=False)

    ####  For IMPG  #######
    impg_reconciled_moves = fields.One2many('reconciled.move.line', 'impg_gstr_reco_id', 'impg_reconciled_rel',
                                           copy=False)
    impg_odoo_missing_moves = fields.One2many('odoo.missing.move.line', 'impg_gstr_reco_id', 'impg_odoo_missing_rel',
                                             copy=False)
    impg_file_missing_moves = fields.One2many('file.missing.move.line', 'impg_gstr_reco_id', 'impg_file_missing_rel',
                                             copy=False)

    select_p_inv = fields.Integer(string='Total Selected Period Invoice', compute='compute_reconcilliation_count',readonly=True)
    reconciled_inv = fields.Integer(string='Total Reconciled Invoice', compute='compute_reconcilliation_count',readonly=True)
    missing_odoo = fields.Integer(string='Total Missing In Odoo', compute='compute_reconcilliation_count',readonly=True)
    missing_file = fields.Integer(string='Total Missing In File', compute='compute_reconcilliation_count',readonly=True)
    # partial_matched = fields.Integer(string='Total Partial Matched', readonly=True)

    reco_type = fields.Selection([('gstr1', "GSTR1"), ('gstr2', "GSTR2"), ('gstr3', "GSTR3")])
    file_data = fields.Binary("File")
    company_id = fields.Many2one('res.company', "Company", default=_default_company)
    ref = fields.Char("Reference")

    b2b_xlx = fields.Binary()
    b2b_filename = fields.Char()
    b2ba_xlx = fields.Binary()
    b2ba_filename = fields.Char()
    cdn_xlx = fields.Binary()
    cdn_filename = fields.Char()

    # Cj- function to filter records based on Gstr Type
    # Gstr1 Display Invoice journal
    # GSTR2 Display Purchase Journal
    @api.onchange('journal_ids')
    def set_journal_domain(self):
        if self.reco_type == 'gstr2':
            return {'domain': {'journal_ids': [('type', '=', 'purchase')]}}
        elif self.reco_type == 'gstr1':
            return {'domain': {'journal_ids': [('type', '=', 'sale')]}}

    @api.depends('b2b_reconciled_moves', 'b2ba_reconciled_moves', 'cdn_reconciled_moves', 'cdnra_reconciled_moves',
                 'isd_reconciled_moves', 'impg_reconciled_moves', 'b2b_odoo_missing_moves',
                 'b2ba_odoo_missing_moves', 'cdn_odoo_missing_moves',  'cdnra_odoo_missing_moves',
                 'isd_odoo_missing_moves', 'impg_odoo_missing_moves', 'b2b_file_missing_moves',
                 'b2ba_file_missing_moves', 'cdn_file_missing_moves', 'cdnra_file_missing_moves',
                 'isd_file_missing_moves', 'impg_file_missing_moves')
    def compute_reconcilliation_count(self):
        for rec in self:
            reconciled_inv_len = len(rec.b2b_reconciled_moves) + len(rec.b2ba_reconciled_moves) + len(rec.cdn_reconciled_moves) + len(rec.cdnra_reconciled_moves) + len(rec.isd_reconciled_moves) + len(rec.impg_reconciled_moves)
            missing_odoo_len = len(rec.b2b_odoo_missing_moves) + len(rec.b2ba_odoo_missing_moves) + len(rec.cdn_odoo_missing_moves) + len(rec.cdnra_odoo_missing_moves) + len(rec.isd_odoo_missing_moves) + len(rec.impg_odoo_missing_moves)
            missing_file_len = len(rec.b2b_file_missing_moves) + len(rec.b2ba_file_missing_moves) + len(rec.cdn_file_missing_moves) + len(rec.cdnra_file_missing_moves) + len(rec.isd_file_missing_moves) + len(rec.impg_file_missing_moves)
            rec.reconciled_inv = reconciled_inv_len
            rec.missing_odoo = missing_odoo_len
            rec.missing_file = missing_file_len
            rec.select_p_inv = reconciled_inv_len + missing_file_len + missing_odoo_len

    def write_xls(self, tab, data, worksheet, style):
        row_index = 2
        worksheet.col(0).width = 8000
        worksheet.col(1).width = 8000
        worksheet.col(2).width = 8000
        worksheet.col(3).width = 8000
        worksheet.col(4).width = 8000
        worksheet.col(5).width = 8000
        worksheet.col(6).width = 8000
        worksheet.col(7).width = 8000
        worksheet.col(8).width = 8000
        worksheet.col(9).width = 8000
        worksheet.col(10).width = 8000
        for rec in data:
            if tab in ('reconciled', 'missing_file'):
                worksheet.write(row_index, 0, rec.move_type, style)
                worksheet.write(row_index, 1, rec.move_id.name, style)
                worksheet.write(row_index, 3, rec.inv_date, style)
                worksheet.write(row_index, 4, rec.move_id.due_days, style)
                worksheet.write(row_index, 5, rec.inv_amt, style)
                worksheet.write(row_index, 6, rec.currency_id.name, style)
                # worksheet.write(row_index, 6, rec.invoice_type, style)
                worksheet.write(row_index, 7, rec.state, style)
            if tab in ('reconciled','missing_odoo'):
                worksheet.write(row_index, 8 if tab == 'reconciled' else 0, rec.file_invoice, style)
                worksheet.write(row_index, 9 if tab == 'reconciled' else 2, rec.file_vendor, style)
                worksheet.write(row_index, 10 if tab == 'reconciled' else 3, rec.file_date, style)
                worksheet.write(row_index, 11 if tab == 'reconciled' else 4, rec.file_amt, style)

            worksheet.write(row_index, 1 if tab == 'missing_odoo' else 2, rec.partner_id.name, style)
            row_index += 1

    def print_headers(self, worksheet, headers, style):
        for index, value in enumerate(headers):
            worksheet.write(0, index, value, style)

    def print_gstr_data(self):
        context = self.env.context.get('inv_type')
        if context == 'b2b':
            reconciled_moves = self.b2b_reconciled_moves
            missing_odoo_moves = self.b2b_odoo_missing_moves
            missing_file_moves = self.b2b_file_missing_moves
        if context == 'b2ba':
            reconciled_moves = self.b2ba_reconciled_moves
            missing_odoo_moves = self.b2ba_odoo_missing_moves
            missing_file_moves = self.b2ba_file_missing_moves
        if context == 'cdn':
            reconciled_moves = self.cdn_reconciled_moves
            missing_odoo_moves = self.cdn_odoo_missing_moves
            missing_file_moves = self.cdn_file_missing_moves
        if context == 'cdnra':
            reconciled_moves = self.cdnra_reconciled_moves
            missing_odoo_moves = self.cdnra_odoo_missing_moves
            missing_file_moves = self.cdnra_file_missing_moves
        if context == 'isd':
            reconciled_moves = self.isd_reconciled_moves
            missing_odoo_moves = self.isd_odoo_missing_moves
            missing_file_moves = self.isd_file_missing_moves
        if context == 'impg':
            reconciled_moves = self.impg_reconciled_moves
            missing_odoo_moves = self.impg_odoo_missing_moves
            missing_file_moves = self.impg_file_missing_moves

        workbook = xlwt.Workbook(encoding='utf-8')
        reconciled_worksheet = workbook.add_sheet("Reconciled")
        missing_odoo_worksheet = workbook.add_sheet("Missing In Odoo")
        missing_file_worksheet = workbook.add_sheet("Missing In File")

        reconciled_headers =["Type","Invoice","Vendor","Invoice Date","180+ due days","Invoice Amount","Currency","Status","File Invoice","File Vendor","File Date","File Amount","Difference Amount"]
        missing_file_headers =["Type","Invoice","Vendor","Invoice Date","180+ due days","Invoice Amount","Currency","Status"]
        missing_odoo_headers =["File Invoice","Vendor","File Vendor","File Date","File Amount"]

        fp = BytesIO()

        header_style = xlwt.easyxf('font: bold on, height 220; align: wrap 1,  horiz center; borders: bottom thin, top thin, left thin, right thin ; pattern: pattern fine_dots, fore_color white, back_color gray_ega;')
        base_style = xlwt.easyxf('align: wrap 1; borders: bottom thin, top thin, left thin, right thin')

        self.print_headers(reconciled_worksheet, reconciled_headers, header_style)
        self.print_headers(missing_odoo_worksheet, missing_odoo_headers, header_style)
        self.print_headers(missing_file_worksheet, missing_file_headers, header_style)
        if reconciled_moves:
            self.write_xls('reconciled', reconciled_moves,reconciled_worksheet, base_style)
        if missing_odoo_moves:
            self.write_xls('missing_odoo', missing_odoo_moves, missing_odoo_worksheet, base_style)
        if missing_file_moves:
            self.write_xls('missing_file', missing_file_moves, missing_file_worksheet, base_style)
        workbook.save(fp)

        out = base64.encodestring(fp.getvalue())
        gst = self.env.company.partner_id.vat
        filename = str(context).capitalize() + gst + '.xls'
        if context == 'b2b':
            self.b2b_xlx = out
            self.b2b_filename = filename
        if context == 'b2ba':
            self.b2ba_xlx = out
            self.b2ba_filename = filename
        if context == 'cdn':
            self.cdn_xlx = out
            self.cdn_filename = filename

class ReconciledMovesLine(models.Model):
    _name = 'reconciled.move.line'
    _description = 'Reconciled Move Line'

    inv_date = fields.Date("Invoice Date")
    move_id = fields.Many2one('account.move', "Invoice")
    partner_id = fields.Many2one('res.partner', "Vendor")
    inv_amt = fields.Float(string='Invoice Amount')
    state = fields.Selection(selection=[('draft', 'Draft'), ('posted', 'Posted'), ('cancel', 'Cancelled')], string='Status')
    move_type = fields.Selection(selection=[
            ('entry', 'Journal Entry'),
            ('out_invoice', 'Customer Invoice'),
            ('out_refund', 'Customer Credit Note'),
            ('in_invoice', 'Vendor Bill'),
            ('in_refund', 'Vendor Credit Note'),
            ('out_receipt', 'Sales Receipt'),
            ('in_receipt', 'Purchase Receipt')], string='Type')
    invoice_type = fields.Selection([
        ('b2b', 'B2B'),
        ('b2cl', 'B2CL'),
        ('b2cs', 'B2CS'),
        ('b2bur', 'B2BUR'),
        ('import', 'IMPS/IMPG'),
        ('export', 'Export'),
        ('cdnr', 'CDNR'),
        ('cdnur', 'CDNUR'),
    ], string='Invoice Type')
    currency_id = fields.Many2one('res.currency',string='Currency')
    file_date = fields.Date(string='File Date')
    file_invoice = fields.Char(string='File Invoice')
    file_vendor = fields.Char(string='File Vendor')
    file_amt = fields.Float(string='File Amount')
    diff_amt = fields.Float(string='Difference Amount')

    b2b_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    b2ba_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    cdn_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    cdnra_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    isd_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    impg_gstr_reco_id = fields.Many2one('gstr.reconciliation')


class OdooMissingMoveLine(models.Model):
    _name = 'odoo.missing.move.line'
    _description = 'Odoo Missing Move Line'

    inv_date = fields.Date("Invoice Date")
    move_id = fields.Many2one('account.move', "Invoice")
    partner_id = fields.Many2one('res.partner', "Vendor")

    file_date = fields.Date(
        string='File Date')
    file_invoice = fields.Char(
        string='File Invoice')
    file_vendor = fields.Char(
        string='File Vendor')
    file_amt = fields.Float(
        string='File Amount')
    inv_amt = fields.Float(
        string='Invoice Amount')
    diff_amt = fields.Float(
        string='Difference Amount')

    b2b_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    b2ba_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    cdn_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    cdnra_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    isd_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    impg_gstr_reco_id = fields.Many2one('gstr.reconciliation')


class FileMissingMoveLine(models.Model):
    _name = 'file.missing.move.line'
    _description = 'File Missing Move Line'

    inv_date = fields.Date("Invoice Date")
    move_id = fields.Many2one('account.move', "Invoice")
    partner_id = fields.Many2one('res.partner', "Vendor")
    inv_amt = fields.Float(string='Invoice Amount')
    state = fields.Selection(selection=[('draft', 'Draft'), ('posted', 'Posted'), ('cancel', 'Cancelled')],
                             string='Status')
    move_type = fields.Selection(selection=[
        ('entry', 'Journal Entry'),
        ('out_invoice', 'Customer Invoice'),
        ('out_refund', 'Customer Credit Note'),
        ('in_invoice', 'Vendor Bill'),
        ('in_refund', 'Vendor Credit Note'),
        ('out_receipt', 'Sales Receipt'),
        ('in_receipt', 'Purchase Receipt'), ], string='Type')
    invoice_type = fields.Selection([
        ('b2b', 'B2B'),
        ('b2cl', 'B2CL'),
        ('b2cs', 'B2CS'),
        ('b2bur', 'B2BUR'),
        ('import', 'IMPS/IMPG'),
        ('export', 'Export'),
        ('cdnr', 'CDNR'),
        ('cdnur', 'CDNUR'),
    ],string='Invoice Type')
    currency_id = fields.Many2one('res.currency', string='Currency')
    # file_date = fields.Date(
    #     string='File Date')
    # file_invoice = fields.Char(
    #     string='File Invoice')
    # file_vendor = fields.Char(
    #     string='File Vendor')
    # file_amt = fields.Float(
    #     string='File Amount')
    # diff_amt = fields.Float(
    #     string='Difference Amount')

    b2b_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    b2ba_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    cdn_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    cdnra_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    isd_gstr_reco_id = fields.Many2one('gstr.reconciliation')
    impg_gstr_reco_id = fields.Many2one('gstr.reconciliation')



