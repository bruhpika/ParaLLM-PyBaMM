# P5 benchmark v3 - retrieval/knowledge ablation

items: `data/eval/extraction_benchmark_v3.jsonl`; repeats per condition (LLM): 3; generated 2026-11-28T14:17:40.393447+00:00

Means +/- population std over repeats. v3 only (P4 not mixed).

- oracle-located (probe window; NOT a performance upper bound): evidence located from the fixture probe.
- real retrieval (BM25): query built from item facets only; BM25 over the complete document store; no probe, target-document filter or gold condition is used.

- real retrieval (BM25): retrieval_bm25_strict: model=mimo-v2.6-flash repeats=3 base_url=https://token-plan-sgp.xiaomimimo.com/v1 date=2026-11-28
- oracle-located (probe window; NOT a performance upper bound): retrieval_strict: model=mimo-v2.6-flash repeats=3 base_url=https://token-plan-sgp.xiaomimimo.com/v1 date=2026-11-28

## all items (mean +/- std over repeats)

| metric | real retrieval (BM25): retrieval_bm25_strict | oracle-located (probe window; NOT a performance upper bound): retrieval_strict |
|---|---|---|
| abstention_accuracy | 0.600 +/- 0.000 | 1.000 +/- 0.000 |
| condition_completeness | 0.231 +/- 0.009 | 0.022 +/- 0.015 |
| false_extraction_rate | 0.137 +/- 0.016 | 0.000 +/- 0.000 |
| parameter_identification_accuracy | 0.758 +/- 0.031 | 0.775 +/- 0.020 |
| provenance_accuracy | 0.605 +/- 0.012 | 0.935 +/- 0.002 |
| qualifier_classification_accuracy | 0.738 +/- 0.036 | 0.764 +/- 0.034 |
| unit_accuracy | 0.749 +/- 0.058 | 0.797 +/- 0.055 |
| value_extraction_accuracy | 0.573 +/- 0.037 | 0.968 +/- 0.001 |

## eval split (mean +/- std)

| metric | real retrieval (BM25): retrieval_bm25_strict | oracle-located (probe window; NOT a performance upper bound): retrieval_strict |
|---|---|---|
| abstention_accuracy | 0.600 +/- 0.000 | 1.000 +/- 0.000 |
| condition_completeness | 0.231 +/- 0.009 | 0.022 +/- 0.015 |
| false_extraction_rate | 0.137 +/- 0.016 | 0.000 +/- 0.000 |
| parameter_identification_accuracy | 0.758 +/- 0.031 | 0.775 +/- 0.020 |
| provenance_accuracy | 0.605 +/- 0.012 | 0.935 +/- 0.002 |
| qualifier_classification_accuracy | 0.738 +/- 0.036 | 0.764 +/- 0.034 |
| unit_accuracy | 0.749 +/- 0.058 | 0.797 +/- 0.055 |
| value_extraction_accuracy | 0.573 +/- 0.037 | 0.968 +/- 0.001 |

## T4 provenance diagnostics (mean)

| check | real retrieval (BM25): retrieval_bm25_strict | oracle-located (probe window; NOT a performance upper bound): retrieval_strict |
|---|---|---|
| conditions_ok_rate | 0.358 | 0.045 |
| document_match_rate | 0.600 | 1.000 |
| locator_visible_rate | 0.339 | 0.469 |
| page_ok_rate | 0.104 | 0.000 |
| paraphrase_warning_rate | 0.156 | 0.131 |
| quote_present_rate | 1.000 | 1.000 |
| quote_verbatim_rate | 0.444 | 0.869 |
| splice_rate | 0.000 | 0.000 |
