# l10n_ch_health_invoice — Odoo Add-on Specification

**Swiss Health Invoicing for Therapists (Tarif 590 / Physiotherapy / GeneralInvoice XML 5.0)**

> This document is a complete functional and technical specification for the
> `l10n_ch_health_invoice` Odoo Community Association (OCA) module.
> It is intended to be fed directly into a code-generating AI model or used
> by a developer to implement, extend, or review the add-on.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Swiss Regulatory Context](#2-swiss-regulatory-context)
3. [Functional Specification](#3-functional-specification)
   - 3.1 [User Roles & Permissions](#31-user-roles--permissions)
   - 3.2 [Core Workflows](#32-core-workflows)
   - 3.3 [Invoice Lifecycle](#33-invoice-lifecycle)
   - 3.4 [Tariff Logic](#34-tariff-logic)
   - 3.5 [XML Export](#35-xml-export)
   - 3.6 [PDF Report](#36-pdf-report)
   - 3.7 [Send Workflow](#37-send-workflow)
   - 3.8 [Data Management](#38-data-management)
4. [Technical Specification](#4-technical-specification)
   - 4.1 [Module Identity & Dependencies](#41-module-identity--dependencies)
   - 4.2 [OCA Coding Standards](#42-oca-coding-standards)
   - 4.3 [Directory Structure](#43-directory-structure)
   - 4.4 [Data Models](#44-data-models)
   - 4.5 [XML Generation Engine](#45-xml-generation-engine)
   - 4.6 [Views & UI](#46-views--ui)
   - 4.7 [Security](#47-security)
   - 4.8 [Data & Demo Files](#48-data--demo-files)
   - 4.9 [Tests](#49-tests)
   - 4.10 [Internationalisation](#410-internationalisation)
   - 4.11 [Missing / Remaining Files](#411-missing--remaining-files)
5. [Field Reference](#5-field-reference)
6. [XML Standard Reference](#6-xml-standard-reference)
7. [Constraints & Validation Rules](#7-constraints--validation-rules)
8. [Known Limitations & Future Work](#8-known-limitations--future-work)

---

## 1. Project Overview

| Attribute | Value |
|---|---|
| **Module name** | `l10n_ch_health_invoice` |
| **Odoo version** | 19.0 |
| **Module version** | 19.0.1.0.0 |
| **License** | LGPL-3.0 |
| **Author** | Odoo Community Association (OCA) |
| **Repository** | `OCA/l10n-switzerland` |
| **Category** | Accounting / Localizations |
| **Dependencies** | `account`, `l10n_ch`, `mail` |
| **Python deps** | `lxml` |

### Purpose

This module enables Swiss health therapists (physiotherapists, complementary
medicine practitioners, massage therapists, acupuncturists, etc.) to generate
**legally valid Swiss health invoices** directly from Odoo, including:

- Human-readable PDF invoices matching Swiss insurer expectations
- Machine-readable **GeneralInvoice XML** files (Forum Datenaustausch standard,
  versions 4.5 and 5.0) for electronic submission to health insurers
- Support for both **Tiers Garant** (patient pays, claims reimbursement) and
  **Tiers Payant** (insurer pays directly) billing models
- Tariff support for **Tarif 590** (complementary medicine), **physiotherapy**,
  and legacy **TARMED** (pre-2026)

### What this module does NOT do

- It does not implement **TARDOC** (which replaced TARMED for *physicians* from
  2026; therapists are unaffected and continue using Tarif 590 / physio tariffs)
- It does not transmit invoices directly via MediPort or other intermediaries
  (the module generates the XML; transmission is out of scope)
- It does not manage franchise/co-payment calculations (these depend on
  patient-insurer contracts not held in Odoo)
- It is not a full EMR/EHR system

---

## 2. Swiss Regulatory Context

Understanding this section is essential for correct implementation.

### 2.1 Tariff landscape for therapists (as of 2026)

| Practitioner type | Applicable tariff | Notes |
|---|---|---|
| Physicians / outpatient clinics | **TARDOC** (from 2026) | Replaced TARMED |
| Physiotherapists | Physiotherapy tariff (311) | Unchanged by TARDOC |
| Complementary medicine (massage, TCM, etc.) | **Tarif 590** | Via supplementary insurance |
| Occupational therapists, speech therapists | Specific tariffs | KVG-regulated |
| **Legacy invoices (treatment before 2026)** | **TARMED 1.09** | Still submittable until 31.12.2030 |

### 2.2 Billing models

- **Tiers Garant (TG)**: The therapist invoices the *patient*. The patient pays
  in full and submits the invoice to their insurer for reimbursement. Most common
  for outpatient complementary medicine.
- **Tiers Payant (TP)**: The therapist invoices the *insurer* directly. The
  insurer pays the provider. More common for physiotherapy under KVG basic
  insurance.

### 2.3 Electronic invoice standard

The **Forum Datenaustausch** defines the `generalInvoiceRequest` XML schema:

| Version | Status | Notes |
|---|---|---|
| 4.5 | Legacy, still widely accepted | Accepted during migration period |
| **5.0** | **Current standard (valid from 2025, mandatory from 2026)** | Requires GLN decoupled from ZSR, AHV number, QR payment section, GUID |

Key identifiers:

| Identifier | Description |
|---|---|
| **GLN** | 13-digit Global Location Number. Identifies a practice location or person. Starts with `76` for Swiss entities. Obtained from the Refdata foundation. |
| **ZSR** | Zahlstellenregister number (issued by santésuisse). Format: one uppercase letter + 6 digits (e.g. `A123456`). Contractual identifier for billing with insurers. In XML 5.0, ZSR and GLN are decoupled. |
| **AHV / AVS** | 13-digit Swiss social security number. Mandatory in XML 5.0. Format: `756.XXXX.XXXX.XX`. |
| **UID** | Swiss company identification number. Format: `CHE-123.456.789`. |

### 2.4 Tarif 590 specifics

- Used for complementary medicine via **supplementary insurance** (VVG), not
  basic insurance (KVG)
- Contains 100+ position codes for therapeutic methods
- Published and updated annually by **OdA KT** (Organisation der Arbeitswelt
  Komplementärtherapie)
- Tariff point value is typically **CHF 1.00** (unlike TARMED which has
  canton-specific values)
- Mandatory invoice fields: practice name/address, ZSR, patient name/DOB,
  service date, tariff code, description, duration, amount, therapist signature

---

## 3. Functional Specification

### 3.1 User Roles & Permissions

| Role | Group XML ID | Capabilities |
|---|---|---|
| **Health Invoice User** | `group_ch_health_invoice_user` | Create/edit/confirm own invoices, generate XML, view patients and tariff positions |
| **Health Invoice Manager** | `group_ch_health_invoice_manager` | All user rights + delete invoices, manage providers/insurers/tariff positions, access configuration menu |

- Users only see invoices belonging to their own company (multi-company record rule)
- Tariff positions and insurers are read-only for regular users
- Providers, insurers, and tariff positions can only be created/modified by managers

### 3.2 Core Workflows

#### Creating a patient

1. Go to **Contacts**, open or create a partner
2. Tick **Is Patient**
3. Fill in **Date of Birth** (mandatory for invoices), **AHV Number** (mandatory
   for XML 5.0), **Health Insurer**, and **Policy Number**

#### Setting up a provider

1. Go to **Health Invoicing (CH) → Configuration → Providers**
2. Create a provider with **ZSR Number**, **GLN**, **Specialty**, and optionally
   link a **Related Contact** (res.partner) for address information

#### Creating an invoice

1. Go to **Health Invoicing (CH) → Invoices → Health Invoices**
2. Click **New**
3. Select: Provider, Patient, Insurer (if Tiers Payant), Billing Model, Tariff Type
4. Set Treatment Start (and optionally End), Canton, Diagnosis
5. Add service lines: for each session select the Tariff Position, Date,
   Duration, and Quantity. Amount is computed automatically.
6. Click **Confirm** — the system validates all required fields
7. Click **Generate XML** to produce the XML file
8. Click **Send…** to download or email the invoice

#### Correcting a sent invoice

- Cancel the original invoice (only if not yet sent electronically, or create a
  correction invoice)
- Create a new invoice referencing the original (correction flow — future work)

### 3.3 Invoice Lifecycle

```
[draft] → (Confirm) → [confirmed] → (Cancel) → [cancelled]
                           │                          │
                    (Generate XML)            (Reset to Draft)
                           │                          │
                    [xml: validated]           → [draft]
                           │
                      (Send…)
                           │
                    [xml: sent]
```

States:
- `draft` — editable, not yet validated
- `confirmed` — locked, ready for XML generation and sending
- `cancelled` — voided; can be reset to draft if not yet sent

XML export states (independent field):
- `draft` — XML not yet generated
- `validated` — XML generated and schema-valid
- `sent` — dispatched to patient or insurer
- `error` — generation failed

### 3.4 Tariff Logic

#### Tarif 590 / Physiotherapy

```
Amount = quantity × tariff_point_value
```

Where `tariff_point_value` is in CHF (typically 1.00 for Tarif 590).

#### TARMED (legacy)

```
Amount = (al_points + tl_points) × tariff_point_value × quantity
```

Where:
- `al_points` = Ärztliche Leistung (medical service) tax points
- `tl_points` = Technische Leistung (technical service) tax points
- `tariff_point_value` = canton-specific CHF value per point

#### Amount totals on the invoice

- `amount_total` = sum of all line amounts
- `amount_patient` = total if Tiers Garant; 0 if Tiers Payant
- `amount_insurer` = total if Tiers Payant; 0 if Tiers Garant

> Note: Real-world franchise/co-payment splits depend on the patient's
> insurance contract. This module does not compute them — the split fields
> are provided as manual overrides for future extension.

### 3.5 XML Export

The module generates a `generalInvoiceRequest` XML file that can be:
- Downloaded directly
- Attached to an email to the patient (TG) or insurer (TP)
- (Future) transmitted via a MediPort intermediary API

#### Version selection

| XML Version | When to use |
|---|---|
| 4.5 | For insurers still on the legacy standard or during the migration period |
| 5.0 | Default from 2025/2026; required for all new invoices |

Version 5.0 adds:
- Document `guid` (UUID)
- `routing` block (separate from `document`)
- GLN-based partner roles with typed role attributes
- `ahv_number` on the patient element
- `gln_location` for multi-site practices
- Structured QR payment section
- `gln` and `zsr` are separate attributes (not interchangeable)

### 3.6 PDF Report

The PDF invoice (`report_ch_health_invoice`) renders:
- **Header**: Invoice number, date, billing model badge (TG/TP), tariff type
- **Provider block**: Name, address, ZSR, GLN
- **Patient block**: Name, address, DOB, AHV (if present), policy number
- **Insurer block**: Name and GLN (Tiers Payant only)
- **Treatment table**: Period, canton, diagnosis, case number, referring physician
- **Service lines table**: Date | Code | Description | Duration | Qty | Point Value | Amount
- **Totals**: Total CHF, patient share, insurer share
- **Footer**: XML standard version and export status

The report is registered as a print action bound to `ch.health.invoice` and
appears in the **Print** menu on the invoice form.

### 3.7 Send Workflow

The send wizard (`ch.health.invoice.send.wizard`) offers three channels:

| Channel | Description |
|---|---|
| **Download XML** | Generates (if needed) and streams the XML file to the browser |
| **Email to Patient** | Attaches the XML to an email sent to `patient_id.email` |
| **Email to Insurer** | Attaches the XML to an email sent to `insurer_id.partner_id.email` |

After successful dispatch, `xml_export_state` is set to `sent`.

### 3.8 Data Management

#### Tariff position catalogue

- Loaded from `data/ch_health_tariff_position_data.xml` at installation
- Should include representative Tarif 590 positions and physiotherapy positions
- Annual updates: managers can import new positions via the UI or a future
  import wizard; old positions should be deactivated (set `active = False`) not
  deleted, to preserve invoice history

#### Known insurer GLNs

- A seed list of major Swiss insurers with their GLNs is loaded from
  `data/ch_health_insurer_data.xml`
- Covers: CSS, Helsana, Swica, Sanitas, Sympany, Assura, Visana, KPT, etc.
- GLN values are marked `noupdate="1"` — manual corrections by managers are preserved

---

## 4. Technical Specification

### 4.1 Module Identity & Dependencies

```python
# __manifest__.py
{
    "name": "Switzerland Health Invoice (TARMED / Tarif 590 / XML 5.0)",
    "version": "19.0.1.0.0",
    "category": "Accounting/Localizations",
    "license": "LGPL-3",
    "author": "Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/l10n-switzerland",
    "depends": ["account", "l10n_ch", "mail"],
    "external_dependencies": {"python": ["lxml"]},
}
```

The `l10n_ch` dependency provides:
- Swiss QR-bill base (`l10n_ch_payment_slip`, ESR/QR payment sections)
- CHF currency reference
- Swiss address helpers

### 4.2 OCA Coding Standards

All code must comply with **OCA Guidelines (2018/08/24)**:

- **PEP8** compliance, enforced via `flake8` / `pylint-odoo`
- **One model per file**, named after the model (dots → underscores)
- **Relative imports** for local modules: `from . import ch_health_invoice`
- **Import order**: stdlib → known third-party → odoo → odoo addons → local → unknown third-party
- **Class names**: UpperCamelCase (`ChHealthInvoice`)
- **Model names**: dot.lowercase.singular (`ch.health.invoice`)
- **Field suffixes**: `_id` for Many2one, `_ids` for One2many/Many2many
- **Method naming conventions**:
  - Compute: `_compute_<field>`
  - Inverse: `_inverse_<field>`
  - Onchange: `_onchange_<field>`
  - Constraint: `_check_<constraint>`
  - Action: `action_<name>` (with `self.ensure_one()`)
- **No `cr.commit()`** outside framework
- **No raw SQL** unless ORM cannot achieve the same result
- **XML IDs**: never prefix with current module name in XML files
- **XML view naming**: `<model_name>_view_<type>` (e.g. `ch_health_invoice_view_form`)
- **Action naming**: `<model_name>_action`
- **4-space indentation** in XML
- `<odoo>` root tag; `<odoo noupdate="1">` for seed data
- **Demo record IDs**: suffixed with `_demo`
- **License header** on every Python file:
  ```python
  # Copyright 2026 Odoo Community Association (OCA)
  # License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
  ```

### 4.3 Directory Structure

```
l10n_ch_health_invoice/
├── __init__.py
├── __manifest__.py
├── controllers/                  # (empty — no HTTP routes needed)
│   └── __init__.py
├── data/
│   ├── ch_health_insurer_data.xml          # Seed: major Swiss insurers + GLNs
│   └── ch_health_tariff_position_data.xml  # Seed: Tarif 590 + physio positions
├── demo/
│   └── ch_health_demo.xml                  # Demo provider, patient, invoice
├── i18n/
│   ├── l10n_ch_health_invoice.pot
│   ├── de.po
│   └── fr.po
├── models/
│   ├── __init__.py
│   ├── ch_health_insurer.py
│   ├── ch_health_invoice.py         # ch.health.invoice + ch.health.invoice.line
│   ├── ch_health_invoice_xml.py     # ch.health.invoice.xml.mixin (AbstractModel)
│   ├── ch_health_patient.py         # res.partner extension
│   ├── ch_health_provider.py
│   └── ch_health_tariff_position.py
├── readme/
│   ├── CONTRIBUTORS.rst
│   ├── DESCRIPTION.rst
│   └── USAGE.rst
├── reports/                          # (alias for views/ QWeb reports per OCA)
├── security/
│   ├── ch_health_invoice_security.xml
│   └── ir.model.access.csv
├── static/
│   └── src/
│       └── img/
│           └── module_icon.png
├── tests/
│   ├── __init__.py
│   ├── test_ch_health_invoice.py
│   ├── test_ch_health_provider.py
│   └── test_ch_health_xml.py
├── views/
│   ├── ch_health_insurer_views.xml
│   ├── ch_health_invoice_views.xml
│   ├── ch_health_patient_views.xml
│   ├── ch_health_provider_views.xml
│   ├── ch_health_tariff_position_views.xml
│   ├── menus.xml
│   └── report_ch_health_invoice.xml   # QWeb PDF template + ir.actions.report
└── wizards/
    ├── __init__.py
    ├── ch_health_invoice_send_wizard.py
    └── ch_health_invoice_send_wizard.xml
```

### 4.4 Data Models

---

#### 4.4.1 `ch.health.provider`

File: `models/ch_health_provider.py`

Represents a therapist or practice that acts as the service provider on invoices.

| Field | Type | Required | Notes |
|---|---|---|---|
| `name` | Char | ✓ | Practice or therapist name |
| `partner_id` | Many2one `res.partner` | | For address info on PDF/XML |
| `zsr_number` | Char | | Regex: `^[A-Z]\d{6}$`. SQL unique constraint. |
| `gln` | Char | | Regex: `^\d{13}$`. SQL unique constraint. |
| `gln_location` | Char | | Second GLN for second site (XML 5.0) |
| `uid_number` | Char | | `CHE-xxx.xxx.xxx` format |
| `specialty` | Selection | ✓ | See selection list below |
| `recognition_body` | Selection | | EMR, ASCA, SVNH, KSK, OdA KT, SGPP, Other |
| `recognition_number` | Char | | Membership/registration number |
| `active` | Boolean | | Default True |

**Specialty selection values:**
`physiotherapy`, `complementary`, `occupational`, `speech`, `nutrition`,
`massage`, `acupuncture`, `homeopathy`, `osteopathy`, `other`

**Constraints:**
- `zsr_number` must match `^[A-Z]\d{6}$` (`@api.constrains`)
- `gln` must match `^\d{13}$` (`@api.constrains`)
- `(zsr_number)` UNIQUE SQL constraint
- `(gln)` UNIQUE SQL constraint

**Inherits:** `mail.thread`, `mail.activity.mixin`

**`name_get`:** Returns `"Name [ZSR]"` format.

---

#### 4.4.2 `res.partner` (extended)

File: `models/ch_health_patient.py`

Adds Swiss health patient fields to the standard contact model.

| Field | Type | Notes |
|---|---|---|
| `ch_ahv_number` | Char | Format `756.XXXX.XXXX.XX`. Mandatory for XML 5.0. |
| `ch_date_of_birth` | Date | Mandatory for all invoices. |
| `ch_insurer_id` | Many2one `ch.health.insurer` | Default insurer for this patient. |
| `ch_insurance_policy_number` | Char | Insurance card or policy number. |
| `ch_is_patient` | Boolean | Flag to identify patient partners. Default False. |

**Constraints:**
- `ch_ahv_number`: strips dots, validates `^756\d{10}$`

**Business method:**
- `_get_ch_ahv_normalized()` → returns AHV as plain 13-digit string for XML embedding

---

#### 4.4.3 `ch.health.insurer`

File: `models/ch_health_insurer.py`

| Field | Type | Required | Notes |
|---|---|---|---|
| `name` | Char | ✓ | |
| `gln` | Char | ✓ | 13 digits. SQL unique. |
| `intermediary_gln` | Char | | MediPort or other intermediary GLN |
| `accepted_xml_version` | Selection | ✓ | `4.5` or `5.0`. Default `5.0`. |
| `partner_id` | Many2one `res.partner` | | For email address on send wizard |
| `active` | Boolean | | Default True |
| `note` | Text | | Internal notes |

**Constraints:** Both `gln` and `intermediary_gln` validated as `^\d{13}$`.

---

#### 4.4.4 `ch.health.tariff.position`

File: `models/ch_health_tariff_position.py`

The tariff catalogue. Each record represents one billable service code.

| Field | Type | Required | Notes |
|---|---|---|---|
| `tariff_type` | Selection | ✓ | `590`, `physio`, `tarmed`, `other` |
| `code` | Char | ✓ | Position number from official catalogue |
| `name` | Char | ✓ | German description |
| `name_fr` | Char | | French description |
| `name_it` | Char | | Italian description |
| `default_duration_minutes` | Integer | | Pre-filled on invoice lines |
| `tariff_point_value` | Float (10,4) | | Default 1.0. CHF per point. |
| `al_points` | Float (10,4) | | TARMED medical points |
| `tl_points` | Float (10,4) | | TARMED technical points |
| `valid_from` | Date | | |
| `valid_to` | Date | | Empty = still valid |
| `active` | Boolean | | Default True |
| `display_name` | Char (computed, stored) | | `[code] name` |

**SQL constraint:** `(code, tariff_type)` UNIQUE

**Computed field:** `display_name` depends on `code`, `name`, `tariff_type`

**Business method:** `is_valid_on_date(date)` → bool

---

#### 4.4.5 `ch.health.invoice`

File: `models/ch_health_invoice.py`

The main invoice model. Does **not** extend `account.move` directly —
it is a standalone model with an optional link to `account.move` via
`account_move_id` for bookkeeping integration.

**Private attributes:**
```python
_name = "ch.health.invoice"
_inherit = ["mail.thread", "mail.activity.mixin"]
_order = "invoice_date desc, name desc"
```

| Field | Type | Required | Default | Notes |
|---|---|---|---|---|
| `name` | Char | auto | `/` | Set from sequence `ch.health.invoice` on create |
| `state` | Selection | ✓ | `draft` | `draft`, `confirmed`, `cancelled` |
| `invoice_date` | Date | ✓ | today | |
| `provider_id` | Many2one `ch.health.provider` | ✓ | | |
| `patient_id` | Many2one `res.partner` | ✓ | | Domain: `ch_is_patient = True` |
| `insurer_id` | Many2one `ch.health.insurer` | | | Required if Tiers Payant |
| `referring_physician_name` | Char | | | |
| `referring_physician_gln` | Char | | | Only for XML 5.0 |
| `billing_model` | Selection | ✓ | `tiers_garant` | `tiers_garant`, `tiers_payant` |
| `tariff_type` | Selection | ✓ | `590` | `590`, `physio`, `tarmed`, `other` |
| `treatment_start` | Date | ✓ | | |
| `treatment_end` | Date | | | |
| `case_number` | Char | | | |
| `diagnosis` | Char | | | Concise, not a medical record |
| `therapy_type` | Selection | | `individual` | `individual`, `group` |
| `canton` | Selection | | | 26 Swiss cantons |
| `remark` | Text | | | For insurer |
| `xml_version` | Selection | ✓ | `5.0` | `4.5`, `5.0` |
| `xml_export_state` | Selection | readonly | `draft` | `draft`, `validated`, `sent`, `error` |
| `xml_file` | Binary | readonly | | Stored as attachment |
| `xml_filename` | Char | readonly | | |
| `invoice_line_ids` | One2many `ch.health.invoice.line` | | | |
| `amount_total` | Monetary (computed, stored) | | | Sum of lines |
| `amount_patient` | Monetary (computed, stored) | | | TG: = total; TP: = 0 |
| `amount_insurer` | Monetary (computed, stored) | | | TP: = total; TG: = 0 |
| `currency_id` | Many2one `res.currency` | ✓ | CHF | |
| `account_move_id` | Many2one `account.move` | readonly | | Optional accounting link |

**Sequence:** `ir.sequence` with code `ch.health.invoice`, prefix
`CH-INV/%(year)s/`, padding 5.

**CRUD override:** `create()` uses `@api.model_create_multi`; assigns sequence
on name = `/`.

**Action methods (all `self.ensure_one()`):**

| Method | Guard | Effect |
|---|---|---|
| `action_confirm()` | state == draft | Calls `_validate_required_fields()`, sets state = confirmed |
| `action_cancel()` | state != cancelled | Raises if xml_export_state == sent; sets state = cancelled |
| `action_reset_to_draft()` | state == cancelled | Resets state to draft, xml_export_state to draft |
| `action_generate_xml()` | state == confirmed | Calls `_generate_xml()`, writes base64 to xml_file, sets xml_export_state = validated |
| `action_send_wizard()` | — | Opens send wizard in `target: new` |

**`_validate_required_fields()`** raises `UserError` listing all missing items:
- `provider_id.zsr_number`
- `provider_id.gln`
- `patient_id.ch_date_of_birth`
- `patient_id.ch_ahv_number` (only for xml_version == 5.0)
- `insurer_id` (only for billing_model == tiers_payant)
- at least one `invoice_line_ids`

**`_generate_xml()`** delegates to `ch.health.invoice.xml.mixin`.

---

#### 4.4.6 `ch.health.invoice.line`

Nested model (defined in the same file as `ch.health.invoice`).

```python
_name = "ch.health.invoice.line"
_order = "service_date, sequence"
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `invoice_id` | Many2one `ch.health.invoice` | ✓ | `ondelete='cascade'` |
| `sequence` | Integer | | Default 10. Handle widget. |
| `tariff_position_id` | Many2one `ch.health.tariff.position` | ✓ | |
| `service_date` | Date | ✓ | Default today |
| `duration_minutes` | Integer | | Pre-filled by `_onchange_tariff_position_id` |
| `quantity` | Float (10,2) | | Default 1.0 |
| `tariff_point_value` | Float (10,4) | computed+stored+editable | From position |
| `al_points` | Float (10,4) | computed+stored+editable | From position (TARMED) |
| `tl_points` | Float (10,4) | computed+stored+editable | From position (TARMED) |
| `amount_total` | Monetary (computed, stored) | | See tariff logic |
| `currency_id` | related `invoice_id.currency_id` | | |
| `note` | Char | | |

---

#### 4.4.7 `ch.health.invoice.xml.mixin` (AbstractModel)

File: `models/ch_health_invoice_xml.py`

```python
_name = "ch.health.invoice.xml.mixin"
_description = "Swiss Health Invoice XML Generator"
```

**External dependency:**
```python
try:
    from lxml import etree
except ImportError:
    _logger.debug("Cannot import lxml – XML generation unavailable.")
    etree = None
```

**Public interface:**
- `_build_xml(invoice)` → `bytes` (UTF-8 encoded XML)
  Dispatches to `_build_xml_45()` or `_build_xml_50()` based on `invoice.xml_version`

**Private builders:**
- `_build_xml_45(invoice)` → `bytes`
- `_build_xml_50(invoice)` → `bytes`

**Private helpers:**
- `_get_language_code()` → `str` (2-letter, from user lang)
- `_add_address_45(parent_el, partner, ns)` — company/postal sub-elements
- `_add_address_50(parent_el, partner, ns)` — address attributes
- `_add_patient_name_45(patient_el, partner, ns)` — person sub-element
- `_add_patient_name_50(patient_el, partner, ns)` — attributes
- `_add_service_line_45(services_el, line, ns)` — service element (4.5)
- `_add_service_line_50(services_el, line, ns)` — service element (5.0)
- `_map_tariff_type(tariff_type)` → XML tariff type code string

**Tariff type mapping:**

| Internal | XML code |
|---|---|
| `590` | `590` |
| `physio` | `311` |
| `tarmed` | `001` |
| `other` | `999` |

---

#### 4.4.8 `ch.health.invoice.send.wizard` (TransientModel)

File: `wizards/ch_health_invoice_send_wizard.py`

| Field | Type | Notes |
|---|---|---|
| `invoice_id` | Many2one `ch.health.invoice` | Required, readonly |
| `xml_version` | related | Readonly display |
| `billing_model` | related | Readonly display |
| `send_channel` | Selection | `download`, `email_patient`, `email_insurer` |
| `note` | Text | Optional email body addition |

**`action_send()`:**
1. Guards: `invoice.state == confirmed`
2. Calls `invoice.action_generate_xml()` if `xml_export_state == draft`
3. Dispatches by channel
4. Sets `xml_export_state = sent`
5. Returns URL action (download) or `act_window_close`

---

### 4.5 XML Generation Engine

#### XML 4.5 document structure

```xml
<?xml version="1.0" encoding="UTF-8"?>
<request xmlns="http://www.forum-datenaustausch.ch/invoice"
         modus="production" language="de">
  <payload type="invoice" created="2026-01-15">
    <header>
      <sender ean_party="7601234567890"/>
      <via ean_party="7600000000000"/>        <!-- optional intermediary -->
      <receiver ean_party="7601001234567"/>
    </header>
    <invoice invoice_id="CH-INV/2026/00001"
             invoice_date="2026-01-15"
             payment_period="30">
      <roles>
        <provider ean_party="7601234567890" zsr="A123456">
          <company name="Praxis Muster">
            <postal>
              <street>Musterstrasse 1</street>
              <zip>8001</zip>
              <city>Zürich</city>
            </postal>
          </company>
        </provider>
        <biller ean_party="7601234567890" zsr="A123456"/>
        <insurer ean_party="7601001234567"/>
      </roles>
      <patient birthdate="1980-03-15"
               insurance_card_number="80756123456789012">
        <person fname="Maria" lname="Muster">
          <postal>
            <street>Patientenweg 5</street>
            <zip>8002</zip>
            <city>Zürich</city>
          </postal>
        </person>
      </patient>
      <treatment date_begin="2026-01-10" date_end="2026-01-15"
                 canton="ZH" type="ambulatory"
                 billing_role="self_dispensing" law="KVG">
        <diagnosis code="Neck pain" code_system="free_text"/>
      </treatment>
      <services>
        <service record_id="1" tariff_type="590"
                 code="7301" name="Massage, 30 min"
                 session="2026-01-10" quantity="1.00"
                 external_factor_mt="1.0000"
                 amount="85.00"/>
      </services>
      <balance currency="CHF" amount="85.00" amount_due="85.00"/>
    </invoice>
  </payload>
</request>
```

#### XML 5.0 document structure

```xml
<?xml version="1.0" encoding="UTF-8"?>
<generalInvoiceRequest
    xmlns="http://www.forum-datenaustausch.ch/invoice/generalInvoice/5.0"
    modus="production"
    language="de"
    guid="550e8400-e29b-41d4-a716-446655440000">

  <routing from_gln="7601234567890"
           to_gln="7601001234567"
           via_gln="7600000000000"/>   <!-- optional -->

  <document invoice_id="CH-INV/2026/00001"
            invoice_date="2026-01-15"
            payment_period_days="30"
            currency="CHF"
            billing_model="tiers_garant">

    <partners>
      <partner role="provider"
               gln="7601234567890"
               zsr="A123456"
               gln_location="7601234567891">
        <address name="Praxis Muster"
                 street="Musterstrasse 1"
                 zip="8001"
                 city="Zürich"/>
      </partner>
      <partner role="insurer" gln="7601001234567"/>
      <partner role="prescriber"
               gln="7601000000099"
               name="Dr. Meier"/>          <!-- optional -->
    </partners>

    <patient ahv_number="7561234567890"
             birthdate="1980-03-15"
             insurance_card_number="80756123456789012"
             first_name="Maria"
             last_name="Muster"/>

    <treatment date_begin="2026-01-10"
               canton="ZH"
               law="KVG">
      <diagnosis>Neck pain</diagnosis>
    </treatment>

    <services>
      <service record_id="1"
               tariff_type="590"
               code="7301"
               service_date="2026-01-10"
               quantity="1.00"
               point_value="1.0000"
               duration_minutes="30"
               amount="85.00"/>
    </services>

    <balance amount_total="85.00" amount_due="85.00"/>

    <qr_payment amount="85.00" currency="CHF" iban=""/>

  </document>
</generalInvoiceRequest>
```

### 4.6 Views & UI

#### Menu structure

```
Health Invoicing (CH)                    [root app menu]
├── Invoices
│   └── Health Invoices                  → ch_health_invoice_action
├── Patients                             → ch_health_patient_action
└── Configuration                        [Manager only]
    ├── Providers                        → ch_health_provider_action
    ├── Health Insurers                  → ch_health_insurer_action
    └── Tariff Positions                 → ch_health_tariff_position_action
```

#### Invoice form view layout

```
[Confirm] [Generate XML] [Send…] [Cancel]     ← header buttons
[● XML Status badge]                           ← stat button
─────────────────────────────────────────────
Invoice  CH-INV/2026/00001
─────────────────────────────────────────────
Parties                    Billing
  Provider: ...              Invoice Date: ...
  Patient:  ...              Billing Model: TG / TP
  Insurer:  ...              Tariff Type:  590
  Referring Physician: ...   XML Version:  5.0
  GLN (physician): ...       Currency:     CHF

Treatment
  Start: ...  End: ...  Canton: ZH  Therapy: Individual
  Case No: ...  Diagnosis: ...
  Remarks: ...

[Service Lines tab]                [XML Export tab]
  date | code | desc | dur | qty | pts | amount
  ─────────────────────────────────────────────
                            Total:  CHF XXXX.XX
                       Patient:  CHF XXXX.XX
                       Insurer:  CHF    0.00

[Chatter]
```

#### Key view decisions

- Use `invisible`/`column_invisible` domain (Odoo 19 standard) to hide TARMED-specific columns unless `tariff_type == 'tarmed'`
- `decoration-success="xml_export_state == 'sent'"` on tree view for sent invoices
- Service lines use `editable="bottom"` tree with a `sequence` handle widget
- The `xml_file` field uses `widget="binary"` with `filename="xml_filename"`

### 4.7 Security

#### Groups

```xml
group_ch_health_invoice_user     implies account.group_account_invoice
group_ch_health_invoice_manager  implies group_ch_health_invoice_user
```

#### Access rights (`ir.model.access.csv`)

| Model | User | Manager |
|---|---|---|
| `ch.health.provider` | R | CRUD |
| `ch.health.insurer` | R | CRUD |
| `ch.health.tariff.position` | R | CRUD |
| `ch.health.invoice` | RWC | CRUD |
| `ch.health.invoice.line` | RWC | CRUD |
| `ch.health.invoice.xml.mixin` | R | R |
| `ch.health.invoice.send.wizard` | RWCD | RWCD |

#### Record rules

- `ch_health_invoice_rule_user`: Users may only read/write invoices where
  `provider_id.partner_id.company_id` is in `user.company_ids`. Managers are exempt.

### 4.8 Data & Demo Files

#### `data/ch_health_tariff_position_data.xml`

Seed data marked `noupdate="1"`. Must include representative positions:

**Tarif 590 examples:**

| Code | Name (DE) | Duration (min) | Point value |
|---|---|---|---|
| 7100 | Erstanamnese und -untersuchung | 60 | 1.00 |
| 7101 | Folgekonsultation | 30 | 1.00 |
| 7200 | Manuelle Therapie, pro 5 Min. | 5 | 1.00 |
| 7301 | Klassische Massage, 30 Min. | 30 | 1.00 |
| 7302 | Klassische Massage, 60 Min. | 60 | 1.00 |
| 7401 | Akupunktur, 30 Min. | 30 | 1.00 |
| 7500 | Phytotherapie-Beratung | 30 | 1.00 |

**Physiotherapy examples (tariff 311):**

| Code | Name | Duration (min) | AL points | TL points |
|---|---|---|---|---|
| 7310 | Einzel-Physiotherapie 20 Min. | 20 | 0 | 0 |
| 7311 | Einzel-Physiotherapie 40 Min. | 40 | 0 | 0 |

> Full Tarif 590 data must be obtained from OdA KT's official publication.
> The seed file should include enough records for demo purposes.

#### `data/ch_health_insurer_data.xml`

Major Swiss health insurers with their production GLNs (marked `noupdate="1"`):

| Name | GLN |
|---|---|
| CSS Kranken-Versicherung AG | 7601001301065 |
| Helsana Versicherungen AG | 7601001000674 |
| SWICA Krankenversicherung AG | 7601003002041 |
| Sanitas Krankenversicherung | 7601001301928 |
| Sympany | 7601001303823 |
| Assura | 7601001000889 |
| Visana Versicherungen AG | 7601001301195 |
| KPT | 7601001303830 |

> GLN values must be verified against the official Refdata / santésuisse register
> before production use.

#### `demo/ch_health_demo.xml`

Creates (IDs suffixed `_demo`):
- One demo provider: `ch_health_provider_demo`
- One demo patient (res.partner): `res_partner_demo_patient`
- One demo insurer reference (linked to CSS)
- One confirmed invoice with 2 service lines: `ch_health_invoice_demo`

### 4.9 Tests

File: `tests/test_ch_health_invoice.py`

Follow OCA testing standards:
- Use `TransactionCase`
- Create all test data within the test (do not rely on demo data)
- Use `freeze_time` for date-dependent tests
- Use the lowest permissions possible (`new_test_user`)

**Required test cases:**

```python
class TestChHealthProvider(TransactionCase):
    def test_zsr_validation_valid(self):       # A123456 → OK
    def test_zsr_validation_invalid(self):     # 1234567 → ValidationError
    def test_gln_validation_valid(self):       # 13 digits → OK
    def test_gln_validation_invalid(self):     # 12 digits → ValidationError

class TestChHealthInvoice(TransactionCase):
    def test_invoice_sequence(self):           # name assigned on create
    def test_confirm_missing_zsr(self):        # UserError if ZSR missing
    def test_confirm_missing_dob(self):        # UserError if DOB missing
    def test_confirm_ahv_required_for_50(self):
    def test_amount_computation_590(self):     # qty * point_value
    def test_amount_computation_tarmed(self):  # (al+tl) * pv * qty
    def test_tiers_garant_amounts(self):       # amount_patient == total
    def test_tiers_payant_amounts(self):       # amount_insurer == total
    def test_cancel_confirmed(self):
    def test_cancel_sent_raises(self):

class TestChHealthInvoiceXml(TransactionCase):
    def test_xml_45_generates(self):           # returns bytes, valid UTF-8
    def test_xml_45_contains_zsr(self):
    def test_xml_50_generates(self):
    def test_xml_50_contains_ahv(self):
    def test_xml_50_contains_guid(self):
    def test_xml_lxml_missing(self):           # RuntimeError if lxml absent
```

### 4.10 Internationalisation

- Translation template: `i18n/l10n_ch_health_invoice.pot`
- Initial translations: `de.po` (German), `fr.po` (French)
- All user-facing strings wrapped in `_()` or `_lt()`
- Field `string=` attributes use English; translations go in `.po` files
- **Do not commit `.po` changes in PRs** — Weblate manages translations

### 4.11 Missing / Remaining Files

The following files were designed but not yet generated. An AI model should
produce them according to this spec:

| File | Priority | Notes |
|---|---|---|
| `data/ch_health_tariff_position_data.xml` | High | Seed Tarif 590 + physio positions |
| `data/ch_health_insurer_data.xml` | High | Major CH insurer GLNs |
| `demo/ch_health_demo.xml` | Medium | Demo provider, patient, invoice |
| `tests/__init__.py` | High | Import test modules |
| `tests/test_ch_health_invoice.py` | High | See test cases above |
| `tests/test_ch_health_provider.py` | Medium | Provider validation tests |
| `tests/test_ch_health_xml.py` | High | XML 4.5 and 5.0 output tests |
| `readme/DESCRIPTION.rst` | Medium | Module description for OCA website |
| `readme/USAGE.rst` | Medium | Step-by-step usage guide |
| `readme/CONTRIBUTORS.rst` | Low | Author/contributor credits |
| `i18n/l10n_ch_health_invoice.pot` | Low | Translation template |
| `i18n/de.po` | Medium | German translations |
| `i18n/fr.po` | Medium | French translations |
| `static/src/img/module_icon.png` | Low | 128×128 px PNG icon |
| `controllers/__init__.py` | Low | Empty, required by OCA structure |
| `hooks.py` (optional) | Low | Only needed if post_init cleanup required |

---

## 5. Field Reference

### Invoice mandatory fields for valid XML

| Field path | XML 4.5 | XML 5.0 |
|---|---|---|
| `provider_id.gln` | ✓ | ✓ |
| `provider_id.zsr_number` | ✓ | ✓ |
| `provider_id.partner_id` (for address) | recommended | recommended |
| `patient_id.ch_date_of_birth` | ✓ | ✓ |
| `patient_id.ch_ahv_number` | — | ✓ |
| `patient_id.name` | ✓ | ✓ |
| `insurer_id.gln` | if TP | if TP |
| `treatment_start` | ✓ | ✓ |
| `invoice_line_ids` (at least one) | ✓ | ✓ |

### Canton codes

`AG, AI, AR, BE, BL, BS, FR, GE, GL, GR, JU, LU, NE, NW, OW, SG, SH, SO, SZ, TG, TI, UR, VD, VS, ZG, ZH`

---

## 6. XML Standard Reference

| Resource | URL |
|---|---|
| Forum Datenaustausch (official spec) | https://www.forum-datenaustausch.ch |
| generalInvoice 5.0 public consultation PDF | https://www.forum-datenaustausch.ch/fileadmin/user_upload/News/Oeffentliche_Konsultation_generalInvoice_5.0.pdf |
| Sumex XML generator library | https://www.sumex1.net/en/xmlmanagers/generalinvoicerequest/ |
| OdA KT (Tarif 590 publisher) | https://www.oda-kt.ch |
| Refdata (GLN registry) | https://www.refdata.ch |
| santésuisse ZSR registry | https://www.santesuisse.ch |
| SWICA electronic invoicing guide | https://www.swica.ch/en/about-swica/partners/service-providers/data-exchange |

---

## 7. Constraints & Validation Rules

### Field-level constraints (`@api.constrains`)

| Model | Field | Rule |
|---|---|---|
| `ch.health.provider` | `zsr_number` | Regex `^[A-Z]\d{6}$` |
| `ch.health.provider` | `gln` | Regex `^\d{13}$` |
| `ch.health.insurer` | `gln` | Regex `^\d{13}$` |
| `ch.health.insurer` | `intermediary_gln` | Regex `^\d{13}$` if set |
| `res.partner` | `ch_ahv_number` | Strips dots, validates `^756\d{10}$` |
| `ch.health.tariff.position` | `valid_from`, `valid_to` | `valid_from <= valid_to` if both set |
| `ch.health.invoice` | `treatment_start`, `treatment_end` | start <= end if both set |
| `ch.health.invoice` | `invoice_line_ids` | Each line's `service_date >= treatment_start` |

### SQL UNIQUE constraints

| Model | Columns |
|---|---|
| `ch.health.provider` | `(zsr_number)` |
| `ch.health.provider` | `(gln)` |
| `ch.health.insurer` | `(gln)` |
| `ch.health.tariff.position` | `(code, tariff_type)` |
| `ch.health.invoice` | `(name)` |

### Business-level validation (`action_confirm → _validate_required_fields`)

Raises `UserError` listing **all** missing items (not just the first) if:
- Provider ZSR missing
- Provider GLN missing
- Patient date of birth missing
- Patient AHV missing AND xml_version == 5.0
- Insurer missing AND billing_model == tiers_payant
- No invoice lines

---

## 8. Known Limitations & Future Work

| Item | Description |
|---|---|
| **Franchise / co-payment** | The module does not split patient/insurer amounts based on the patient's deductible. `amount_patient` and `amount_insurer` are derived solely from billing model. Extend for real-world use. |
| **MediPort / intermediary API** | The module generates XML; actual transmission via HTTPS to an intermediary requires a separate connector (e.g. `l10n_ch_health_invoice_mediport`). |
| **Correction invoices** | No built-in storno/correction flow. A cancellation invoice type (negative amounts, reference to original) should be added. |
| **KVG vs VVG split** | Tarif 590 is primarily VVG (supplementary). Mixed KVG/VVG treatments on one invoice are not supported. |
| **Group therapy** | The `therapy_type = group` field is stored but group-size billing logic is not implemented. |
| **XML schema validation** | The module builds XML structurally but does not validate against the official XSD. Add XSD validation using `lxml.etree.XMLSchema` in a future PR. |
| **TARDOC** | Deliberately excluded. TARDOC is for physicians, not therapists. If needed, create a separate `l10n_ch_tardoc_invoice` module. |
| **Accounting integration** | `account_move_id` is provided as a link field but the workflow to auto-create an `account.move` from a health invoice is not implemented. |
| **Tariff annual update wizard** | Currently tariff positions must be updated manually via CSV/XML import. A dedicated import wizard pulling from OdA KT would be valuable. |
| **QR-bill on PDF** | The PDF report includes a placeholder for the Swiss QR-bill payment section. Full integration with `l10n_ch`'s QR-bill rendering requires passing the invoice amount and IBAN. |
| **Patient gender** | Required in XML 4.5 (`gender` attribute on `<patient>`). Currently hardcoded to `unknown`. Add `gender` field to `res.partner` or use Odoo 17's native field if available. |
