# ReturnRadar

**Know your options. Protect every purchase.**

*Multilingual Consumer Purchase Protection and Policy Intelligence Platform*  
Built for **BharatGen Embeddathon 2026** (Techfest 2026–27, IIT Bombay).

**Live Streamlit Demo:** [https://returnradar-p4rnhshzi8rtzawenutfv5.streamlit.app/](https://returnradar-p4rnhshzi8rtzawenutfv5.streamlit.app/)  
**Evaluation Report (Queries, Outputs & Keyword Baseline Comparison):** [EVALUATION.md](EVALUATION.md)

---

## 1. Problem Statement

Indian consumers buy products across online marketplaces, omnichannel electronics retailers, fashion stores, local neighbourhood shops, and direct manufacturer websites. Their invoices, return windows, replacement deadlines, and warranty terms are fragmented across documents and written largely in dense legal English.

When a product fails or arrives wrong, consumers struggle to:
- Remember whether return, replacement, or warranty deadlines are still open.
- Express issues in regional Indian languages (such as Telugu or Hindi) and locate relevant English policy clauses.
- Spot hidden exclusions (for example, opened in-ear audio items cannot be returned for preference, even when a general 14-day return clause exists).
- Detect contradictions between a product listing page and a seller's general policy.

---

## 2. Solution Overview

**ReturnRadar** is a local-first, responsive consumer protection platform powered **exclusively** by **BharatGen Param 2 Embedding** alongside deterministic deadline and policy rule engines.

- Consumers manage purchases, upload digital PDFs or paste text receipts (extracted deterministically via `pypdf` and regex without any OCR AI), and track return, replacement, and warranty deadlines in `Asia/Kolkata` timezone.
- On **Ask ReturnRadar**, users describe problems naturally in English, Telugu, Hindi, or code-mixed phrasing.
- **Param 2 Embedding** bridges languages to retrieve matching purchases, issue categories, general permissions, conditions, exceptions, and alternative warranty routes.
- A **deterministic policy rule engine** evaluates confirmed user conditions, computes exact calendar deadlines, flags policy conflicts, and displays verbatim source-backed policy evidence—without ever hallucinating eligibility or guessing unconfirmed facts.

---

## 3. Real-World Use Cases

1. **One-Side Earbud Audio Failure (Telugu Query → English Policy):** A consumer asks *"నా హెడ్‌ఫోన్స్‌లో ఒక వైపు సౌండ్ రావడం లేదు"* and immediately learns that `EchoBuds S` (delivered 11 Dec 2026) is within its 7-day replacement window (closes 18 Dec 2026), sees the 10-day vs 7-day listing/seller policy conflict, and gets the exact replacement checklist.
2. **Opened Earbuds Sound Dislike (Exception-Aware Retrieval):** A consumer asks *"I opened my earbuds but I do not like the sound quality."* ReturnRadar distinguishes preference dissatisfaction from functional defects, retrieves mandatory hygiene exclusion `BC-EL-EXC-01`, and avoids misleading return advice.
3. **Expired Seller Replacement with Active Warranty:** A washing machine fails 3 months after delivery. ReturnRadar shows the 10-day seller replacement window is expired while the 24-month manufacturer warranty remains active.
4. **Compare Before Buying:** Side-by-side protection comparison for `EchoBuds S` across `BazaarCart`, `DeccanElectro`, `KaveriTech Direct`, and `MetroLocal Retail` (transparently flagging missing local-store terms).
5. **Policy Conflict Detection:** Compares equivalent seller clauses (same seller, category, scope, remedy, and unit) to flag discrepancies such as `10-day` product listing replacement vs `7-day` seller electronics policy without falsely flagging `12-month` warranty vs `7-day` replacement.

---

## 4. Main Innovations

1. **Exception-Aware Multi-Channel Retrieval:** Separate retrieval channels for *General Policy Permissions*, *Product-Specific Conditions*, *Mandatory Exclusions*, and *Alternative Support/Warranty* backed by explicit parent/child clause linkage (`related_clause_codes` / `parent_clause_code`) so top-k cutoffs never drop critical exclusions.
2. **Deterministic Eligibility & Date Engine:** Zero reliance on generative AI for legal rules or dates; supports 9 explicit states (`Window open`, `Closing today`, `Expired`, `Unavailable`, `Potentially applicable`, `Excluded by confirmed condition`, `Missing information`, `Conflicting information`, `Requires review`), leap-year month arithmetic, delivery vs purchase counting, and non-zero handling of missing policy durations.
3. **Equivalent-Scope Policy Conflict Detector:** Flags real policy inconsistencies and recommends the earlier precautionary deadline without claiming legal precedence.

---

## 5. Architecture

```text
React + TypeScript + Vite (:5173)
         │  (/api Vite proxy)
         ▼
FastAPI Backend (:8000)
  ├── Param2EmbeddingClient ──► BharatGen Param 2 Embedding API (HTTPS)
  ├── EmbeddingRepository   ──► NumPy Cosine Similarity + SQLite Vectors
  ├── Retrieval Services    ──► Product / Issue / Policy / Exception Channels
  ├── Deterministic Engines ──► DeadlineService / EligibilityRuleEngine
  ├── Comparison & Invoices ──► PolicyComparisonService / InvoiceParserService
  └── SQLite (returnradar.db via SQLAlchemy)
```

See [docs/architecture.md](docs/architecture.md) for details.

---

## 6. Model Usage Documentation (BharatGen Param 2 Embedding)

The **only** AI model permitted or integrated in ReturnRadar is **BharatGen Param 2 Embedding**. No LLMs, neural rerankers, sentence-transformers, OCR AI, speech-to-text, or translation models are used anywhere in the application.

| Operation | Method | Data Sent | Batching & Caching |
|---|---|---|---|
| Connection Smoke Test | `Param2EmbeddingClient.embed_documents` | 3 synthetic test sentences (EN, TE, HI) | Single batch; not stored |
| Product Indexing | `EmbeddingRepository.sync_product_embeddings` | Sanitized product title, brand, category, model, seller, description (no private invoice fields) | Batched; cached in `product_embeddings` by `content_hash` + `model_id` |
| Policy Clause Indexing | `EmbeddingRepository.sync_policy_embeddings` | Clause headings, scope, seller, and original clause text | Batched; cached in `policy_embeddings` by `content_hash` + `model_id` |
| Issue Exemplar Indexing | `EmbeddingRepository.sync_issue_exemplars` | Curated EN/TE/HI/mixed issue exemplars | Batched; cached in `issue_exemplars` by `content_hash` |
| Live Consumer Queries | `Param2EmbeddingClient.embed_query` | PII-redacted user query (`redact_pii` strips emails, phones, card numbers, PINs, invoice IDs) | Single query embedding (`input_type="query"`) |
| Cross-Lingual Policy Explorer Search (`POST /api/policies/search`) | `Param2EmbeddingClient.embed_query` | PII-redacted query across English, Hindi, and Telugu policy clauses | Single query embedding |
| End-to-End Evaluation Benchmark (`scripts/evaluate.py`) | `EvaluationService` | Labelled synthetic test queries (PII-free) | Query calls with shared cache across ablation modes |
| 5-Direction Cross-Lingual Benchmark (`scripts/evaluate_cross_lingual.py`) | `EvaluationService.run_cross_lingual_benchmark` | 40 synthetic cross-lingual policy queries (PII-free) | Batched via `embed_documents` |

See [docs/model_usage.md](docs/model_usage.md) for complete details.

---

## 7. Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, Lucide React, Recharts
- **Backend:** Python 3.13 (3.11+ compatible), FastAPI, Pydantic, SQLAlchemy, SQLite, NumPy, HTTPX, python-dotenv, pypdf, python-dateutil, tzdata
- **Testing:** Pytest, FastAPI TestClient, Playwright, TypeScript (`tsc --noEmit`), Vite production build

---

## 8. Folder Structure

```text
ReturnRadar/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── routes/
│   │   ├── services/
│   │   ├── repositories/
│   │   └── utils/
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── services/
│       ├── hooks/
│       ├── layouts/
│       ├── types/
│       └── locales/
├── data/
│   ├── synthetic/
│   ├── policies/
│   └── evaluation/
├── scripts/
│   ├── seed_database.py
│   ├── generate_embeddings.py
│   ├── evaluate.py
│   └── test_connection.py
├── docs/
├── .env.example
├── .gitignore
├── setup.ps1
├── start.ps1
├── DEMO.md
├── EVALUATION.md
└── PROGRESS.md
```

---

## 9. Installation & Execution (Windows)

### Automated Setup
```powershell
.\setup.ps1
.\start.ps1
```

### Manual Setup Commands
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd frontend
npm install
cd ..
.\.venv\Scripts\python.exe scripts\seed_database.py
```

### Environment Configuration
Copy `.env.example` to `.env` in the project root and populate server-side credentials:
```env
PARAM_API_KEY=<your_private_key>
PARAM_API_URL=<official_param2_https_endpoint>
PARAM_MODEL_ID=<official_param2_model_id>
APP_TIMEZONE=Asia/Kolkata
APP_ENV=development
```
Place the official BharatGen API specification in `PARAM_API_SPEC.md`. Never commit `.env` or expose keys to the frontend.

### Running Manually
- **Live Hosted Streamlit App:** [https://returnradar-p4rnhshzi8rtzawenutfv5.streamlit.app/](https://returnradar-p4rnhshzi8rtzawenutfv5.streamlit.app/) (`streamlit_app.py`)
- **Backend:** `.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000`
- **Frontend:** `cd frontend; npm run dev`
- **Application URL:** `http://127.0.0.1:5173`
- **Backend URL:** `http://127.0.0.1:8000`
- **Swagger API Docs:** `http://127.0.0.1:8000/docs`

---

## 10. Dataset & Evaluation Methodology

- **Synthetic Dataset:** 32 seeded purchases across 6 categories (`Electronics`, `Clothing`, `Footwear`, `Home appliances`, `Furniture`, `Accessories`), 6 fictional sellers (`BazaarCart`, `DeccanElectro`, `VastraMart`, `NarmadaHome`, `KaveriTech Direct`, `MetroLocal Retail`), 191 policy clauses across 13 policy documents (167 English, 12 Hindi, 12 Telugu across multiple versions), and 31 multilingual issue exemplars.
- **Evaluation Benchmark (`data/evaluation/queries.json`):** 96 labelled queries (30 `dev`, 66 `test`) spanning English, Telugu, Hindi, code-mixed queries, paraphrases, similar products, exceptions, and unrelated queries.
- **Measured Results (`test` split, 66 queries):**
  - `keyword_baseline`: Product Top-1 = **46.43%** (EN 92.0%, TE 0.0%, HI 0.0%, Mixed 60.0%), Policy Recall@3 = **27.08%**, MRR = **0.3095**, Exception Recall = **32.20%**, No-Match Accuracy = **100.0%**, Deadline Accuracy = **96.15%**, Avg Latency = **9.31 ms**.
  - `param2_semantic`: Product Top-1 = **85.71%** (EN 96.0%, TE 66.67%, HI 85.71%, Mixed 80.0%), Policy Recall@3 = **38.10%**, MRR = **0.4196**, Exception Recall = **64.41%**, No-Match Accuracy = **90.0%**, Deadline Accuracy = **96.30%**, Avg Latency = **1813.19 ms**.
  - `param2_exception_aware`: Product Top-1 = **85.71%**, Policy Recall@3 = **38.10%**, MRR = **0.4196**, Exception Recall = **81.36%** (+16.95 percentage points over plain semantic retrieval), No-Match Accuracy = **90.0%**, Deadline Accuracy = **96.30%**, Avg Latency = **1804.92 ms**.
- **5-Direction Cross-Lingual Policy Retrieval (`data/evaluation/cross_lingual_policies.json`, 40 queries):**
  - `keyword_baseline` (Overall): Recall@1 = **30.00%**, Recall@3 = **28.33%**, Recall@5 = **28.33%**, Precision@1 = **30.00%**, Precision@3 = **11.67%**, MRR = **0.3000**.
  - `param2_cross_lingual` (Overall): Recall@1 = **95.00%**, Recall@3 = **81.67%**, Recall@5 = **88.33%**, Precision@1 = **95.00%**, Precision@3 = **40.83%**, MRR = **0.9750**.
  - Per direction (`param2_cross_lingual`): `hi_to_en` (R@1=87.5%, MRR=0.9375), `te_to_en` (R@1=87.5%, MRR=0.9375), `en_to_hi` (R@1=100.0%, MRR=1.000), `hi_to_te` (R@1=100.0%, MRR=1.000), `te_to_hi` (R@1=100.0%, MRR=1.000).

See [EVALUATION.md](EVALUATION.md) for full details.

---

## 11. Limitations & Future Improvements

- **Limitations:**
  - Live cross-lingual semantic retrieval requires active BharatGen Param 2 API credentials and official `PARAM_API_SPEC.md` protocol details; before API setup or after the 17 Dec 2026 6 PM IST competition cutoff, semantic search gracefully reports unavailability while deterministic CRUD, deadlines, conflict checks, and warranty tracking remain functional.
  - Scanned image-only PDFs cannot be parsed without OCR and fall back cleanly to editable manual entry.
  - UI localization currently covers English, Telugu, and Hindi.
- **Future Improvements:**
  - Add more regional Indian UI languages (Tamil, Kannada, Marathi, Bengali).
  - Support batch multi-invoice ZIP imports and browser push notifications via service workers.

---

## 12. Open-Source Acknowledgements

Built with FastAPI, SQLAlchemy, Pydantic, NumPy, HTTPX, pypdf, React, TypeScript, Vite, Tailwind CSS, Lucide Icons, and Recharts.
