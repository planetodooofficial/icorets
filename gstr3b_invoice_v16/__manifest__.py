{
  "name"                 :  "Odoo GSTR3B - Returns And Invoices",
  "summary"              :  """Odoo GSTR3B - Returns And Invoices allows you to get the Simplified GSTR Summary in JSON format which can be directly uploaded to file GSTR3B.""",
  "category"             :  "Accounting",
  "version"              :  '19.0.1.0.0',
  "sequence"             :  1,
  "author"               :  "Planet Odoo",
  "license"              :  "Other proprietary",
  "website"              :  "planet-odoo.com",
  "description"          :  """Odoo GSTR3B - Return And Invoices
GSTR3B
Odoo GSTR3b
GST
GST Module
GSTR3B returns
File GSTR3b via Odoo
Tax filing
Odoo Tax GSTR3B
GSTR3B Tax
GSTR 3B Filing
GSTR-3B - Return Filing
GST returns
GSTR3B - Return And Invoices via Odoo""",
  "depends"              :  ['gst_invoice_v16'],
  "data"                 :  [
                             'views/gstr3_view.xml',
                             'views/product_view.xml',
                            ],
  "images"               :  ['static/description/Banner.png'],
  "application"          :  True,
  "installable"          :  True,
  "auto_install"         :  False,
}
