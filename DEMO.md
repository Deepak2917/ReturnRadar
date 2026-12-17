# ReturnRadar — Judge Demonstration Guide

Reference Demo Date: **16 December 2026** (`Asia/Kolkata`).

## 1. Start the Application
Run `.\start.ps1` from the `ReturnRadar` root directory, then open `http://127.0.0.1:5173`.

## 2. Primary Walkthrough (EchoBuds S — Preference vs Functional Defect)
1. Open **Dashboard** (`/`): observe 32 seeded purchases, category value distribution, and approaching deadlines (`EchoBuds S` replacement closing `2026-12-18`, `VoltMax 65W GaN Charger` closing today `2026-12-16`, `VayuPure HEPA Air Purifier` warranty expiring `2026-12-28`).
2. Switch language in the top-right selector between **English**, **తెలుగు (Telugu)**, and **हिन्दी (Hindi)** to see full UI template localization.
3. Open **Ask ReturnRadar** (`/ask`):
   - **Customer B (Telugu Functional Defect):** Enter `నా హెడ్‌ఫోన్స్‌లో ఒక వైపు సౌండ్ రావడం లేదు`.
     - Observe `EchoBuds S` matched, issue classified as `functional_defect`, replacement window (`2026-12-18`, 2 days left), and policy conflict alert (`10-day` listing vs `7-day` seller policy with `7-day` precautionary reminder).
     - Confirm `No` for accidental/physical damage -> status becomes `Potentially Applicable` for replacement.
   - **Customer A (Opened Preference Exclusion):** Enter `I opened my earbuds but I do not like the sound quality.`
     - Confirm `Yes` to `Is the product packaging opened?` -> rule engine triggers mandatory exception `BC-EL-EXC-01` and sets status to `Excluded by Confirmed Condition`.
4. Open **Compare** (`/compare`): search `EchoBuds S` to compare BazaarCart (₹3,499, 7d replacement, 12m warranty), DeccanElectro (₹3,699, 10d replacement), KaveriTech Direct (₹3,599, 14d replacement, 18m warranty), and MetroLocal Retail (₹3,350, missing return/replacement data flagged).
5. Open **Policy Explorer** (`/policies`): view the detected policy conflict cards (`CONF-*`) showing original Source A vs Source B side by side.
6. Open **Add Purchase** (`/add`): upload a digital `.pdf` or paste a receipt text (`Seller: BazaarCart ... Grand Total: INR 3499`), verify editable preview, and save to SQLite.
7. Open **Reminders** (`/reminders`): create a reminder and click **Export .ICS** to download a standard calendar event.
8. Open **Evaluation** (`/evaluation`): inspect measured benchmark metrics and run test evaluation.
