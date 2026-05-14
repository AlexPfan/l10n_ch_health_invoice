Setup
-----

1. **Create a Provider**: Go to *Health Invoicing (CH) → Configuration →
   Providers*. Enter the practice name, ZSR number, GLN, and specialty.
   Optionally link a Related Contact (``res.partner``) for address information
   on PDF and XML output.

2. **Mark Patients**: Open a contact in *Contacts*, tick **Is Patient**, and
   fill in Date of Birth (mandatory), AHV Number (mandatory for XML 5.0),
   Health Insurer, and Policy Number.

3. **Configure Insurers** (optional): Go to *Health Invoicing (CH) →
   Configuration → Health Insurers* to verify or add insurer GLNs. A seed
   list of major Swiss insurers is pre-loaded on installation.

Creating an Invoice
-------------------

1. Go to *Health Invoicing (CH) → Invoices → Health Invoices* and click **New**.
2. Select **Provider**, **Patient**, **Billing Model** (Tiers Garant or Tiers
   Payant), and **Tariff Type**.
3. Set **Treatment Start** date and optionally Treatment End, Canton, and
   Diagnosis.
4. Add **Service Lines**: for each session select the Tariff Position (the
   duration and point value are pre-filled), and enter the Quantity.
5. Click **Confirm** — the system validates all required fields and locks the
   invoice.
6. Click **Generate XML** to produce the GeneralInvoice XML file.
7. Click **Send…** to download the XML or email it to the patient or insurer.

Tariff Positions
----------------

The pre-loaded catalogue covers representative Tarif 590 and physiotherapy
positions. Managers can add or deactivate positions via *Configuration →
Tariff Positions*. Deactivate outdated positions (do not delete them) to
preserve invoice history.

XML Version
-----------

XML 5.0 is the default and required for all new invoices from 2026. XML 4.5
remains available for insurers still on the legacy standard. The version can
be selected per invoice.
