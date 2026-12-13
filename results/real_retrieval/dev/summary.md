# P5 benchmark v3 - retrieval/knowledge ablation

items: `data/eval/extraction_benchmark_v3.jsonl`; repeats per condition (LLM): 1; generated 2026-11-28T11:28:11.959834+00:00

Means +/- population std over repeats. v3 only (P4 not mixed).

- oracle-located (probe window; NOT a performance upper bound): evidence located from the fixture probe.
- real retrieval (BM25): query built from item facets only; BM25 over the complete document store; no probe, target-document filter or gold condition is used.

- real retrieval (BM25): retrieval_bm25_strict: model=mimo-v2.6-flash repeats=1 base_url=n/a date=2026-11-28

## all items (mean +/- std over repeats)

| metric | real retrieval (BM25): retrieval_bm25_strict |
|---|---|
| abstention_accuracy | 0.000 +/- 0.000 |
| condition_completeness | 0.500 +/- 0.000 |
| false_extraction_rate | 0.000 +/- 0.000 |
| parameter_identification_accuracy | 0.667 +/- 0.000 |
| provenance_accuracy | 0.625 +/- 0.000 |
| qualifier_classification_accuracy | 0.750 +/- 0.000 |
| unit_accuracy | 1.000 +/- 0.000 |
| value_extraction_accuracy | 1.000 +/- 0.000 |

## dev split (mean +/- std)

| metric | real retrieval (BM25): retrieval_bm25_strict |
|---|---|
| abstention_accuracy | 0.000 +/- 0.000 |
| condition_completeness | 0.500 +/- 0.000 |
| false_extraction_rate | 0.000 +/- 0.000 |
| parameter_identification_accuracy | 0.667 +/- 0.000 |
| provenance_accuracy | 0.625 +/- 0.000 |
| qualifier_classification_accuracy | 0.750 +/- 0.000 |
| unit_accuracy | 1.000 +/- 0.000 |
| value_extraction_accuracy | 1.000 +/- 0.000 |

## T4 provenance diagnostics (mean)

| check | real retrieval (BM25): retrieval_bm25_strict |
|---|---|
| conditions_ok_rate | 0.500 |
| document_match_rate | 0.864 |
| locator_visible_rate | 0.318 |
| page_ok_rate | 0.000 |
| paraphrase_warning_rate | 0.227 |
| quote_present_rate | 1.000 |
| quote_verbatim_rate | 0.636 |
| splice_rate | 0.000 |
