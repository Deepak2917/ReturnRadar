# ReturnRadar API Documentation

Interactive Swagger documentation is available at `http://127.0.0.1:8000/docs` when the backend is running.

## Endpoints
- `GET /api/health` — Backend, database, and Param 2 readiness status (never exposes secrets).
- `GET /api/preferences` / `PUT /api/preferences` — Persistent language (`en`, `te`, `hi`), demo visibility, and reference date toggle.
- `GET /api/dashboard` — Aggregated database metrics, approaching deadlines, and category value distribution.
- `GET /api/purchases`, `POST /api/purchases`, `GET /api/purchases/{id}`, `PUT /api/purchases/{id}`, `DELETE /api/purchases/{id}` — Full CRUD for user and demo purchases.
- `POST /api/invoices/preview` — Extracts seller, product, price, date, invoice #, and order # from digital `.pdf`/`.txt` files or pasted receipts using `pypdf` and regex.
- `POST /api/search` — Multilingual problem search (`param2_exception_aware`, `param2_semantic`, `keyword_baseline`).
- `POST /api/assess` — Re-evaluates deterministic eligibility after user confirms missing factual conditions.
- `GET /api/policies`, `GET /api/policies/{id}`, `POST /api/policies` — Policy document and clause management.
- `POST /api/policies/compare` — Cross-seller protection comparison for a product.
- `POST /api/policies/conflicts` — Detects conflicting durations or counting bases across equivalent clauses.
- `GET /api/warranties` — Warranty vault with `active`, `expiring`, and `expired` filters.
- `GET /api/reminders`, `POST /api/reminders`, `PATCH /api/reminders/{id}`, `DELETE /api/reminders/{id}`, `GET /api/reminders/{id}/ics` — Reminder CRUD and RFC 5545 `.ics` export.
- `GET /api/evaluation/results`, `POST /api/evaluation/run` — Benchmark metrics and on-demand evaluation execution.
- `POST /api/demo/reset` — Restores synthetic demo data while preserving all user-created purchases (`is_demo = false`).
- `POST /api/embeddings/sync` — Indexes changed products, clauses, and issue exemplars using Param 2.
