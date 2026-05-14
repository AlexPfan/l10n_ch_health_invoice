# l10n_ch_health_invoice

Odoo 19 add-on for Swiss health invoicing — Tarif 590, physiotherapy, GeneralInvoice XML 4.5 / 5.0.

---

## Functional Overview

This module enables Swiss health therapists (physiotherapists, complementary medicine practitioners, massage therapists, acupuncturists, etc.) to create, validate, and transmit legally compliant health invoices directly from Odoo.

### What it does

- Generates **human-readable PDF invoices** formatted to Swiss insurer expectations
- Produces machine-readable **GeneralInvoice XML** (Forum Datenaustausch standard, versions 4.5 and 5.0) for electronic submission to health insurers
- Supports both Swiss billing models:
  - **Tiers Garant (TG)** — the therapist invoices the patient; the patient pays and claims reimbursement from their insurer
  - **Tiers Payant (TP)** — the therapist invoices the insurer directly
- Supports tariff types: **Tarif 590** (complementary medicine via VVG), **Physiotherapy (311)**, and legacy **TARMED** (pre-2026 treatments)
- Ships with a pre-loaded catalogue of representative tariff positions and major Swiss insurer GLNs

### What it does NOT do

- Does not transmit invoices via MediPort or other intermediaries — it generates the XML; dispatch is manual
- Does not implement TARDOC (for physicians from 2026; therapists are unaffected)
- Does not calculate franchise / co-payment splits (depends on patient-insurer contracts)
- Does not replace an EMR / EHR system

### Swiss identifiers handled

| Identifier | Format | Required for |
|---|---|---|
| **GLN** | 13 digits (e.g. `7601234567890`) | XML 4.5 + 5.0 |
| **ZSR** | Letter + 6 digits (e.g. `A123456`) | XML 4.5 + 5.0 |
| **AHV / AVS** | `756.XXXX.XXXX.XX` | XML 5.0 only |
| **UID** | `CHE-123.456.789` | Optional |

### XML version differences

| Feature | XML 4.5 | XML 5.0 |
|---|---|---|
| Document GUID | No | Yes (UUID) |
| Routing block | No | Yes |
| AHV number on patient | No | Yes (mandatory) |
| GLN / ZSR decoupled | No | Yes |
| QR payment section | No | Yes |
| Status (2026) | Legacy, still accepted | Mandatory for new invoices |

### Invoice lifecycle

```
[Draft] → Confirm → [Confirmed] → Generate XML → [XML: Generated]
                                               → Send… → [XML: Sent]
             ↓
          Cancel → [Cancelled] → Reset to Draft → [Draft]
```

---

## How to Use

### 1. Initial setup

#### Create a provider

Go to **Health Invoicing (CH) → Configuration → Providers** and create at least one provider record.

Required fields:
- **Name** — practice or therapist name
- **Specialty** — e.g. Complementary Medicine, Physiotherapy
- **ZSR Number** — format `A123456` (issued by santésuisse)
- **GLN** — 13-digit Global Location Number (from Refdata)

Optional but recommended:
- **Related Contact** — link to a `res.partner` for address information on the PDF and XML output
- **GLN Location** — second GLN for multi-site practices (XML 5.0)

#### Configure insurers

A seed list of major Swiss insurers (CSS, Helsana, SWICA, Sanitas, Sympany, Assura, Visana, KPT) is pre-loaded with their production GLNs. Go to **Configuration → Health Insurers** to verify or add more.

> **Important:** Verify GLN values against the official Refdata / santésuisse register before production use.

### 2. Register patients

Open a contact in **Contacts**, tick **Is Patient**, then fill in:

| Field | Notes |
|---|---|
| **Date of Birth** | Mandatory for all invoices |
| **AHV / AVS Number** | Format `756.XXXX.XXXX.XX` — mandatory for XML 5.0 |
| **Health Insurer** | Default insurer for pre-filling Tiers Payant invoices |
| **Insurance Policy Number** | Printed on PDF and embedded in XML |

Alternatively, browse patients directly via **Health Invoicing (CH) → Patients**.

### 3. Create and confirm an invoice

1. Go to **Health Invoicing (CH) → Invoices → Health Invoices** and click **New**
2. Fill in the header:
   - **Provider**, **Patient**, **Billing Model**, **Tariff Type**, **XML Version**
   - **Insurer** (required when billing model is Tiers Payant)
   - **Treatment Start** (and optionally End, Canton, Diagnosis)
3. Add **Service Lines** — select a tariff position; duration and point value are pre-filled from the catalogue. Adjust quantity if needed.
4. Click **Confirm**. Odoo validates all required fields and locks the invoice for editing.

#### Amount calculation

| Tariff | Formula |
|---|---|
| Tarif 590 / Physiotherapy | `Qty × Point Value` |
| TARMED | `(AL Points + TL Points) × Point Value × Qty` |

### 4. Generate the XML

Click **Generate XML** on a confirmed invoice. Odoo builds a `generalInvoiceRequest` XML file and attaches it to the invoice. The XML status badge changes to **Generated**.

If generation fails (e.g. missing `lxml`), the badge changes to **Error** and the error message is shown.

### 5. Send the invoice

Click **Send…** to open the send wizard. Choose one of three channels:

| Channel | Action |
|---|---|
| **Download XML** | Streams the XML file to your browser |
| **Email to Patient** | Attaches the XML to an email sent to the patient's email address |
| **Email to Insurer** | Attaches the XML to an email sent to the insurer's contact email |

After dispatch the XML status changes to **Sent**. A sent invoice cannot be cancelled.

### 6. Print the PDF

From the invoice form, use the **Print** menu → **Swiss Health Invoice** to download a formatted PDF containing provider/patient/insurer details, the service lines table, and totals.

---

## Configuration Reference

### User roles

| Role | Access |
|---|---|
| **Health Invoice User** | Create/edit/confirm own invoices, generate XML, read tariff positions and insurers |
| **Health Invoice Manager** | All user rights + delete invoices, manage providers/insurers/tariff positions, access Configuration menu |

### Tariff positions

Go to **Configuration → Tariff Positions** to view or manage the catalogue. A representative set of Tarif 590 and physiotherapy positions is pre-loaded on installation.

- To retire an outdated position, set it to **Archived** (do not delete — this preserves invoice history)
- Annual updates from OdA KT can be imported via the standard Odoo import tool

---

## Technical

| Attribute | Value |
|---|---|
| Module name | `l10n_ch_health_invoice` |
| Odoo version | 19.0 |
| License | LGPL-3 |
| Dependencies | `account`, `l10n_ch`, `mail` |
| Python dependency | `lxml` (for XML generation) |
| Repository | [OCA/l10n-switzerland](https://github.com/OCA/l10n-switzerland) |

Install `lxml` in your Odoo environment:

```bash
pip install lxml
```
