# Benchmark summary (2026-12-08 03:52 UTC)

Configuration: `{"run_at": "2026-12-08 03:52 UTC", "model": "gemini-3.5-flash-lite", "embedding_model": "gemini-embedding-001", "temperature": 0.2, "limits": {"textbook": 4, "supplementary": 2}, "chunk_words": 180, "overlap_words": 40, "pieces": 158}`

| Case | Category | Turns passed | Case passed |
|---|---|---|---|
| M1 | multi_turn | 5/5 | yes |
| M2 | multi_turn | 5/5 | yes |
| M3 | multi_turn | 4/4 | yes |
| M4 | multi_turn | 5/5 | yes |
| A1 | academic_retrieval | 1/1 | yes |
| A2 | academic_retrieval | 1/1 | yes |
| A3 | academic_retrieval | 1/1 | yes |
| C1 | contemporary | 1/1 | yes |
| C2 | contemporary | 1/1 | yes |

| Measure | Result |
|---|---|
| Cases passed | 9/9 |
| Expected status | 24/24 turns |
| Relevant evidence retrieved | 22/22 |
| Relevant evidence cited | 22/22 |
| Citations point to retrieved pieces | 24/24 |
| Session isolation | 1/1 |
| Latency P50 / P95 | 9192 / 17223 ms |
| Tokens in / out, all turns | 56659 / 4090 |
| Errors | 0/24 turns |

## With and without retrieval (word checks only)

| Case | Direct model | With retrieval |
|---|---|---|
| A1 | pass | pass |
| A2 | pass | pass |
| A3 | pass | pass |
| C1 | pass | pass |
| C2 | pass | pass |
