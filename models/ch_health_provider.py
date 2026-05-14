# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ChHealthProvider(models.Model):
    _name = "ch.health.provider"
    _description = "Swiss Health Invoice Provider"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    name = fields.Char(required=True, tracking=True)
    partner_id = fields.Many2one("res.partner", string="Related Contact")
    zsr_number = fields.Char(string="ZSR Number", tracking=True)
    gln = fields.Char(string="GLN", tracking=True)
    gln_location = fields.Char(string="GLN Location (2nd Site)")
    uid_number = fields.Char(string="UID Number")
    specialty = fields.Selection(
        selection=[
            ("physiotherapy", "Physiotherapy"),
            ("complementary", "Complementary Medicine"),
            ("occupational", "Occupational Therapy"),
            ("speech", "Speech Therapy"),
            ("nutrition", "Nutrition"),
            ("massage", "Massage"),
            ("acupuncture", "Acupuncture"),
            ("homeopathy", "Homeopathy"),
            ("osteopathy", "Osteopathy"),
            ("other", "Other"),
        ],
        required=True,
    )
    recognition_body = fields.Selection(
        selection=[
            ("emr", "EMR"),
            ("asca", "ASCA"),
            ("svnh", "SVNH"),
            ("ksk", "KSK"),
            ("oda_kt", "OdA KT"),
            ("sgpp", "SGPP"),
            ("other", "Other"),
        ],
        string="Recognition Body",
    )
    recognition_number = fields.Char(string="Recognition Number")
    active = fields.Boolean(default=True)

    _sql_constraints = [
        (
            "zsr_unique",
            "UNIQUE(zsr_number)",
            "ZSR number must be unique.",
        ),
        (
            "gln_unique",
            "UNIQUE(gln)",
            "GLN must be unique.",
        ),
    ]

    def _compute_display_name(self):
        for rec in self:
            if rec.zsr_number:
                rec.display_name = f"{rec.name} [{rec.zsr_number}]"
            else:
                rec.display_name = rec.name

    @api.constrains("zsr_number")
    def _check_zsr_number(self):
        for rec in self:
            if rec.zsr_number and not re.match(r"^[A-Z]\d{6}$", rec.zsr_number):
                raise ValidationError(
                    _(
                        "ZSR number '%(zsr)s' is invalid. "
                        "It must be one uppercase letter followed by 6 digits (e.g. A123456).",
                        zsr=rec.zsr_number,
                    )
                )

    @api.constrains("gln")
    def _check_gln(self):
        for rec in self:
            if rec.gln and not re.match(r"^\d{13}$", rec.gln):
                raise ValidationError(
                    _("GLN '%(gln)s' is invalid. It must be exactly 13 digits.", gln=rec.gln)
                )

    @api.constrains("gln_location")
    def _check_gln_location(self):
        for rec in self:
            if rec.gln_location and not re.match(r"^\d{13}$", rec.gln_location):
                raise ValidationError(
                    _(
                        "GLN Location '%(gln)s' is invalid. It must be exactly 13 digits.",
                        gln=rec.gln_location,
                    )
                )
