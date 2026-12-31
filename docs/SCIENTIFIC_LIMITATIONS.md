# Scientific Limitations & Responsible Disclosure

This document states what PARALLM demonstrates and, critically, what it does
**not** establish. Read before citing or operationalizing results.

## 1. No independent experimental validation (this beta)

**The public beta does not claim independent experimental validation.** No
calibrated parameters are validated against an independent, held-out
experimental dataset in this release. A real-data fitting experiment is
**designed but not run** (T6): disjoint calibration/validation, active-material
volume fractions primary (positive diffusivity secondary; negative diffusivity
≤2C unobservable per P2), executed via the PyBaMM engine — blocked pending
eligible data. See `docs/P5_REAL_DATA_EXPERIMENT_DESIGN.md`.

## 2. Experimental data availability — unresolved

No dataset currently in the repository satisfies the Chen2020-aligned
validation target (LG M50 BoL, 25 °C ± 1 K, CC-CV + galvanostatic discharge at
0.5C/1C/2C + low-rate OCV, documented license, independent of calibration):
- The audited LG M50 PyProBE sample (`data/registry/dataset_audit_lgm50.json`)
  is C/10 pseudo-OCV **charge** at ~32.3 °C with **license UNRESOLVED** —
  ineligible for calibration or validation claims.
- Chen2020 original experimental traces are **UNRESOLVED / not present**.
- A **licence-cleared dataset** exists (Brosa Planella et al. 2021, LG M50 at
  25 °C, C/10–C/2–1C–2C, BSD-3-Clause) and is **acquired for feasibility work
  only** (decision D-2; raw data gitignored, manifest
  `data/registry/dataset_tec_lgm50_2021.json`). It is **not** calibration or
  validation data: cell temperature reaches 33.9 °C at 1C and 57.7 °C at 2C,
  cell lot/generation equivalence to the Chen2020 set is unverified, and it
  has no GITT block. No fitting has been performed. See
  `docs/D4_DATASET_CANDIDATE_TEC.md` and `docs/DECISION_RECORD_2026-12-13.md`.
Details and required protocol: `docs/P5_DATA_ACQUISITION.md`,
`docs/EXPERIMENTAL_DATA_REQUIREMENTS.md`. Calibration data must never double as
validation data.

## 3. Synthetic recovery ≠ experimental validation; optimization ≠ identifiability

P2 demonstrates synthetic parameter recovery on seeded, model-generated data and
reports sensitivity/identifiability analyses. A successful optimization or a
good synthetic recovery **does not** prove parameter identifiability on real
cells and **is not** experimental validation. Structural/model mismatch,
unmodeled physics, and parameter correlations (e.g., electrolyte diffusivity ↔
exchange current, |corr|>0.8 in P2) limit what voltage data can identify.

## 4. Literature extraction — P5 v3 (37 items, 3 repeats/arm)

Benchmark v3 (37 items, 8 dev/29 eval, 6 abstention, 6 docs, v3 only) was run
with 3 repeats per LLM arm (mean ± std). Grounded retrieval
(oracle-located `retrieval_strict`, n=3, all/eval) achieved value 0.946±0.022 / 0.953±0.017,
provenance 0.928±0.026 / 0.929±0.001, qualifier 0.741±0.033 / 0.776±0.019,
false extraction 0.000, abstention 1.000; strict no-evidence abstained on all
items. **However:**

- **Experimental-condition extraction is weak (explicit).** Condition
  completeness is **0.116 (all) / 0.035 (eval)** under retrieval (many
  passages lack an explicitly stated temperature+cell_config; inference is
  forbidden). The memory arm's higher condition score (0.483) is **ungrounded**
  filling, not evidence.
- **Memory-without-evidence produces unsupported claims:** provenance 0.000,
  false extraction 0.275, abstention 0.333. It must not be treated as a
  parameter source.
- **Residual errors remain** (e.g., Rct-vs-j0 payload confusion, table
  scale/header parsing on specific items) and **run-to-run variance** is
  observed at temperature 0. Per-item consistency: `results/p5/benchmark_v3/`.
- Results depend on the configured model/endpoint/prompt and the 37-item
  fixture; they measure evidence-grounded extraction on this benchmark, not
  general electrochemical reasoning.

Full numbers and protocol: `docs/BENCHMARK_RESULTS.md`,
`docs/P5_RETRIEVAL_ABLATION.md`, `docs/P5_EXTRACTION_RELIABILITY.md`.

## 4b. v0.2 evaluation status (expert agreement)

The v0.2 headline metric is **agreement between the applicability rubric and
expert decisions** on a labelled set of ≥20 conflict/applicability cases
(`docs/ROADMAP_V0.2.md` §3.1). Two honest caveats, stated wherever the number
appears:

- The labels were **reviewed and approved by the project owner on 2026-11-20**;
  `reviewed_by`/`reviewed_on` are recorded on every case. The set is small
  (24 cases, 2 ambiguous), so the subclass breakdown is descriptive.
- The labelled set must contain ambiguous cases whose expert answer is
  `REVIEW`; agreement computed only on decidable cases would overstate the
  rubric's usefulness.
- The 0.958 figure was measured under **rubric v2** (`results/v2/applicability/`
  records `rubric_version: rubric-v2`). It does **not** validate the current
  rubric-v6 decision path (the current CLI default), which adds
  cell/chemistry-specific transfer guards, makes `current_function`
  cell-specific, and changes some decisions to `REVIEW`. No new
  expert-agreement study has been run for v4, v5 or v6.

## 4c. Association discipline — what it can and cannot do

The opt-in association discipline (`eval/association.py`) requires each
extracted condition to be supported inside the value's local scope (table row
+ caption/column-header, or quote sentence + one adjacent condition sentence).
Limitations, all measured or by construction:

- **Text order, not layout.** The scope cannot see column geometry: a cell
  product line naming both cells (`High energy (HE): …50E High power (HP):
  …30T`) is legitimately attached to every row of that table, so a wrong-cell
  claim that matches the other cell's name is not caught. Wrong claims score
  wrong; they are just not silently promoted to `not_stated`.
- **Heuristic table detection.** Tables are found by numeric runs and
  captions; the caption/column-header region is recovered by extending at
  most three lines above the body. An unusually tall header can be truncated
  and its conditions then only reach the value through the document-level
  fallback (temperature/cell/chemistry/format only).
- **Fixed method vocabulary.** Only recognised method families are accepted
  (EIS/impedance, GITT, Arrhenius, CIM, simulation/model, DVA, ICA, CV, pulse,
  fit). A genuinely novel technique named in the local scope is dropped —
  conservative against invention, hostile to recall.
- **Post-hoc, not preventive.** The discipline stops wrong associations from
  being *scored*; it does not make the extractor abstain. The raw
  (`raw_invented_condition_rate`) numbers show what the model actually
  claims.
- **Gold-vs-evidence specificity.** Some gold cells are more specific than
  the evidence text (e.g. `inr21700+50e` where the block only names
  `LG M50 21700`); dropping the model's more specific naming can lose a
  condition-accuracy point while being correct about what the evidence
  states. Reported as flat aggregate accuracy (±0.01) with chemistry down
  slightly (0.11 → 0.09).
- **Evaluation hygiene.** Rules were developed on the dev half of the seeded
  split and the test half evaluated once (seed 20261119); the fixture is 30
  items from 3 CC BY papers, and the extractor is a free-tier model. The
  numbers are a diagnostic for the evidence/association layer, not a
  capability claim.

## 4d. Real-retrieval LLM run — measured gap, not a capability claim

The real-retrieval LLM arm was run on the public v3 fixture on 2026-11-28
(29 eval items, 3 repeats, `mimo-v2.6-flash`; committed under
`results/real_retrieval/`). Against the oracle-located arm, value extraction
falls **0.968 → 0.573**, provenance **0.935 → 0.605**, abstention **1.000 →
0.600**, and false extraction rises **0.000 → 0.137**; condition completeness
is 0.231 (real) vs 0.022 (oracle). Gold-passage recall@8 is **0.448**, so 16 of
29 eval items never saw the gold passage. The report separates
retrieved-but-extracted-wrongly failures from gold-not-retrieved failures.

Caveats stated with the numbers:

- The benchmark is **public** and was used during development; this is not a
  blind held-out estimate.
- **One model**, temperature 0, with observed run-to-run variance across
  repeats.
- The oracle arm is a **location oracle**, not a performance ceiling, and its
  evidence volume is much smaller than the BM25 block; the two arms are not
  interchangeable settings.
- No prompt, scorer, retrieval setting or gold answer was changed for the run.
- These are extraction results, not parameter identifiability or experimental
  validation.

## 4e. V2.5 formally closed with the exit criterion unmet (owner decision)

The V2.5 condition-extraction milestone is **closed, not passed**. The frozen
v27 arm (private v4, 30 items, 3 repeats) measured condition completeness
(association) **0.398 ± 0.020** against the ≥ 0.5 gate and false extraction
**0.067 ± 0.033** against 0.000. The criterion was never relaxed, no further
test-half run was performed, and no post-hoc threshold change was made.
Consequences and caveats:

- V2.6 (closed loop) remains **hard-gated on the closed-unmet V2.5 (D9)**;
  a closed-unmet V2.5 does not unlock it. Under the owner's explicit
  2026-12-21 override, a bounded, auditable SYNTHETIC demo has landed
  (`src/pybamm_closed_loop/closed_loop/`, `results/v2/closed_loop_demo/`,
  `parallm loop`) as software/workflow audit only — 5 parameters, 5
  iterations, 2 synthetic recalibrations, no registry writes. It is **not**
  scientific validation of the loop or its parameters and inherits this
  V2.5 evidence limitation: an automated loop over an unreliable condition
  layer would amplify errors.
- Root causes are recorded in `docs/issues/V2.5_exit_criterion_not_met.md`:
  extraction (not evidence) dominates the gap, an evidence-reachability
  ceiling caps the cell field at 0.333, and 3 repeats cannot demonstrate a
  0.000 false-extraction rate even in principle.
- Reopening V2.5 is a new milestone with explicit owner assignment and a
  pre-declared split and repeat count; the measured real-retrieval gap in §4d
  is the independent reason to treat the evidence layer as the bottleneck.

## 5. Scope, model, and parameter caveats

- Target demonstrator: PyBaMM DFN, Chen2020 (LG M50 graphite/NMC), isothermal
  298.15 K reference; pinned `pybamm==26.8.0.0`. Conclusions may not transfer
  to other chemistries, formats, models, temperatures, or degradation states.
- Chen2020 paper values vs the packaged PyBaMM parameter set differ in
  documented ways (e.g., tuned effective vs measured values, set extensions);
  see `docs/CHEN2020_DISCREPANCY_ANALYSIS.md`. Conflicts are preserved, not
  silently resolved.
- LLM output never overwrites scientific parameters without deterministic
  validation and explicit approval. Missing/unclear values remain unresolved.

## 6. Non-goals of this beta

No autonomous parameter invention, no fine-tuned electrochemistry LLM, no
claims of universal identifiability, no independent experimental validation,
and no real-data calibration in P5. P6–P8 (closed loop, fine-tuning, further
validation) are out of scope for this beta; the V2.6 bounded SYNTHETIC audit
demo landed under owner override is workflow audit only, not scientific
validation (§4e).
## 7. Committed artefacts still tied to older rubric versions

These files are historical and were **not** regenerated during the v4/v5 fix
rounds. Their numbers must not be read as evidence for the current rubric.

| Committed path | Recorded rubric / status |
|---|---|
| `results/v2/applicability/agreement.json` and `summary.md` | `rubric-v2`; the 0.958 expert-agreement figure comes from this run |
| `results/v2/applicability_v4a/agreement.json` and `summary.md` | `rubric-v2` (7-case PUBLIC set) |
| `results/v2/synthetic_validation/report.json` and `summary.md` | `rubric-v2` |
| `results/v03/param_set/parallm_chen2020_ext.json` | `rubric_version: NOT_RECORDED` on every dossier entry |
| `results/v03/param_set/manifest.json` | generated by `scripts/v03/build_param_set.py`; no gate approval (`PENDING_HUMAN_APPROVAL`) |
| `scripts/v03/build_param_set.py` | writes `rubric_version: NOT_RECORDED` (v03 artifact path, not the v4 assemble path) |

`docs/ROADMAP_V0.2.md`, `docs/V4A_MINI_BENCHMARK.md` and `CHANGELOG.md` also
contain "expert agreement" wording for those older runs. They are historical
records; the v4/v5 caveat above applies to all of them. Current decision counts
and the pending graphite-SiOx list are in `docs/STEP4_TRANSFER_REVIEW.md`.
