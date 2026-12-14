
{
  "name"                 :  "GST - Returns and Invoices",
  "summary"              :  """Odoo GST - Returns and Invoices helps to file the monthly return that summarizes all outward supplies by registered taxpayers""",
  "category"             :  "Accounting",
  "version"              :  '19.0.1.0.0',
  "sequence"             :  1,
  "author"               :  "Planet Odoo",
  "license"              :  "Other proprietary",
  "description"          :  """GST - Returns and Invoices
GST
One Nation One Tax
Tax
Odoo Tax
Odoo GST
Returns and Invoices
Goods and Services Tax
Tax module
Tax App
GST module
Goods and Services Tax in Odoo""",
  "depends"              :  [
                             'l10n_in',
                             'account_tax_python',
                            ],
  "data"                 :  [
                             'data/data_unit_quantity_code.xml',
                             'data/data_uom_mapping.xml',
                             'data/data_dashboard.xml',
                             'security/gst_security.xml',
                             'wizard/message_wizard_view.xml',
                             'wizard/invoice_type_wizard_view.xml',
                             'wizard/upload_reconciliation_view.xml',
                             'data/gob_server_actions.xml',
                             # 'views/account_move_view.xml',
                             'views/gst_view.xml',
                             'views/gstr2_view.xml',
                             'views/res_partner_views.xml',
                             'views/gst_dashboard_view.xml',
                             'views/account_fiscalyear_view.xml',
                             'views/ir_attachment_view.xml',
                             'views/account_period_view.xml',
                             'views/gst_sequence.xml',
                             'views/unit_quantity_code_view.xml',
                             'views/uom_map_view.xml',
                             'views/gst_action_view.xml',
                             'views/reconciliation_view.xml',
                             'views/gst_menu_view.xml',
                             'security/ir.model.access.csv',

                            ],
  "images"               :  ['static/description/Banner.png'],
  "application"          :  True,
  "installable"          :  True,
  "auto_install"         :  False,
  "assets"               :  {
    'web.assets_backend' :  [
                             'gst_invoice_v16/static/src/scss/gst_dashboard.scss',
                            ],
                            },
}
