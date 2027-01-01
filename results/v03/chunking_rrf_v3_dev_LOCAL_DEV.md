# LOCAL-DEV — table-aware chunking + weighted hybrid RRF (v3 dev split)

**Label: LOCAL-DEV (development split only; NOT a held-out or test result).**

Generated: 2026-12-31T18:26:20.560420+00:00
Split: `configs/retrieval/dev_test_split.json` v3/dev (18 items; seed 20261119). The v3 test split was not evaluated.
Local store: `data/literature_store` (6 documents with raw text present, 351 original segments).

BM25 tuning (`k1=1.5, b=0.5`) is the existing `configs/retrieval/lexical_config.json`;
chunking defaults are the new opt-in defaults (`max_tokens=384`, `overlap_tokens=48`, `max_chars=2400`, `table_aware=True`).
Queries are the leak-safe v3 facet queries (`query_for_item`); probes are used
only after retrieval to label gold segments/chunks.

## Corpus / chunking preflight

- original segments: 351; chunks: 316 (94 table chunks)
- chunk budget audit: {'n_chunks': 316, 'n_table_chunks': 94, 'n_over_token_budget': 0, 'n_over_char_budget': 0, 'max_tokens': 384, 'max_chars': 2304, 'metadata': {'max_tokens': 384, 'max_chars': 2400}}
- original token stats: {'n_texts': 351, 'proxy_over_254': 62, 'proxy_over_512': 48, 'proxy_max': 4155, 'minilm_over_254': 62, 'minilm_over_512': 49, 'minilm_max': 4697, 'minilm_mean': 207.16239316239316}
- chunked token stats: {'n_texts': 316, 'proxy_over_254': 160, 'proxy_over_512': 0, 'proxy_max': 384, 'minilm_over_254': 169, 'minilm_over_512': 3, 'minilm_max': 547, 'minilm_mean': 265.8259493670886}
- gold labels retrievable: original 18/18, chunked 18/18
- probe-derived original gold matches frozen audit labels: 18/18
- dense model (cached, offline): `sentence-transformers/all-MiniLM-L6-v2`; encode report: {'n_texts': 316, 'n_chunked': 169, 'fraction_chunked': 0.5348101265822784, 'max_seq_length': 256, 'token_budget': 254, 'longest_token_count': 547, 'handling': 'explicit token-window chunking + mean pooling + renormalisation; no silent truncation'}

## Retrieval results (dev items, mean per item)

| configuration | recall@1 | recall@3 | recall@5 | recall@8 | recall@10 | MRR | mean chars top-8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline_flat_bm25_k1_1.5_b_0.75 | 0.222 | 0.333 | 0.444 | 0.500 | 0.500 | 0.310 | 4661.062 |
| baseline_flat_bm25_tuned_b_0.5 | 0.278 | 0.389 | 0.444 | 0.500 | 0.556 | 0.351 | 6065.250 |
| chunked_table_aware_bm25_b_0.75 | 0.056 | 0.278 | 0.333 | 0.333 | 0.389 | 0.175 | 1427.083 |
| chunked_table_aware_bm25_tuned_b_0.5 | 0.111 | 0.278 | 0.333 | 0.389 | 0.389 | 0.206 | 1472.694 |
| chunked_table_aware_dense_minilm | 0.278 | 0.333 | 0.333 | 0.333 | 0.333 | 0.296 | 1260.215 |
| chunked_hybrid_rrf_w1_0 | 0.111 | 0.278 | 0.333 | 0.389 | 0.389 | 0.206 | 1472.694 |
| chunked_hybrid_rrf_w0_1 | 0.278 | 0.333 | 0.333 | 0.333 | 0.333 | 0.296 | 1260.215 |
| chunked_hybrid_rrf_w1_1 | 0.278 | 0.333 | 0.333 | 0.389 | 0.389 | 0.304 | 1355.632 |
| chunked_hybrid_rrf_w2_1 | 0.222 | 0.333 | 0.333 | 0.389 | 0.389 | 0.278 | 1475.167 |
| chunked_hybrid_rrf_w1_2 | 0.278 | 0.333 | 0.333 | 0.333 | 0.333 | 0.296 | 1276.201 |
| chunked_hybrid_rrf_w3_1 | 0.222 | 0.333 | 0.333 | 0.389 | 0.389 | 0.278 | 1475.167 |
| chunked_hybrid_rrf_w1_3 | 0.278 | 0.333 | 0.333 | 0.333 | 0.333 | 0.296 | 1276.201 |

Notes:
- Mean chars are indexed segment/chunk text characters (including the
  deterministic context prefix for chunks) over the top-8 hits.
- Hybrid variants fuse tuned BM25 and MiniLM top-10 candidate lists with
  weighted RRF (`k=60`, weight order = BM25, dense). Weights are
  reported as a dev-only diagnostic grid, not selected as a locked test config.
- The local store includes locally-present ignored Chen2020 raw/segment files;
  baseline configurations are re-measured on the same local corpus as chunked
  configurations so the side-by-side is apples-to-apples. Committed results
  under `results/` were not modified.
- This is a retrieval diagnostic only: no LLM calls, no extraction score,
  no validation claim and no parameter identifiability claim.
