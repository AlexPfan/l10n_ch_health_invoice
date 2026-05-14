# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestChHealthInvoice(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Provider = cls.env["ch.health.provider"]
        cls.Invoice = cls.env["ch.health.invoice"]
        cls.Insurer = cls.env["ch.health.insurer"]
        cls.TariffPos = cls.env["ch.health.tariff.position"]

        cls.provider = cls.Provider.create(
            {
                "name": "Test Provider",
                "specialty": "complementary",
                "zsr_number": "T123456",
                "gln": "7600000000001",
            }
        )
        cls.patient = cls.env["res.partner"].create(
            {
                "name": "Hans Muster",
                "ch_is_patient": True,
                "ch_date_of_birth": "1975-06-15",
                "ch_ahv_number": "756.1111.2222.33",
            }
        )
        cls.insurer = cls.Insurer.create(
            {
                "name": "Test Insurer",
                "gln": "7600000000002",
                "accepted_xml_version": "5.0",
            }
        )
        cls.tariff_pos = cls.TariffPos.create(
            {
                "tariff_type": "590",
                "code": "TEST01",
                "name": "Test Position",
                "tariff_point_value": 100.0,
                "default_duration_minutes": 30,
            }
        )

    def _make_invoice(self, **kwargs):
        defaults = {
            "provider_id": self.provider.id,
            "patient_id": self.patient.id,
            "billing_model": "tiers_garant",
            "tariff_type": "590",
            "xml_version": "5.0",
            "treatment_start": "2026-02-01",
            "invoice_line_ids": [
                (
                    0,
                    0,
                    {
                        "tariff_position_id": self.tariff_pos.id,
                        "service_date": "2026-02-01",
                        "quantity": 1.0,
                    },
                )
            ],
        }
        defaults.update(kwargs)
        return self.Invoice.create(defaults)

    def test_invoice_sequence(self):
        inv = self._make_invoice()
        self.assertNotEqual(inv.name, "/")
        self.assertIn("CH-INV/", inv.name)

    def test_invoice_sequence_year(self):
        inv = self._make_invoice()
        self.assertIn("2026", inv.name)

    def test_confirm_sets_state(self):
        inv = self._make_invoice()
        inv.action_confirm()
        self.assertEqual(inv.state, "confirmed")

    def test_confirm_missing_zsr(self):
        provider_no_zsr = self.Provider.create(
            {"name": "No ZSR", "specialty": "massage"}
        )
        inv = self._make_invoice(provider_id=provider_no_zsr.id)
        with self.assertRaises(UserError):
            inv.action_confirm()

    def test_confirm_missing_gln(self):
        provider_no_gln = self.Provider.create(
            {"name": "No GLN", "specialty": "massage", "zsr_number": "X999999"}
        )
        inv = self._make_invoice(provider_id=provider_no_gln.id)
        with self.assertRaises(UserError):
            inv.action_confirm()

    def test_confirm_missing_dob(self):
        patient_no_dob = self.env["res.partner"].create(
            {
                "name": "No DOB",
                "ch_is_patient": True,
                "ch_ahv_number": "756.9999.8888.77",
            }
        )
        inv = self._make_invoice(patient_id=patient_no_dob.id)
        with self.assertRaises(UserError):
            inv.action_confirm()

    def test_confirm_ahv_required_for_50(self):
        patient_no_ahv = self.env["res.partner"].create(
            {
                "name": "No AHV",
                "ch_is_patient": True,
                "ch_date_of_birth": "1990-01-01",
            }
        )
        inv = self._make_invoice(patient_id=patient_no_ahv.id, xml_version="5.0")
        with self.assertRaises(UserError):
            inv.action_confirm()

    def test_confirm_ahv_not_required_for_45(self):
        patient_no_ahv = self.env["res.partner"].create(
            {
                "name": "No AHV v45",
                "ch_is_patient": True,
                "ch_date_of_birth": "1990-01-01",
            }
        )
        inv = self._make_invoice(patient_id=patient_no_ahv.id, xml_version="4.5")
        inv.action_confirm()
        self.assertEqual(inv.state, "confirmed")

    def test_confirm_no_lines(self):
        inv = self.Invoice.create(
            {
                "provider_id": self.provider.id,
                "patient_id": self.patient.id,
                "billing_model": "tiers_garant",
                "tariff_type": "590",
                "xml_version": "5.0",
                "treatment_start": "2026-02-01",
            }
        )
        with self.assertRaises(UserError):
            inv.action_confirm()

    def test_confirm_tiers_payant_requires_insurer(self):
        inv = self._make_invoice(billing_model="tiers_payant")
        with self.assertRaises(UserError):
            inv.action_confirm()

    def test_confirm_tiers_payant_with_insurer(self):
        inv = self._make_invoice(
            billing_model="tiers_payant", insurer_id=self.insurer.id
        )
        inv.action_confirm()
        self.assertEqual(inv.state, "confirmed")

    def test_amount_computation_590(self):
        inv = self._make_invoice()
        # tariff_point_value=100, qty=1 → amount=100
        line = inv.invoice_line_ids[0]
        self.assertAlmostEqual(line.amount_total, 100.0)
        self.assertAlmostEqual(inv.amount_total, 100.0)

    def test_amount_computation_tarmed(self):
        pos_tarmed = self.TariffPos.create(
            {
                "tariff_type": "tarmed",
                "code": "TAR01",
                "name": "TARMED Test",
                "tariff_point_value": 2.0,
                "al_points": 3.0,
                "tl_points": 2.0,
            }
        )
        inv = self.Invoice.create(
            {
                "provider_id": self.provider.id,
                "patient_id": self.patient.id,
                "billing_model": "tiers_garant",
                "tariff_type": "tarmed",
                "xml_version": "4.5",
                "treatment_start": "2026-02-01",
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "tariff_position_id": pos_tarmed.id,
                            "service_date": "2026-02-01",
                            "quantity": 1.0,
                        },
                    )
                ],
            }
        )
        line = inv.invoice_line_ids[0]
        # (al_points + tl_points) * point_value * qty = (3+2)*2*1 = 10
        self.assertAlmostEqual(line.amount_total, 10.0)

    def test_tiers_garant_amounts(self):
        inv = self._make_invoice()
        self.assertAlmostEqual(inv.amount_patient, inv.amount_total)
        self.assertAlmostEqual(inv.amount_insurer, 0.0)

    def test_tiers_payant_amounts(self):
        inv = self._make_invoice(
            billing_model="tiers_payant", insurer_id=self.insurer.id
        )
        self.assertAlmostEqual(inv.amount_insurer, inv.amount_total)
        self.assertAlmostEqual(inv.amount_patient, 0.0)

    def test_cancel_confirmed(self):
        inv = self._make_invoice()
        inv.action_confirm()
        inv.action_cancel()
        self.assertEqual(inv.state, "cancelled")

    def test_cancel_sent_raises(self):
        inv = self._make_invoice()
        inv.action_confirm()
        inv.write({"xml_export_state": "sent"})
        with self.assertRaises(UserError):
            inv.action_cancel()

    def test_reset_to_draft(self):
        inv = self._make_invoice()
        inv.action_confirm()
        inv.action_cancel()
        inv.action_reset_to_draft()
        self.assertEqual(inv.state, "draft")
        self.assertEqual(inv.xml_export_state, "draft")

    def test_treatment_date_constraint(self):
        with self.assertRaises(ValidationError):
            self._make_invoice(
                treatment_start="2026-02-10",
                treatment_end="2026-02-01",
            )

    def test_line_service_date_before_treatment_start(self):
        with self.assertRaises(ValidationError):
            self.Invoice.create(
                {
                    "provider_id": self.provider.id,
                    "patient_id": self.patient.id,
                    "billing_model": "tiers_garant",
                    "tariff_type": "590",
                    "xml_version": "5.0",
                    "treatment_start": "2026-02-05",
                    "invoice_line_ids": [
                        (
                            0,
                            0,
                            {
                                "tariff_position_id": self.tariff_pos.id,
                                "service_date": "2026-02-01",  # before start
                                "quantity": 1.0,
                            },
                        )
                    ],
                }
            )

    def test_onchange_tariff_position_fills_duration(self):
        inv = self._make_invoice()
        line = inv.invoice_line_ids[0]
        self.assertEqual(line.duration_minutes, 30)
