# LOCAL-TEST — table-aware chunking + weighted hybrid RRF (v3 test split)

**Label: LOCAL-TEST (local corpus, not a committed/held-out benchmark result).**

Generated: 2027-01-01T04:12:32.646239+00:00
Split: `configs/retrieval/dev_test_split.json` v3/test (19 items; seed 20261119). This is an offline local-corpus evaluation of the frozen test item IDs; the dev split was not re-evaluated here and no test-specific tuning or configuration selection was performed.
Local store: `data/literature_store` (6 documents with raw text present, 351 original segments).

## Exact corpus composition (local store)

  - `chen2020_jes_167_080534`: 108 original segments, 76 chunks
  - `chen2020_supplement_s1`: 47 original segments, 12 chunks
  - `dessantis2023_batteries9_0146`: 26 original segments, 73 chunks
  - `goussian2024_batteries10_00205`: 22 original segments, 47 chunks
  - `laue2021_jappl_electrochem_51_1253`: 13 original segments, 89 chunks
  - `pybamm_parameter_sets_docs`: 135 original segments, 19 chunks

Evaluated item IDs (19): E1-msmr-pos-j0, E3-msmr-4th-reaction-placeholder, E4-supp-sep-porosity, E8-table-diffusivities, E9-max-concentration-pos, P5-D1-lfp-j0-vs-temperature, P5-D5-radius-and-cell-area, P5-DRC-rct-vs-temperature, P5-G3-abstain-capacity-confidential, P5-L3-exchange-current-table, P5-L4-solid-diffusivity-table, P5-L5-transference-literature, P5-L7-reference-system-temperature, P5-L8-abstain-tortuosity-exponent, V1-porosity-prose, V3-rated-capacity-prose, V4-isothermal-temperature, V5-reaction-rates, V6-abstain-sem

Queries are the leak-safe v3 facet queries (`query_for_item`); probes are used
only after retrieval to label gold segments/chunks and are never part of a query.

BM25 tuning (`k1=1.5, b=0.5`) is the existing `configs/retrieval/lexical_config.json`;
chunking defaults are the new opt-in defaults (`max_tokens=384`, `overlap_tokens=48`, `max_chars=2400`, `table_aware=True`).

## Corpus / chunking preflight

- original segments: 351; chunks: 316 (94 table chunks)
- chunk budget audit: {'n_chunks': 316, 'n_table_chunks': 94, 'n_over_token_budget': 0, 'n_over_char_budget': 0, 'max_tokens': 384, 'max_chars': 2304, 'metadata': {'max_tokens': 384, 'max_chars': 2400}}
- original token stats: {'n_texts': 351, 'proxy_over_254': 62, 'proxy_over_512': 48, 'proxy_max': 4155, 'minilm_over_254': 62, 'minilm_over_512': 49, 'minilm_max': 4697, 'minilm_mean': 207.16239316239316}
- chunked token stats: {'n_texts': 316, 'proxy_over_254': 160, 'proxy_over_512': 0, 'proxy_max': 384, 'minilm_over_254': 169, 'minilm_over_512': 3, 'minilm_max': 547, 'minilm_mean': 265.8259493670886}
- gold labels retrievable: original 19/19, chunked 19/19
- probe-derived original gold matches frozen audit labels: 19/19
- dense model (cached, offline): `sentence-transformers/all-MiniLM-L6-v2`; encode report: {'n_texts': 316, 'n_chunked': 169, 'fraction_chunked': 0.5348101265822784, 'max_seq_length': 256, 'token_budget': 254, 'longest_token_count': 547, 'handling': 'explicit token-window chunking + mean pooling + renormalisation; no silent truncation'}

## Retrieval results (test items, mean per item)

| configuration | recall@1 | recall@3 | recall@5 | recall@8 | recall@10 | MRR | mean chars top-8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline_flat_bm25_k1_1.5_b_0.75 | 0.158 | 0.368 | 0.474 | 0.474 | 0.474 | 0.267 | 4971.947 |
| baseline_flat_bm25_tuned_b_0.5 | 0.211 | 0.316 | 0.474 | 0.526 | 0.632 | 0.312 | 6368.474 |
| chunked_table_aware_bm25_b_0.75 | 0.105 | 0.316 | 0.368 | 0.526 | 0.526 | 0.237 | 1483.230 |
| chunked_table_aware_bm25_tuned_b_0.5 | 0.158 | 0.263 | 0.368 | 0.526 | 0.579 | 0.260 | 1552.882 |
| chunked_table_aware_dense_minilm | 0.263 | 0.316 | 0.368 | 0.368 | 0.368 | 0.294 | 1169.375 |
| chunked_hybrid_rrf_w1_0 | 0.158 | 0.263 | 0.368 | 0.526 | 0.579 | 0.260 | 1552.882 |
| chunked_hybrid_rrf_w0_1 | 0.263 | 0.316 | 0.368 | 0.368 | 0.368 | 0.294 | 1169.375 |
| chunked_hybrid_rrf_w1_1 | 0.211 | 0.368 | 0.421 | 0.474 | 0.474 | 0.299 | 1369.697 |
| chunked_hybrid_rrf_w2_1 | 0.211 | 0.368 | 0.474 | 0.526 | 0.579 | 0.323 | 1532.526 |
| chunked_hybrid_rrf_w1_2 | 0.263 | 0.316 | 0.368 | 0.368 | 0.368 | 0.294 | 1186.678 |
| chunked_hybrid_rrf_w3_1 | 0.211 | 0.368 | 0.474 | 0.526 | 0.579 | 0.323 | 1532.526 |
| chunked_hybrid_rrf_w1_3 | 0.263 | 0.316 | 0.368 | 0.368 | 0.368 | 0.294 | 1186.678 |

Notes:
- Mean chars are indexed segment/chunk text characters (including the
  deterministic context prefix for chunks) over the top-8 hits.
- Hybrid variants fuse tuned BM25 and MiniLM top-10 candidate lists with
  weighted RRF (`k=60`, weight order = BM25, dense). Weights are
  reported as the same diagnostic grid used for dev; they were not tuned or selected on the test split.
- The local store includes locally-present ignored Chen2020 raw/segment files;
  baseline configurations are re-measured on the same local corpus as chunked
  configurations so the side-by-side is apples-to-apples. Committed results
  under `results/` were not modified.
- This is a retrieval diagnostic only: no LLM calls, no extraction score,
  no validation claim and no parameter identifiability claim.

## Comparison against the LOCAL-DEV result (same local corpus, same code path)

Reference: `results/v03/chunking_rrf_v3_dev_LOCAL_DEV.md` (v3/dev, 18 items).
No dev file or configuration was modified; both splits were measured on the
same local corpus (6 documents, 351 original segments, 316 chunks, 94 table
chunks) with the same deterministic defaults and the same dense model.

| configuration | dev recall@8 (18 items) | test recall@8 (19 items) |
|---|---:|---:|
| baseline_flat_bm25_k1_1.5_b_0.75 | 0.500 | 0.474 |
| baseline_flat_bm25_tuned_b_0.5 | 0.500 | 0.526 |
| chunked_table_aware_bm25_b_0.75 | 0.333 | 0.526 |
| chunked_table_aware_bm25_tuned_b_0.5 | 0.389 | 0.526 |
| chunked_table_aware_dense_minilm | 0.333 | 0.368 |
| chunked_hybrid_rrf_w1_1 | 0.389 | 0.474 |
| chunked_hybrid_rrf_w2_1 | 0.389 | 0.526 |
| chunked_hybrid_rrf_w3_1 | 0.389 | 0.526 |

Honest interpretation:

- The negative LOCAL-DEV finding (chunked tuned BM25 recall@8 `0.389` versus
  flat tuned BM25 `0.500`) **does not reproduce on the v3 test split**: both
  measure recall@8 `0.526`. Chunked untuned BM25 also changes from `0.333`
  (dev) to `0.526` (test), versus flat untuned `0.474` on test.
- The direction is therefore split-dependent on these small local splits
  (18 dev / 19 test items), not a stable negative result. Neither split alone
  establishes superiority; the local-corpus test evaluation is not a committed,
  held-out, or statistically powered benchmark result.
- Chunking still yields much shorter top-8 units (mean indexed chars about
  `1553` for chunked tuned BM25 vs `6368` for flat tuned BM25 on test), at the
  cost of lower recall@1 (`0.158` vs `0.211`) and recall@10 (`0.579` vs
  `0.632`) for chunked tuned BM25 on test.
- Dense-only MiniLM remains at `0.368` recall@8 on test (vs `0.333` on dev);
  the best hybrid grid entries (`w2_1`, `w3_1`) reach `0.526` recall@8, equal
  to flat tuned BM25 and better MRR (`0.323` vs `0.312`). No test-driven weight
  selection was done; the dev diagnostic grid was reused unchanged.
