# P5 Retrieval / Knowledge Ablation (Task 3)

**Benchmark v3 only** (`data/eval/extraction_benchmark_v3.jsonl`, 37 items, 8 dev /
29 eval) — no P4/v2 aggregates are mixed. Model: `mimo-v2.6-flash` via the
configured OpenAI-compatible endpoint, temperature 0. Same task, schema, and
frozen P4 scoring rubric across conditions. **3 repeat runs per LLM condition**
(run-to-run variance observed at temperature 0); raw model outputs preserved
verbatim per repeat.

Raw outputs + reports: `results/p5/benchmark_v3/` (`raw_outputs_<cond>_r<k>.jsonl`,
`report_<cond>_r<k>.json`, `aggregate_<cond>.json`, `consistency_<cond>.json`,
`summary.md`). Two retrieval_strict repeats hit transient transport failures
(`http.client.IncompleteRead`, `TimeoutError`/DNS `URLError`); originals
preserved (`raw_outputs_retrieval_strict_r0.partial_pre_incompleteread.jsonl`),
runs resumed with an expanded retry wrapper (`RobustLLMClient`, T3 reliability
hardened in `eval/benchmark_p5.py`; `benchmarks/p5/run_ablation.py` uses it).
No prompt/scoring/model/fixture change between repeats.

## Conditions

| condition | evidence | knowledge | prompt |
|---|---|---|---|
| `retrieval_strict` | **oracle-located (probe window; NOT a performance upper bound)**: ±260-char archive passage around probe | no (evidence only) | P5 strict |
| `retrieval_bm25_strict` | **real retrieval (BM25)**: full-store query from facets | no (evidence only) | P5 strict |
| `no_retrieval_strict` | none | no | P5 strict → must abstain |
| `no_retrieval_memory` | none | **permitted** (marked) | P5 memory: `document_id=model_knowledge`, `quote=null`, method `model memory (unverified)` |
| `offline` (reference) | oracle-located passage | n/a | deterministic extractor |
| `offline_bm25` (reference) | real BM25 passages | n/a | deterministic extractor |

The oracle arm receives one small probe window; the BM25 arms receive the
full-store top-k segments. Oracle accuracy is therefore a location-oracle
result, not a performance ceiling.

## Aggregate metrics (all 37 items, mean ± pop std over repeats)

| metric | retrieval_strict (n=3) | no_retrieval_memory (n=3) | no_retrieval_strict (n=3) | offline (n=1) |
|---|---:|---:|---:|---:|
| parameter identification | **0.718 ± 0.009** | 0.378 ± 0.086 | 0.000 ± 0.000 | 0.500 ± 0.000 |
| value extraction (matched) | **0.946 ± 0.022** | 0.272 ± 0.083 | n/a | 0.500 ± 0.000 |
| unit accuracy (matched) | **0.839 ± 0.002** | 0.720 ± 0.112 | n/a | 0.769 ± 0.000 |
| provenance (matched) | **0.928 ± 0.026** | 0.000 ± 0.000 | n/a | 1.000 ± 0.000 |
| condition completeness (matched) | 0.116 ± 0.011 | 0.483 ± 0.062 | n/a | 0.000 ± 0.000 |
| qualifier accuracy (matched) | **0.741 ± 0.033** | 0.497 ± 0.045 | n/a | 0.115 ± 0.000 |
| abstention accuracy | **1.000 ± 0.000** | 0.333 ± 0.136 | **1.000 ± 0.000** | 1.000 ± 0.000 |
| false extraction rate | **0.000 ± 0.000** | 0.275 ± 0.042 | n/a | 0.000 ± 0.000 |

Held-out **eval split** (29 items), retrieval_strict: id 0.708±0.012, value
0.953±0.017, provenance 0.953±0.017 (matched), condition 0.035±0.001, qualifier
0.776±0.019, false 0.000±0.000.

## Interpretation (evidence vs unsupported claims)

- **Retrieval is required for grounded extraction on this benchmark.**
  `no_retrieval_strict` abstains on every item across all 3 repeats (leakage-safe
  behavior reproduced at v3 scale). `retrieval_strict` achieves high value/unit/
  provenance on matched candidates with **zero false extractions** and perfect
  abstention.
- **Memory-permitted without evidence is not a substitute for provenance.**
  `no_retrieval_memory` produces candidates (id 0.378, higher variance) but with
  **0.000 provenance, 0.275 false-extraction rate, and 0.333 abstention accuracy**
  — it fails to abstain on abstention items and emits unverifiable/unsupported
  claims (mean ~8.8 unsupported candidates total-equivalent per run diagnostics;
  `unsupported_mean` per item in `consistency_no_retrieval_memory.json`). Its
  higher condition-completeness (0.483) reflects the model freely filling stated
  conditions from memory, not evidence-grounded condition capture.
- **Condition completeness is the main residual weakness under retrieval** (0.116
  all / 0.035 eval): many passages state parameter values without explicitly
  stating temperature + cell_config together, and rule 6 forbids inference.

## Real BM25 retrieval and the real-retrieval LLM arm

`benchmarks/v2/report_retrieval_recall.py --benchmark v3` measures gold-segment
recall for the real-retrieval arm without any model call: recall@1 **0.189**,
recall@3 **0.351**, recall@5 **0.459**, recall@10 **0.486** over 37 items
(`results/p5/benchmark_v3/retrieval_recall.md`). The query uses only the
`RetrievalFacets` fields; the probe labels the gold segment *after* retrieval.

The deterministic offline side-by-side (no API) is in
`results/p5/benchmark_v3/summary.md`: oracle → real gives parameter
identification **0.500 → 0.846**, value extraction **0.500 → 0.386**,
provenance **1.000 → 0.773**, false extraction **0.000 → 0.195**, abstention
**1.000 → 0.167**. This is the offline extractor, not the LLM; it shows that
removing the oracle locator changes both recall and error modes.

The LLM arm `retrieval_bm25_strict` was run on 2026-11-28 (29 eval items, 3
repeats, same model/schema/scorer as the oracle arm; committed under
`results/real_retrieval/`). Eval-split means ± std: value extraction **0.573 ±
0.037** (oracle 0.968 ± 0.001), provenance **0.605 ± 0.012** (0.935 ± 0.002),
false extraction **0.137 ± 0.016** (0.000), abstention **0.600** (1.000), with
gold-passage recall@8 = **0.448** (16/29 gold passages absent from the top-8).
The run report and failure split are in `results/real_retrieval/REPORT.md`.

## Per-item consistency (oracle-located retrieval_strict, 3 repeats)

15 metric-variances observed across 13 items; most are qualifier/condition/unit
borderline cases. Consistently weak items: `E12-j0-pos-eis` (id 0.00, Rct-vs-j0
payload confusion, known P4), `P5-L3-exchange-current-table` and
`P5-L4-solid-diffusivity-table`/`P5-L6-electrolyte-diffusivity-table` (table
scale/header parsing), `V5-reaction-rates` (id 0.00), `E4-supp-sep-porosity`
(id 0.33 mean). Consistently correct abstention on all 6 abstention items.
Full table: `results/p5/benchmark_v3/consistency_retrieval_strict.json`.

## Reproducibility

```bash
# (requires PYCL_LLM_API_KEY/BASE_URL/MODEL in env; key never written)
.venv-ecosystem312/bin/python benchmarks/p5/run_ablation.py --condition all --repeats 3
.venv-ecosystem312/bin/python benchmarks/p5/compute_consistency.py
```