# Copyright 2026 Odoo Community Association (OCA)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestChHealthProvider(TransactionCase):
    def setUp(self):
        super().setUp()
        self.Provider = self.env["ch.health.provider"]
        self.base_vals = {"name": "Praxis Test", "specialty": "physiotherapy"}

    def _make(self, **kwargs):
        return self.Provider.create({**self.base_vals, **kwargs})

    def test_zsr_validation_valid(self):
        provider = self._make(zsr_number="A123456")
        self.assertEqual(provider.zsr_number, "A123456")

    def test_zsr_validation_invalid_no_letter(self):
        with self.assertRaises(ValidationError):
            self._make(zsr_number="1234567")

    def test_zsr_validation_invalid_too_short(self):
        with self.assertRaises(ValidationError):
            self._make(zsr_number="A12345")

    def test_zsr_validation_invalid_lowercase(self):
        with self.assertRaises(ValidationError):
            self._make(zsr_number="a123456")

    def test_gln_validation_valid(self):
        provider = self._make(gln="7601234567890")
        self.assertEqual(provider.gln, "7601234567890")

    def test_gln_validation_invalid_too_short(self):
        with self.assertRaises(ValidationError):
            self._make(gln="760123456789")  # 12 digits

    def test_gln_validation_invalid_letters(self):
        with self.assertRaises(ValidationError):
            self._make(gln="760123456789X")

    def test_gln_location_validation_valid(self):
        provider = self._make(gln_location="7601234567891")
        self.assertEqual(provider.gln_location, "7601234567891")

    def test_gln_location_validation_invalid(self):
        with self.assertRaises(ValidationError):
            self._make(gln_location="123")

    def test_display_name_with_zsr(self):
        provider = self._make(zsr_number="B654321")
        self.assertIn("B654321", provider.display_name)
        self.assertIn("Praxis Test", provider.display_name)

    def test_display_name_without_zsr(self):
        provider = self._make()
        self.assertEqual(provider.display_name, "Praxis Test")

    def test_zsr_uniqueness(self):
        self._make(zsr_number="C111111")
        with self.assertRaises(Exception):
            self._make(name="Other Praxis", zsr_number="C111111")

    def test_gln_uniqueness(self):
        self._make(gln="7601111111111")
        with self.assertRaises(Exception):
            self._make(name="Other Praxis", gln="7601111111111")
