# ReturnRadar Architecture

ReturnRadar is a lightweight, single-user local web platform running on Windows without GPU dependencies.

```
[ React + TypeScript + Vite (:5173) ]
               |  (/api Vite proxy)
               v
[ FastAPI Backend (:8000) ]
   |-- Param2EmbeddingClient ---> [ BharatGen Param 2 Embedding API (HTTPS) ]
   |-- EmbeddingRepository   ---> [ NumPy Cosine Similarity + SQLite Vectors ]
   |-- Retrieval Services:
   |     - ProductRetrievalService
   |     - IssueMatchingService
   |     - PolicyRetrievalService (general / condition / alternative)
   |     - ExceptionRetrievalService (explicit clause links + semantic channel)
   |-- Deterministic Engines:
   |     - DeadlineService (Asia/Kolkata, delivery/purchase basis, leap years)
   |     - EligibilityRuleEngine (9 explicit states, zero guessing)
   |     - PolicyComparisonService (conflict detection & seller compare)
   |     - InvoiceParserService (pypdf text extraction + regex, no OCR AI)
   v
[ SQLite Database (returnradar.db via SQLAlchemy) ]
```

## Core Design Principles
1. **Strict Single-Model Compliance:** Only BharatGen Param 2 Embedding is used for semantic vector representations. No LLMs, no neural rerankers, and no OCR/ASR/translation models are invoked.
2. **Exception-Aware Multi-Channel Retrieval:** General clauses, product conditions, mandatory exceptions, and alternative warranty routes are retrieved through dedicated channels with structural parent/child linkage so top-k cutoffs never drop critical exclusions.
3. **Deterministic Legal & Date Math:** Deadlines, leap-year calendar month arithmetic, missing policy durations, and confirmed condition checks are executed deterministically in Python.
