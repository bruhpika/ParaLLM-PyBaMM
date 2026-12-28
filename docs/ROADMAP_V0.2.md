# PARALLM v0.2 Roadmap — "Parameter Assembly" (proposal, 2026-11-08)

Status: **in execution; V2.5 formally closed (2026-12-13, exit criterion NOT
met).** V2.5 (evidence layer + verification pass + `not_stated` discipline) and
V2.1 (applicability rubric v2 + expert-agreement case set) are implemented;
see §2.9 for measured status. This document defines the intent, scope, exit
criteria and risks; the milestone plan follows the repository's incremental rule
(work one milestone at a time, only after explicit assignment).

Audience: **battery researchers already using PyBaMM/PyBOP** (the group that
actually has the parameter problem today).

---

## 1. Why v0.2 exists — the gap, stated honestly

v0.1 (P0–P5) delivers the *evidence pipeline*: ingest → retrieve → extract with
provenance → deterministic validation → provenance-tracked registry → synthetic
estimation/identifiability → literature benchmark with retrieval ablation. What
it does **not** deliver is the step a modeller actually needs next:

> **"Given literature, which value should *my* cell use, why, what were the
> alternatives, and which of these can I ever measure?"**

Today the project can tell you *what a paper says* (with a verified quote). It
cannot tell you *which paper applies to your cell*, cannot *resolve conflicts*,
and cannot *say which parameters your planned experiment can ever identify*.
Those are the missing ingredients, and they are where the differentiation lies
(competitive scan: `docs/POSITIONING.md`).

The v0.1 numbers that motivate this: value extraction 0.946, provenance 0.928,
false extraction 0.000 — but **condition completeness 0.116** and **no
independent experimental validation**. Conditions are not a cosmetic field;
without them a value cannot be matched to a target cell, which is exactly the
decision the next layer must make.

## 2. The core concept: the Parameter Assembly layer

For a **target cell + model + protocol**, assemble a defensible parameter set in
which every field carries evidence and a decision.

### 2.1 Per-parameter dossier — **the central scientific artifact**

The dossier, not the CLI and not an extraction interface, is the artifact of
this project. **A researcher must be able to defend every number in the
resulting PyBaMM parameter set using the dossier alone.** Required fields (all
mandatory; "not stated" is an acceptable value, silence is not):

| # | field | content |
|---|---|---|
| 1 | **selected parameter and units** | canonical parameter id, selected value, unit (and canonical value/unit) |
| 2 | **original literature value** | the value exactly as printed in the source, before canonicalisation |
| 3 | **verified quotation and page** | verbatim quote + document id + locator + page (when the archive has a real page structure) + verification state |
| 4 | **experimental conditions** | cell product, chemistry, format, temperature, SOC, protocol, as stated by the source |
| 5 | **alternative values and conflicts** | every competing value with its own source, method and conditions; conflicts are preserved, never dropped |
| 6 | **applicability rationale** | the rubric rules that fired, with their inputs, and the resulting score |
| 7 | **identifiability assessment** | observability of this parameter under the stated protocol (V2.3), or an explicit "not assessed" |
| 8 | **final recommendation** | the decision (`USE / FIX / CALIBRATE / MEASURE / REJECT / REVIEW`) and the next action |
| 9 | **human approval status** | who approved what, when, against which rubric version (or "pending") |

```
Negative particle diffusivity [m2.s-1]
  decision:         FIX at 3.3e-14 m2.s-1  (do not fit)              [1, 8]
  literature value: 3.3e-14 m2 s-1 (as printed)                     [2]
  quote/page:      "..." (Table V) — chen2020_jes_167_080534 p.9 — verified ✔   [3]
  conditions:      LG M50 21700, half-cell (Li counter), 298.15 K, 50 % SOC    [4]
  alternatives:    Laue 2021: 9.35e-15 (NMC111/graphite) → NOT APPLICABLE    [5]
                   Chen2020 set: 3.3e-14 (tuned at 1C) → applicable, method differs
  applicability:   chemistry 1.00 (same cell), method 0.60 (calibrated),      [6]
                   temperature 1.00 (298.15 K) → total 0.884
  identifiability: |S| = 0.011–0.048 over 0.5C–2C → UNOBSERVABLE              [7]
  recommendation:  fix at literature value; if accuracy needed, measure via GITT [8]
  approval:        pending human sign-off (rubric-v2)                          [9]
```

```
Negative particle diffusivity [m2.s-1]
  decision:       FIX at 3.3e-14  (do not fit)
  basis:          literature_derived — GITT, 25 °C, 50 % SOC | quote verified ✔ | doc+page recorded
  conflicts:      Laue 2021: 9.35e-15 (NMC111/graphite) → NOT APPLICABLE (chemistry ≠ target)
                  Chen2020 set: 3.3e-14 (tuned at 1C) → applicable, method differs (tuned vs measured)
  observability:  |S| = 0.011–0.048 over 0.5C–2C → UNOBSERVABLE under this protocol
  action:         fix at literature value; if accuracy needed, measure via GITT
  approvals:      [pending human sign-off]
```

### 2.2 Decision taxonomy (fixed set, no free-form invention)

| decision | meaning | typical trigger |
|---|---|---|
| `USE` | adopt this value for the target | applicability matches, best available evidence |
| `FIX` | adopt and hold constant (do not fit) | literature value + unobservable under protocol |
| `CALIBRATE` | free parameter for estimation | observable under protocol + adequate prior |
| `MEASURE` | not identifiable now; specify the experiment | unobservable + accuracy-critical |
| `REJECT` | exclude this candidate | inapplicable conditions, implausible, unverifiable quote |

### 2.3 The applicability rubric (auditable by construction)

Hand-set, deterministic, **no learned weights in v0.2**. Every decision records
*which rules fired and with what inputs*, so any user can re-derive or contest
it. Dimensions scored per candidate value against the target specification:

| dimension | example signal | source |
|---|---|---|
| chemistry match | NMC811 vs NMC111 vs LFP | value `conditions` + registry |
| format / geometry match | 21700 vs pouch vs coin | value `conditions` |
| temperature match | 25 °C vs 60 °C | value `conditions` |
| state of charge | 50 % SOC vs pristine | value `conditions` |
| method class | measured / fitted / calculated / assumed / tuned | value `kind` + `method` |
| evidence integrity | quote verbatim-verified, locator present, page present | provenance check (P5) |
| cross-source agreement | agreement across independent sources | registry `conflicts[]` |
| model applicability | scalar-declarable in PyBaMM, unit-convertible | registry `mapping.py` |

Rubric outputs: an ordered candidate list with a *reason string per candidate*
(never a bare number), plus the decision and its fired rules.

### 2.4 Human gate (mandatory, non-negotiable)

The assembly engine produces **decision support**, never autonomous parameter
writes. Registry mutation requires deterministic validation + explicit approval
(AGENTS.md rule 10). The gate is part of the artifact: `approvals[]` records who
approved what, when, and against which rubric version.

### 2.5 LLM boundary (unchanged, restated)

The LLM reads evidence and proposes; it never decides values. Every numeric
decision path (unit conversion, applicability scoring, identifiability,
calibration) is deterministic. This is a deliberate scientific stance, and it is
the axis on which we differ from the closest neighbour (see
`docs/POSITIONING.md`).

## 2.9 Execution status (2026-11-17)

| item | status | evidence |
|---|---|---|
| **V2.5** evidence layer (condition-aware window + document-level setup + table-aware chunking + top-k multi-window + verification pass + `not_stated` discipline + protocol context-scorer fix) | **implemented and measured; roadmap exit criterion (≥0.5 completeness, false extraction 0.000) NOT met — FORMALLY CLOSED 2026-12-13 (owner decision) at the frozen v27 arm 0.398 / 0.067; the criterion was never relaxed** | `literature/evidence.py`, `eval/benchmark_v4.py`; deterministic coverage on v3: temperature availability **0.108 → 0.838**, SOC **0.108 → 0.757**, chemistry **0.243 → 0.838**, method **0.649 → 1.000**. Private v4 (30 items, categories A–E, 3 CC BY papers, fixture not published), 3 repeats/arm, canonical run re-scored offline: condition-field accuracy **0.144 ± 0.016 (compact) → 0.294 ± 0.018 (expanded) → 0.310 ± 0.022 (v25)** [raw, pre-discipline: 0.165 / 0.300 / 0.320], value found 0.389 → 0.389 → 0.583. Scorer fix (2026-11-19): abstaining contexts no longer count as protocol claims (they were 94 of 110 invented claims) — invented rate now **0.067 → 0.200 → 0.058** (superseding 0.411 → 0.500 → 0.439) and the protocol field rises 0.607/0.619/0.743; the discipline pass still removes **none** of the residual (cue-anchored) inventions. The **association discipline** (2026-11-22, `eval/association.py`, opt-in `--discipline association`) fixes exactly that: value-local scope checks (table row + caption/column-header, or quote sentence + one adjacent condition sentence; document fallback only for temperature/cell/chemistry/format from explicitly global statements) cut the invented rate **0.108 → 0.044** on all 30 items (dev 0.096 → 0.022, test 0.120 → 0.067, rules frozen on dev, test evaluated once) with condition-field accuracy flat (0.249 → 0.254) and method accuracy up (0.51 → 0.58); `trace` stays default and reproduces the canonical numbers exactly. All v4 evidence modes are **oracle-located (probe window; NOT performance upper bounds)** (probe-based, not retrieval); real full-store BM25 recall is recall@1 0.300 / @3 0.867 / @5 0.900 / @10 1.000 (`results/v2/v4/retrieval_recall.md`), with the v4 LLM retrieval arm run 2026-12-13 (association: condition 0.481 ± 0.036, invented 0.089 ± 0.042, value 0.244 ± 0.016; completeness above the oracle window but value accuracy roughly halved — §7.3). The v3 real-retrieval LLM arm was run on 2026-11-28: value extraction 0.573 vs 0.968 oracle, false extraction 0.137 vs 0.000, recall@8 0.448 (`results/real_retrieval/REPORT.md`). Design + results: `docs/V2_PRIVATE_V4_BENCHMARK.md` |
| **V2.1** applicability & conflict engine (rubric v2: `cell_product` + `electrolyte` dimensions) | **implemented; expert-agreement benchmark run against owner-reviewed labels (2026-11-20); exit criterion met** | `assembly/` package (rubric, resolution, dossier, gate); over the real 96-record registry: 96 dossiers, 7 same-source conflicts all resolved to the source's operative value with the alternative preserved, 0 spurious escalations. Expert-agreement case set built (24 private cases, §3.1): decision agreement **0.958** (≥80% threshold met), 1 mismatch (`APP-AMB-exchange-current-density`, ambiguous class 1/2). Labels are **owner-reviewed** (`reviewed_by`/`reviewed_on` recorded; 24 reviewed, 0 drafted). Aggregates: `results/v2/applicability/` |
| **V2.2** dossier | **implemented (CLI + manifest + traceability check); traceability acceptance MET (96/96, 2026-11-22)** | `parallm assemble` (`cli.py`): 9-field dossiers → JSON + Markdown + approved-only PyBaMM export + reproducibility manifest; deterministic quote verification (**53/53 recorded quotes verify** against the archive); `check_traceability` flags values carried without a quote and without an explicit status flag — the 17 `LITERATURE_DERIVED` flags were closed on 2026-11-22 by backfilling verbatim quotes from the article PDF (`scripts/backfill_chen2020_quotes.py`, revision-logged, values untouched; article PDF sha256 owner-confirmed, licence verified CC BY-NC-ND 4.0 in the PDF text) |
| **V2.3** identifiability | **implemented; acceptance met** (P2 finding reproduced in the report) | `assembly/observability.py`: recorded P2 artifacts → per-parameter observability + fit/fix/measure action matrix + decision upgrades (CALIBRATE/MEASURE); 7/96 parameters assessed (6 CALIBRATE, 1 MEASURE/FIX), 89 explicitly `not_assessed` |
| **V2.4** synthetic end-to-end validation | **implemented; acceptance met** (prediction reproduced on 5/5 seeds) | `benchmarks/v2/run_synthetic_validation.py` + `results/v2/synthetic_validation/`: deliberate mismatch, held-out rates, positive/negative controls — held-out RMSE 4.4 ± 0.1 mV (baseline) → 1.1 ± 0.1 mV (positive control) → 4.4 ± 0.1 mV (negative control, no gain), stable across 5 seeds; labelled SYNTHETIC; figure `results/v2/synthetic_validation/heldout_rmse.png` |
| **V2.6** closed loop | **hard-gated on V2.5 (D9, unmet); bounded, auditable SYNTHETIC demo landed 2026-12-21 under the owner's explicit override — software/workflow audit only, not scientific validation of the loop or parameters** (see §4.2) | `src/pybamm_closed_loop/closed_loop/`, `parallm loop`, `results/v2/closed_loop_demo/`: 5 parameters, 5 iterations, hash-chained log, 2 synthetic recalibrations, `SYNTHETIC_DEMO_APPROVER`, no registry writes |
| **V2.7** productisation | **CI + packaging scaffolding landed; PyPI publish pending owner** (credentials + version decision) | `.github/workflows/ci.yml`: lint + test matrix on Python 3.10/3.11/3.12, ecosystem job (pybop stack on 3.12), and a package job (build sdist/wheel, install the wheel in a clean venv, smoke-test `parallm --help`). `pyproject.toml`: readme/license/classifiers/keywords added; `parallm` entry point verified from an installed wheel. CI excludes the `characterization`-tagged numeric gates (documented same-machine/same-venv baselines) and skips the private PyProBE sample when absent; pytest failures surface as check annotations. Docs site, examples gallery and the v4a mini-benchmark landed (`docs/V4A_MINI_BENCHMARK.md`) |

Note the sequencing consequence: V2.1's rubric consumes the evidence produced by
V2.5, so V2.1 is evaluated with the expanded evidence mode. V2.1 is now closed
(owner-reviewed labels, 2026-11-20). V2.5 is **formally closed with its exit
criterion unmet** (owner decision, 2026-12-13): the frozen v27 arm is
0.398 / 0.067 against the criterion (completeness ≥0.5 on v4, false extraction
0.000), which was never relaxed. Closure does **not** unblock V2.6 (§4.2):
reopening V2.5 requires a new milestone and explicit owner assignment.

## 3. Workstreams, exit criteria, dependencies

### 3.1 Headline scientific metric for v0.2: expert agreement

The primary scientific evaluation of the assembly layer is **agreement with
expert decisions on applicability and conflict resolution** — not extraction
accuracy. Metric definition:

- A labelled case set of ≥20 conflict/applicability situations, each with
  candidates drawn from the real registry / corpus (no invented values), an
  **expert decision** (drafted by the assistant, reviewed and owned by the
  project owner) and a rationale.
- The rubric's decision is compared with the expert decision:
  **agreement rate = matched decisions / cases**, reported overall and split by
  case class (`USE/FIX` vs `REVIEW`), with every mismatch listed.
- Threshold: **≥ 80 % overall** (V2.1 exit criterion) and no systematic failure
  mode in any single rubric dimension.

The set must contain **ambiguous** cases whose expert answer is `REVIEW`; a
rubric that never abstains would score well while being useless. Agreement is
reported with the status of the label set (drafted vs owner-reviewed); the
current set is **owner-reviewed (2026-11-20)**, and that status is stated
wherever the number appears.

| ID | Workstream | Scope | Exit criterion (measurable) | Depends on |
|---|---|---|---|---|
| **V2.5** | **Evidence engineering (P8′, replaces fine-tuning)** | Multi-window retrieval (top-k deduped passages, page ranges), table-aware chunking (header + body), condition-window expansion, optional verification pass gated by the deterministic quote checker | Condition completeness on the **private v4** materially above 0.116 (target ≥0.5) with false extraction still 0.000 | v0.1 retrieval + eval |
| **V2.1** | **Applicability & conflict engine** | Condition schema for values, deterministic rubric, decision taxonomy, rule-firing recorder, conflict resolution with preserved alternatives | Decides ≥20 conflict/applicability cases with rule-level rationale; **expert agreement ≥80 %** (headline metric, §3.1) | V2.5 evidence windows + v0.1 registry/provenance |
| **V2.2** | **Dossier & assembly report** | The per-parameter dossier (9 mandatory fields, §2.1) as the central artifact; set-level summary; JSON + Markdown + PyBaMM export | Reproducible report for the LG M50 target; **every field traceable to a verified quote or an explicit `assumed` flag**; every dossier contains all 9 fields | V2.1 |
| **V2.3** | **Identifiability assessment (observability join)** | Attach FIM/Sobol/profile-likelihood results per parameter; produce the fit/fix/measure action matrix | Dossier states per-parameter identifiability and action; reproduces the P2 finding (negative diffusivity unobservable ≤2C) | V2.2 + P2 artifacts |
| **V2.4** | **Synthetic end-to-end validation** | Protocol-faithful synthetic experiment with deliberate model/parameter mismatch: assemble → calibrate on one rate → validate on held-out rates; **negative control** (fit an unobservable parameter → validation degrades) | Held-out-rate error vs baseline reported; negative control reproduces as predicted. Labelled **synthetic**, never experimental | V2.2, V2.3, engine + calibration |
| **V2.6** | **Closed-loop refinement (P7)** | Parameter-targeted loop: dossier flags a field → targeted evidence request → retrieval → extraction → validation → approval → recalibrate → iteration log | Auditable end-to-end demo over ≥5 parameters, with a replayable iteration log | V2.2, V2.5 — **gate override recorded 2026-12-21 (owner instruction); V2.5 remains closed-unmet, see §4.2** |
| **V2.7** | **Productisation & community** | PyPI publish (`parallm-pybamm`), CI matrix (3.10–3.12), docs site, examples gallery, positioning doc, **applicability mini-benchmark (v4a)** | `pip install parallm-pybamm` works; CI green on the matrix; v4a published | all above (continuous) |

Effort guidance (for the owner, one working week ≈ 1 unit): V2.1 ≈ 2 units,
V2.2 ≈ 1.5, V2.3 ≈ 1, V2.4 ≈ 2, V2.5 ≈ 2, V2.6 ≈ 2, V2.7 ≈ 1.5 spread over the
release. One milestone at a time; each ends with tests, docs, and a commit.

### 3.2 External evidence for the V2.5 follow-up direction (checked 2026-11-17)

The measured V2.5 finding — a deterministic evidence-trace check removes
**none** of the invented conditions, because the invented number's token does
occur somewhere in the passage — was checked against the published
literature (full citations, non-comparability caveat and quoted findings:
`docs/V2_PRIVATE_V4_BENCHMARK.md` §9). Corroboration, summarised:

- Cross-context numeric contamination ("similar numerical data is presented in
  multiple contexts… leading to confusion or overwriting") is a **known LLM
  extraction failure mode** (Yaghi-group LLM comparison for synthesis-condition
  extraction).
- **Source-tracked, multi-stage extraction** — a companion source text per
  value plus iterative passes and a final confirmation pass — is the
  documented remedy for exactly this mis-attribution class (MetMINE, *RSC
  Digital Discovery* 2026; arXiv:2510.05142 report F1 ≈ 0.96 vs 0.869
  single-pass).
- Binding the **condition to its value** (not finding either one) is the
  recognised bottleneck for value+condition records (Phi et al., WASP 2025:
  hybrid pipeline 67.9 % F1 vs direct LLM 56.7 % on 5-ary tuples with a
  CONDITION slot).
- Whether our residual gap is an evidence-layer problem or an
  **extractor-capability problem** (we measured with a free-tier lite model,
  while frontier models reach ~0.6–0.8 on related tasks) is an open question;
  isolating it requires a controlled stronger-extractor re-run — an owner
  decision, not taken here.

These references **inform** the V2.5 follow-up scope (condition↔value
association, per-value source spans, confirmation pass); they are external
results on other tasks and are not evidence for our own numbers.

## 4. Sequencing and gates

```
V2.5 ──► V2.1 ──► V2.2 ──► V2.3 ──► V2.4 ──► V2.6 ──► V2.7 (continuous)
evidence  applic.  dossier  identif.  synth.   loop    product
   └─ conditions feed applicability ┘
```

Gate after each milestone: exit criterion met, tests added, docs updated, one
commit, explicit go/no-go from the scientific decision-maker.

**Order rationale (corrected 2026-11-08):** **V2.5 comes first.** The
applicability rubric scores *conditions* (chemistry, temperature, SOC, format);
building it before the evidence layer reliably supplies those conditions would
encode incomplete inputs into the decision logic — the rubric would penalise
correct values for metadata that the retrieval layer should have supplied. So:
fix the evidence (V2.5), then decide applicability (V2.1), then expose the
decisions as the dossier (V2.2), then make them scientifically meaningful
(identifiability V2.3, synthetic validation V2.4), and only then close the loop
(V2.6).

### 4.2 The closed loop is gated on V2.1–V2.5 (hard gate)

**D9 hard gate: V2.6 may not start** until V2.1, V2.2, V2.3 and V2.4 have all
met their exit criteria, the synthetic validation is stable across repeats, the
dossier has been reviewed by the scientific decision-maker on a real parameter
set, **and the V2.5 evidence-layer exit criterion has been met** (owner decision
2026-11-22: held until the V2.5 exit criterion closes). A bounded SYNTHETIC
workflow audit demo was later landed under the recorded 2026-12-21 owner
override (see below); the gate itself stays shut and V2.5 stays closed-unmet.

**Gate status (2026-12-13):** V2.1 ✅ (agreement 0.958 against
**owner-reviewed** labels, 2026-11-20), V2.3 ✅ (P2 finding reproduced in the
report) and V2.4 ✅ (prediction reproduced on **5/5 seeds** — repeat stability
confirmed). V2.2 ✅ (traceability **96/96** after the 2026-11-22 verbatim-quote
backfill from the owner-supplied article PDF). All four gate milestones now
meet their exit criteria. The V2.5 gate condition is **not satisfied**: V2.5
was formally closed on 2026-12-13 with its exit criterion unmet (frozen v27
arm 0.398 / 0.067 against ≥0.5 / 0.000; owner decision 2026-11-27 to stop
after v27).

**Owner override recorded (2026-12-21):** the project owner explicitly
instructed implementing V2.6 despite the unmet V2.5 gate ("v2.5 is hard u go
with v2.6 in pahse c..." / 2026-12-21). This override is documented here; it
does **not** reopen V2.5, does **not** change V2.5 thresholds/frozen results,
and does **not** present V2.5 as met. V2.6 work delivered under this override
is a bounded, auditable demo and must be interpreted with the V2.5 evidence
limitation still open.

Rationale: an automated loop that repeatedly retrieves evidence and recalibrates
an incorrect parameter is not a scientific instrument — it is an automated way of
producing incorrect results, faster and with more confidence. The human approval
gate (D6) keeps the loop honest; without a reliable, reviewable decision layer
underneath, the loop would amplify the very errors the project exists to
prevent.

## 5. Decisions taken (2026-11-08, by the project owner)

| # | Decision | Rationale | Revisit when |
|---|---|---|---|
| D1 | **Auditable, hand-set applicability rubric** (no learned weights in v0.2) | Determinism, reviewability, reproducibility; weights can be calibrated against the expert-labelled set later, with the rubric version recorded | v4a conflict set reaches a stable size |
| D2 | **LG M50 / Chen2020 only for v0.2** | Depth and honesty over breadth; multi-chemistry needs its own parameter sets and would dilute the assembly logic | v0.3 (see TODO below) |
| D3 | **No fine-tuning** (P8 → P8′ evidence engineering) | The bottleneck is evidence coverage/conditions, not model weights; no credible training corpus exists (37 expert items); fine-tuning is unauditable and risks the abstention safety property (v0.1 memory arm: 0.275 false extraction, 0.333 abstention) | a real labelled corpus (≥10³ extractions) **and** a private v4 exist |
| D4 | **No real-data-dependent claims** in v0.2 | Acquisition/licensing is unresolved; the audited LG M50 sample is ineligible (C/10 charge pOCV, ~32.3 °C, license UNRESOLVED) | an eligible dataset passes the T5 protocol + license audit |
| D5 | **Benchmark privacy** | v3 is public → it is a regression suite, not a held-out benchmark. v4 (and v4a answers) must be kept private until the corresponding release | release of each benchmark version |
| D6 | **Human gate mandatory** | Rule 10; assembly is decision support, never autonomous writes | never (unless the owner changes the project rules) |
| D7 | **LLM stays out of the numeric decision path** | Matches the project's identity and its closest-neighbour differentiation | never |
| D8 | **The per-parameter dossier is the central artifact** (9 mandatory fields, §2.1) | A researcher must be able to defend every number in the resulting PyBaMM parameter set from the dossier alone; the report/CLI is a rendering of the dossier, not the product | never |
| D9 | **V2.6 is hard-gated on V2.1–V2.5** (§4.2) | An automated retrieval/recalibration loop over an unreliable decision layer automates incorrect results | when V2.1–V2.5 exit criteria are met and the synthetic validation is stable (V2.5 closed 2026-12-13 **unmet**, so the gate stays shut) |
| D10 | **Expert agreement is a headline metric**, not a footnote | The assembly layer's value is measured by agreement with expert judgement, always reported with the status of the label set (drafted vs owner-reviewed) | when the label set is revised (current set owner-reviewed 2026-11-20) |

## 6. Explicitly out of scope for v0.2

- Fine-tuning / fine-tuned electrochemistry LLM (D3).
- Autonomous parameter writes without approval (D6).
- Multi-chemistry/format support beyond LG M50 (D2 → TODO).
- Claims of independent experimental validation (D4).
- Marketing language ("digital twin", "validated parameterization") before D4 is
  satisfied.
- Starting the closed loop before V2.1–V2.5 are reliable (D9).

## 7. TODO (carried into the queue, not v0.2 scope)

*Queue status (2026-12-28): `TODO.md` itself is fully closed; the entries below
are retained as the historical v0.2-out-of-scope queue with their current
statuses (open scientific/owner blockers remain open).*

1. **Multi-chemistry coverage (LFP/graphite, NMC811, Li-metal)** — needs its own
   parameter sets + applicability rules; highest-value v0.3 item. **Implemented
   (2026-11-27):** declarative `configs/v3/` target specs for LFP/graphite
   (`Prada2013`), NMC811/LG M50 (`ORegan2022`) and Li-metal/NMC (`Xu2019`), with
   all set names/OCP fields introspected from PyBaMM 26.8.0.0 and v0.2 LG M50
   behaviour unchanged (`docs/V3_CHEMISTRY_COVERAGE.md`). No `NMC811`-named set
   and no LMO set exist in the pinned install — recorded `UNRESOLVED`, not
   fabricated.
2. **Experimental dataset acquisition & licensing** — Chen2020 traces (author
   request), public LG M50 multi-rate sets; blocks the experimental-validation
   claim. Still blocked (D4): no dataset satisfies T6.
3. **Observables beyond voltage** — forward EIS, OCV-vs-SOC, dQ/dV, GITT-D, to
   improve identifiability structurally. **Implemented (2026-11-27):**
   `pybamm_engine/observables.py` + `multi_observable_fim` + forward benchmark
   (`docs/FORWARD_OBSERVABLES.md`, `results/observables/`), all PyBaMM 26.8.0.0
   API signatures verified by introspection. Voltage-only calibration path is
   deliberately unchanged; connecting observables to calibration objectives
   needs separate approval.
4. **First-party parameter set** ("ParaLLM-Chen2020-ext") from the 16 documented
   discrepancy families, with per-field provenance. **Implemented as a candidate
   artifact (2026-11-27):** 11 numeric discrepancy families **plus** 16
   set-extension families = 27 fields (see
   `docs/FIRST_PARTY_PARAMETER_SET.md`). Not an approved/exportable PyBaMM set:
   no gate, no registry writes, no set registration (rule 10).
5. **PyPI release + CI + docs site + examples gallery.** CI/docs/gallery landed;
   PyPI publish pending owner credentials + version decision.
6. **Experimentation with a small local model** (optional, only if D3's revisit
   condition is met).
7. **Observable-augmented observability diagnostic for negative diffusivity**
   (**implemented 2026-11-27; protocol-corrected flip to OBSERVABLE; joint
   three-parameter collinearity check passed; decision unchanged**). Asked
   whether GITT-D and/or EIS change the observability
   verdict for `neg_particle_diffusivity` — documented `UNOBSERVABLE` from
   voltage-only ≤2C (mean |normalized sensitivity| 0.011 / 0.021 / 0.048, all
   < 0.05). Landed `benchmarks/observables/diffusivity_multi_observable_fim.py`
   + `configs/v03/observable_identifiability.yaml`; finite-difference
   observable Jacobians using the verified `pybamm_engine/observables.py`
   curves fed into the landed `multi_observable_fim` with declared
   per-observable noise; SYNTHETIC-labelled artifacts in
   `results/observables/diffusivity_multi_observable_fim.{json,md}`.
   **Result (after two disclosed corrections):** the verdict flips to
   `OBSERVABLE` (low-SOC GITT pulse drop mean |S| 0.082, sqrt(t) slope 0.100
   clear the 0.05 bar), but the corrected **true** SE reduction from adding
   GITT + EIS is only **1.007×** (3.42 % → 3.39 %): the flip is carried by the
   per-block |S| limb, not by added precision. The diagnostic makes no
   dossier write (AGENTS.md rule 10); see the owner decision below. The
   committed baseline reproduces exactly
   (Δ = 0.0 at 0.5C/1C/2C).
   **Correction 1 (protocol):** the first run used the PyBaMM default 100% SOC,
   where the graphite OCP is flat; its "no flip" conclusion was a protocol
   artefact. The committed protocol is 20% SOC / 0.2C, validated against the
   3.0 V cutoff; `gitt_protocol_warnings()` flags full-charge runs and an
   integration test pins the corrected signal.
   **Correction 2 (units):** the first two runs divided dimensionless
   sensitivities by a noise in volts, scaling every implied SE by its
   observable's `y_scale` (old figures 9.029e4 → 1.796e5, "1.41×" and
   "0.236 %" were wrong). The FIM now uses raw sensitivities against noise in
   observable units, and GITT feature noises are propagated from the 1 mV
   per-sample noise (drop √2·σ, sqrt(t) slope σ/√Sxx). The classification
   verdict survives; the information-gain claim does not.
   **Joint collinearity check (same milestone, corrected):** `D_neg`, `j0_neg`
   and `D_e` freed together give a `D_neg` marginal relative SE of **0.0452**
   (single-parameter 0.0339; variance inflation **1.78**), correlations 0.36 /
   −0.655 / −0.657, all below the declared 0.9 warning; classification
   `OBSERVABLE` with only 0.5 percentage points of margin against the 5 % rule.
   Voltage-only joint misses the SE limb by 0.04 pp (0.0504) and the |S| limb
   (0.0476); GITT features alone leave `D_neg` at ±125 %. A 0.5–5 %
   finite-difference sweep is stable (SE deviation <0.9 %). Artifacts:
   `results/observables/joint_diffusivity_fim.{json,md}`.
   **Recovery dry-run (synthetic, gates 2/3 machinery):** joint least squares
   on §2.7 GITT raw voltage recovers `j0_neg` (z = 0.23) but `D_neg`/`D_e`
   fail the multi-start spread rule (shallow valley, ρ = −0.90); the `D_neg`
   profile is closed at [0.35, 0.82] (95 %) — bounded, not pinned
   (`results/observables/diffusivity_gitt_recovery.{json,md}`).
   **Limits:** only three parameters are free, function-valued parameters are
   perturbed by a constant multiplier (their form is assumed known), and this
   remains a local synthetic FIM, not identifiability proof; GITT features
   include ohmic/kinetic overpotential; rules 7/8 apply. EIS remains a verified
   PyBaMM 26.8.0.0 formulation limitation (positive control ~0.37 from kinetics
   vs ~8e-5 from 100× diffusivity), pinned by an integration test.
   **Diagnostic only:** no calibration-objective change, no registry write, no
   decision change (AGENTS.md rule 10; `docs/FORWARD_OBSERVABLES.md`).
   **Deliverables (2026-11-27):** the measurement specification for an
   experimental GITT dataset (`docs/EXPERIMENTAL_DATA_REQUIREMENTS.md` §2.7)
   and the owner decision package for `MEASURE` vs `CALIBRATE`
   (`docs/D_NEG_ACTION_DECISION.md`). **Owner decision (2026-11-27): option C —
   conditional `CALIBRATE`**; at that date the action was `MEASURE` and was to
   stay unchanged until a §2.7 dataset, a synthetic joint recovery, a
   closed profile likelihood and a pre-declared data split are all recorded.
   Those prerequisites remain pending, so the
   deterministic observability join is unchanged and no dossier write occurs
   (AGENTS.md rule 10): `results/sensitivity/assembly_lgm50/report.json`
   records `neg_particle_diffusivity` as decision `FIX`, identifiability
   `UNOBSERVABLE`, action `FIX`.

## 8. Risk register

| risk | likelihood | impact | mitigation |
|---|---|---|---|
| Applicability rubric encodes our own bias | medium | high | rule-firing transcript + expert agreement metric (V2.1) + human override |
| Benchmark overfitting (v3 public) | high | medium | private v4; v4a answers withheld; report dev/eval separately (D5) |
| Scope creep into multi-chemistry | medium | medium | D2 gate; new chemistry requires a new milestone assignment |
| Synthetic validation mistaken for experimental | medium | high | labelled "synthetic" in every artifact; docs/SCIENTIFIC_LIMITATIONS updated at release |
| Assembly report becomes a "black box" | low | high | every field traceable to a quote; no unexplained decisions |
| v0.1 evidence quality limits everything upstream | medium | medium | V2.5 before the report; conditions become load-bearing |

## 9. Naming reconciliation (housekeeping)

Two phase vocabularies co-exist and confuse readers:

- **PRD phases**: P0…P8 — the original plan (P6 = literature extraction,
  P7 = closed loop, P8 = fine-tuning study).
- **Shipped milestones** (git history, v0.1 release notes): P0…P5 —
  baseline → ecosystem audit → estimation/identifiability → literature &
  provenance → LLM evaluation → reliability/v3 benchmark/ablation.

From v0.2 onward, releases are described as **v0.x feature sets**; PRD phase
names are retained only in local-only planning archives. Mapping table:

| PRD phase | shipped as | v0.2 status |
|---|---|---|
| P0 baseline | milestone P0 | done (v0.1) |
| P1 registry | milestone P1/P3 | done (v0.1) |
| P2 synthetic | milestone P2 | done (v0.1) |
| P3 inverse estimation | milestone P2 | done (v0.1) |
| P4 identifiability/UQ | milestone P2 | done (v0.1) |
| P5 experimental validation | — | **blocked** (D4) |
| P6 literature extraction | milestones P3–P5 | done (v0.1) |
| P7 closed loop | **V2.6** | bounded SYNTHETIC audit demo landed under owner override (2026-12-21); V2.5 gate still unmet, not scientifically validated (§4.2) |
| P8 fine-tuning study | **P8′ = V2.5** (evidence engineering) | replanned (D3) |
