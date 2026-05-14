# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = "res.partner"

    ch_ahv_number = fields.Char(string="AHV / AVS Number")
    ch_date_of_birth = fields.Date(string="Date of Birth")
    ch_insurer_id = fields.Many2one("ch.health.insurer", string="Health Insurer")
    ch_insurance_policy_number = fields.Char(string="Insurance Policy Number")
    ch_is_patient = fields.Boolean(string="Is Patient", default=False)

    @api.constrains("ch_ahv_number")
    def _check_ch_ahv_number(self):
        for rec in self:
            if rec.ch_ahv_number:
                normalized = rec.ch_ahv_number.replace(".", "")
                if not re.match(r"^756\d{10}$", normalized):
                    raise ValidationError(
                        _(
                            "AHV number '%(ahv)s' is invalid. "
                            "Expected format: 756.XXXX.XXXX.XX",
                            ahv=rec.ch_ahv_number,
                        )
                    )

    def _get_ch_ahv_normalized(self):
        self.ensure_one()
        if not self.ch_ahv_number:
            return ""
        return self.ch_ahv_number.replace(".", "")
