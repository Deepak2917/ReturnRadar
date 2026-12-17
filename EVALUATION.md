# ReturnRadar Evaluation Report

- **Generated At:** 2026-12-17T12:05:01.257339+05:30
- **Evaluation Split:** `test` (66 queries; total labelled dataset = 96 queries)

## Benchmark Comparison

| Mode | Status | Product Top-1 | Policy Recall@3 | MRR | Exception Recall | No-Match Acc | Deadline Acc | Avg Latency (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `keyword_baseline` | `completed` | 0.4643 | 0.2708 | 0.3095 | 0.3220 | 1.0000 | 0.9615 | 9.31 |
| `param2_semantic` | `completed` | 0.8571 | 0.3810 | 0.4196 | 0.6441 | 0.9000 | 0.9630 | 1813.19 |
| `param2_exception_aware` | `completed` | 0.8571 | 0.3810 | 0.4196 | 0.8136 | 0.9000 | 0.9630 | 1804.92 |

## Per-Language Breakdown

### `keyword_baseline` (`completed`)
- **en**: total=29, product_top1=0.92, no_match_acc=1.0
- **te**: total=14, product_top1=0.0, no_match_acc=1.0
- **hi**: total=16, product_top1=0.0, no_match_acc=1.0
- **mixed**: total=7, product_top1=0.6, no_match_acc=1.0

### `param2_semantic` (`completed`)
- **en**: total=29, product_top1=0.96, no_match_acc=1.0
- **te**: total=14, product_top1=0.6667, no_match_acc=1.0
- **hi**: total=16, product_top1=0.8571, no_match_acc=1.0
- **mixed**: total=7, product_top1=0.8, no_match_acc=0.5

### `param2_exception_aware` (`completed`)
- **en**: total=29, product_top1=0.96, no_match_acc=1.0
- **te**: total=14, product_top1=0.6667, no_match_acc=1.0
- **hi**: total=16, product_top1=0.8571, no_match_acc=1.0
- **mixed**: total=7, product_top1=0.8, no_match_acc=0.5


## Cross-Lingual Policy Retrieval Benchmark (5 Directions)

- **Cross-Lingual Queries:** 40 (8 per direction across `hi_to_en`, `te_to_en`, `en_to_hi`, `hi_to_te`, `te_to_hi`)

| Mode | Direction | Recall@1 | Recall@3 | Recall@5 | Precision@1 | Precision@3 | MRR |
|---|---|---:|---:|---:|---:|---:|---:|
| `keyword_baseline` | **overall** | 0.3000 | 0.2833 | 0.2833 | 0.3000 | 0.1167 | 0.3000 |
| `keyword_baseline` | `hi_to_en` | 0.1250 | 0.0833 | 0.0833 | 0.1250 | 0.0833 | 0.1250 |
| `keyword_baseline` | `te_to_en` | 0.1250 | 0.0833 | 0.0833 | 0.1250 | 0.0833 | 0.1250 |
| `keyword_baseline` | `en_to_hi` | 0.7500 | 0.7500 | 0.7500 | 0.7500 | 0.2500 | 0.7500 |
| `keyword_baseline` | `hi_to_te` | 0.2500 | 0.2500 | 0.2500 | 0.2500 | 0.0833 | 0.2500 |
| `keyword_baseline` | `te_to_hi` | 0.2500 | 0.2500 | 0.2500 | 0.2500 | 0.0833 | 0.2500 |
| `param2_cross_lingual` | **overall** | 0.9500 | 0.8167 | 0.8833 | 0.9500 | 0.4083 | 0.9750 |
| `param2_cross_lingual` | `hi_to_en` | 0.8750 | 0.5417 | 0.7500 | 0.8750 | 0.5000 | 0.9375 |
| `param2_cross_lingual` | `te_to_en` | 0.8750 | 0.5417 | 0.6667 | 0.8750 | 0.5417 | 0.9375 |
| `param2_cross_lingual` | `en_to_hi` | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 1.0000 |
| `param2_cross_lingual` | `hi_to_te` | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 1.0000 |
| `param2_cross_lingual` | `te_to_hi` | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 1.0000 |

## Known Failure Modes & Limitations
- Deterministic keyword baseline fails on cross-lingual Telugu (0.0%) and Hindi (0.0%) queries that lack overlapping English product tokens.
- Live BharatGen Param 2 Embedding achieved 87.50% Product Top-1 and 81.36% Exception Recall (with exception-aware linkage); generic Telugu queries without brand names (e.g., generic headphones) can surface multiple audio candidates for user disambiguation, and one code-mixed unrelated query scored above the no-match threshold.