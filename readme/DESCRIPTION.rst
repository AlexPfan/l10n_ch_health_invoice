This module enables Swiss health therapists (physiotherapists, complementary
medicine practitioners, massage therapists, acupuncturists, and others) to
generate **legally valid Swiss health invoices** directly from Odoo.

Features
--------

* Human-readable **PDF invoices** matching Swiss insurer expectations
* Machine-readable **GeneralInvoice XML** files (Forum Datenaustausch standard,
  versions 4.5 and 5.0) for electronic submission to health insurers
* Support for **Tiers Garant** (patient pays, claims reimbursement) and
  **Tiers Payant** (insurer pays directly) billing models
* Tariff support for **Tarif 590** (complementary medicine), **Physiotherapy
  (311)**, and legacy **TARMED** (pre-2026 treatments)
* Seed catalogue of major Swiss health insurers with production GLNs
* Seed catalogue of representative Tarif 590 and physiotherapy positions
* Send workflow: download XML, email to patient, or email to insurer
* Full XML 5.0 compliance: GUID, decoupled GLN/ZSR, AHV number, QR payment
  section, structured partner roles

Swiss Identifiers Supported
----------------------------

* **GLN** (13-digit Global Location Number)
* **ZSR** (Zahlstellenregister, format ``A123456``)
* **AHV / AVS** (Swiss social security number, format ``756.XXXX.XXXX.XX``)
* **UID** (Swiss company identification, format ``CHE-123.456.789``)
