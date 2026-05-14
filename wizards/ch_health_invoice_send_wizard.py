# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import _, fields, models
from odoo.exceptions import UserError


class ChHealthInvoiceSendWizard(models.TransientModel):
    _name = "ch.health.invoice.send.wizard"
    _description = "Swiss Health Invoice Send Wizard"

    invoice_id = fields.Many2one(
        "ch.health.invoice", string="Invoice", required=True, readonly=True
    )
    xml_version = fields.Selection(related="invoice_id.xml_version", readonly=True)
    billing_model = fields.Selection(
        related="invoice_id.billing_model", readonly=True
    )
    send_channel = fields.Selection(
        selection=[
            ("download", "Download XML"),
            ("email_patient", "Email to Patient"),
            ("email_insurer", "Email to Insurer"),
        ],
        string="Send via",
        required=True,
        default="download",
    )
    note = fields.Text(string="Additional Note")

    def action_send(self):
        self.ensure_one()
        invoice = self.invoice_id
        if invoice.state != "confirmed":
            raise UserError(_("Only confirmed invoices can be sent."))
        if invoice.xml_export_state == "draft":
            invoice.action_generate_xml()

        if self.send_channel == "download":
            invoice.write({"xml_export_state": "sent"})
            return {
                "type": "ir.actions.act_url",
                "url": (
                    f"/web/content/{invoice._name}/{invoice.id}"
                    f"/xml_file/{invoice.xml_filename}?download=true"
                ),
                "target": "self",
            }
        if self.send_channel == "email_patient":
            if not invoice.patient_id.email:
                raise UserError(_("Patient has no email address configured."))
            self._send_email(
                invoice,
                invoice.patient_id.email,
                invoice.patient_id.name,
            )
        elif self.send_channel == "email_insurer":
            if not invoice.insurer_id:
                raise UserError(_("No insurer is set on the invoice."))
            if not invoice.insurer_id.partner_id or not invoice.insurer_id.partner_id.email:
                raise UserError(_("Insurer has no email address configured."))
            self._send_email(
                invoice,
                invoice.insurer_id.partner_id.email,
                invoice.insurer_id.name,
            )

        invoice.write({"xml_export_state": "sent"})
        return {"type": "ir.actions.act_window_close"}

    def _send_email(self, invoice, email, recipient_name):
        attachment = self.env["ir.attachment"].search(
            [
                ("res_model", "=", "ch.health.invoice"),
                ("res_id", "=", invoice.id),
                ("name", "=", invoice.xml_filename),
            ],
            limit=1,
        )
        body = _("Please find attached the health invoice %(name)s.", name=invoice.name)
        if self.note:
            body = f"{body}\n\n{self.note}"
        mail_values = {
            "subject": _("Health Invoice %(name)s", name=invoice.name),
            "body_html": f"<p>{body}</p>",
            "email_to": email,
            "attachment_ids": [(4, attachment.id)] if attachment else [],
        }
        self.env["mail.mail"].create(mail_values).send()
