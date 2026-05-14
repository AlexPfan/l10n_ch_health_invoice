# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestChHealthInvoiceXml(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Provider = cls.env["ch.health.provider"]
        cls.Invoice = cls.env["ch.health.invoice"]
        cls.Insurer = cls.env["ch.health.insurer"]
        cls.TariffPos = cls.env["ch.health.tariff.position"]

        provider_partner = cls.env["res.partner"].create(
            {
                "name": "Praxis XML Test",
                "street": "Teststrasse 1",
                "zip": "3000",
                "city": "Bern",
                "country_id": cls.env.ref("base.ch").id,
            }
        )
        cls.provider = cls.Provider.create(
            {
                "name": "Praxis XML Test",
                "specialty": "complementary",
                "zsr_number": "X234567",
                "gln": "7600000000010",
                "partner_id": provider_partner.id,
            }
        )
        cls.patient = cls.env["res.partner"].create(
            {
                "name": "Anna Mustermann",
                "street": "Patientenweg 1",
                "zip": "3001",
                "city": "Bern",
                "ch_is_patient": True,
                "ch_date_of_birth": "1985-07-20",
                "ch_ahv_number": "756.4444.5555.66",
                "ch_insurance_policy_number": "ABC123",
            }
        )
        cls.insurer = cls.Insurer.create(
            {
                "name": "XML Test Insurer",
                "gln": "7600000000020",
                "accepted_xml_version": "5.0",
            }
        )
        cls.tariff_pos = cls.TariffPos.create(
            {
                "tariff_type": "590",
                "code": "XML01",
                "name": "XML Test Position",
                "tariff_point_value": 75.0,
                "default_duration_minutes": 30,
            }
        )

    def _make_confirmed_invoice(self, xml_version="5.0", **kwargs):
        defaults = {
            "provider_id": self.provider.id,
            "patient_id": self.patient.id,
            "billing_model": "tiers_garant",
            "tariff_type": "590",
            "xml_version": xml_version,
            "treatment_start": "2026-03-01",
            "canton": "BE",
            "diagnosis": "Test diagnosis",
            "invoice_line_ids": [
                (
                    0,
                    0,
                    {
                        "tariff_position_id": self.tariff_pos.id,
                        "service_date": "2026-03-01",
                        "quantity": 1.0,
                    },
                )
            ],
        }
        defaults.update(kwargs)
        inv = self.Invoice.create(defaults)
        inv.action_confirm()
        return inv

    def _build(self, invoice):
        return self.env["ch.health.invoice.xml.mixin"]._build_xml(invoice)

    def test_xml_45_generates(self):
        inv = self._make_confirmed_invoice(xml_version="4.5")
        result = self._build(inv)
        self.assertIsInstance(result, bytes)
        result.decode("utf-8")  # must be valid UTF-8

    def test_xml_45_is_valid_xml(self):
        from lxml import etree

        inv = self._make_confirmed_invoice(xml_version="4.5")
        xml_bytes = self._build(inv)
        doc = etree.fromstring(xml_bytes)
        self.assertIsNotNone(doc)

    def test_xml_45_root_element(self):
        from lxml import etree

        inv = self._make_confirmed_invoice(xml_version="4.5")
        xml_bytes = self._build(inv)
        doc = etree.fromstring(xml_bytes)
        self.assertIn("request", doc.tag)

    def test_xml_45_contains_zsr(self):
        inv = self._make_confirmed_invoice(xml_version="4.5")
        xml_bytes = self._build(inv)
        self.assertIn(b"X234567", xml_bytes)

    def test_xml_45_contains_gln(self):
        inv = self._make_confirmed_invoice(xml_version="4.5")
        xml_bytes = self._build(inv)
        self.assertIn(b"7600000000010", xml_bytes)

    def test_xml_45_contains_invoice_id(self):
        inv = self._make_confirmed_invoice(xml_version="4.5")
        xml_bytes = self._build(inv)
        self.assertIn(inv.name.encode(), xml_bytes)

    def test_xml_50_generates(self):
        inv = self._make_confirmed_invoice(xml_version="5.0")
        result = self._build(inv)
        self.assertIsInstance(result, bytes)
        result.decode("utf-8")

    def test_xml_50_is_valid_xml(self):
        from lxml import etree

        inv = self._make_confirmed_invoice(xml_version="5.0")
        xml_bytes = self._build(inv)
        doc = etree.fromstring(xml_bytes)
        self.assertIsNotNone(doc)

    def test_xml_50_root_element(self):
        from lxml import etree

        inv = self._make_confirmed_invoice(xml_version="5.0")
        xml_bytes = self._build(inv)
        doc = etree.fromstring(xml_bytes)
        self.assertIn("generalInvoiceRequest", doc.tag)

    def test_xml_50_contains_guid(self):
        from lxml import etree

        inv = self._make_confirmed_invoice(xml_version="5.0")
        xml_bytes = self._build(inv)
        doc = etree.fromstring(xml_bytes)
        guid = doc.get("guid")
        self.assertIsNotNone(guid)
        # UUIDs have exactly 4 hyphens
        self.assertEqual(guid.count("-"), 4)

    def test_xml_50_contains_ahv(self):
        inv = self._make_confirmed_invoice(xml_version="5.0")
        xml_bytes = self._build(inv)
        # AHV normalized: 756.4444.5555.66 → 7564444555566
        self.assertIn(b"7564444555566", xml_bytes)

    def test_xml_50_contains_zsr(self):
        inv = self._make_confirmed_invoice(xml_version="5.0")
        xml_bytes = self._build(inv)
        self.assertIn(b"X234567", xml_bytes)

    def test_xml_50_contains_routing(self):
        from lxml import etree

        inv = self._make_confirmed_invoice(xml_version="5.0")
        xml_bytes = self._build(inv)
        doc = etree.fromstring(xml_bytes)
        ns = "http://www.forum-datenaustausch.ch/invoice/generalInvoice/5.0"
        routing = doc.find(f"{{{ns}}}routing")
        self.assertIsNotNone(routing)

    def test_xml_50_contains_qr_payment(self):
        from lxml import etree

        inv = self._make_confirmed_invoice(xml_version="5.0")
        xml_bytes = self._build(inv)
        doc = etree.fromstring(xml_bytes)
        ns = "http://www.forum-datenaustausch.ch/invoice/generalInvoice/5.0"
        doc_el = doc.find(f"{{{ns}}}document")
        qr = doc_el.find(f"{{{ns}}}qr_payment")
        self.assertIsNotNone(qr)

    def test_xml_50_tiers_payant_includes_insurer(self):
        inv = self._make_confirmed_invoice(
            xml_version="5.0",
            billing_model="tiers_payant",
            insurer_id=self.insurer.id,
        )
        xml_bytes = self._build(inv)
        self.assertIn(b"7600000000020", xml_bytes)

    def test_xml_tariff_type_mapping_590(self):
        inv = self._make_confirmed_invoice(xml_version="5.0", tariff_type="590")
        xml_bytes = self._build(inv)
        self.assertIn(b'tariff_type="590"', xml_bytes)

    def test_xml_tariff_type_mapping_physio(self):
        pos_physio = self.TariffPos.create(
            {
                "tariff_type": "physio",
                "code": "PHY01",
                "name": "Physio Test",
                "tariff_point_value": 50.0,
            }
        )
        inv = self._make_confirmed_invoice(
            xml_version="5.0",
            tariff_type="physio",
            invoice_line_ids=[
                (
                    0,
                    0,
                    {
                        "tariff_position_id": pos_physio.id,
                        "service_date": "2026-03-01",
                        "quantity": 1.0,
                    },
                )
            ],
        )
        xml_bytes = self._build(inv)
        self.assertIn(b'tariff_type="311"', xml_bytes)

    def test_xml_lxml_missing(self):
        import odoo.addons.l10n_ch_health_invoice.models.ch_health_invoice_xml as xml_mod

        inv = self._make_confirmed_invoice(xml_version="5.0")
        mixin = self.env["ch.health.invoice.xml.mixin"]
        with patch.object(xml_mod, "etree", None):
            with self.assertRaises(UserError):
                mixin._build_xml(inv)

    def test_action_generate_xml_writes_file(self):
        inv = self._make_confirmed_invoice(xml_version="5.0")
        inv.action_generate_xml()
        self.assertEqual(inv.xml_export_state, "validated")
        self.assertTrue(inv.xml_file)
        self.assertTrue(inv.xml_filename.endswith(".xml"))
