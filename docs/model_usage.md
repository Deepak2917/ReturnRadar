# Model Usage Documentation — BharatGen Param 2 Embedding

ReturnRadar uses **exclusively** the BharatGen Param 2 Embedding model via `backend/app/services/param2_client.py`.

## Permitted Model Call Inventory

| Call Site | Purpose | Data Transmitted | Batching & Caching Behavior |
|---|---|---|---|
| `scripts/test_connection.py` (`Param2EmbeddingClient.embed_documents`) | Live API health check & dynamic vector dimension detection | 3 short synthetic sentences (EN, TE, HI) | Single batch of 3 texts; not persisted |
| `scripts/generate_embeddings.py` (`EmbeddingRepository.sync_product_embeddings`) | Index purchase product catalog descriptions | Concise product name, brand, category, model, seller, description (no invoice PII) | Batched (`max_batch_size`); cached in `product_embeddings` keyed by `content_hash` + `model_id` |
| `scripts/generate_embeddings.py` (`EmbeddingRepository.sync_policy_embeddings`) | Index policy clauses across general, condition, exception, and alternative channels | Clause metadata + original clause text | Batched; cached in `policy_embeddings` keyed by `content_hash` + `model_id` |
| `scripts/generate_embeddings.py` (`EmbeddingRepository.sync_issue_exemplars`) | Index curated EN/TE/HI/mixed issue exemplars | Short canonical issue descriptions | Batched; cached in `issue_exemplars` keyed by `content_hash` |
| `POST /api/search` (`Param2EmbeddingClient.embed_query`) | Embed user's live problem description | PII-redacted user query (`redact_pii` strips emails, phones, card numbers, PINs, invoice IDs) | Single query call (`input_type="query"`) |
| `POST /api/policies/search` (`Param2EmbeddingClient.embed_query`) | Direct cross-lingual policy clause search across EN, HI, and TE documents | PII-redacted policy search query | Single query call |
| `scripts/evaluate.py` (`EvaluationService`) | Benchmark `param2_semantic` and `param2_exception_aware` on test queries | Labelled synthetic test queries (PII-free) | Sequential query calls with shared query vector cache |
| `scripts/evaluate_cross_lingual.py` (`EvaluationService.run_cross_lingual_benchmark`) | Benchmark 5 cross-lingual policy retrieval directions (`hi_to_en`, `te_to_en`, `en_to_hi`, `hi_to_te`, `te_to_hi`) | 40 synthetic cross-lingual policy queries (PII-free) | Batched via `embed_documents` (3 batches) |

## Prohibited Models
No LLMs, neural rerankers, sentence-transformers, OCR AI models, speech recognition models, or external translation models are installed or invoked anywhere in ReturnRadar.
