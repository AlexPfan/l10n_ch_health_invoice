# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

import base64

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

CANTON_SELECTION = [
    ("AG", "Aargau"),
    ("AI", "Appenzell Innerrhoden"),
    ("AR", "Appenzell Ausserrhoden"),
    ("BE", "Bern"),
    ("BL", "Basel-Landschaft"),
    ("BS", "Basel-Stadt"),
    ("FR", "Fribourg"),
    ("GE", "Geneva"),
    ("GL", "Glarus"),
    ("GR", "Graubünden"),
    ("JU", "Jura"),
    ("LU", "Lucerne"),
    ("NE", "Neuchâtel"),
    ("NW", "Nidwalden"),
    ("OW", "Obwalden"),
    ("SG", "St. Gallen"),
    ("SH", "Schaffhausen"),
    ("SO", "Solothurn"),
    ("SZ", "Schwyz"),
    ("TG", "Thurgau"),
    ("TI", "Ticino"),
    ("UR", "Uri"),
    ("VD", "Vaud"),
    ("VS", "Valais"),
    ("ZG", "Zug"),
    ("ZH", "Zürich"),
]


class ChHealthInvoice(models.Model):
    _name = "ch.health.invoice"
    _description = "Swiss Health Invoice"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "invoice_date desc, name desc"

    name = fields.Char(default="/", copy=False, readonly=True)
    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("confirmed", "Confirmed"),
            ("cancelled", "Cancelled"),
        ],
        default="draft",
        required=True,
        tracking=True,
    )
    invoice_date = fields.Date(required=True, default=fields.Date.today)
    provider_id = fields.Many2one(
        "ch.health.provider",
        string="Provider",
        required=True,
        tracking=True,
    )
    patient_id = fields.Many2one(
        "res.partner",
        string="Patient",
        required=True,
        domain=[("ch_is_patient", "=", True)],
        tracking=True,
    )
    insurer_id = fields.Many2one("ch.health.insurer", string="Insurer", tracking=True)
    referring_physician_name = fields.Char(string="Referring Physician")
    referring_physician_gln = fields.Char(string="Referring Physician GLN")
    billing_model = fields.Selection(
        selection=[
            ("tiers_garant", "Tiers Garant"),
            ("tiers_payant", "Tiers Payant"),
        ],
        string="Billing Model",
        required=True,
        default="tiers_garant",
        tracking=True,
    )
    tariff_type = fields.Selection(
        selection=[
            ("590", "Tarif 590"),
            ("physio", "Physiotherapy"),
            ("tarmed", "TARMED"),
            ("other", "Other"),
        ],
        string="Tariff Type",
        required=True,
        default="590",
        tracking=True,
    )
    treatment_start = fields.Date(string="Treatment Start", required=True)
    treatment_end = fields.Date(string="Treatment End")
    case_number = fields.Char(string="Case Number")
    diagnosis = fields.Char()
    therapy_type = fields.Selection(
        selection=[("individual", "Individual"), ("group", "Group")],
        string="Therapy Type",
        default="individual",
    )
    canton = fields.Selection(selection=CANTON_SELECTION, string="Canton")
    remark = fields.Text(string="Remarks")
    xml_version = fields.Selection(
        selection=[("4.5", "4.5"), ("5.0", "5.0")],
        string="XML Version",
        required=True,
        default="5.0",
    )
    xml_export_state = fields.Selection(
        selection=[
            ("draft", "Not Generated"),
            ("validated", "Generated"),
            ("sent", "Sent"),
            ("error", "Error"),
        ],
        string="XML Status",
        default="draft",
        readonly=True,
        tracking=True,
    )
    xml_file = fields.Binary(string="XML File", readonly=True, attachment=True)
    xml_filename = fields.Char(string="XML Filename", readonly=True)
    invoice_line_ids = fields.One2many(
        "ch.health.invoice.line",
        "invoice_id",
        string="Service Lines",
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        default=lambda self: self.env.ref("base.CHF"),
    )
    amount_total = fields.Monetary(
        compute="_compute_amounts",
        store=True,
        string="Total Amount",
    )
    amount_patient = fields.Monetary(
        compute="_compute_amounts",
        store=True,
        string="Patient Share",
    )
    amount_insurer = fields.Monetary(
        compute="_compute_amounts",
        store=True,
        string="Insurer Share",
    )
    account_move_id = fields.Many2one(
        "account.move",
        string="Accounting Entry",
        readonly=True,
    )

    _sql_constraints = [
        ("name_unique", "UNIQUE(name)", "Invoice number must be unique."),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("ch.health.invoice") or "/"
                )
        return super().create(vals_list)

    @api.depends("invoice_line_ids.amount_total", "billing_model")
    def _compute_amounts(self):
        for inv in self:
            total = sum(inv.invoice_line_ids.mapped("amount_total"))
            inv.amount_total = total
            if inv.billing_model == "tiers_garant":
                inv.amount_patient = total
                inv.amount_insurer = 0.0
            else:
                inv.amount_patient = 0.0
                inv.amount_insurer = total

    @api.constrains("treatment_start", "treatment_end")
    def _check_treatment_dates(self):
        for rec in self:
            if (
                rec.treatment_start
                and rec.treatment_end
                and rec.treatment_start > rec.treatment_end
            ):
                raise ValidationError(
                    _("Treatment Start must be before or equal to Treatment End.")
                )

    @api.constrains("invoice_line_ids", "treatment_start")
    def _check_line_service_dates(self):
        for rec in self:
            if not rec.treatment_start:
                continue
            for line in rec.invoice_line_ids:
                if line.service_date and line.service_date < rec.treatment_start:
                    raise ValidationError(
                        _(
                            "Service date on line '%(pos)s' cannot be before the treatment start date.",
                            pos=line.tariff_position_id.display_name or "",
                        )
                    )

    def _validate_required_fields(self):
        self.ensure_one()
        errors = []
        if not self.provider_id.zsr_number:
            errors.append(_("• Provider ZSR number is missing."))
        if not self.provider_id.gln:
            errors.append(_("• Provider GLN is missing."))
        if not self.patient_id.ch_date_of_birth:
            errors.append(_("• Patient date of birth is missing."))
        if self.xml_version == "5.0" and not self.patient_id.ch_ahv_number:
            errors.append(_("• Patient AHV number is required for XML version 5.0."))
        if self.billing_model == "tiers_payant" and not self.insurer_id:
            errors.append(_("• Insurer is required for Tiers Payant billing."))
        if not self.invoice_line_ids:
            errors.append(_("• At least one service line is required."))
        if errors:
            raise UserError(
                _("Cannot confirm invoice. Please fix the following:\n\n%s")
                % "\n".join(errors)
            )

    def action_confirm(self):
        self.ensure_one()
        if self.state != "draft":
            raise UserError(_("Only draft invoices can be confirmed."))
        self._validate_required_fields()
        self.write({"state": "confirmed"})

    def action_cancel(self):
        self.ensure_one()
        if self.state == "cancelled":
            raise UserError(_("This invoice is already cancelled."))
        if self.xml_export_state == "sent":
            raise UserError(
                _("Cannot cancel an invoice that has already been sent electronically.")
            )
        self.write({"state": "cancelled"})

    def action_reset_to_draft(self):
        self.ensure_one()
        if self.state != "cancelled":
            raise UserError(_("Only cancelled invoices can be reset to draft."))
        self.write({"state": "draft", "xml_export_state": "draft"})

    def _generate_xml(self):
        self.ensure_one()
        return self.env["ch.health.invoice.xml.mixin"]._build_xml(self)

    def action_generate_xml(self):
        self.ensure_one()
        if self.state != "confirmed":
            raise UserError(_("Only confirmed invoices can generate XML."))
        try:
            xml_bytes = self._generate_xml()
            filename = f"{self.name.replace('/', '-')}.xml"
            self.write(
                {
                    "xml_file": base64.b64encode(xml_bytes),
                    "xml_filename": filename,
                    "xml_export_state": "validated",
                }
            )
        except Exception as exc:
            self.write({"xml_export_state": "error"})
            raise UserError(_("XML generation failed: %s") % str(exc)) from exc

    def action_send_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Send Invoice"),
            "res_model": "ch.health.invoice.send.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_invoice_id": self.id},
        }


class ChHealthInvoiceLine(models.Model):
    _name = "ch.health.invoice.line"
    _description = "Swiss Health Invoice Line"
    _order = "service_date, sequence"

    invoice_id = fields.Many2one(
        "ch.health.invoice",
        string="Invoice",
        required=True,
        ondelete="cascade",
    )
    sequence = fields.Integer(default=10)
    tariff_position_id = fields.Many2one(
        "ch.health.tariff.position",
        string="Tariff Position",
        required=True,
    )
    service_date = fields.Date(string="Date", required=True, default=fields.Date.today)
    duration_minutes = fields.Integer(string="Duration (min)")
    quantity = fields.Float(string="Qty", digits=(10, 2), default=1.0)
    tariff_point_value = fields.Float(
        string="Point Value (CHF)",
        compute="_compute_from_position",
        store=True,
        readonly=False,
        digits=(10, 4),
    )
    al_points = fields.Float(
        string="AL Points",
        compute="_compute_from_position",
        store=True,
        readonly=False,
        digits=(10, 4),
    )
    tl_points = fields.Float(
        string="TL Points",
        compute="_compute_from_position",
        store=True,
        readonly=False,
        digits=(10, 4),
    )
    amount_total = fields.Monetary(
        string="Amount",
        compute="_compute_amount_total",
        store=True,
    )
    currency_id = fields.Many2one(related="invoice_id.currency_id", store=True)
    note = fields.Char(string="Note")

    @api.depends("tariff_position_id")
    def _compute_from_position(self):
        for line in self:
            pos = line.tariff_position_id
            if pos:
                line.tariff_point_value = pos.tariff_point_value
                line.al_points = pos.al_points
                line.tl_points = pos.tl_points
            else:
                line.tariff_point_value = 1.0
                line.al_points = 0.0
                line.tl_points = 0.0

    @api.onchange("tariff_position_id")
    def _onchange_tariff_position_id(self):
        if self.tariff_position_id and self.tariff_position_id.default_duration_minutes:
            self.duration_minutes = self.tariff_position_id.default_duration_minutes

    @api.depends(
        "quantity",
        "tariff_point_value",
        "al_points",
        "tl_points",
        "invoice_id.tariff_type",
    )
    def _compute_amount_total(self):
        for line in self:
            if line.invoice_id.tariff_type == "tarmed":
                line.amount_total = (
                    (line.al_points + line.tl_points)
                    * line.tariff_point_value
                    * line.quantity
                )
            else:
                line.amount_total = line.quantity * line.tariff_point_value
