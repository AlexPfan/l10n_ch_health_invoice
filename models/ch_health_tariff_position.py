# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ChHealthTariffPosition(models.Model):
    _name = "ch.health.tariff.position"
    _description = "Swiss Health Tariff Position"
    _order = "tariff_type, code"

    tariff_type = fields.Selection(
        selection=[
            ("590", "Tarif 590"),
            ("physio", "Physiotherapy"),
            ("tarmed", "TARMED"),
            ("other", "Other"),
        ],
        required=True,
        string="Tariff Type",
    )
    code = fields.Char(required=True)
    name = fields.Char(required=True, string="Description (DE)")
    name_fr = fields.Char(string="Description (FR)")
    name_it = fields.Char(string="Description (IT)")
    default_duration_minutes = fields.Integer(string="Default Duration (min)")
    tariff_point_value = fields.Float(
        string="Point Value (CHF)",
        digits=(10, 4),
        default=1.0,
    )
    al_points = fields.Float(string="AL Points (TARMED)", digits=(10, 4))
    tl_points = fields.Float(string="TL Points (TARMED)", digits=(10, 4))
    valid_from = fields.Date(string="Valid From")
    valid_to = fields.Date(string="Valid To")
    active = fields.Boolean(default=True)
    # Override base display_name to store it for efficient filtering on invoice lines
    display_name = fields.Char(
        compute="_compute_display_name",
        store=True,
        string="Display Name",
    )

    _sql_constraints = [
        (
            "code_tariff_type_unique",
            "UNIQUE(code, tariff_type)",
            "Tariff position code must be unique per tariff type.",
        ),
    ]

    @api.depends("code", "name", "tariff_type")
    def _compute_display_name(self):
        for rec in self:
            if rec.code and rec.name:
                rec.display_name = f"[{rec.code}] {rec.name}"
            else:
                rec.display_name = rec.name or rec.code or ""

    @api.constrains("valid_from", "valid_to")
    def _check_valid_dates(self):
        for rec in self:
            if rec.valid_from and rec.valid_to and rec.valid_from > rec.valid_to:
                raise ValidationError(_("'Valid From' must be before or equal to 'Valid To'."))

    def is_valid_on_date(self, date):
        self.ensure_one()
        if self.valid_from and date < self.valid_from:
            return False
        if self.valid_to and date > self.valid_to:
            return False
        return True
