import pytz

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError
from odoo.tools import html_escape


class EInvoiceService(models.Model):
    _name = "po.einvoice.service"
    _description = "eInvoice Client"

    partner_id = fields.Many2one("res.partner", string="GSTN Partner")
    gstin = fields.Char("GSTIN")
    gstn_username = fields.Char("Username")
    gstn_password = fields.Char("Password")
    token = fields.Char("Token")
    token_validity = fields.Datetime("Valid Until")
    is_token_valid = fields.Boolean(compute="_is_token_valid", string="Valid Token")
    company_id = fields.Many2one('res.company', 'Company', required=True,
                                 default=lambda self: self.env.company)

    @api.onchange('partner_id')
    def set_gstin_data(self):
        if self.partner_id:
            self.gstin = self.partner_id.vat

    def _is_token_valid(self):
        for service in self:
            service.is_token_valid = bool(service.token_validity and service.token_validity > fields.Datetime.now())

    def _connect(self, params, url_path):
        self.ensure_one()
        params = dict(params or {})
        params.setdefault("username", self.gstn_username)
        params.setdefault("gstin", self.gstin or self.partner_id.vat)
        try:
            return self.env['iap.account']._l10n_in_connect_to_server(
                self.company_id.sudo().l10n_in_edi_production_env,
                params,
                url_path,
                "l10n_in_edi.endpoint",
            )
        except AccessError:
            return {"error": [{
                "code": "404",
                "message": _("Unable to connect to the online E-invoice service. "
                             "The web service may be temporary down. Please try again in a moment."),
            }]}

    def _authenticate(self, password=None):
        self.ensure_one()
        response = self._connect({"password": password or self.gstn_password}, "/iap/l10n_in_edi/1/authenticate")
        data = response.get("data")
        if data:
            tz = pytz.timezone("Asia/Kolkata")
            local_time = tz.localize(fields.Datetime.to_datetime(data["TokenExpiry"]))
            self.sudo().write({
                'token_validity': fields.Datetime.to_string(local_time.astimezone(pytz.utc)),
                'token': data["AuthToken"],
            })
        return response

    def _get_token(self):
        self.ensure_one()
        if self.gstn_username and self.is_token_valid:
            return self.token
        if self.gstn_username and self.gstn_password:
            self._authenticate()
            return self.token
        return False

    def _call(self, url_end_point, json_payload=False, params=False):
        self.ensure_one()
        token = self._get_token()
        if not token:
            return {"error": [{"code": "0", "message": _(
                "E-Invoice login for GSTIN %s is not configured or the password is not saved.",
                self.gstin or self.partner_id.vat or '')}]}
        base = {"auth_token": token}
        if params:
            base.update(params)
        else:
            base["json_payload"] = json_payload
        return self._connect(base, f"/iap/l10n_in_edi/1/{url_end_point}")

    def setup(self, gstn_password=None):
        self.ensure_one()
        response = self._authenticate(gstn_password)
        if response and response.get("error"):
            raise UserError("\n".join("[%s] %s" % (e.get("code"), e.get("message")) for e in response["error"]))
        if gstn_password:
            self.gstn_password = gstn_password
