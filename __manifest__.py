# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

{
    "name": "Switzerland Health Invoice (TARMED / Tarif 590 / XML 5.0)",
    "version": "19.0.1.0.0",
    "category": "Accounting/Localizations",
    "summary": "Swiss health invoicing for therapists: Tarif 590, physiotherapy, GeneralInvoice XML 5.0",
    "license": "LGPL-3",
    "author": "Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/l10n-switzerland",
    "depends": ["account", "l10n_ch", "mail"],
    "external_dependencies": {"python": ["lxml"]},
    "data": [
        "security/ch_health_invoice_security.xml",
        "security/ir.model.access.csv",
        "data/ch_health_invoice_sequence.xml",
        "data/ch_health_tariff_position_data.xml",
        "data/ch_health_insurer_data.xml",
        "views/ch_health_provider_views.xml",
        "views/ch_health_insurer_views.xml",
        "views/ch_health_tariff_position_views.xml",
        "views/ch_health_patient_views.xml",
        "views/ch_health_invoice_views.xml",
        "views/report_ch_health_invoice.xml",
        "wizards/ch_health_invoice_send_wizard.xml",
        "views/menus.xml",
    ],
    "demo": [
        "demo/ch_health_demo.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
