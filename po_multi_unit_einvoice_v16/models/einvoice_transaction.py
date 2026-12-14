from odoo import fields, models


class EInvoiceTransaction(models.Model):
    _name = "po.einvoice.transact"
    _description = "E-Invoice Transaction"

    name = fields.Char("IRN Number")
    ack_no = fields.Char("Ack No.")
    ack_date = fields.Date("Acknowledgement Date")
    qr_code = fields.Char("QR Code Data")
    move_id = fields.Many2one('account.move')
    response = fields.Text("Response")

    def preview_qrcode(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': "/report/barcode/?barcode_type=%s&value=%s&width=%s&height=%s&quiet=%s" % ('QR', self.qr_code, 200, 200, 0),
        }
