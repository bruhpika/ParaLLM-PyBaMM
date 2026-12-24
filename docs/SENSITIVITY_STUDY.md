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
- **Decision join:** mapping the screen into
  `assembly/observability.py` / dossiers changes dossier decisions and needs
  explicit owner approval (rule 10, D6).

## 6. Staged parametrization (M3)

Benchmark: `benchmarks/sensitivity/staged_fit.py`
(config `configs/p2/staged_fit.yaml`; artifacts
`results/sensitivity/staged_fit/{report.json,summary.md}`; test
`tests/integration/test_staged_fit.py`, ecosystem-gated — run under
`.venv-ecosystem312` because Stage B uses PyBOP).

Implements the professor's staged method on **model-generated** data with a
deliberately offset synthetic truth (multiplicative offsets recorded in the
config: thermo ×0.95/×1.05, D_pos ×1.10, D_neg ×1.50). Recovery error is
measured against that declared truth.

| stage | what | result |
|---|---|---|
| **A** | geometry fixed (not fitted) | 19 geometry parameters held at installed/registry values, decision `FIX` |
| **B** | thermodynamics at C/20 (43200 s, 100 %→~40 % SOC), PyBOP multi-start | `Maximum concentration in positive electrode` **0.26 %**, `Initial concentration in positive electrode` **0.32 %** rel. error |
| **C** | transport scale-factors from low-SOC GITT (§2.7 protocol, thermodynamics held at Stage-B result), scipy `least_squares` | D_pos scale **0.924** (truth 1.100, 16.0 %); **D_neg 0.613 (truth 1.500, 59.1 % — not recovered)** |
| **D** | held-out 0.5C/1C/2C validation | baseline **43.83 mV** → staged **6.48 mV**; +unobservable D_neg **6.29 mV** |

**Stage D verdicts (all reproduced):**

- `sensitive_improves_held_out`: **True** — fitting the screen's sensitive
  parameters cuts held-out RMSE 43.8 → 6.5 mV (≈7×), well past the 1 % rule.
- `unobservable_adds_nothing`: **True** — adding the poorly-constrained D_neg
  changes held-out by **−0.19 mV, below the declared 2 mV noise floor**.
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
   thermo error the fit collapses to the bound. This is why Stage B's accuracy
   (0.3 %) is load-bearing for Stage C, and why Stage C's residual D_pos error
   (16 %) is dominated by the remaining ~0.3 % thermo error, not by noise.

### 6.2 Limitations

- Synthetic only; recovery against a declared truth is a method check, not
  identifiability (rule 7) or experimental validation (rule 8).
- Stage C inherits Stage-B thermo error (staged error accumulation); a joint
  refinement or a thermo-insensitive GITT feature fit (pulse drop / √t slope)
  would be needed for tighter diffusivity precision.
- Each diffusivity is fitted separately so the positive/negative controls stay
  isolated; a joint fit would expose their correlation.
- No registry record or dossier decision is changed (rule 10).
