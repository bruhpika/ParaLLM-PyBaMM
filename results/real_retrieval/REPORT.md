# Real-retrieval LLM evaluation — P5 benchmark v3

This measures the system as it is. No prompts, scoring, retrieval settings
(`k=8`), benchmark items or gold answers were changed. No model call was made
before approval; no key was printed or written to any artifact.

## Run metadata

- **model:** `mimo-v2.6-flash` (recorded in both eval arms' metadata; dev model
  recovered from the raw-output provider tag after a metadata crash).
- **endpoint host:** `token-plan-sgp.xiaomimimo.com` (URL host only; the full
  base URL and key are not reproduced here). The dev arm's endpoint host was
  not recorded because the run crashed before metadata was written.
- **date:** 2026-11-28.
- **git commit:** `a2ce30a4aa371922417acdcb4f8f17d74de40c19` recorded by the
  `retrieval_bm25_strict` eval arm and `2997aa97490a7ffb541015d98bb5735477ff58be`
  by the `retrieval_strict` arm. **Caveat:** a concurrent session was committing
  to another branch and moving `HEAD` during the runs, so `run_guard.git_commit()`
  captured the ambient working-tree `HEAD`, not the evaluation branch tip. The
  runner code actually used was `eval/real-retrieval` at `2451495`
  (`--out-dir` support plus the live-metadata collision fix). The dev run used
  `8716060` (before that fix). This is a provenance limitation, not a code change
  during the run.
- **commands** (exact, from Step 2):

  ```bash
  # dev (8 calls)
  .venv-ecosystem312/bin/python benchmarks/p5/run_ablation.py \
    --condition retrieval_bm25_strict --split dev --repeats 1 --live \
    --out-dir results/real_retrieval/dev
  # eval arm 1 (87 calls)
  .venv-ecosystem312/bin/python benchmarks/p5/run_ablation.py \
    --condition retrieval_bm25_strict --split eval --repeats 3 --live \
    --out-dir results/real_retrieval/eval
  # eval arm 2 (87 calls)
  .venv-ecosystem312/bin/python benchmarks/p5/run_ablation.py \
    --condition retrieval_strict --split eval --repeats 3 --live \
    --out-dir results/real_retrieval/eval
  ```

- **model calls:** 8 dev + 87 + 87 eval = **182 successful calls** (no retries
  were needed). No run was repeated because of a low score.

## Items run and skipped

- **dev (8):** `V1-porosity-prose`, `V2-conductivity-prose`,
  `V3-rated-capacity-prose`, `V4-isothermal-temperature`, `V5-reaction-rates`,
  `V6-abstain-sem`, `P5-L7-reference-system-temperature`,
  `P5-D1-lfp-j0-vs-temperature`.
- **eval (29):** `E8-table-diffusivities`, `E9-max-concentration-pos`,
  `E10-particle-radii-list`, `E11-bruggeman-theoretical`, `E12-j0-pos-eis`,
  `E13-transference`, `E15-volume-fractions-table`, `E4-supp-sep-porosity`,
  `E7-supp-datasheet-abstain`, `E1-msmr-pos-j0`, `E2-msmr-neg-j0`,
  `E3-msmr-4th-reaction-placeholder`, `E-docs-kokam-capacity`,
  `E-docs-sei-abstain`, `P5-L1-thickness-table`, `P5-L2-porosity-table`,
  `P5-L3-exchange-current-table`, `P5-L4-solid-diffusivity-table`,
  `P5-L5-transference-literature`, `P5-L6-electrolyte-diffusivity-table`,
  `P5-L8-abstain-tortuosity-exponent`, `P5-D2-sei-j0-arrhenius`,
  `P5-D3-lfp-cs-max-comsol`, `P5-D4-lfp-sigma-D-comsol`,
  `P5-D5-radius-and-cell-area`, `P5-DRC-rct-vs-temperature`,
  `P5-D6-abstain-transference`, `P5-G2-symmetry-factor-assumption`,
  `P5-G3-abstain-capacity-confidential`.
- **skipped:** none. Both Chen2020 article and supplement texts are present in
  `data/literature_store/raw/`, so no availability-based skip applied.

## Results — eval split, mean ± population std over 3 repeats

Both arms used the same 29 items, model, schema and scorer. `retrieval_strict`
is the oracle-located ±260-character probe window (a location oracle, **not** a
performance ceiling); `retrieval_bm25_strict` is real BM25 top-8 over the full
document store with a query built only from item facets.

| metric | retrieval_bm25_strict | retrieval_strict | items behind metric |
|---|---:|---:|---|
| parameter identification | 0.758 ± 0.031 | 0.775 ± 0.020 | all 29 eval items |
| value extraction (matched only) | 0.573 ± 0.037 | 0.968 ± 0.001 | items with ≥1 matched candidate: bm25 18/18/19 (mean 18.3); oracle 18/19/19 (mean 18.7) |
| unit accuracy (matched only) | 0.749 ± 0.058 | 0.797 ± 0.055 | matched candidates only |
| provenance (matched only) | 0.605 ± 0.012 | 0.935 ± 0.002 | matched candidates only |
| condition completeness (matched only) | 0.231 ± 0.009 | 0.022 ± 0.015 | matched candidates only |
| qualifier accuracy (matched only) | 0.738 ± 0.036 | 0.764 ± 0.034 | matched candidates only |
| abstention accuracy | 0.600 ± 0.000 | 1.000 ± 0.000 | all 29 eval items; 5 are abstention items (bm25: 3/5 correct) |
| false extraction rate | 0.137 ± 0.016 | 0.000 ± 0.000 | all 29 eval items |

"matched only" metrics are computed over candidates matched to a gold value,
so their denominator is smaller than 29 and varies by arm and repeat. The
per-repeat `matched` counts are in `results/real_retrieval/eval/report_*.json`.
Parameter identification, abstention accuracy and false extraction rate use all
29 items. The aggregate `n` is the number of repeats (3) for every cell.

The gap is large and reported as-is: real retrieval loses ~0.4 provenance and
~0.4 value accuracy, produces a 0.137 false-extraction rate, and abstention
drops from 1.000 to 0.600 — largely because gold passages are missing from the
top-8 on many items (gold-passage recall@8 = 0.448 on eval, 0.625 on dev).
Condition completeness is low in **both** arms (0.231 vs 0.022); the oracle arm
is slightly worse, consistent with the known "value stated without both
conditions" limitation, not a retrieval gain.

## Dev split (1 repeat, retrieval_bm25_strict)

| metric | value |
|---|---:|
| parameter identification | 0.667 |
| value extraction (matched) | 1.000 |
| unit accuracy (matched) | 1.000 |
| provenance (matched) | 0.625 |
| condition completeness (matched) | 0.500 |
| qualifier accuracy (matched) | 0.750 |
| abstention accuracy | 0.000 |
| false extraction rate | 0.000 |

Dev abstention accuracy 0.000 is a genuine poor result: `V6-abstain-sem`
produced 4 candidates instead of abstaining, while `V3-rated-capacity-prose`
and `V5-reaction-rates` abstained but were not abstention items. One parse/
validation failure: `V5-reaction-rates` emitted 8 candidates with Unicode
scientific notation (`3.42·10−6`), all rejected as `value is not numeric` by the
frozen deterministic validator; no scoring or prompt change was made. The dev
run also hit a live-metadata `TypeError` after all 8 model calls; the frozen raw
output was preserved and the report regenerated with `--replay` (no new calls).

## Failure split: gold passage not retrieved vs retrieved but extracted wrongly

Using the same post-retrieval gold label (segment containing the fixture probe)
as `benchmarks/v2/report_retrieval_recall.py`:

- **eval gold-passage recall@8:** 13/29 items (0.448). For these 13 items the
  gold segment was in the evidence shown to the extractor; failures there are
  *retrieved-but-extracted-wrongly* (wrong value/unit/quote, false extraction,
  or wrong abstention decision).
- **16/29 eval items had the gold segment absent from the top-8.** These are
  *gold-not-retrieved* failures. They account for the systematic abstentions on
  `E8-table-diffusivities`, `E4-supp-sep-porosity`, `P5-L4-solid-diffusivity-table`,
  `P5-L6-electrolyte-diffusivity-table`, and the false extractions on
  `P5-L8-abstain-tortuosity-exponent`, `P5-G3-abstain-capacity-confidential`
  (the model extracted from non-gold passages that happened to mention the
  quantity).
- Concretely, in `retrieval_bm25_strict` r0:
  - `E8-table-diffusivities`: gold `chen2020_jes_167_080534#seg00052` **was**
    retrieved (rank 3), yet the model abstained all 3 repeats → retrieved but
    extracted wrongly.
  - `E12-j0-pos-eis`: gold `chen2020_jes_167_080534#seg00057` was retrieved
    (rank 2), but outputs were 0/1/0 candidates → extracted wrongly (known
    Rct-vs-j0 confusion).
  - `E4-supp-sep-porosity`: gold `chen2020_supplement_s1#seg00033` was
    **not** retrieved; the top-8 included supplement segments `#00017/#00022/#00013`
    instead → abstained all 3 repeats → gold not retrieved.
  - `P5-L4-solid-diffusivity-table`: gold
    `laue2021_jappl_electrochem_51_1253#seg00005` was **not** retrieved
    (laue `#00008/#00004/#00009/#00006` were) → 2 abstentions + 1 wrong match.
  - `P5-L6-electrolyte-diffusivity-table`: gold
    `laue2021_jappl_electrochem_51_1253#seg00005` not retrieved → abstained
    all 3 repeats.
  - `P5-L8-abstain-tortuosity-exponent`: gold
    `laue2021_jappl_electrochem_51_1253#seg00004` not retrieved; BM25 top-8
    contained Chen2020/supplement prose → 5–6 false extractions per repeat.
  - `P5-G3-abstain-capacity-confidential`: gold
    `goussian2024_batteries10_00205#seg00020` not retrieved → 2–4 false
    extractions per repeat.
  - `P5-D5-radius-and-cell-area`: gold
    `dessantis2023_batteries9_0146#seg00015` not retrieved → 0–2 false
    extractions per repeat and partial matches.

## Five representative failures (item ID + evidence location)

1. **`P5-L8-abstain-tortuosity-exponent`** — gold passage
   `laue2021_jappl_electrochem_51_1253#seg00004` was not in top-8; retrieved
   evidence was `chen2020_jes_167_080534#seg00003/#00035/#00076/#00044/#00042`
   and `chen2020_supplement_s1#seg00045`. The model emitted 5–6 unsupported
   candidates per repeat (false extraction). Location: bm25 report r0
   `retrieval_audits` + `per_item`.
2. **`P5-G3-abstain-capacity-confidential`** — gold
   `goussian2024_batteries10_00205#seg00020` absent; retrieved
   `pybamm_parameter_sets_docs#seg00081/#00082`,
   `dessantis2023_batteries9_0146#seg00017/#00000/#00019/#00021`. Model emitted
   2–4 false candidates. Location: same audit.
3. **`E4-supp-sep-porosity`** — gold `chen2020_supplement_s1#seg00033` absent;
   retrieved supplement segments `#00017/#00022/#00013` plus article/PyBaMM
   segments. Abstained in all 3 repeats despite a matched gold being available
   in the store. Location: `report_retrieval_bm25_strict_r{0,1,2}.json`.
4. **`E12-j0-pos-eis`** — gold `chen2020_jes_167_080534#seg00057` **was**
   retrieved at rank 2, yet the extractor returned 0/1/0 candidates (the known
   Rct-vs-j0 payload confusion). Location: bm25 audit r0 and oracle arm (also
   abstained in all 3 oracle repeats).
5. **`P5-D5-radius-and-cell-area`** — gold
   `dessantis2023_batteries9_0146#seg00015` absent; retrieved
   `dessantis2023_batteries9_0146#seg00007/#00005/#00008/#00023`,
   `chen2020_jes_167_080534#seg00035/#00073`,
   `chen2020_supplement_s1#seg00013/#00022`. Produced 0–2 false extractions and
   only partial gold match. Location: bm25 audit r0 + `per_item`.

## Operational checks

- **Transport errors:** none in either eval arm; all 29 items × 3 repeats × 2
  arms completed with raw outputs non-empty.
- **Parse failures:** none in eval; one validation failure in dev
  (`V5-reaction-rates`, Unicode scientific notation rejected by the frozen
  validator). No scoring change made.
- **Empty outputs:** none.
- **Interruptions:** none during eval; the dev run's post-call metadata crash
  was recovered by replaying frozen raw output without any new model call.

## Limitations

- Small **public** benchmark (37 items) already used during development; these
  eval items are not a blind held-out set.
- **One model** only (`mimo-v2.6-flash`), temperature 0, with observable
  run-to-run variance across repeats.
- **Skipped items:** none, but this depends on locally acquired, non-redistributed
  Chen2020 article and supplement texts; a fresh checkout without them would
  skip those items.
- **No experimental validation.** Synthetic/prose fixtures and literature
  excerpts only; a successful extraction is not parameter identifiability.
- The oracle arm is a **location oracle**, not a performance ceiling.
- Poor results are reported as-is. **No comparison with older committed
  numbers** was made: older numbers used the same model name but a different
  recorded item set/branch state, so they are not directly comparable here.
- The `git_commit` recorded in the reports reflects a concurrently moved `HEAD`
  rather than the evaluation branch tip (see Run metadata).
