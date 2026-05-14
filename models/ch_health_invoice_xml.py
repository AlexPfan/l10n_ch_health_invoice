# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

import logging
import uuid
from datetime import date

from odoo import _, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

try:
    from lxml import etree
except ImportError:
    _logger.debug("Cannot import lxml – XML generation unavailable.")
    etree = None


class ChHealthInvoiceXmlMixin(models.AbstractModel):
    _name = "ch.health.invoice.xml.mixin"
    _description = "Swiss Health Invoice XML Generator"

    def _build_xml(self, invoice):
        if etree is None:
            raise UserError(
                _("lxml is not installed. Please install it to enable XML generation.")
            )
        if invoice.xml_version == "4.5":
            return self._build_xml_45(invoice)
        return self._build_xml_50(invoice)

    # ── XML 4.5 ──────────────────────────────────────────────────────────────

    def _build_xml_45(self, invoice):
        ns = "http://www.forum-datenaustausch.ch/invoice"
        root = etree.Element(
            "request",
            nsmap={None: ns},
            attrib={
                "modus": "production",
                "language": self._get_language_code(),
            },
        )
        payload = etree.SubElement(
            root, "payload", type="invoice", created=str(date.today())
        )
        header = etree.SubElement(payload, "header")
        etree.SubElement(header, "sender", ean_party=invoice.provider_id.gln or "")
        if invoice.insurer_id and invoice.insurer_id.intermediary_gln:
            etree.SubElement(
                header, "via", ean_party=invoice.insurer_id.intermediary_gln
            )
        if invoice.insurer_id:
            etree.SubElement(
                header, "receiver", ean_party=invoice.insurer_id.gln or ""
            )

        inv_el = etree.SubElement(
            payload,
            "invoice",
            invoice_id=invoice.name,
            invoice_date=str(invoice.invoice_date),
            payment_period="30",
        )

        roles = etree.SubElement(inv_el, "roles")
        provider_el = etree.SubElement(
            roles,
            "provider",
            ean_party=invoice.provider_id.gln or "",
            zsr=invoice.provider_id.zsr_number or "",
        )
        if invoice.provider_id.partner_id:
            self._add_address_45(provider_el, invoice.provider_id.partner_id)

        etree.SubElement(
            roles,
            "biller",
            ean_party=invoice.provider_id.gln or "",
            zsr=invoice.provider_id.zsr_number or "",
        )
        if invoice.insurer_id:
            etree.SubElement(roles, "insurer", ean_party=invoice.insurer_id.gln or "")

        patient_attrs = {}
        if invoice.patient_id.ch_date_of_birth:
            patient_attrs["birthdate"] = str(invoice.patient_id.ch_date_of_birth)
        if invoice.patient_id.ch_insurance_policy_number:
            patient_attrs["insurance_card_number"] = (
                invoice.patient_id.ch_insurance_policy_number
            )
        patient_el = etree.SubElement(inv_el, "patient", **patient_attrs)
        self._add_patient_name_45(patient_el, invoice.patient_id)

        treatment_attrs = {
            "type": "ambulatory",
            "billing_role": "self_dispensing",
            "law": "VVG",
        }
        if invoice.treatment_start:
            treatment_attrs["date_begin"] = str(invoice.treatment_start)
        if invoice.treatment_end:
            treatment_attrs["date_end"] = str(invoice.treatment_end)
        if invoice.canton:
            treatment_attrs["canton"] = invoice.canton
        treatment_el = etree.SubElement(inv_el, "treatment", **treatment_attrs)
        if invoice.diagnosis:
            etree.SubElement(
                treatment_el,
                "diagnosis",
                code=invoice.diagnosis,
                code_system="free_text",
            )

        services_el = etree.SubElement(inv_el, "services")
        for idx, line in enumerate(invoice.invoice_line_ids, start=1):
            self._add_service_line_45(services_el, line, idx)

        etree.SubElement(
            inv_el,
            "balance",
            currency="CHF",
            amount=f"{invoice.amount_total:.2f}",
            amount_due=f"{invoice.amount_total:.2f}",
        )

        return etree.tostring(
            root, xml_declaration=True, encoding="UTF-8", pretty_print=True
        )

    def _add_address_45(self, parent_el, partner):
        company_el = etree.SubElement(parent_el, "company", name=partner.name or "")
        postal = etree.SubElement(company_el, "postal")
        if partner.street:
            etree.SubElement(postal, "street").text = partner.street
        if partner.zip:
            etree.SubElement(postal, "zip").text = partner.zip
        if partner.city:
            etree.SubElement(postal, "city").text = partner.city

    def _add_patient_name_45(self, patient_el, partner):
        full_name = partner.name or ""
        parts = full_name.split(" ", 1)
        fname = parts[0]
        lname = parts[1] if len(parts) > 1 else ""
        person_el = etree.SubElement(patient_el, "person", fname=fname, lname=lname)
        postal = etree.SubElement(person_el, "postal")
        if partner.street:
            etree.SubElement(postal, "street").text = partner.street
        if partner.zip:
            etree.SubElement(postal, "zip").text = partner.zip
        if partner.city:
            etree.SubElement(postal, "city").text = partner.city

    def _add_service_line_45(self, services_el, line, record_id):
        pos = line.tariff_position_id
        etree.SubElement(
            services_el,
            "service",
            record_id=str(record_id),
            tariff_type=self._map_tariff_type(pos.tariff_type if pos else "other"),
            code=pos.code if pos else "",
            name=pos.name if pos else "",
            session=str(line.service_date) if line.service_date else "",
            quantity=f"{line.quantity:.2f}",
            external_factor_mt=f"{line.tariff_point_value:.4f}",
            amount=f"{line.amount_total:.2f}",
        )

    # ── XML 5.0 ──────────────────────────────────────────────────────────────

    def _build_xml_50(self, invoice):
        ns = "http://www.forum-datenaustausch.ch/invoice/generalInvoice/5.0"
        root = etree.Element(
            "generalInvoiceRequest",
            nsmap={None: ns},
            attrib={
                "modus": "production",
                "language": self._get_language_code(),
                "guid": str(uuid.uuid4()),
            },
        )

        routing_attrs = {"from_gln": invoice.provider_id.gln or ""}
        if invoice.insurer_id:
            routing_attrs["to_gln"] = invoice.insurer_id.gln or ""
            if invoice.insurer_id.intermediary_gln:
                routing_attrs["via_gln"] = invoice.insurer_id.intermediary_gln
        etree.SubElement(root, "routing", **routing_attrs)

        document_el = etree.SubElement(
            root,
            "document",
            invoice_id=invoice.name,
            invoice_date=str(invoice.invoice_date),
            payment_period_days="30",
            currency="CHF",
            billing_model=invoice.billing_model,
        )

        partners_el = etree.SubElement(document_el, "partners")
        provider_attrs = {
            "role": "provider",
            "gln": invoice.provider_id.gln or "",
            "zsr": invoice.provider_id.zsr_number or "",
        }
        if invoice.provider_id.gln_location:
            provider_attrs["gln_location"] = invoice.provider_id.gln_location
        provider_partner_el = etree.SubElement(partners_el, "partner", **provider_attrs)
        if invoice.provider_id.partner_id:
            self._add_address_50(provider_partner_el, invoice.provider_id.partner_id)

        if invoice.insurer_id:
            etree.SubElement(
                partners_el, "partner", role="insurer", gln=invoice.insurer_id.gln or ""
            )

        if invoice.referring_physician_gln or invoice.referring_physician_name:
            prescriber_attrs = {"role": "prescriber"}
            if invoice.referring_physician_gln:
                prescriber_attrs["gln"] = invoice.referring_physician_gln
            if invoice.referring_physician_name:
                prescriber_attrs["name"] = invoice.referring_physician_name
            etree.SubElement(partners_el, "partner", **prescriber_attrs)

        full_name = invoice.patient_id.name or ""
        name_parts = full_name.split(" ", 1)
        patient_attrs = {
            "birthdate": (
                str(invoice.patient_id.ch_date_of_birth)
                if invoice.patient_id.ch_date_of_birth
                else ""
            ),
            "first_name": name_parts[0],
            "last_name": name_parts[1] if len(name_parts) > 1 else "",
        }
        ahv = invoice.patient_id._get_ch_ahv_normalized()
        if ahv:
            patient_attrs["ahv_number"] = ahv
        if invoice.patient_id.ch_insurance_policy_number:
            patient_attrs["insurance_card_number"] = (
                invoice.patient_id.ch_insurance_policy_number
            )
        etree.SubElement(document_el, "patient", **patient_attrs)

        treatment_attrs = {"law": "VVG"}
        if invoice.treatment_start:
            treatment_attrs["date_begin"] = str(invoice.treatment_start)
        if invoice.canton:
            treatment_attrs["canton"] = invoice.canton
        treatment_el = etree.SubElement(document_el, "treatment", **treatment_attrs)
        if invoice.diagnosis:
            etree.SubElement(treatment_el, "diagnosis").text = invoice.diagnosis

        services_el = etree.SubElement(document_el, "services")
        for idx, line in enumerate(invoice.invoice_line_ids, start=1):
            self._add_service_line_50(services_el, line, idx)

        etree.SubElement(
            document_el,
            "balance",
            amount_total=f"{invoice.amount_total:.2f}",
            amount_due=f"{invoice.amount_total:.2f}",
        )

        iban = ""
        if invoice.provider_id.partner_id:
            bank = self.env["res.partner.bank"].search(
                [("partner_id", "=", invoice.provider_id.partner_id.id)], limit=1
            )
            if bank:
                iban = bank.acc_number or ""
        etree.SubElement(
            document_el,
            "qr_payment",
            amount=f"{invoice.amount_total:.2f}",
            currency="CHF",
            iban=iban,
        )

        return etree.tostring(
            root, xml_declaration=True, encoding="UTF-8", pretty_print=True
        )

    def _add_address_50(self, parent_el, partner):
        attrs = {"name": partner.name or ""}
        if partner.street:
            attrs["street"] = partner.street
        if partner.zip:
            attrs["zip"] = partner.zip
        if partner.city:
            attrs["city"] = partner.city
        etree.SubElement(parent_el, "address", **attrs)

    def _add_service_line_50(self, services_el, line, record_id):
        pos = line.tariff_position_id
        attrs = {
            "record_id": str(record_id),
            "tariff_type": self._map_tariff_type(pos.tariff_type if pos else "other"),
            "code": pos.code if pos else "",
            "service_date": str(line.service_date) if line.service_date else "",
            "quantity": f"{line.quantity:.2f}",
            "point_value": f"{line.tariff_point_value:.4f}",
            "amount": f"{line.amount_total:.2f}",
        }
        if line.duration_minutes:
            attrs["duration_minutes"] = str(line.duration_minutes)
        etree.SubElement(services_el, "service", **attrs)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _get_language_code(self):
        lang = self.env.user.lang or "de_CH"
        return lang[:2].lower()

    def _map_tariff_type(self, tariff_type):
        return {
            "590": "590",
            "physio": "311",
            "tarmed": "001",
            "other": "999",
        }.get(tariff_type, "999")
