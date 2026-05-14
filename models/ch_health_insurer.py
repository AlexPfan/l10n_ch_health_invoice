# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ChHealthInsurer(models.Model):
    _name = "ch.health.insurer"
    _description = "Swiss Health Insurer"
    _order = "name"

    name = fields.Char(required=True)
    gln = fields.Char(string="GLN", required=True)
    intermediary_gln = fields.Char(string="Intermediary GLN")
    accepted_xml_version = fields.Selection(
        selection=[("4.5", "4.5"), ("5.0", "5.0")],
        string="Accepted XML Version",
        required=True,
        default="5.0",
    )
    partner_id = fields.Many2one("res.partner", string="Contact")
    active = fields.Boolean(default=True)
    note = fields.Text(string="Notes")

    _sql_constraints = [
        ("gln_unique", "UNIQUE(gln)", "Insurer GLN must be unique."),
    ]

    @api.constrains("gln")
    def _check_gln(self):
        for rec in self:
            if rec.gln and not re.match(r"^\d{13}$", rec.gln):
                raise ValidationError(
                    _("Insurer GLN '%(gln)s' is invalid. It must be exactly 13 digits.", gln=rec.gln)
                )

    @api.constrains("intermediary_gln")
    def _check_intermediary_gln(self):
        for rec in self:
            if rec.intermediary_gln and not re.match(r"^\d{13}$", rec.intermediary_gln):
                raise ValidationError(
                    _(
                        "Intermediary GLN '%(gln)s' is invalid. It must be exactly 13 digits.",
                        gln=rec.intermediary_gln,
                    )
                )
