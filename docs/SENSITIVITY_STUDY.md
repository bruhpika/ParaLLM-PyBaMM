# Parameter Sensitivity Study (±5% one-at-a-time screen)

Phase: sensitivity screen (M1 + M2). Question: **which Chen2020 parameters
move the DFN terminal voltage by more than the numerical noise floor at the
configured use conditions?**

**Rule 7/8 compliance:** a sensitivity is not an estimate, not an identifiability
proof and not experimental validation. Everything here is **model-generated
(SYNTHETIC)**: there is no experimental data in this study (policy D4,
`docs/ROADMAP_V0.2.md`).

## 1. Method

For every parameter θᵢ of the installed `pybamm.ParameterValues("Chen2020")`
(93 keys → **86 numeric scalars + 6 function-valued keys**, verified by
introspection against PyBaMM **26.8.0.0**) the DFN terminal voltage is
simulated at θᵢ(1±0.05), one parameter at a time:

- **Elasticity** (dimensionless, matches the committed P2 convention so
  rankings stay comparable with `results/p2/diffusivity_feasibility`):

  ```
  S(t) = (y₊(t) − y₋(t)) / (2 · rel · std(y₀)),   rel = 0.05
  ```

  Function-valued parameters (OCP, exchange-current density, electrolyte
  transport) are perturbed by scaling their **output in memory** (study-only
  device; reported values are never overwritten).

- **Conditions:** 0.5C, 1C and 2C galvanostatic discharges (the same windows
  as the P2 feasibility study), 24 query times each.
- **Numerical noise floor:** a duplicate baseline (zero-perturbation control)
  is solved per condition. A parameter counts as *sensitive* only when its
  combined mean |S| exceeds **3×** the largest duplicate-run noise floor.
- **Ranking / redundancy:** the sensitivity matrix (rows = concatenated query
  times across conditions, columns = parameters) is column-normalised and
  analysed with **pivoted QR** for numerical rank and correlated/redundant
  parameters; pairwise correlation is reported for the top ranks.
- **Rank stability:** per-condition rankings are compared for the top
  parameters.

## 2. Reproduction

```bash
# Fast software tests (unit + integration; benchmark/characterization excluded)
.venv/bin/python -m pytest -q -m "not benchmark and not characterization"

# Sensitivity screen (writes results/sensitivity/sensitivity_oat/)
.venv/bin/python benchmarks/sensitivity/oat_screen.py \
    --config configs/p2/sensitivity_oat.yaml --out results/sensitivity

# Re-run over an existing report
.venv/bin/python benchmarks/sensitivity/oat_screen.py \
    --config configs/p2/sensitivity_oat.yaml --out results/sensitivity --force

# Staged parametrization (M3; needs PyBOP -> ecosystem env)
.venv-ecosystem312/bin/python benchmarks/sensitivity/staged_fit.py \
    --config configs/p2/staged_fit.yaml --out results/sensitivity

# M3 integration test (ecosystem-gated; skipped without PyBOP)
.venv-ecosystem312/bin/python -m pytest -q tests/integration/test_staged_fit.py

# Staged recovery extension covering all 14 CALIBRATE parameters (SYNTHETIC;
# core env is sufficient — scipy only)
.venv/bin/python benchmarks/sensitivity/staged_fit_extension.py \
    --config configs/p2/staged_fit_extension.yaml --out results/sensitivity

# Extension software test (unit + integration smoke)
.venv/bin/python -m pytest -q tests/unit/test_staged_extension.py \
    tests/integration/test_staged_fit_extension.py
```

Artifacts: `results/sensitivity/sensitivity_oat/`
(`report.json`, `sensitivity_ranking.png`, `sensitivity_heatmap.png`,
`sensitivity_correlation.png`). Runtime ≈ 145 s on the reference machine
(558 DFN solves; no parallelism, deterministic).

Library code: `src/pybamm_closed_loop/calibration/sensitivity.py`
(inventory + screening arithmetic) and
`src/pybamm_closed_loop/pybamm_engine/sensitivity_runs.py`
(all PyBaMM interaction for the screen, per AGENTS.md).
Tests: `tests/unit/test_sensitivity.py` (29),
`tests/integration/test_sensitivity_screen.py` (1, end-to-end smoke).

## 3. Results

- **Noise floor: exactly 0.0** on all three conditions (the IDAKLU double
  precision solve is deterministic), so the 3× threshold collapses to
  "any non-zero response". The ranking, not the threshold, is the signal here.
- **Errors: none.** All 92 parameters perturbed successfully in all
  conditions (a failed perturbation is recorded per parameter and excluded
  from the combined matrix, never silently dropped).
- **Combined QR rank: 33 of 92** — 59 parameters add no independent direction
  once the sensitive set is spanned (structurally redundant or strongly
  correlated under voltage-only observation). These are candidates to **fix**
  at literature values rather than fit.
- **Sensitive above noise floor: 35** of 92. **57 parameters have exactly
  zero sensitivity** in this configuration.

### 3.1 Top 30 by combined mean |elasticity|

| # | parameter | mean \|S\| | category |
|---:|---|---:|---|
| 1 | Positive electrode OCP [V] | 58.14 | thermodynamic |
| 2 | Ambient temperature [K] | 8.72 | thermal |
| 3 | Maximum concentration in positive electrode [mol.m-3] | 7.50 | thermodynamic |
| 4 | Initial concentration in positive electrode [mol.m-3] | 4.89 | thermodynamic |
| 5 | Electrode height [m] | 4.33 | geometry |
| 6 | Electrode width [m] | 4.33 | geometry |
| 7 | Number of electrodes connected in parallel to make a cell | 4.33 | geometry |
| 8 | Nominal cell capacity [A.h] | 4.31 | other |
| 9 | Positive electrode active material volume fraction | 2.59 | geometry |
| 10 | Positive electrode thickness [m] | 2.27 | geometry |
| 11 | Positive particle radius [m] | 1.77 | geometry |
| 12 | Maximum concentration in negative electrode [mol.m-3] | 1.38 | thermodynamic |
| 13 | Negative electrode OCP [V] | 1.33 | thermodynamic |
| 14 | Initial concentration in negative electrode [mol.m-3] | 1.18 | thermodynamic |
| 15 | Negative electrode Bruggeman coefficient (electrolyte) | 0.98 | transport |
| 16 | Positive particle diffusivity [m2.s-1] | 0.77 | transport |
| 17 | Negative electrode active material volume fraction | 0.68 | geometry |
| 18 | Electrolyte diffusivity [m2.s-1] | 0.65 | transport |
| 19 | Negative particle radius [m] | 0.64 | geometry |
| 20 | Negative electrode exchange-current density [A.m-2] | 0.63 | kinetic |
| 21 | Positive electrode porosity | 0.63 | geometry |
| 22 | Negative electrode porosity | 0.62 | geometry |
| 23 | Positive electrode Bruggeman coefficient (electrolyte) | 0.56 | transport |
| 24 | Initial concentration in electrolyte [mol.m-3] | 0.46 | thermodynamic |
| 25 | Thermodynamic factor | 0.40 | transport |
| 26 | Cation transference number | 0.38 | transport |
| 27 | Negative electrode thickness [m] | 0.34 | geometry |
| 28 | Electrolyte conductivity [S.m-1] | 0.26 | transport |
| 29 | Positive electrode exchange-current density [A.m-2] | 0.23 | kinetic |
| 30 | Separator porosity | 0.16 | geometry |

Remaining sensitive parameters (31–35): Separator Bruggeman coefficient
(electrolyte) 0.115, Positive electrode conductivity 0.101, Separator
thickness 0.082, **Negative particle diffusivity 0.0267**,
Negative electrode conductivity 0.0001.

Category breakdown of the top 20: geometry 8, thermodynamic 6, transport 3,
thermal 1, other 1, kinetic 1.

### 3.2 Consistency with the committed P2 findings

The screen **independently reproduces** the P2 feasibility verdicts
(`docs/PARAMETER_SELECTION.md`):

- **Negative particle diffusivity** is the weakest sensitive parameter
  (0.0267), consistent with the recorded UNOBSERVABLE verdict from voltage at
  ≤2C (mean |S| 0.011–0.048 in P2).
- **Positive particle diffusivity** (0.77) and **electrolyte diffusivity**
  (0.65) rank well above it, matching P2's "observable / good candidate".
- Both exchange-current densities rank below the diffusivities, consistent
  with the recorded strong negative-D ↔ negative-i0 correlation.

### 3.3 Rank stability

Top-4 ranks are stable across all three conditions (Positive OCP #1, Ambient
temperature #2, Positive max concentration #3 everywhere); the first swaps
appear at rank 4–8 (e.g. positive initial concentration 4→8, parallel-electrode
count 7→4). No top-10 parameter leaves the top 10 in any condition.

### 3.4 Zero-sensitivity parameters (57)

These are **not physically insensitive**; they have **no effect on the
terminal voltage in this configuration** because the default DFN does not use
them: SEI / LAM / EC-diffusion parameters (no aging options are enabled),
thermal parameters (isothermal default), current-collector thickness/conductivity,
voltage cut-offs beyond the fixed-duration step, and `Current function`.
A zero here means *"not exercised by this model configuration"* and must not
be read as *"unimportant for the cell"*.

## 4. Interpretation and limitations

1. **Screening, not estimation.** The ranking identifies which parameters
   *move the output*; it does not identify which can be *recovered* from data.
   Identifiability still requires the FIM/profile/bootstrap/Sobol diagnostics
   in `calibration/identifiability.py` (rule 7).
2. **Synthetic only.** No experimental data is used or implied (D4). The
   screen is a model-configuration statement, not a cell measurement.
3. **Single model configuration.** Sensitivities are conditional on the
   default DFN (no aging options, isothermal, `VAR_PTS` default mesh). Enabling
   SEI/plating/mechanics or changing the mesh changes the zero set and can
   change ranks.
4. **Voltage-only, one observable.** Adding EIS/OCV/dQ-dV/GITT features
   (`pybamm_engine/observables.py`) would change which parameters are visible;
   that combination study is a separate deliverable.
5. **±5% is a local linearisation.** Large parameters (e.g. OCP scaling) can
   dominate; the ranking is order-of-magnitude guidance, not a precision claim.
6. **Redundancy is protocol-dependent.** The QR rank 33/92 is for these three
   discharge windows; other protocols can change which parameters become
   separable.

## 5. Next steps

- **Staged fit (M3): implemented — see §6.**
- **Decision join: implemented — see §7.** The screen now feeds
  `assembly/observability.py` / dossiers (opt-in via
  `parallm assemble --sensitivity-report`); rule-10 approval given by the
  project owner.

## 6. Staged parametrization (M3)

Benchmark: `benchmarks/sensitivity/staged_fit.py`
(config `configs/p2/staged_fit.yaml`; artifacts
`results/sensitivity/staged_fit/{report.json,summary.md}`; test
`tests/integration/test_staged_fit.py`, ecosystem-gated — run under
`.venv-ecosystem312` because Stage B uses PyBOP).

Implements the professor's staged method on **model-generated** data with a
deliberately offset synthetic truth (multiplicative offsets recorded in the
config: thermo ×0.95/×1.05, D_pos ×1.10; the negative diffusivity is
deliberately **not** offset — it stays nominal, per the fix-insensitive-params
method). Recovery error is measured against that declared truth.

| stage | what | result |
|---|---|---|
| **A** | geometry fixed (not fitted) | 19 geometry parameters held at installed/registry values, decision `FIX` |
| **B** | thermodynamics at C/20 (43200 s, 100 %→~40 % SOC), PyBOP multi-start | `Maximum concentration in positive electrode` **0.23 %**, `Initial concentration in positive electrode` **0.28 %** rel. error |
| **C** | transport scale-factors from low-SOC GITT **rest-relaxation features** (thermo-insensitive), thermodynamics held at Stage-B result, scipy `least_squares` | D_pos scale **0.994** (truth 1.100, 9.6 %, multi-start spread 1.003); D_neg **0.913** (truth 1.000, 8.7 %, spread 1.095 — less pinned) |
| **D** | held-out 0.5C/1C/2C validation | baseline **43.76 mV** → staged **4.25 mV**; +unobservable D_neg **4.20 mV** |

**Stage D verdicts (all reproduced):**

- `sensitive_improves_held_out`: **True** — fitting the screen's sensitive
  parameters cuts held-out RMSE 43.8 → 4.25 mV (≈10×), well past the 1 % rule.
- `unobservable_adds_nothing`: **True** — adding the poorly-constrained D_neg
  changes held-out by **−0.045 mV, far below the declared 2 mV noise floor**.
- `prediction_reproduced`: **True**.

This independently confirms the screen's headline finding: **fitting the
unobservable negative particle diffusivity does not improve held-out
validation**, while fitting the sensitive set does.

### 6.1 Engineering findings (reproducible)

1. **Multi-start is required for Stage B.** A single nominal start stalls in a
   shallow region (4–6 % error); three declared starts reach 0.04–0.32 % with a
   ~10× lower cost. All starts are recorded in the report.
2. **PyBOP's finite-difference gradient is unreliable at diffusivity
   magnitudes (~1e-15).** Fitting the raw diffusivity through
   `calibration/fitting.py` collapsed to the lower bound. Stage C therefore fits
   **multiplicative scale factors** (order-1) with `scipy.optimize.least_squares`
   — the same device the repo's own `diffusivity_gitt_recovery.py` uses.
3. **Raw-voltage GITT fitting is hypersensitive to thermodynamic accuracy.**
   With thermodynamics at the exact truth D_pos recovers to 4.8 %; with a ~5 %
   thermo error the fit collapses to the bound. Stage B's ~0.3 % accuracy is
   therefore load-bearing.
4. **Rest-relaxation features remove the thermo sensitivity.** During a rest
   the current is zero, so the OCV (thermodynamics) is constant and cancels in
   `V(t) − V(t_rest_start)`; only the diffusion relaxation remains. Fitting
   these features instead of raw voltage improves D_pos recovery from
   **16 % → 9.6 %** and improves held-out staged RMSE from **6.5 → 4.25 mV**.
   The residual 9.6 % is **measurement-noise-limited** at the declared 2 mV
   over 5 pulses (the multi-start spread is 1.003, i.e. the fit is tightly
   pinned — the offset is a single-noise-realization effect, not instability);
   √t-slope features give the same result, confirming the noise limit rather
   than a feature deficiency.
5. **Joint thermo+diffusivity fitting is worse, not better.** Freeing the
   thermodynamics alongside D_pos in raw GITT lets them trade off (lower cost,
   D_pos error 36 %): the raw voltage cannot separate them. This is why Stage C
   fixes thermodynamics and uses thermo-insensitive features.

### 6.2 Limitations

- Synthetic only; recovery against a declared truth is a method check, not
  identifiability (rule 7) or experimental validation (rule 8).
- Stage C's D_pos precision (9.6 %) is noise-limited at the declared 2 mV /
  5-pulse protocol; lower noise or more pulses would tighten it.
- The negative diffusivity is not offset in the truth (nominal), so its
  "recovery" is near nominal by construction; the meaningful negative-control
  signal is that its estimate is less pinned (spread 1.095) and applying it
  changes held-out by only 0.045 mV (below noise).
- Each diffusivity is fitted separately so the positive/negative controls stay
  isolated; a joint fit exposes their correlation (finding 5).
- No registry record or dossier decision is changed by M3 itself (rule 10);
  the screen→dossier join is a separate opt-in step (§7).

## 7. Decision join (screen → dossiers)

The M2 screen now feeds the assembly layer's identifiability field (dossier
field 7), **opt-in** and rule-10-gated:

- `assembly/observability.py::load_observability_from_screen` reads a
  `sensitivity_oat/report.json` and applies the **same**
  `SENSITIVITY_OBSERVABILITY_THRESHOLD = 0.05` as the P2 study (the screen uses
  the identical normalisation `S = (y₊ − y₋)/(2·rel·std(y₀))`, so its
  `mean_abs_elasticity` is directly comparable to P2's
  `mean_abs_normalized_sensitivity`). A parameter is `UNOBSERVABLE` only when
  **every** screened condition is below the threshold; a failed perturbation
  (`null`) is never classified.
- `merge_observability` gives the recorded **P2 artifacts precedence** and lets
  the wider screen fill only the parameters P2 never assessed — accepted P2
  results are never overwritten.
- `parallm assemble --sensitivity-report <path>` wires the join in (recorded
  in `manifest.json` under `observability.sensitivity_report`). Without the
  flag behaviour is unchanged.

Measured on the real registry + screen (LG M50 target):

| | assessed | CALIBRATE | FIX | not_assessed |
|---|---:|---:|---:|---:|
| P2 only (default) | 7 | 6 | 1 | 89 |
| + sensitivity screen | 92 | 33 | 59 | 4 |
| + fix overrides (geometry/operating) | 92 | **19** | **73** | 4 |

The screen independently reproduces P2's classifications where they overlap
(negative diffusivity 0.011/0.021/0.048 → `UNOBSERVABLE`; positive diffusivity
and both volume fractions → `OBSERVABLE`), and assesses 85 parameters P2 left
`not_assessed`. Zero-sensitivity parameters are labelled *"not exercised by
this model configuration"* rather than presented as physically insensitive.

### 7.1 Fix overrides — observable ≠ should-fit

`apply_fix_overrides` (CLI `--fix-overrides <canonical-id>`, repeatable)
forces listed parameters to `FIX` **regardless of observability**: directly
measurable **geometry** and **operating conditions** are held at their measured
values rather than estimated from voltage, even though the screen shows them to
be voltage-observable. This encodes the professor's staged method (fix geometry
first) and COBRAPRO (fix A/l/eps/R/brugg from measurement). The override is
recorded as a `fix_override` rule in each dossier's transcript and in the
manifest — it never writes a value (rule 10).

For this run, 20 ids were overridden (14 were `CALIBRATE`, 6 already `FIX`),
moving the action matrix from 33/59 to **19 CALIBRATE / 73 FIX**
(4 `not_assessed`). The resulting fit candidates contain **no geometry and no
ambient temperature** — only thermodynamic, kinetic and transport parameters,
which is the method's intent. The dossier `next_step` for an
observable-but-fixed parameter says *"fix at the measured value and do not
fit"* rather than the unobservability text (honest labelling).

**Fit candidates (19 action-`CALIBRATE`):** `pos/neg_electrode_ocp`,
`pos/neg_max_concentration`, `pos/neg_initial_concentration`,
`nominal_cell_capacity`, `initial_electrolyte_concentration`,
`neg/pos_bruggeman_electrolyte`, `cation_transference_number`,
`thermodynamic_factor`, `electrolyte_conductivity`, `electrolyte_diffusivity`,
`pos_electrode_conductivity`, `pos_particle_diffusivity`,
`neg/pos_exchange_current_density`. (5 of these were `decision=REVIEW` and are
resolved to `USE` baseline in §7.2; 14 remain `decision=CALIBRATE` for staged
calibration; 4 parameters — activation energies and reaction rates — are
outside the screen's scalar inventory and stay `not_assessed`.)

Rule 10 / D6: this is decision **support** — the join is opt-in, every
assessment carries its rule-firing transcript and source artifact, and no
value is written to the registry. The exported PyBaMM set still requires gate
approval.

### 7.2 Human resolution of the 52 REVIEW dossiers

All 52 `REVIEW` decisions were resolved by the owner (`reviewer: bruhpika`,
2026-12-26) in `results/sensitivity/assembly_lgm50/resolution.json`; each
record is bound to its dossier by `binding_sha256` and the resolution file hash
is recorded in `manifest.json` (`resolutions.n_resolved = 52`):

- **5 sensitive fit-list parameters → `USE`** at the Chen2020/LG M50 operative
  baseline: `pos_initial_concentration`, `nominal_cell_capacity`,
  `neg_max_concentration`, `neg_initial_concentration`,
  `initial_electrolyte_concentration`. `neg_max_concentration` explicitly
  adopts **33133 mol·m⁻³** (operative) and preserves the same-source
  calculated 29583 alternative as a recorded conflict (not dropped).
- **47 → `FIX`**: measurable geometry/material (`pos_particle_radius`,
  `separator_porosity`), assumed charge-transfer coefficients (0.5), the LG M50
  voltage window (2.5–4.2 V) and zero-sensitivity defaults — re-review the
  SEI/thermal subset if those model options are enabled later.

Resulting dossier decisions: **9 `USE` / 73 `FIX` / 14 `CALIBRATE` /
0 `REVIEW`** (the 4 `not_assessed` parameters already carried `USE`). The 5
resolved `USE` parameters remain action-`CALIBRATE` because they are
voltage-observable: `USE` adopts the baseline now, and refinement belongs to
the staged calibration workflow, not to this resolution. `apply_resolutions`
now also updates `recommendation.next_step` so a resolved dossier no longer
reports "unresolved".

No registry value is written (rule 10). `gate.pending.json` is the fail-closed
template (82 hash-bound entries, 73 FIX + 9 USE); the 14 `CALIBRATE` decisions
remain non-exportable until calibrated and approved. The gate was then approved
by the owner — see §7.3.

### 7.3 Human gate approval and first approved export (2026-12-26)

After reviewing the gate sheet (`gate.review.md`), the resolutions and the
sensitivity artifacts, the owner approved all 82 exportable decisions
(9 `USE` + 73 `FIX`) in a live session on **2026-12-26**
(`gate.approved.json`: approver `bruhpika`, real ISO timestamp, per-entry
reason recorded; `gate.pending.json` left untouched as the fail-closed
template). Re-running `parallm assemble` with the identical arguments plus
`--gate gate.approved.json` reproduced the dossiers **byte-identically**
(the binding hashes all re-verified) and the export unblocked:

- `n_exported = 82`, `blocked = 0` (`pybamm_export.json`).
- `lgm50_approved_parameters.json` — all 82 approved canonical values,
  `approved_only: true`, with 2 recorded limitations (literature-fit origin
  for `neg_max_concentration` / `neg_particle_diffusivity` without a
  recorded calibration report).
- `lgm50_approved_parameters.py` — 78 PyBaMM-mapped scalar keys, every key
  verified against the installed Chen2020 parameter set; function-valued
  parameters are never coerced to numbers (hence 82→78).

This is an **approved baseline export** (Chen2020 operative values with
recorded provenance), not a calibrated or validated parameter set: the 14
`CALIBRATE` decisions are still excluded by design, and the export's
limitations travel with the artifact (rules 7–9).

## 8. Numerical convergence (mesh & solver tolerances)

Benchmark: `benchmarks/sensitivity/convergence_check.py`,
config `configs/p2/convergence.yaml`,
artifacts `results/sensitivity/convergence_check/{report.json,summary.md,traces.json}`,
integration test `tests/integration/test_convergence_check.py`.

Declared before running: reference = 80 points in every 1D domain with
`IDAKLUSolver(rtol=atol=1e-8)`; ladder = PyBaMM-default DFN mesh (20 points) +
default solver, 30/40/60-point meshes, and a `tol_tight` level (20-point mesh
+ `rtol=atol=1e-8`) that isolates solver tolerance. Acceptance thresholds vs
reference: trace RMSE ≤ 0.5 mV and max |ΔV| ≤ 2 mV; elasticity
|ΔS| ≤ max(0.005, 5 %·|S_ref|).

| condition | default RMSE / max (mV) | mesh_40 | mesh_60 | tol_tight | first pass |
|---|---:|---:|---:|---:|---|
| 0.5C discharge | 1.07 / 4.95 | 0.26 / 1.19 | 0.07 / 0.31 | 1.08 / 4.95 | mesh_40 |
| 1C discharge | 1.93 / 8.53 | 0.46 / 2.00 | 0.12 / 0.50 | 1.93 / 8.52 | mesh_60 |
| 2C discharge | 3.07 / 10.33 | 0.69 / 2.21 | 0.20 / 0.59 | 3.07 / 10.33 | mesh_60 |
| Stage-C GITT (trace) | 0.21 / 0.46 | 0.05 / 0.11 | 0.02 / 0.04 | 0.21 / 0.46 | default |
| Stage-C GITT (rest features) | 0.26 / 0.42 | — | — | — | default |

**Findings:**

1. **The default DFN mesh is not converged on absolute voltage** (up to 10 mV
   max / 3 mV RMSE at 2C). Tightening only the solver tolerance changes
   essentially nothing (`tol_tight` matches `default`), so the error is
   spatial discretisation, not time integration. **`mesh_60` is the first
   level that passes all thresholds; `mesh_40` is borderline** (2C max
   2.21 mV). Future calibration/validation runs should use ≥60 points or the
   reported voltage bias (~1–3 mV RMSE) must be kept in mind.
2. **The ±5 % screen elasticities are stable across all levels**: default
   vs reference deviations are ≤ 3.5 % for the declared shortlist (D_pos
   3.5 %, OCP 1.2 %, positive max concentration 0.8 %, Bruggeman 2.7 %,
   electrolyte diffusivity 0.7 %, j0 1.1 %; zero parameter 0.0000), and
   `mesh_60` is within 0.4 %. The screen ranking is therefore not a mesh
   artifact.
3. **The Stage-C GITT rest-relaxation signal is already converged on the
   default mesh** (feature RMSE 0.26 mV, max 0.42 mV), which supports the M3
   synthetic transport recovery using that protocol.
4. Scope: numerical verification only — no parameter fitting and no
   experimental claim (rules 7/8).

## 9. Staged recovery extension — all 14 `CALIBRATE` parameters (SYNTHETIC)

Benchmark: `benchmarks/sensitivity/staged_fit_extension.py`
(config `configs/p2/staged_fit_extension.yaml`; artifacts
`results/sensitivity/staged_fit_extension/{report.json,summary.md,manifest.json}`;
helper library `src/pybamm_closed_loop/calibration/staged.py`; tests
`tests/unit/test_staged_extension.py` +
`tests/integration/test_staged_fit_extension.py`, core env — scipy only).
It extends the M3 staged method (`§6`) to **every parameter whose committed
assembly decision is `CALIBRATE`** (14 parameters; set verified against
`results/sensitivity/assembly_lgm50/report.json`, config truth scales must
match the assembly set exactly).

**Declared protocol and truth.** SYNTHETIC only: data are model-generated from
a declared multiplicative truth offset per parameter
(`configs/p2/staged_fit_extension.yaml`), with 2 mV Gaussian noise and
deterministic per-condition seeds. Scalar parameters are fitted as positive
scale factors on the installed Chen2020 nominal (`scale * nominal`); function
parameters multiply the function output by the scale in memory through
`pybamm_engine` helpers (no PyBaMM API outside `pybamm_engine`, no persisted
value edits). Progressive truth: a stage's data use declared truth for that
stage and earlier stages (later stages nominal), and each fit holds earlier
stages at their **estimates** — exposing staged error propagation rather than
leaking later truths. Every block is bounded, multi-start `scipy`
`least_squares`, reporting all starts, Jacobian singular values/condition
number and pairwise correlations. No registry value or dossier decision is
written or changed (rule 10).

**Coverage (all 14):**

| stage | parameters | recovery result (declared truth) |
|---|---|---|
| **B** thermo at C/20 | pos max concentration, pos OCP, neg OCP | pos max **0.11 %**, pos OCP **0.05 %**, neg OCP **2.14 %**; max pairwise corr 0.797 |
| **C** particle transport (GITT rest features) | D_pos (positive); D_neg negative control | D_pos **3.70 %** (truth 1.100, estimate 1.1407, spread 1.0055); negative control estimate **1.3315** vs nominal truth 1.0 |
| **D** kinetics (short 3C discharge) | pos j0, neg j0 | pos j0 **28.15 %**, neg j0 **24.54 %**; Jacobian correlation **−0.998** |
| **E** electrolyte transport (0.5C/1C/2C) | electrolyte diffusivity, conductivity, cation transference, thermodynamic factor | errors **19.4–68.5 %**; thermodynamic factor hits upper bound 2.0; max corr 0.85 |
| **F** microstructure/electronic (0.5C/1C/2C) | neg/pos/sep Bruggeman, pos electrode conductivity | neg Bruggeman **3.91 %**, pos Bruggeman **10.89 %**, sep Bruggeman **33.80 %**, pos conductivity **35.06 %** |

**Overall declared-truth recovery:** **5/14 within 10 %** (the three Stage-B
thermo scales, D_pos, negative Bruggeman) and **9/14 within 25 %** (also
negative j0, electrolyte diffusivity/conductivity and positive Bruggeman). Stage-F
multi-start spread is 1.117 for separator Bruggeman and 1.040 for positive
conductivity (less pinned); stage-E/D/B spreads are near 1.000 — the fits are
precisely converged to **biased** optima because upstream prior error and
parameter trade-offs dominate, not optimiser instability.

**Stage G — held-out synthetic validation** (0.5C/1C/2C; data generated from
the full declared 14-parameter truth + 2 mV noise):

| arm | mean RMSE [mV] |
|---|---:|
| baseline (nominal) | 42.241 |
| staged (all 14 estimates) | 3.758 |
| staged + unobservable D_neg estimate | 3.243 |
| noise-floor reference (truth vs noisy) | 1.772 |

`staged_improves_held_out = True` (≈11× lower than baseline, though still
2.12× the noise-floor reference). Adding the D_neg estimate changes held-out
RMSE by **−0.515 mV (−13.7 %)**, below the declared 2 mV absolute noise
threshold (`unobservable_adds_nothing = True`, `prediction_reproduced = True`),
but the relative change shows it is compensating upstream staged errors rather
than adding an identifiable physical effect.

**Findings:**

1. **Coverage is not recovery.** All 14 `CALIBRATE` parameters enter the staged
   workflow, but only 5/14 recover within 10 %. The screen lists them as
   `OBSERVABLE` (they move terminal voltage), which is not the same as being
   independently identifiable.
2. **Staged errors propagate and compound.** Stage-B neg-OCP bias and Stage-C
   D_pos error propagate into kinetics (Stage D), which then biases electrolyte
   transport (Stage E) and microstructure (Stage F); later stages absorb prior
   mismatch instead of recovering their own scales.
3. **Voltage-fit success hides trade-offs.** Held-out RMSE improves 42.2 →
   3.8 mV while 9/14 individual parameters are >10 % off and the two j0 scales
   are nearly collinear (correlation −0.998). Low multi-start spread does not
   imply unbiased recovery. This directly enforces scientific rule 7.
4. **Negative-control semantics.** Fitting D_neg alone to rest features
   generated with an offset D_pos yields D_neg = 1.33 (truth nominal 1.0): the
   two diffusivity scales enter rest relaxation similarly, so the isolated
   negative control absorbs the positive offset. It is not evidence for a
   physical D_neg change.
5. **`not_assessed` registry parameters (4).** `neg_activation_energy`,
   `pos_activation_energy`, `neg_reaction_rate`, `pos_reaction_rate` have no
   installed Chen2020 key in the pinned PyBaMM model (installed inventory
   checked; their registry `pybamm_names` are empty). They are reported as
   `not_assessable_current_model`, kept `not_assessed`, and never invented or
   fitted.

**Limitations:** synthetic method check under the generating model's
assumptions; not experimental validation (rule 8) and not an identifiability
proof (rule 7). Declared offsets and short discharge/GITT protocols are
deliberately simple; weaker recovery may improve with richer protocols (e.g.
EIS for the j0 pair, longer/lower-rate electrolyte windows), but must not be
read as experimental evidence. No calibration data were fitted and no gate
approval/export state changes.

## 10. EIS-kinetics method comparison — separating the j0 pair (SYNTHETIC)

Benchmark: `benchmarks/sensitivity/kinetics_eis.py`
(config `configs/p2/kinetics_eis.yaml`; artifacts
`results/sensitivity/kinetics_eis/{report.json,summary.md,manifest.json}`;
helpers `src/pybamm_closed_loop/calibration/kinetics.py`; tests
`tests/unit/test_kinetics_eis.py`, `tests/integration/test_kinetics_eis_smoke.py`).

**Motivation.** Stage D of the staged extension (§9) fitted the positive and
negative exchange-current-density scales from a single short 3C discharge and
recovered them poorly (28.15 % / 24.54 % error) with near-collinear Jacobian
directions (max |corr| 0.998). That means the 3C voltage trace cannot
separate the two j0 scales: the optimiser moved along a compensated direction
and the staged-prior bias amplified the error.

**Controlled, prior-free comparison.** Same declared truth as Stage D
(pos j0 ×1.20, neg j0 ×0.85), everything else nominal, same noise/bounds/
multi-starts, three data designs:

| arm | pos j0 err | neg j0 err | max |corr| | cond | spread (pos/neg) |
|---|---:|---:|---:|---:|---|
| 3C trace only | 13.08 % | 10.80 % | 0.996 | 22.6 | 1.0003 / 1.0003 |
| EIS only (40 pts, 10 mHz–10 kHz, 50 % SOC) | 0.90 % | 0.01 % | 0.796 | 24.7 | 1.0000 / 1.0000 |
| EIS + 3C combined | 0.27 % | 0.05 % | 0.598 | 10.8 | 1.0000 / 1.0000 |

**Findings (synthetic, method-check only):**
1. The 3C-only arm reproduces the Stage-D collinearity (|corr| 0.996). In
   this prior-free run the errors are smaller (13 %/11 %) than Stage D
   (28 %/25 %) because there is no upstream bias to propagate — confirming
   that Stage-D's large errors were prior bias moving along a collinear
   direction, not a random failure.
2. EIS alone substantially decorrelates the pair (0.996 → 0.796) and recovers
   both scales to <1 % at the declared 1e-4 Ω noise.
3. Combining EIS with the 3C trace separates them further (|corr| 0.598,
   condition 22.6 → 10.8) and gives the best recovery (0.27 % / 0.05 %).

**Limitations:** single noise realization; EIS is small-signal at one SOC
(0.5) with a simple Gaussian impedance-noise model (no Kramers-Kronig /
instrument model). The correlation/condition are design properties of the
data design, but this is still a synthetic method check — not experimental
validation and not a general identifiability proof (rules 7/8). No parameter
is persisted and no registry/dossier decision is changed (rule 10). The
next method step is to replace Stage D's trace-only j0 fit with an
EIS+short-pulse design inside the staged extension, then re-run the full
14-parameter recovery.

## 11. Staged extension + EIS kinetics (P1, SYNTHETIC)

Artifact: `results/sensitivity/staged_fit_extension_eis/` (config
`configs/p2/staged_fit_extension.yaml`, run_id `staged_fit_extension_eis`).
This reruns the 14-parameter staged extension (§9) with Stage D changed from a
3C-trace-only fit to **EIS (40 pts, 10 mHz–10 kHz, 50 % SOC, 1e-4 Ω noise) +
3C trace** (2 mV noise), the design selected by §10. The trace-only Stage D
is retained as an ablation inside the same report. The §9 artifact
(`results/sensitivity/staged_fit_extension/`) is kept as the before-baseline.

| metric | §9 trace-only Stage D | §11 EIS+3C Stage D |
|---|---:|---:|
| Stage D pos/neg j0 error | 28.15 % / 24.54 % | **6.13 % / 0.55 %** |
| Stage D max |corr| / cond | 0.998 / 29.2 | **0.622 / 9.7** |
| trace-only ablation (same run) | — | 28.15 % / 24.54 %, |corr| 0.998 |
| overall recovery ≤10 % / ≤25 % | 5/14 / 9/14 | **9/14 / 12/14** |
| Stage E errors (diff/cond/t+/thermo) | 19.4/20.7/68.5/66.7 % (thermo at bound) | **15.1/4.4/29.1/11.3 %** (no bound) |
| Stage F pos conductivity error | 35.06 % | **4.01 %** |
| held-out RMSE baseline → staged | 42.24 → 3.76 mV (2.12× noise floor) | **42.24 → 2.07 mV (1.17× noise floor)** |

**Reading (synthetic, rule 7/8):** fixing the kinetics collinearity removes the
large Stage-D prior bias, which materially improves downstream electrolyte and
microstructure recovery (notably thermodynamic factor no longer hits its
bound, and positive-electrode conductivity drops to 4.01 %). Two parameters
remain >25 % (cation transference 29.11 %, separator Bruggeman 28.04 %,
separator spread 1.35) and Stage E still shows |corr| 0.923 — so the workflow
is improved but not “identified”. The D_neg negative control is unchanged in
meaning (still absorbs D_pos offset when fitted alone). No parameter is
persisted; no registry/dossier decision changes.

## 12. Follow-up diagnostics (P1b, SYNTHETIC, 2026-12-27)

Artifacts (all synthetic, rules 7/8; no registry/dossier/gate writes):
- `results/sensitivity/profiles_weak_params/` (1D re-optimised cost profiles, lean: n_grid=5, max_nfev=15)
- `results/sensitivity/stage_e_ablation/` (CC vs pulse-rest vs combined)
- `results/sensitivity/staged_fit_extension_multiseed_2seed/` (N=2 seeds; small stability check)
- `results/sensitivity/calibration_readiness.{json,md}` (reporting join)

### 12.1 1D cost profiles (weak params + negative control)

Profiled by fixing one scale on a coarse lean grid (`n_grid=5`, `max_nfev=15`;
same residual/bounds; earlier stages held at declared truth). Δχ² threshold
3.84 (95%, 1 dof).

| parameter | stage | class | 95% interval (grid) | max Δχ² |
|---|---|---|---:|---:|
| Cation transference number | stage E | bounded (wide) | [0.875, 1.25] | 40.1 |
| Separator Bruggeman coefficient (electrolyte) | stage F | one_sided | [0.5, 1.625] | 11.7 |
| Negative particle diffusivity [m2.s-1] (negative control) | stage C | unresolved_no_within_threshold_point | none | 720.7 |
| Positive particle diffusivity [m2.s-1] | stage C | unresolved_no_within_threshold_point (coarse) | none | 249.4 |

The committed `profiles_weak_params/report.json` still carries the older
`unbounded_or_flat` label for the two D_neg/D_pos rows: the raw result JSON is
deliberately not rewritten here. `calibration/staged.py::profile_scale_block`
now distinguishes `unresolved_grid_misses_ci`,
`unresolved_no_converged_points` and `unbounded_or_flat` (fixed 2026-12-28
with unit tests), so the table above uses the corrected classification; any
re-run would emit the `unresolved_*` label rather than claiming flatness.

**Reading:** cation transference shows a minimum but a wide interval (weakly pinned, consistent with 29% single-seed error). Separator Bruggeman is one-sided on this grid. **D_neg (max Δχ² 720.7) and D_pos (249.4) have no grid point inside the 95 % region, so their intervals are unresolved** — these are coarse, non-converged diagnostics, **not proofs of flatness or unboundedness**. Across the four profiles only 8/20 grid points report `success: true` (Stage E and F each 1/5, hitting `max_nfev`), and the Stage C grids (0.1–10.0) miss the global optimum near scale 1.13/1.14. Additional caveat: although `profile_scale_block` is passed two scale names for each Stage C profile, the residuals hold the companion diffusivity fixed (D_pos at its declared truth in `dneg_residual`; D_neg at nominal 1.0 in `dpos_residual`), so the second free parameter was **not re-optimised** and the Δχ² curves are conditional on it. Neither row should be read as a reversal of §9's D_pos recovery; both need a finer grid, converged `max_nfev`, and genuine companion re-optimisation before any flat/unbounded claim.

### 12.2 Stage-E protocol ablation (CC vs pulse-rest)

Same 4 electrolyte-transport params, same bounds/starts/noise; earlier stages held at truth.

| design | max err % | mean err % | max|corr| | cond |
|---|---:|---:|---:|---:|
| cc_baseline (0.5/1/2C) | 10.19 | 4.94 | 0.963 | 62.4 |
| pulse_rest (1C/2C pulse+rest) | **2.89** | **2.30** | 0.957 | **41.4** |
| combined | 5.10 | 2.38 | 0.962 | 62.6 |

**Reading:** pulse-rest improves Stage-E recovery/conditioning on this synthetic diagnostic (consistent with transport-timescale excitation). This is a protocol-design signal, not a validation claim; not auto-applied to the extension config.

### 12.3 Multiseed stability (N=2, small)

Two seeds (`20261226`,`20261227`) of the full EIS+3C staged extension. **Small N — indicative only.**

- mean within 10%: 6/14; mean within 25%: 10/14 (single-seed P1 was 9/14 and 12/14).
- Stage D remains separated: |corr| mean 0.651, cond mean 8.2 (neg j0 1.84%±1.29%; pos j0 16.65%±10.52%).
- Unstable/weak across seeds (mean% ± std%): cation transference 51.5±22.4, separator Bruggeman 41.3±13.3, thermodynamic factor 39.0±27.7, electrolyte diffusivity 29.4±14.2, pos particle diffusivity 19.4±15.7.
- Stable: c_max 0.14±0.03, pos OCP 0.03±0.02, neg OCP 1.77±0.37, neg Bruggeman 5.28±3.61.

**Reading:** the single-seed P1 improvement is real for Stage D separation, but several Stage E/F/C parameters are **noise/initialization-sensitive** across seeds; the single-run point estimates overstate confidence. This reinforces rule 7 (no identifiability claim) and motivates pulse-rest / wider protocol / profile-likelihood reporting over point estimates.

### 12.4 P1b artifact provenance caveats (2026-12-28 audit)

- `results/sensitivity/staged_fit_extension_multiseed_2seed/report.json` records
  `config_path: "/tmp/ms2.yaml"` (`config_sha256: 223399e2…`), which does **not**
  match `configs/p2/staged_fit_extension_multiseed.yaml` (`d81dba80…`). Only
  2 seeds are committed (`20261226`, `20261227`), and `20261226` reproduces the
  single-seed P1 run (9/14 ≤10 %, 12/14 ≤25 %): effectively **1 additional
  independent seed, not 2**, and not reproducible from the committed config.
  The 5/14 (≤10 %) and 8/14 (≤25 %) mean common-recovery counts are therefore
  **indicative only**.
- `results/sensitivity/calibration_readiness.json` has `observability: null` for
  all 14 parameters, uses single-seed errors (9/14 ≤10 %, 12/14 ≤25 % from
  `staged_fit_extension_eis/report.json`), and has no committed driver script or
  run manifest recording the generating command and input hashes (only the pure
  helper `calibration/readiness.py`). It is **reporting-only** and should be
  rebuilt with provenance and multiseed context.
- `results/sensitivity/staged_fit_extension/` (trace-only Stage D baseline)
  records config hash `9ee357…` in `manifest.json`, while current
  `configs/p2/staged_fit_extension.yaml` has hash `0cdf423…`
  (`run_id: staged_fit_extension_eis`); the historical trace-only config is
  recoverable from git history. `results/sensitivity/staged_fit_extension_eis/report.json`
  has `config_path: null` (its `manifest.json` records the config path and hash).
- **All these are SYNTHETIC diagnostics (rules 7/8)**: none proves
  identifiability or constitutes experimental validation.

### 12.5 P1c-T1: forward protocol convergence gate (synthetic, 2026-12-28)

Benchmark: `benchmarks/sensitivity/protocol_convergence.py`
(config `configs/p2/protocol_convergence.yaml`, sha256 `85f6805b…`; artifacts
`results/sensitivity/protocol_convergence_staged_extension/{report.json,summary.md,manifest.json}`;
runtime 32.5 s, PyBaMM 26.8.0.0 / Python 3.14.10). Forward-only gate over the
**exact 13 staged-extension protocols** (Stage-B C/20, Stage-C GITT, Stage-D
3C + 40-pt EIS at 50 % SOC, Stage-E/F 0.5C/1C/2C, Stage-G held-out traces)
compared against `reference` = 80 points in every 1D domain with
`rtol=atol=1e-8`; levels are `default` (PyBaMM default DFN mesh + solver),
`mesh_60` (60 pts in each of `x_n,x_s,x_p,r_n,r_p`, `rtol=1e-4`, `atol=1e-6`)
and `reference`. Noise floors (`0.002 V`, `1e-4 Ohm`) are **metadata only**:
no noise is generated, no fit is performed. Pre-declared thresholds (**not
relaxed**): trace RMSE ≤ 0.5 mV & max ≤ 2.0 mV; GITT feature RMSE ≤ 0.5 mV &
max ≤ 2.0 mV; EIS RMSE ≤ 5e-5 Ohm & max ≤ 2e-4 Ohm; `weak` = ×2.0.

**EIS caveat:** `EISSimulation.solve` in pinned PyBaMM 26.8.0.0 accepts no
`rtol`/`atol`, so the EIS condition is a **mesh-only** comparison
(`eis_comparison: mesh_only`, `solver_tolerance_assessed: false`).

| level | pass / weak / fail / error | notable deviations vs `reference` |
|---|---|---|
| `default` | 2 / 3 / 8 / 0 | `3C_kinetics` RMSE **8.3276 mV**, max **22.8265 mV**; `2C_electrolyte` 4.0891 / 14.3618 mV; `1C` 1.6541 / 8.5260 mV; `EIS_stage_d` **6.187e-4 Ohm** / 1.408e-3 Ohm (vs 1e-4 Ohm noise floor) |
| `mesh_60` | 11 / 2 / 0 / 0 | `3C_kinetics` **0.6688 mV** / 3.2334 mV (within ×2 weak bounds 1.0 / 4.0 mV); `EIS_stage_d` **8.243e-5 Ohm** / 1.749e-4 Ohm (within ×2 weak bounds 1e-4 / 4e-4 Ohm) |
| `reference` | 13 / 0 / 0 / 0 | pass by definition |

**Gate verdict: `UNRESOLVED_MESH_NOT_CONVERGED` (`mesh_60_converged: false`).**
The default-mesh biases are large relative to the declared 2 mV synthetic
noise, so **all accepted P1b staged-fit runs (§9–§12.4) were performed on a
numerically unconverged mesh**; their error attributions must be read with that
bias in mind. `mesh_60` clears all hard thresholds but retains two ×2-`weak`
conditions and must **not** be described as converged; `reference` passes
13/13 by definition. No threshold was relaxed and no retry on a finer mesh is
claimed here.

**Provenance:** `manifest.json` records the committed config path + sha256,
output file sha256s, PyBaMM/Python versions, the SYNTHETIC label and scope
flags (`synthetic_only: true`, `experimental_validation_claimed: false`,
`identifiability_proven: false`, `registry_values_written: false`,
`dossier_decisions_changed: false`).

**Gating consequence (as of T1):** P1c-T2 (5-seed `mesh_60` staged fit, config
`configs/p2/staged_fit_extension_multiseed_mesh60.yaml` declared but **NOT
run**) was **GATED on prerequisite P2 not met**. T1b and T1c below resolve P2;
see the final consequence at the end of §12.5 for the current status.

Supporting engineering fixes landed with T1: `compute_eis(..., var_pts=...)`
mesh plumbing; partial-`var_pts` merge with `model.default_var_pts` in the
engine wrappers (PyBaMM 26.8.0.0 does not merge partial `var_pts`); staged-fit
numerics propagation, a no-`/tmp`-config multiseed wrapper, and
common-intersection aggregation.

**Scientific limits (rules 7/8/10):** this is a synthetic forward-only
numerical check — mesh/solver agreement does **not** prove parameter
identifiability (rule 7), is **not** experimental validation and uses no
experimental data (rules 8/9), and neither writes a parameter value nor changes
a dossier decision (rule 10).

#### P1c-T1b (pre-declared finer gate, 2026-12-28)

Pre-declared finer-level revision of T1, written **after** T1's
`UNRESOLVED_MESH_NOT_CONVERGED` verdict and **before** running the gate:
`benchmarks/sensitivity/protocol_convergence.py --config
configs/p2/protocol_convergence_fine.yaml --out results/sensitivity`
(config sha256 `f026e6c562b…`; artifacts
`results/sensitivity/protocol_convergence_fine/{report.json,summary.md,manifest.json}`;
runtime 62.8 s, PyBaMM 26.8.0.0 / Python 3.14.10). **All 13 conditions and all
thresholds are copied verbatim from T1 (NO relaxation)**: trace RMSE ≤ 0.5 mV /
max ≤ 2.0 mV; GITT features 0.5 / 2.0 mV; EIS 5e-5 / 2e-4 Ohm; `weak` = ×2.0.
Levels: `default`; `mesh_60` (60 pts, `rtol=1e-4`, `atol=1e-6`); `mesh_80`
(80 pts, `rtol=1e-5`, `atol=1e-7`) = declared `gate_level`; `fine_reference`
(120 pts, `rtol=atol=1e-8`) = reference. EIS remains **mesh-only**
(`solver_tolerance_assessed: false`, `EISSimulation.solve` in pinned
PyBaMM 26.8.0.0 exposes no `rtol`/`atol`).

| level vs `fine_reference` | pass / weak / fail / error | notable deviations |
|---|---|---|
| `default` | 2 / 3 / 8 / 0 | `3C_kinetics` 8.8285 / 25.4460 mV; `EIS_stage_d` 6.741e-4 / 1.493e-3 Ohm |
| `mesh_60` | 10 / 1 / 2 / 0 | `3C_kinetics` **1.1984 / 5.8529 mV (fail)**; `EIS_stage_d` **1.633e-4 / 3.393e-4 Ohm (fail)**; `2C` weak 0.4493 / 2.1294 mV |
| `mesh_80` (gate) | 11 / 2 / 0 / 0 | `3C_kinetics` **0.5281 / 2.6186 mV**; `EIS_stage_d` **8.352e-5 / 1.737e-4 Ohm** (both within ×2 weak bounds 1.0 / 4.0 mV and 1e-4 / 4e-4 Ohm) |
| `fine_reference` | 13 / 0 / 0 / 0 | pass by definition |

**Gate verdict: `UNRESOLVED_MESH_NOT_CONVERGED`** (`gate_level: mesh_80`,
`gate_converged: false`; legacy `mesh_60_converged: null`). T1's `mesh_60`
11/2/0 was measured against T1's coarser `mesh_80` reference; changing the
reference to the 120-point `fine_reference` changes the `mesh_60` comparison
honestly (10/1/2), while T1b's declared gate level `mesh_80` reproduces the
same `3C_kinetics` + `EIS_stage_d` weak pair as T1's `mesh_60`.

**CORRECTION (2026-12-28) — the earlier "EIS error is mesh-insensitive across
60/80/120 points" reading was WRONG.** It was an aliasing artifact of equal
spacing in `1/N`: `1/60 − 1/80 = 1/80 − 1/120 = 1/240`, so a genuine **O(1/N)**
spatial error produces *identical* increments for those two pairs and masquerades
as a constant offset. A read-only source-level diagnosis of pinned PyBaMM
26.8.0.0 found that `EISSimulation` uses a direct sparse LU solve (`spsolve`)
with no `rtol`/`atol` knob and linear residuals of 1e-11..1e-9 — **no
solver-tolerance floor** exists. The exact Stage-D EIS error follows
`RMSE(ΔZ) ≈ 0.0202 Ohm × |1/N_a − 1/N_b|` over N=60..200. Single-domain
refinement at fixed base mesh 80 isolated **99%** of the mesh-80→160 difference
to the positive-particle radial domain `r_p` (`r_p`: 1.229e-4 Ohm RMSE;
`x_p`/`x_n`/`r_n`/`x_s` each ≤1.5e-6 Ohm). **Mechanism hypothesis (NOT proven):**
FVM resolution of the thin solid-diffusion boundary layer in the positive
particle (`D_pos = 4e-15` vs `D_neg = 3.3e-14 m²/s`); quadratic
`BoundaryValue` extrapolation only slightly reduces the error
(8.24e-5 → 7.31e-5 Ohm), so it is only part of the cause. The T1b verdict
`UNRESOLVED_MESH_NOT_CONVERGED` at `mesh_80` stands as the measured gate
outcome, but its stated *interpretation* ("not removable by further mesh
refinement") is **superseded** by the diagnosis and by T1c below. By contrast
`3C_kinetics` RMSE decreases **0.6688 → 0.5281 mV**
(max 3.2334 → 2.6186 mV) as the reference increases 80 → 120, converging
slowly toward but **not meeting** the pre-declared 0.5 mV / 2.0 mV pass
thresholds.

**Gating consequence (as recorded at T1b; superseded by T1c below):** P1c-T2
(5-seed `mesh_60` staged fit,
`configs/p2/staged_fit_extension_multiseed_mesh60.yaml`) was **GATED on
prerequisite P2 (`UNRESOLVED_MESH_NOT_CONVERGED`)** at that point. No threshold
was relaxed, no post-hoc retry on a yet finer mesh is claimed here, and no
registry/dossier/gate write occurred.

**Scientific limits (rules 7/8/10):** synthetic forward-only numerical check —
mesh/solver agreement does **not** prove parameter identifiability (rule 7), is
**not** experimental validation and uses no experimental data (rules 8/9), and
neither writes a parameter value nor changes a dossier decision (rule 10).

#### P1c-T1c (r_p radial-mesh diagnostic and full 13-condition confirmation, 2026-12-28)

Pre-declared diagnostic and confirmation following the `1/N`-aliasing
correction above. Both use `benchmarks/sensitivity/protocol_convergence.py`,
PyBaMM 26.8.0.0 / Python 3.14.10, **all thresholds verbatim and unrelaxed**
(trace RMSE ≤ 0.5 mV / max ≤ 2.0 mV; GITT features 0.5 / 2.0 mV; EIS 5e-5 /
2e-4 Ohm; `weak` = ×2.0), no frequency trimmed, forward-only clean synthetic
observables (no noise generated, no fit performed).

1. **Diagnostic:** `configs/p2/rp_mesh_diagnostic.yaml` (sha256
   `83e1a933…`, runtime 35.4 s; artifacts
   `results/sensitivity/rp_mesh_diagnostic/{report.json,summary.md,manifest.json}`).
   Only the two previously weak conditions (`3C_kinetics`, `EIS_stage_d`) at
   fixed `x_n=x_s=x_p=r_n=80`, `rtol=1e-5`/`atol=1e-7`, with a
   **non-uniform-in-`1/N`** `r_p` ladder
   `{80, 160, 240, 320, 480 (gate), 640 (reference)}`; EIS mesh-only.
   **Verdict: `MESH_CONVERGED` at `rp_480`.** `3C_kinetics` RMSE
   **0.8286 mV (fail)** at `base_80` → **0.2025 mV (pass)** at `rp_160` →
   **0.0078 mV** at `rp_480`; `EIS_stage_d` RMSE
   **1.954e-4 Ohm (fail)** at `base_80` → **3.084e-5 Ohm (pass)** at `rp_320` →
   **1.032e-5 Ohm** at `rp_480`.
2. **Full 13-condition confirmation:**
   `configs/p2/protocol_convergence_converged.yaml` (sha256 `e19d525b…`,
   runtime 161.0 s; artifacts
   `results/sensitivity/protocol_convergence_converged/{report.json,summary.md,manifest.json}`)
   at the same pre-declared converged mesh (`rp_480` gate vs `rp_640`
   reference; `{x_n,x_s,x_p,r_n:80, r_p:480}`, `rtol=1e-5`, `atol=1e-7`),
   with all 13 conditions and thresholds verbatim from T1/T1b.
   **Verdict: `MESH_CONVERGED` — 13/13 pass, 0 weak / 0 fail / 0 error** at
   `rp_480` (e.g. `3C_kinetics` 0.0078 mV / 0.0461 mV max;
   `EIS_stage_d` 1.032e-5 Ohm / 2.159e-5 Ohm max). Config sha256 and output
   file hashes match the manifests; SYNTHETIC scope flags intact
   (`synthetic_only: true`, `experimental_validation_claimed: false`,
   `identifiability_proven: false`, `registry_values_written: false`,
   `dossier_decisions_changed: false`).

**EIS mesh-only caveat:** `EISSimulation.solve` in pinned PyBaMM 26.8.0.0
exposes no `rtol`/`atol`, so the EIS condition remains a **mesh-only** comparison
(`eis_comparison: mesh_only`, `solver_tolerance_assessed: false`). EIS
solver-tolerance sensitivity is therefore still **unassessed** by the installed
API; the source-level diagnosis above rules out a solver-tolerance floor for the
direct sparse LU solve, but does not replace an API-level tolerance sweep.

**Consequence — prerequisite P2 is MET** for the declared converged numerics
`{x_n,x_s,x_p:80, r_n:80, r_p:480}`, `rtol=1e-5`, `atol=1e-7` (EIS mesh-only);
no threshold was relaxed and no frequencies were trimmed. **T2 (5-seed
mesh-converged staged fit) is now complete — see the results below.**

**Important qualification on prior staged-fit numbers (rules 7/8/9/10):** the
Stage-D EIS+3C kinetics results of §11 (`|corr| 0.622`, recovery 6.13 % / 0.55
%) used the **default mesh 20 for BOTH synthetic data generation and the fit**,
so discretisation error cancelled at the generating truth. Those numbers remain
**default-mesh conditional diagnostics**, not converged-DFN identifiability
evidence: a successful synthetic fit is not proof of identifiability (rule 7)
and synthetic parameter recovery is not experimental validation (rule 8); no
calibration data were used as independent validation (rule 9), and no parameter
value or dossier/gate decision was written or changed (rule 10).

#### P1c-T2 results (five-seed stage-specific converged run, 2026-12-29)

**Configs, numerics and runtime.** Wrapper
`configs/p2/staged_fit_extension_multiseed_converged.yaml` (sha256
`46239ee2…`) over stage-specific base config
`configs/p2/staged_fit_extension_converged.yaml` (sha256 `eb7a01e8…`), 5 seeds
`[20261226..20261230]`, `min_seeds: 5`, common-intersection recovery
classification (10 % / 25 %, every seed must meet the threshold). Artifact:
`results/sensitivity/staged_fit_extension_multiseed_converged/`
(`report.json`, `summary.md`, `manifest.json`, `seeds/seed<seed>/*`,
`report_seed<seed>.json`). **EXIT=0, total runtime 7588.0 s** (PyBaMM 26.8.0.0);
`--resume` reused the pilot seed 20261226 (1867.6 s) and solved the other four
(1899.1 / 1804.3 / 1918.8 / 1965.7 s).

**Stage-specific numerics (OOM-driven, pre-declared, gate-backed).** Uniform
`r_p=480` or `r_p=320` refinement across all six stages caused `SIGKILL`
(exit 137, out-of-memory) inside Stage B's 43,200 s C/20 trace, which was
already converged at `mesh_60` (0.005 mV RMSE; ~3.0 GB / ~1.13 GB peak RSS).
The base config therefore assigns `mesh_60` (`{x_n,x_s,x_p,r_n,r_p:60}`,
`rtol=1e-4`, `atol=1e-6`) to `stage_b_thermodynamics`,
`stage_c_particle_transport`, `stage_e_electrolyte_transport`,
`stage_f_microstructure` and `stage_g_held_out`; only `stage_d_kinetics`
(3C + 40-pt EIS) uses `{x_n,x_s,x_p,r_n:80, r_p:320}`, `rtol=1e-5`,
`atol=1e-7`. All other keys are verbatim from
`configs/p2/staged_fit_extension.yaml` (distinct `run_id` only); EIS remains
**mesh-only** because `EISSimulation.solve` in pinned PyBaMM 26.8.0.0 exposes
no `rtol`/`atol`. Backed by T1
(`results/sensitivity/protocol_convergence_staged_extension/`: `mesh_60` 11
pass / 2 weak, both weak confined to Stage-D) and
`configs/p2/protocol_convergence_rp320.yaml` (`d494e96a…`: 13/13 pass
`MESH_CONVERGED` at `rp_320` vs `rp_640`); no threshold relaxed, no frequency
trimmed. `benchmarks/sensitivity/staged_fit_extension.py` gained validated
`numerics_by_stage`; `staged_fit_extension_multiseed.py` gained `--resume`
with strict sha256/seed/numerics provenance checks.

**Recovery (14 `CALIBRATE` parameters, declared synthetic truth):**

| count basis | within 10 % | within 25 % |
|---|---:|---:|
| **Common intersection (every seed)** | **4/14** | **8/14** |
| Mean-based (`n_mean_*`) | 5/14 | 10/14 |

- **Common within 10 % (4):** Maximum concentration in positive electrode
  [mol.m-3]; Negative electrode OCP [V]; Negative electrode exchange-current
  density [A.m-2]; Positive electrode OCP [V].
- **Common within 25 % (8):** those four plus Electrolyte conductivity
  [S.m-1]; Negative electrode Bruggeman coefficient (electrolyte); Positive
  electrode Bruggeman coefficient (electrolyte); Positive electrode
  conductivity [S.m-1].
- The mean-based counts (5/14 within 10 %, 10/14 within 25 %) are **distinct**
  from the common-intersection counts (4/14, 8/14) and are labelled
  separately: a parameter can be within threshold on average while failing in
  individual seeds. The common intersection is the conservative stability
  statement.
- **Per-seed within-10 % counts:** `[9, 4, 5, 9, 7]` (mean 6.80 ± 2.04);
  **within-25 %:** `[13, 8, 8, 11, 11]` (mean 10.20 ± 1.94) — a 5-parameter
  swing at 10 % across seeds, demonstrating strong seed sensitivity.

**Structurally weak / seed-sensitive parameters** (mean ± std
`rel_error_pct`, seeds within 10 % / 25 %): Cation transference number
**52.18 ± 14.29 %** (0/5, 0/5); Separator Bruggeman coefficient (electrolyte)
**37.78 ± 22.03 %** (1/5, 2/5); Thermodynamic factor **34.97 ± 18.76 %**
(0/5, 2/5); Electrolyte diffusivity [m2.s-1] **30.39 ± 9.09 %** (0/5, 1/5);
Positive electrode exchange-current density [A.m-2] **21.12 ± 8.11 %**
(1/5, 3/5); Positive particle diffusivity [m2.s-1] **17.66 ± 12.27 %**
(2/5, 3/5); Positive electrode Bruggeman coefficient (electrolyte)
**16.36 ± 6.75 %** (1/5, 5/5); Positive electrode conductivity [S.m-1]
**15.18 ± 9.18 %** (2/5, 5/5); Electrolyte conductivity [S.m-1]
**10.42 ± 8.08 %** (3/5, 5/5). Stable by contrast: Negative electrode
Bruggeman **3.77 ± 3.46 %**, Negative j0 **1.75 ± 0.93 %**, Negative OCP
**1.45 ± 0.84 %**, Pos max concentration **0.14 ± 0.05 %**, Pos OCP
**0.03 ± 0.01 %**.

**Held-out and Stage-D diagnostics:** held-out staged mean RMSE
**3.73 ± 1.33 mV** (0.00372958 ± 0.00133075 V); Stage-D max |corr| mean
**0.6255**, condition number mean **9.94**. The j0 pair separation is stable
across seeds, but downstream transport/thermodynamic recovery is not.

**Provenance verification:** `manifest.json` binds both committed config
hashes (wrapper `46239ee2…`, stage-specific base `eb7a01e8…`) and **22
output hashes** (`report.json`, `summary.md`, five `report_seed<seed>.json`,
and `seeds/seed<seed>/{manifest.json,report.json,summary.md}` for all 5 seeds)
— 22 output hashes + both config hashes verified. Records
`resumed_seeds: [20261226]`, `solved_seeds: [20261227..20261230]`,
PyBaMM 26.8.0.0, `status: synthetic_staged_fit_multiseed_method_check_only`,
label **SYNTHETIC**, and scope flags `synthetic_only: true`,
`experimental_validation_claimed: false`, `identifiability_proven: false`,
`registry_values_written: false`, `dossier_decisions_changed: false`.

**Interpretation (rules 7/8/9/10):** with converged stage-specific numerics
and 5 seeds, only **4/14** `CALIBRATE` parameters are robustly recovered
within 10 % in **every** seed (8/14 within 25 %) — materially **stricter**
than the earlier single-seed default-mesh **9/14** headline (§11), which
overstated confidence (rule 7): default-mesh discretisation error cancelled
between synthetic data generation and the fit, and one noise realization
cannot expose seed sensitivity. Stage-D j0 pair separation (|corr| 0.6255) is
stable, but downstream transport/thermodynamic parameters remain
seed-sensitive or structurally weak. This is a **synthetic method diagnostic**,
NOT an identifiability proof (rule 7) and NOT experimental validation (rule 8);
no calibration data were used as independent validation (rule 9), and no
registry value or dossier/gate decision was written or changed (rule 10) — the
14 `CALIBRATE` decisions remain excluded from the human-approved export (§7.3).

**Prerequisite status:** the P1c-T2 prerequisite gates P1 (provenance), P2
(mesh convergence), P3 (numerics propagation) and P4 (seeds/report plumbing)
are now complete. The P6 reporting-side observability/provenance join is now
rebuilt (see below), while **P5 (`D_neg` decision C) and P7 (licensed
experimental dataset) remain unresolved/open**; no experimental calibration or
validation is claimed.

#### P6 calibration-readiness observability rebuild (2026-12-31)

**Reporting-only, deterministic synthetic join** (`rules 7/8/10`). The
historical `results/sensitivity/calibration_readiness.{json,md}` artifact is
**retained untouched** (single-seed default-mesh errors, `observability: null`
for all 14 parameters; see §12.4). A new artifact supersedes it for readiness
reporting:

- Helper: `calibration/readiness.py::build_multiseed_readiness_report`
  (pure, deterministic, no I/O, no PyBaMM) plus the read-only
  `registry.seed.SPEC` name → canonical-id inversion.
- Driver: `scripts/sensitivity/build_calibration_readiness.py`
  (`--assembly`, `--multiseed`, `--out-prefix`).
- Artifacts: `results/sensitivity/calibration_readiness_converged.{json,md}`
  and `calibration_readiness_converged.manifest.json` (input/output sha256s,
  driver sha256, source label, scope flags; deterministic, no timestamps).

**Join content:** the 14 `CALIBRATE` parameters are joined by canonical id to
`results/sensitivity/assembly_lgm50/report.json` observability
(`bucket = identifiability.status`, plus `action` and `protocols`):
**14/14 observability joined** (all `OBSERVABLE`). Recovery uses the committed
five-seed stage-specific converged report
`results/sensitivity/staged_fit_extension_multiseed_converged/report.json`
(`rel_error_pct = rel_error_pct_mean`, plus std, `n_seeds = 5`,
`n_within_10pct`, `n_within_25pct`). The explicit `data_gap_note` is passed
through **verbatim** from the historical JSON (all 14 identical; no gaps were
invented).

**Readiness counts (mean-based vs conservative common intersection, 14
parameters):**

| basis | within 10 % | within 25 % |
|---|---:|---:|
| Mean-based (`rel_error_pct_mean`; readiness classification) | 5/14 | 10/14 |
| Common intersection (every one of 5 seeds) | 4/14 | 8/14 |

Four parameters fall in the weak `>25 %` mean bucket (cation transference,
electrolyte diffusivity, separator Bruggeman, thermodynamic factor). Multiseed
context passed through: held-out staged mean RMSE 3.73 ± 1.33 mV; Stage-D
max |corr| mean 0.6255, condition number mean 9.94. The mean-based counts are
**distinct** from the conservative common-intersection counts and are labelled
separately; the common intersection is the stability statement.

**Scope and non-claims:** reporting-only synthetic join; **no registry value,
dossier decision, gate, or approved export was written or changed**. This is
**not** an identifiability proof (rule 7), **not** experimental validation
(rule 8), and synthetic recovery is not equivalent to experimental validation.
The rebuilt artifact closes the observability-join/provenance gap in the P1b
readiness report only; **P5 (`D_neg` decision C) and P7 (licensed experimental
dataset) remain blocked**, and the 14 `CALIBRATE` parameters remain excluded
from the approved export (§7.3).

### 12.6 Converged 1D cost profiles (synthetic, 2027-01-01)

Artifact: `results/sensitivity/profiles_weak_params_converged/`
(`report.json`, `summary.md`, `manifest.json`); new config
`configs/p2/profile_weak_params_converged.yaml` (sha256 `60777dd5…`) and
benchmark `benchmarks/sensitivity/profile_weak_params_converged.py` (the
historical `configs/p2/profile_weak_params.yaml`,
`benchmarks/sensitivity/profile_weak_params.py` and `calibration/staged.py`
were left untouched). Extension config
`configs/p2/staged_fit_extension_converged.yaml` (sha256 `eb7a01e8…`) supplies
the validated P1c stage-specific numerics: `mesh_60` for B/C/E/F/G (Stage D
numerics present if used; not used here). Pre-declared threshold: **Δχ² =
3.841 (95 %, 1 dof), not relaxed**. Grid/solver budget: Stage E/F
`n_grid=7`, `max_nfev=40`; Stage C `n_grid=11`, `max_nfev=100`. Runtime
**5301.0 s** (PyBaMM 26.8.0.0 / Python 3.14.10). The Stage-C residuals now
use the free companion slot: profiling `D_neg` genuinely re-optimises `D_pos`
(and vice versa) at every grid point.

| parameter | stage | class | 95 % interval (grid) | max Δχ² | success / grid | runtime_s |
|---|---|---|---:|---:|---:|---:|
| Cation transference number | stage E | bounded | [1.0, 1.25] | 38.97 | 7/7 | 1351.0 |
| Separator Bruggeman coefficient (electrolyte) | stage F | one_sided | [0.5, 1.75] | 12.22 | 7/7 | 1578.5 |
| Negative particle diffusivity [m2.s-1] (negative control) | stage C | one_sided | [1.09, 10.0] | 389.34 | 11/11 | 1124.9 |
| Positive particle diffusivity [m2.s-1] | stage C | bounded | [1.09, 2.08] | 754.10 | 11/11 | 1237.8 |

**Comparison with §12.1:** the coarse run had only 8/20 grid points report
`success: true` and classified both Stage-C diffusivities as
`unresolved_no_within_threshold_point` (then mislabelled `unbounded_or_flat` in
the raw JSON), while holding the companion diffusivity fixed. With the finer
grid, converged `max_nfev`, P1c numerics and genuine companion re-optimisation,
**all 36/36 grid points succeed**, Stage E narrows from [0.875, 1.25] to
[1.0, 1.25], Stage F remains one-sided ([0.5, 1.75]), `D_neg` no longer has a
"no point inside the CI" failure and is one-sided over the measured grid
(lower bound 1.09, upper grid edge 10.0 — weak/upper-unresolved, **not** a
flatness or unboundedness proof), and `D_pos` becomes bounded on [1.09, 2.08].
Some local fixed-value profiles reach slightly lower χ² than the free joint
fit (negative Δχ² up to ~0.5), indicating the free fit can stop at a local
optimum; multimodality is not excluded. This remains a **SYNTHETIC method
diagnostic only** — no identifiability proof (rule 7), no experimental
validation (rule 8/9), no parameter value written, and no registry/dossier/gate
decision changed (rule 10). Manifest verifies config/extension/driver and
output sha256s with all scope flags intact.

### 12.7 Weak-parameter protocol-design screening (synthetic, 2027-01-01)

Artifact: `results/sensitivity/weak_param_protocol_screen/`
(`report.json`, `summary.md`, `manifest.json`); new config
`configs/p2/weak_param_protocol_screen.yaml` (sha256 `5125e888…`) and new
benchmark `benchmarks/sensitivity/weak_param_protocol_screen.py` (no existing
config, benchmark or parameter value was modified). Extension config
`configs/p2/staged_fit_extension_converged.yaml` (sha256 `eb7a01e8…`) supplies
the declared truth, inventory and P1c converged `mesh_60` numerics (verified
equal to its Stage-E/F blocks; no `r_p=480` mesh). The **pre-declared scoring
rule** (fixed in the config before running) compares candidate protocols for the
four weak / seed-sensitive parameters from §12.5 — cation transference number,
separator Bruggeman coefficient (electrolyte), thermodynamic factor and
electrolyte diffusivity — using the local Fisher information matrix
`FIM = J^T J` at the declared truth (central finite differences, relative step
`0.01`, 2 mV declared noise, seed `20261226`), with all other `CALIBRATE`
parameters held at truth. Primary metric: `max_marginal_relative_se_pct`
(lower is better); secondary: condition number (lower is better). Marginal
relative SE is `100 * sqrt(pinv(FIM)_jj) / truth_scale_j`; mean `|S|` per
parameter block is the mean absolute sensitivity in mV per unit scale factor.
Runtime **115.9 s** (PyBaMM 26.8.0.0 / Python 3.14.10); all input/output
sha256s in `manifest.json` verified.

| design | max marginal rel SE % | condition number | min singular value | max \|corr\| | runtime_s |
|---|---:|---:|---:|---:|---:|
| `cc_baseline` (0.5C/1C/2C) | 18.70 | 61.04 | 3.899 | 0.884 | 24.7 |
| `low_soc_pulse_rest` | **12.20** | 79.62 | 5.189 | 0.902 | 25.2 |
| `long_relaxation_pulse_rest` | 48.46 | 34.99 | 1.363 | 0.982 | 33.1 |
| `combined` | 15.66 | 53.46 | 4.399 | 0.890 | 33.0 |

**Verdict (comparative local protocol-design signal only):** under the
pre-declared primary metric the ranking is `low_soc_pulse_rest` (12.20 %) <
`combined` (15.66 %) < `cc_baseline` (18.70 %) < `long_relaxation_pulse_rest`
(48.46 %). `low_soc_pulse_rest` reduces the worst local marginal relative SE
for cation transference (12.20 % vs 14.15 % baseline) and separator Bruggeman
(11.78 % vs 18.70 %), while thermodynamic factor (~6 %) and electrolyte
diffusivity (~4 %) change little; its condition number is worse than the CC and
combined designs (79.62 vs 61.04 / 53.46), and all designs retain high
parameter correlation (max |corr| 0.88–0.98). The 600 s long-relaxation design
has the lowest condition number but much smaller mean |S| and the worst
marginal SE on cation transference and thermodynamic factor, so it ranks last
on the primary metric. These are local FIM standard errors at truth, not the
five-seed fit errors of §12.5, and are not expected-recovery predictions.

**Scope (rules 7/8/9/10):** this is a **synthetic protocol-design signal**, not
experimental validation (rule 8), not an identifiability proof (rule 7), and
uses no calibration data as independent validation (rule 9). Local
linearisation at truth only; multimodality and global nonlinearity are not
assessed. **No config change was applied**: no staged-fit config, parameter
value, registry record, dossier decision or gate was written or changed (rule
10). Manifest scope flags: `synthetic_only: true`,
`experimental_validation_claimed: false`, `identifiability_proven: false`,
`registry_values_written: false`, `dossier_decisions_changed: false`.

### 12.8 Five-seed synthetic staged fit with low-SOC pulse-rest Stage E (synthetic, 2027-01-01)

Artifact: `results/sensitivity/staged_fit_extension_multiseed_pulse_rest/`
(`report.json`, `summary.md`, `manifest.json`, per-seed reports/manifests);
new configs `configs/p2/staged_fit_extension_pulse_rest.yaml` (sha256
`f169cd51…`) and `configs/p2/staged_fit_extension_multiseed_pulse_rest.yaml`
(sha256 `edd21790…`). The base config derives from the committed converged
config with **only** the Stage-E protocol replaced by the `low_soc_pulse_rest`
design declared in `configs/p2/weak_param_protocol_screen.yaml`; all other
keys — `numerics_by_stage` (`mesh_60` for B/C/E/F/G; Stage D `r_p=320` with
`x_n=x_s=x_p=r_n=80`, `rtol=1e-5`, `atol=1e-7`), bounds, starts, truth scales,
noise, seed and classification thresholds — are verbatim. No existing config
was edited. The wrapper carries the **pre-declared comparison metric** (fixed
before running): common-intersection within-10 %/25 % counts across all five
seeds `[20261226..20261230]`, per-parameter mean ± std relative errors, and
held-out RMSE against the committed five-seed baseline
`results/sensitivity/staged_fit_extension_multiseed_converged/`. Runtime
**11327.6 s** (PyBaMM 26.8.0.0 / Python 3.14.10); manifest binds both config
hashes, all 22 output hashes, PyBaMM/Python versions and all scope flags (all
verified).

| metric | baseline (CC Stage E) | pulse-rest Stage E |
|---|---:|---:|
| common intersection within 10 % (5/5 seeds) | 4/14 | 4/14 |
| common intersection within 25 % (5/5 seeds) | 8/14 | 6/14 |
| per-seed within-10 % counts | [9, 4, 5, 9, 7] | [12, 4, 5, 6, 9] |
| per-seed within-25 % counts | [13, 8, 8, 11, 11] | [14, 7, 8, 9, 12] |
| held-out staged mean RMSE (mV) | 3.73 ± 1.33 | 3.62 ± 1.27 |

| weak parameter (mean ± std rel. error %) | baseline | pulse-rest |
|---|---:|---:|
| Cation transference number | 52.18 ± 14.29 | 48.67 ± 26.28 |
| Electrolyte diffusivity [m2.s-1] | 30.39 ± 9.09 | 26.16 ± 14.79 |
| Separator Bruggeman coefficient (electrolyte) | 37.78 ± 22.03 | 34.88 ± 19.07 |
| Thermodynamic factor | 34.97 ± 18.76 | 41.38 ± 21.86 |

**Verdict:** under the pre-declared metrics the pulse-rest Stage-E protocol
gives the same common-intersection within-10 % count (4/14), a **lower**
common-intersection within-25 % count (6/14 vs 8/14; positive Bruggeman and
positive conductivity are no longer within 25 % in every seed), slightly lower
mean errors for electrolyte diffusivity, separator Bruggeman and cation
transference (with larger cation std) but slightly higher thermodynamic-factor
error, and held-out RMSE within one baseline std (3.62 ± 1.27 mV vs
3.73 ± 1.33 mV). The run took longer (11327.6 s vs 7588.0 s). Stages B/C/D are
identical to baseline by construction of the staged truth; differences in
Stages E/F/G reflect the changed Stage-E protocol and its propagated prior.

**Scope (rules 7/8/9/10):** synthetic protocol-design comparison only; **not**
an identifiability proof (rule 7), **not** experimental validation (rule 8),
and no calibration data used as independent validation (rule 9). **No config
change was auto-applied**: no committed staged-fit config, parameter value,
registry record, dossier decision or gate was written or changed (rule 10).
Manifest scope flags: `synthetic_only: true`,
`experimental_validation_claimed: false`, `identifiability_proven: false`,
`registry_values_written: false`, `dossier_decisions_changed: false`.
