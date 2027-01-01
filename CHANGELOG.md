# Changelog

All notable changes to PARALLM are documented here. The project retains the
PRD phase names (P0–P8) for historical mapping; the *shipped* v0.1 feature set
is milestones P0–P5, and v0.2 work is tracked as V2.x (see
`docs/ROADMAP_V0.2.md` §9). Scientific behavior is versioned conservatively and
documented with provenance.

## [Unreleased]

### P2 — five-seed staged fit with low-SOC pulse-rest Stage E (synthetic, 2027-01-01)

- Added new configs `configs/p2/staged_fit_extension_pulse_rest.yaml`
  (`f169cd51…`, converged base with ONLY Stage-E protocol replaced by the
  screen's `low_soc_pulse_rest` design) and
  `configs/p2/staged_fit_extension_multiseed_pulse_rest.yaml` (`edd21790…`,
  same 5 seeds, pre-declared comparison metric); existing configs untouched.
  The multiseed manifest now also records `python_version` (per-seed manifests
  record both `pybamm_version` and `python_version`).
- Artifact `results/sensitivity/staged_fit_extension_multiseed_pulse_rest/{report.json,summary.md,manifest.json,seeds/...}`
  with 22 verified output hashes, both config hashes, PyBaMM 26.8.0.0 / Python
  3.14.10 and all scope flags; runtime 11327.6 s. vs committed baseline: common
  intersection within 10 % 4/14 vs 4/14, within 25 % 6/14 vs 8/14, held-out
  staged mean RMSE 3.62 ± 1.27 mV vs 3.73 ± 1.33 mV; weak-parameter mean errors
  mixed (electrolyte diffusivity, separator Bruggeman, cation transference
  lower; thermodynamic factor higher).
- **Scope (rules 7/8/9/10):** synthetic protocol-design comparison only; no
  identifiability/validation claim, no parameter values written, no
  registry/dossier/gate writes, and no config auto-applied. Docs:
  `docs/SENSITIVITY_STUDY.md` §12.8; index updated in `results/README.md`.

### P2 — weak-parameter protocol-design screening (synthetic, 2027-01-01)

- Added new config `configs/p2/weak_param_protocol_screen.yaml` (`5125e888…`)
  and benchmark `benchmarks/sensitivity/weak_param_protocol_screen.py`
  (existing configs untouched). Pre-declared local-FIM screening (central
  differences at declared truth, 2 mV noise, seed 20261226, converged P1c
  `mesh_60` numerics) of four candidate protocols for the four weak /
  seed-sensitive parameters from the converged five-seed fit: CC baseline,
  low-SOC pulse-rest, long-relaxation pulse-rest, combined. Primary metric
  `max_marginal_relative_se_pct`; secondary condition number, fixed before
  running.
- Artifact `results/sensitivity/weak_param_protocol_screen/{report.json,summary.md,manifest.json}`
  (input/output sha256s + driver/config/extension hashes verified; scope flags
  `synthetic_only: true`, `experimental_validation_claimed: false`,
  `identifiability_proven: false`, `registry_values_written: false`,
  `dossier_decisions_changed: false`); runtime 115.9 s (PyBaMM 26.8.0.0 /
  Python 3.14.10). Ranking: `low_soc_pulse_rest` 12.20 % max marginal rel SE <
  `combined` 15.66 % < `cc_baseline` 18.70 % < `long_relaxation_pulse_rest`
  48.46 %; all designs retain max |corr| 0.88–0.98.
- **Scope (rules 7/8/9/10):** synthetic local protocol-design signal only; not
  an identifiability proof, not experimental validation, and **no config
  change applied**. Docs: `docs/SENSITIVITY_STUDY.md` §12.7; index updated in
  `results/README.md`; added unit tests for config, FIM diagnostics and
  ranking.

### P1b/P2 — converged 1D cost profiles with companion re-optimisation (synthetic, 2027-01-01)

- Added new config `configs/p2/profile_weak_params_converged.yaml` (historical
  coarse config untouched) and benchmark
  `benchmarks/sensitivity/profile_weak_params_converged.py` (historical
  benchmark and `calibration/staged.py` untouched). Uses P1c converged
  `mesh_60` numerics via `configs/p2/staged_fit_extension_converged.yaml`,
  finer grid (`n_grid=7`, `max_nfev=40` for E/F; `n_grid=11`, `max_nfev=100`
  for Stage C) and genuine Stage-C companion re-optimisation (`D_pos` re-fit
  while profiling `D_neg`, and vice versa). Pre-declared Δχ² threshold 3.841
  (95 %, 1 dof) not relaxed.
- Artifact `results/sensitivity/profiles_weak_params_converged/{report.json,summary.md,manifest.json}`;
  36/36 grid points converged (vs 8/20 in §12.1), runtime 5301.0 s: cation
  transference bounded [1.0, 1.25]; separator Bruggeman one_sided [0.5, 1.75];
  `D_neg` one_sided [1.09, 10.0] (upper grid-bounded, not flatness proof);
  `D_pos` bounded [1.09, 2.08]. Manifest verifies config/extension/driver and
  output sha256s; scope flags `synthetic_only: true`,
  `experimental_validation_claimed: false`, `identifiability_proven: false`,
  `registry_values_written: false`, `dossier_decisions_changed: false`.
- **Scope (rules 7/8/9/10):** synthetic method diagnostic only; no
  identifiability proof, no experimental validation, no parameter values
  written, no registry/dossier/gate changes. Docs: `docs/SENSITIVITY_STUDY.md`
  §12.6; index updated in `results/README.md`.

### P6 — calibration-readiness observability rebuild (reporting only, synthetic, 2026-12-31)

- Added pure deterministic join
  `calibration/readiness.py::build_multiseed_readiness_report` (plus
  read-only `registry.seed.SPEC` name → canonical-id inversion) and committed
  driver `scripts/sensitivity/build_calibration_readiness.py`
  (`--assembly`, `--multiseed`, `--out-prefix`). Artifacts:
  `results/sensitivity/calibration_readiness_converged.{json,md,manifest.json}`
  with manifest binding input/output/driver sha256s, label, scope flags and
  deterministic generation metadata (no secrets, no env dump).
- **Joins:** 14 `CALIBRATE` parameters; observability 14/14 from
  `results/sensitivity/assembly_lgm50/report.json`
  (`bucket = identifiability.status`, plus `action`/`protocols`); recovery
  from the committed five-seed converged report (`rel_error_pct_mean` + std,
  `n_seeds = 5`, within-10%/25% seed counts). `data_gap_note` passed through
  verbatim from the historical JSON (no invented gaps). Mean-based readiness:
  **5/14 ≤10 %, 10/14 ≤25 %**; conservative common intersection: **4/14 ≤10 %,
  8/14 ≤25 %** (reported separately); 4 weak `>25 %`. Held-out staged mean
  RMSE 3.73 ± 1.33 mV; Stage-D max |corr| 0.6255, condition number 9.94.
- **History retained:** historical single-seed
  `results/sensitivity/calibration_readiness.{json,md}` (observability `null`)
  left untouched and marked superseded for readiness reporting in
  `results/README.md`; docs updated in `docs/SENSITIVITY_STUDY.md` §12.5
  (P6 subsection). Added deterministic unit tests for observability join,
  common-intersection counts and data-gap passthrough.
- **Scope (rules 7/8/10):** reporting-only synthetic join; no registry value,
  dossier decision, gate or approved export written or changed; not an
  identifiability proof and not experimental validation. P5 (`D_neg` decision
  C) and P7 (licensed experimental dataset) remain blocked.

### P1c-T2 — five-seed converged multiseed result (synthetic, 2026-12-29)

- Completed EXIT=0 in 7588.0 s (PyBaMM 26.8.0.0): `--resume` reused pilot seed
  20261226 (1867.6 s) and solved 20261227..20261230 (1899.1 / 1804.3 / 1918.8 /
  1965.7 s). `configs/p2/staged_fit_extension_multiseed_converged.yaml`
  (`46239ee2…`) over `configs/p2/staged_fit_extension_converged.yaml`
  (`eb7a01e8…`): `mesh_60` for B/C/E/F/G and `{x_n,x_s,x_p,r_n:80, r_p:320}`,
  `rtol=1e-5`/`atol=1e-7` for Stage-D 3C+EIS (EIS mesh-only). Artifact
  `results/sensitivity/staged_fit_extension_multiseed_converged/`
  (`report.json`, `summary.md`, `manifest.json`, `seeds/seed<seed>/*`,
  `report_seed<seed>.json`); 22 output hashes + both config hashes verified.
- **Headline (common intersection across ALL 5 seeds, 14 `CALIBRATE`):**
  **4/14 within 10 %** (pos max concentration, neg OCP, neg j0, pos OCP) and
  **8/14 within 25 %** (+ electrolyte conductivity, neg/pos Bruggeman, pos
  conductivity). Mean-based counts 5/14 (10 %) and 10/14 (25 %) are distinct
  and labelled separately. Per-seed within-10 % `[9,4,5,9,7]` (6.80±2.04) and
  within-25 % `[13,8,8,11,11]` (10.20±1.94) show strong seed sensitivity.
  Held-out staged RMSE 3.73±1.33 mV; Stage-D max|corr| mean 0.6255, condition
  mean 9.94.
- **Weak/seed-sensitive (mean±std %):** cation transference 52.18±14.29,
  separator Bruggeman 37.78±22.03, thermodynamic factor 34.97±18.76,
  electrolyte diffusivity 30.39±9.09, pos j0 21.12±8.11, pos particle
  diffusivity 17.66±12.27, pos Bruggeman 16.36±6.75, pos conductivity
  15.18±9.18, electrolyte conductivity 10.42±8.08.
- **Interpretation (rules 7/8/9/10):** materially stricter than the earlier
  single-seed default-mesh 9/14 headline, which overstated confidence; this is
  a SYNTHETIC method diagnostic, NOT an identifiability proof (rule 7), NOT
  experimental validation (rule 8), uses no calibration data as independent
  validation (rule 9), and changes no registry/dossier/gate decision (rule 10;
  14 `CALIBRATE` decisions remain excluded from the export). Prerequisites
  P1–P4 complete; P5 (`D_neg` decision C), P6 (calibration-readiness
  observability) and P7 (licensed experimental dataset) remain open. Docs:
  `docs/SENSITIVITY_STUDY.md` §12.5.

### P1c-T1c — r_p radial-mesh convergence confirmed (synthetic, 2026-12-28)

- **Correction to the P1c-T1b entry below:** the earlier statement "**EIS error
  is mesh-insensitive** (8.243e-5 Ohm in T1 mesh_60 vs 80, 8.352e-5 Ohm here
  mesh_80 vs 120), so the ~8e-5 Ohm offset is not removable by further mesh
  refinement" was **WRONG** — an aliasing artifact of equal spacing in `1/N`
  (`1/60 − 1/80 = 1/80 − 1/120 = 1/240`), which makes a genuine O(1/N) error
  produce identical increments. A read-only source-level diagnosis of pinned
  PyBaMM 26.8.0.0 found `EISSimulation` uses direct sparse LU `spsolve` with no
  `rtol`/`atol` and linear residuals 1e-11..1e-9 (no solver-tolerance floor);
  exact Stage-D EIS error follows `RMSE(ΔZ) ≈ 0.0202 Ohm × |1/N_a − 1/N_b|`
  over N=60..200, with 99% of the mesh-80→160 difference isolated to the
  positive-particle radial domain `r_p` (1.229e-4 Ohm RMSE; other four domains
  ≤1.5e-6 Ohm). Mechanism hypothesis (**NOT proven**): FVM resolution of the
  thin positive-particle solid-diffusion boundary layer (D_pos=4e-15 vs
  D_neg=3.3e-14 m²/s); quadratic `BoundaryValue` extrapolation only slightly
  helps (8.24e-5→7.31e-5 Ohm), so it is only part of the cause. T1b's measured
  `UNRESOLVED_MESH_NOT_CONVERGED` verdict stands, but its "mesh-insensitive"
  interpretation is superseded.
- **Pre-declared `r_p` diagnostic:**
  `configs/p2/rp_mesh_diagnostic.yaml` (sha256 `83e1a933…`, 35.4 s;
  `results/sensitivity/rp_mesh_diagnostic/{report.json,summary.md,manifest.json}`),
  2 weak conditions at fixed `x_n=x_s=x_p=r_n=80`, `rtol=1e-5`/`atol=1e-7`,
  `r_p ∈ {80,160,240,320,480(gate),640(reference)}`, all T1/T1b thresholds
  verbatim, EIS mesh-only → **`MESH_CONVERGED` at `rp_480`**: `3C_kinetics`
  RMSE 0.8286 mV fail (`base_80`) → 0.2025 mV pass (`rp_160`) → 0.0078 mV
  (`rp_480`); `EIS_stage_d` 1.954e-4 Ohm fail (`base_80`) → 3.084e-5 Ohm pass
  (`rp_320`) → 1.032e-5 Ohm (`rp_480`).
- **Full 13-condition confirmation:**
  `configs/p2/protocol_convergence_converged.yaml` (sha256 `e19d525b…`,
  161.0 s;
  `results/sensitivity/protocol_convergence_converged/{report.json,summary.md,manifest.json}`)
  at `{x_n,x_s,x_p,r_n:80, r_p:480}` gate vs `rp_640` reference with all 13
  conditions and thresholds verbatim from T1/T1b → **`MESH_CONVERGED`**, 13/13
  pass, 0 weak/fail/error at `rp_480`; config sha256 and output hashes match the
  manifests, SYNTHETIC scope flags intact. EIS remains **mesh-only**
  (`solver_tolerance_assessed: false`); EIS solver-tolerance sensitivity is still
  unassessed by the PyBaMM 26.8.0.0 API. No threshold relaxed, no frequency
  trimmed.
- **Consequence:** prerequisite **P2 (mesh convergence gate) is MET** for the
  declared converged numerics `{x_n,x_s,x_p:80, r_n:80, r_p:480}`,
  `rtol=1e-5`, `atol=1e-7` (EIS mesh-only). **T2 (5-seed mesh-converged staged
  fit) is now unblocked in principle but NOT YET RUN.** Prior Stage-D EIS+3C
  kinetics numbers (`|corr| 0.622`, recovery 6.13%/0.55%) used default mesh 20
  for BOTH synthetic data generation and fit, so discretisation error cancelled
  at the generating truth — they remain default-mesh conditional diagnostics,
  NOT converged-DFN identifiability evidence (rules 7/8). Synthetic forward-only
  numerical check: no identifiability proof, no experimental validation, no
  calibration data used as validation, no parameter/dossier/gate writes
  (rules 7/8/9/10). Docs: `docs/SENSITIVITY_STUDY.md` §12.5.

### P1c-T1b — pre-declared finer convergence gate (synthetic, 2026-12-28)

- Pre-declared finer-level revision of T1 with **all 13 conditions and all
  thresholds copied verbatim (NO relaxation)**:
  `benchmarks/sensitivity/protocol_convergence.py --config
  configs/p2/protocol_convergence_fine.yaml --out results/sensitivity`
  (sha256 `f026e6c5…`;
  `results/sensitivity/protocol_convergence_fine/{report.json,summary.md,manifest.json}`,
  62.8 s, PyBaMM 26.8.0.0; docs `docs/SENSITIVITY_STUDY.md` §12.5). Declared
  `gate_level: mesh_80` (80 pts, rtol 1e-5 / atol 1e-7) vs
  `fine_reference` (120 pts, rtol=atol=1e-8). Verdict still
  **`UNRESOLVED_MESH_NOT_CONVERGED`** (`gate_converged: false`, legacy
  `mesh_60_converged: null`): `mesh_80` 11 pass / 2 weak / 0 fail (`3C_kinetics`
  0.5281 mV RMSE / 2.6186 mV max; `EIS_stage_d` 8.352e-5 / 1.737e-4 Ohm — the
  same weak pair as T1, inside ×2 bounds); `mesh_60` against the finer
  reference 10 / 1 / 2 (`3C_kinetics` 1.1984 / 5.8529 mV and `EIS_stage_d`
  1.633e-4 / 3.393e-4 Ohm fail); `default` 2 / 3 / 8; `fine_reference` 13/13.
  An earlier "**EIS error is mesh-insensitive**" reading
  (8.243e-5 Ohm in T1 mesh_60 vs 80, 8.352e-5 Ohm here mesh_80 vs 120) claimed
  the ~8e-5 Ohm offset was not removable by further mesh refinement —
  **THIS WAS WRONG (corrected in P1c-T1c above)**: equal `1/N` spacing aliased
  an O(1/N) error, 99% of which comes from `r_p` and converges under radial
  refinement. `EISSimulation.solve` exposes no rtol/atol
  (mesh-only, `solver_tolerance_assessed: false`), but there is no
  solver-tolerance floor (direct sparse LU, residuals 1e-11..1e-9). `3C_kinetics` decreases 0.6688 → 0.5281 mV toward but not
  into the 0.5 / 2.0 mV pass thresholds. P1c-T2 (5-seed `mesh_60` fit) remains
  **GATED** on prerequisite P2; no threshold relaxed, no finer-mesh retry
  claimed, synthetic only (rules 7/8/10), no registry/dossier/gate writes.
- Benchmark now supports a config-declared `gate_level` (strictly validated
  against declared levels; default `mesh_60` and legacy
  `mesh_60_converged` behaviour preserved when absent).

### P1c-T1 — exact-protocol convergence gate (synthetic, 2026-12-28)

- Added forward-only mesh/solver convergence gate over the exact 13
  staged-extension protocols (`benchmarks/sensitivity/protocol_convergence.py`,
  `configs/p2/protocol_convergence.yaml` sha256 `85f6805b…`;
  `results/sensitivity/protocol_convergence_staged_extension/{report.json,summary.md,manifest.json}`,
  PyBaMM 26.8.0.0, 32.5 s; docs `docs/SENSITIVITY_STUDY.md` §12.5).
  **Verdict `UNRESOLVED_MESH_NOT_CONVERGED` (`mesh_60_converged: false`)** at
  the pre-declared, unrelaxed thresholds (trace/GITT RMSE ≤ 0.5 mV & max ≤
  2.0 mV; EIS RMSE ≤ 5e-5 Ohm & max ≤ 2e-4 Ohm; weak ×2.0): `default` 2 pass /
  3 weak / 8 fail (e.g. `3C_kinetics` 8.3276 mV RMSE / 22.8265 mV max,
  `2C_electrolyte` 4.0891 / 14.3618 mV, `EIS_stage_d` 6.187e-4 / 1.408e-3 Ohm
  vs the metadata-only 2 mV / 1e-4 Ohm noise floors), so all accepted P1b
  staged-fit runs used a numerically unconverged mesh; `mesh_60` 11 pass /
  2 weak / 0 fail (`3C_kinetics` 0.6688 / 3.2334 mV and `EIS_stage_d` 8.243e-5
  / 1.749e-4 Ohm, within ×2 weak bounds — **not** converged); `reference`
  13/13 pass by definition. EIS is **mesh-only** because
  `EISSimulation.solve` in pinned 26.8.0.0 accepts no `rtol`/`atol`
  (`solver_tolerance_assessed: false`). Clean synthetic observables only: no
  noise generated, no fitting, no identifiability or validation claim
  (rules 7/8/10), no finer-mesh retry claimed. P1c-T2 (5-seed `mesh_60` fit;
  config declared, not run) remains gated on prerequisite P2 not met.

### Documentation status reconciliation and profile-classifier fix (2026-12-28)

- Reconciled stale milestone/decision statements against committed artifacts (docs only; no registry, dossier, gate, parameter or results-JSON changes): V2.6 is hard-gated on V2.5's formally closed unmet criterion (D9), with a bounded auditable SYNTHETIC workflow demo landed under the recorded 2026-12-21 owner override (not scientific validation); owner decision C for `neg_particle_diffusivity` remains pending its prerequisites, so the current `assembly_lgm50` dossier still records `FIX`/`UNOBSERVABLE` (rule 10). Historical "V2.6 not started" entries below are superseded by this note. P1b provenance caveats (non-committed `/tmp` multiseed config, single-seed readiness artifact with null observability, stale baseline config hash) are indexed in `docs/SENSITIVITY_STUDY.md` §12.4.
- Fixed `calibration/staged.profile_scale_block` classifier: a coarse grid with no point inside the 95% region but large `max_delta_chi2` now reports `unresolved_grid_misses_ci` instead of `unbounded_or_flat`; added `unresolved_no_converged_points`, `unbounded_or_flat` (all converged points inside CI), and convergence-count keys (`n_grid_points`, `n_converged_points`). 4 new deterministic unit tests in `tests/unit/test_staged_extension.py`; committed `results/sensitivity/profiles_weak_params/` JSON is unchanged (regenerate only in a future benchmark run).

### P1b identifiability follow-ups — profiles / Stage-E ablation / multiseed (synthetic, 2026-12-27)

- Added 1D re-optimised cost-profile helper (`calibration/staged.profile_scale_block`) + lean profile benchmark (`results/sensitivity/profiles_weak_params/`): cation transference bounded-but-wide [0.875,1.25], separator Bruggeman one-sided [0.5,1.625]; D_neg (max Δχ² 720.7) and D_pos (249.4) have **no point inside the 95% region** on the coarse grid (n_grid=5, max_nfev=15; 12/20 grid points `success: false`) — unresolved intervals from non-converged diagnostics, **not** flat/unbounded proofs. Caveat: the Stage-C residuals hold the companion diffusivity fixed rather than re-optimising it; the classifier now reports `unresolved_grid_misses_ci` on re-run, while the committed report.json is unchanged. P1b provenance caveats recorded in `docs/SENSITIVITY_STUDY.md` §12.4.
- Added Stage-E protocol ablation (`results/sensitivity/stage_e_ablation/`): pulse-rest beats CC baseline on synthetic diagnostic (max err 2.89% vs 10.19%, cond 41.4 vs 62.4); combined middle. Protocol-design signal only, not auto-applied.
- Added multiseed aggregation + 2-seed stability check (`results/sensitivity/staged_fit_extension_multiseed_2seed/`, N=2 indicative): Stage D separation stable (|corr| mean 0.651, neg j0 1.84%±1.29%) but several Stage E/F/C params swing across seeds (cation transference 51.5±22.4%, separator Bruggeman 41.3±13.3%, thermodynamic factor 39.0±27.7%), showing single-seed point estimates overstate confidence (rule 7).
- Added calibration-readiness report (`results/sensitivity/calibration_readiness.{json,md}`, reporting-only). No registry/dossier/gate writes; synthetic only (rules 7/8).

### Staged extension P1 — EIS+3C kinetics stage (synthetic, 2026-12-26)

- Re-ran the 14-parameter staged extension with Stage D = EIS+3C (the §10-selected
  design) plus a trace-only ablation recorded in the same report
  (`results/sensitivity/staged_fit_extension_eis/`, config run_id
  `staged_fit_extension_eis`; §9 baseline artifact kept). Stage D improved from
  28.15/24.54% & |corr| 0.998 to **6.13/0.55% & |corr| 0.622** (ablation reproduces
  the old collinearity). Downstream: overall recovery 5/14→9/14 within 10%
  (9/14→12/14 within 25%), thermodynamic factor no longer bound (66.7%→11.3%),
  pos conductivity 35.1%→4.0%, held-out RMSE 3.76→2.07 mV (1.17× noise floor).
  Remaining weak: cation transference 29.1%, separator Bruggeman 28.0% (spread
  1.35), Stage E |corr| 0.923. Synthetic method check only (rules 7/8); no
  parameter/dossier writes. Docs: SENSITIVITY_STUDY §11.

### EIS-kinetics method comparison — j0 pair separation (synthetic, 2026-12-26)

- **`benchmarks/sensitivity/kinetics_eis.py`** (+ `configs/p2/kinetics_eis.yaml`,
  `calibration/kinetics.py`, unit + integration smoke tests) compares three
  data designs for the positive/negative exchange-current-density scale pair
  (same declared truth as Stage D: pos×1.20, neg×0.85; prior-free, 2 mV trace
  noise / 1e-4 Ω impedance noise): 3C trace only, EIS only, EIS+3C combined.
  Result (synthetic): 3C reproduces Stage-D collinearity (|corr| 0.996);
  EIS decorrelates to 0.796 (errors 0.90%/0.01%); EIS+3C to 0.598 with
  condition 22.6→10.8 (errors 0.27%/0.05%). Confirms Stage-D's 28%/25%
  errors were prior bias moving along a collinear direction, and that an
  EIS+short-pulse design is the right replacement for the kinetics stage.
  Method check only (rules 7/8); no parameter/dossier writes.
  Artifacts: `results/sensitivity/kinetics_eis/`. Docs: SENSITIVITY_STUDY §10.

### First human-approved LG M50 export (owner gate approval, 2026-12-26)

- The owner approved all 82 exportable dossier decisions (9 `USE` +
  73 `FIX`) after reviewing `gate.review.md`, the 52 REVIEW resolutions and
  the sensitivity artifacts. Recorded in
  `results/sensitivity/assembly_lgm50/gate.approved.json` (approver
  `bruhpika`, real ISO timestamps, per-entry reasons; the fail-closed
  `gate.pending.json` template is untouched). Re-running `parallm assemble`
  with `--gate` reproduced the dossiers byte-identically (all binding hashes
  re-verified) and unblocked the export: `n_exported=82`, `blocked=0`.
  Artifacts: `pybamm_export.json` plus
  `lgm50_approved_parameters.{json,py}` — all 82 approved canonical values
  (`approved_only: true`, 2 recorded literature-fit limitations) and 78
  PyBaMM-mapped scalar keys verified against the installed Chen2020 set
  (function-valued parameters never coerced to numbers). This is an approved
  baseline export with provenance, **not** a calibrated/validated parameter
  set: the 14 `CALIBRATE` decisions remain excluded by design (rules 7–9).
  Docs: `docs/SENSITIVITY_STUDY.md` §7.3.

Work committed after the v0.2 beta release is recorded here.

### Parameter sensitivity screen, staged parametrization and decision join (2026-12-24)

- **±5% OAT sensitivity screen** of the full installed `Chen2020` inventory
  (93 keys → 86 numeric scalars + 6 function-valued) across 0.5C/1C/2C
  (`benchmarks/sensitivity/oat_screen.py`, `configs/p2/sensitivity_oat.yaml`,
  `src/pybamm_closed_loop/calibration/sensitivity.py`,
  `pybamm_engine/sensitivity_runs.py`). Duplicate-baseline noise floor is
  exactly 0 (deterministic IDAKLU); pivoted-QR gives rank 33/92 (59 redundant),
  35 parameters sensitive and 57 zero-in-configuration (labelled "not exercised
  by this model configuration"). Independently reproduces the committed P2
  verdicts (negative diffusivity unobservable at ≤2C, positive diffusivity and
  volume fractions observable). Artifacts: `results/sensitivity/sensitivity_oat/`.
- **Synthetic staged parametrization** (M3, `benchmarks/sensitivity/staged_fit.py`)
  implementing the professor's staged method on model-generated data: Stage A
  fixes 19 geometry parameters; Stage B fits thermodynamics at C/20 with
  multi-start (0.23 % / 0.28 % recovery — a single start stalls at 4–6 %);
  Stage C fits transport scale-factors from low-SOC GITT **rest-relaxation
  features** (thermo-insensitive; D_pos 9.6 %, noise-limited at the declared
  2 mV; PyBOP's FD gradient is unreliable at diffusivity ~1e-15 so scipy scale
  factors are used); Stage D validates on held-out 0.5C/1C/2C — baseline
  43.8 mV → staged 4.25 mV, and adding the unobservable negative diffusivity
  changes held-out by 0.045 mV (< noise), so it adds nothing.
  Artifacts: `results/sensitivity/staged_fit/`.
- **Decision join (screen → dossiers), opt-in** under rule 10:
  `assembly/observability.py::load_observability_from_screen` +
  `merge_observability`, wired via `parallm assemble --sensitivity-report`.
  P2 artifacts keep precedence; the wider screen fills only uncovered
  parameters (7 → 92 assessed). **Fix overrides** (`apply_fix_overrides`,
  CLI `--fix-overrides`) force directly-measurable geometry and operating
  conditions to `FIX` even when voltage-observable (observable ≠ should-fit;
  professor's staged method / COBRAPRO), recorded as a `fix_override` rule —
  for the LG M50 target this moves the matrix to 19 CALIBRATE / 73 FIX /
  4 not_assessed, with no geometry or ambient temperature in the fit list.
  All 52 `REVIEW` dossiers were then resolved by the owner
  (`results/sensitivity/assembly_lgm50/resolution.json`, reviewer `bruhpika`):
  5 sensitive parameters → `USE` at the Chen2020 operative baseline
  (`neg_max_concentration` adopts 33133 with the 29583 conflict preserved),
  47 → `FIX`; final decisions **9 USE / 73 FIX / 14 CALIBRATE / 0 REVIEW**.
  `apply_resolutions` now updates `recommendation.next_step` for resolved
  dossiers (no longer "unresolved") + test.
  No registry value is written — decision support only; export still needs
  gate approval (pending gate: 82 unapproved entries; export empty).
- Docs: `docs/SENSITIVITY_STUDY.md` (screen, staged fit, join, resolutions,
  engineering findings, limitations) with a navigation entry; tests
  `tests/unit/test_sensitivity.py`, `tests/integration/test_sensitivity_screen.py`,
  `tests/integration/test_staged_fit.py` (ecosystem-gated), 8 added
  observability-join tests and resolution next_step tests.
- **Gate review sheet:** `parallm assemble` now also writes
  `gate.review.md` (rendered from `report.json` + `gate.pending.json`) grouped
  by `USE`/`FIX` with values, basis, sources and binding hashes, plus the
  non-exportable decisions that cannot yet be approved. Markdown is read-only
  guidance; `gate.pending.json` remains the sole approval input (rule 10).
- **Numerical convergence check** (`benchmarks/sensitivity/convergence_check.py`,
  `configs/p2/convergence.yaml`, artifacts
  `results/sensitivity/convergence_check/`): `mesh`/tolerance ladder vs an
  80-point + `rtol=atol=1e-8` reference. PyBaMM-default mesh is **not**
  converged on absolute voltage (0.5/1/2C RMSE 1.07/1.93/3.07 mV, max up to
  10.3 mV); tight tolerance alone changes nothing (spatial error), `mesh_60`
  is the first full pass (RMSE ≤ 0.20 mV, max ≤ 0.59 mV). ±5 % elasticities are
  stable across levels (default vs reference ≤ 3.5 %), and the Stage-C GITT
  rest features are converged on the default mesh (RMSE 0.26 mV).
  `pybamm_engine/sensitivity_runs.py` + `observables.run_gitt_d` accept
  verified `var_pts`/`rtol`/`atol` overrides; docs §8 updated; integration
  test added.
- **TEC LG M50 forward-feasibility pilot (simulation-only, zero fitting):**
  `configs/v03/tec_feasibility.yaml` (pre-declared C/10–2C, cycle 1, near-
  isothermal vs self-heating caveat, proposed future split not executed),
  `scripts/v03/run_tec_feasibility.py`, and
  `pybamm_engine/forward_runs.py::run_galvanostatic_discharge` (verified
  `isothermal`/`lumped` thermal options, unmodified parameter sets, 60-point
  mesh + IDAKLU 1e-6 per convergence study). Compares `Chen2020` isothermal vs
  `ORegan2022` isothermal/lumped thermal against all 16 sha256-verified TEC
  CSVs: near-isothermal C/10–C/2 RMSE ~49–58 mV for ORegan2022 vs 102–145 mV
  Chen2020; at 2C lumped thermal reduces ORegan RMSE from 160 to 79 mV and
  gives 53.1 °C simulated vs 57.6 °C measured `LogTempMid`. Artifacts:
  `results/v03/tec_feasibility/{report.json,summary.md,manifest.json,*.svg,*.png}`;
  docs `docs/TEC_FORWARD_FEASIBILITY.md` (+ D4 pointer); unit + integration
  tests. Explicitly no fitting/writes, no validation claim (rules 7–9).

### CLI workflow modes: `parallm modes` (2026-12-26)

- **User-facing wizard** (`cli_app/modes.py` catalog +
  `cli_app/commands/modes.py`, wired as `parallm modes`): asks "what do you
  need?" interactively (Questionary with numbered plain-input fallback,
  mirroring `init`) and prints the exact commands for each research workflow —
  workspace setup, OAT sensitivity screen, M3 staged fit, the new 14-parameter
  staged extension, convergence check, TEC feasibility pilot, assemble,
  human REVIEW resolution, approved-only export, baseline simulation and
  single synthetic PyBOP fit — each with its binding scientific caveats
  (SYNTHETIC-only, fail-closed gate, rule 7/8 statements) and the required
  environment (core vs ecosystem). `--list` and `--mode ID` are scriptable;
  piped/non-TTY invocations safely print the catalog instead of prompting;
  unknown ids are a structured `E201`. Guidance only: the command never
  executes anything and never changes scientific state. Docs: `docs/CLI.md`,
  README table; tests `tests/unit/test_cli_modes.py` (8).

### Staged synthetic recovery extension — all 14 `CALIBRATE` parameters (2026-12-26)

- **Extension benchmark** `benchmarks/sensitivity/staged_fit_extension.py`
  (+ `configs/p2/staged_fit_extension.yaml`, reusable
  `calibration/staged.py`, tests `tests/unit/test_staged_extension.py` and
  `tests/integration/test_staged_fit_extension.py`, core env/scipy only)
  covers all 14 assembly-`CALIBRATE` parameters in declared stages validated
  against `results/sensitivity/assembly_lgm50/report.json`: B thermo
  (pos max concentration + pos/neg OCP), C particle transport (D_pos GITT
  rest features + D_neg negative control), D kinetics (pos/neg j0), E
  electrolyte transport (diffusivity, conductivity, transference,
  thermodynamic factor), F microstructure/electronic (three Bruggeman +
  pos conductivity), G held-out synthetic validation. SYNTHETIC only: declared
  truth offsets, 2 mV noise seeds, bounded multi-start fits, staged prior
  propagation; no registry value or dossier decision changed.
- **Results** (`results/sensitivity/staged_fit_extension/`): full coverage
  14/14, but declared-truth recovery **5/14 within 10 %**, 9/14 within 25 %.
  Stage B pos max/pos OCP 0.11 %/0.05 %, neg OCP 2.14 %; D_pos 3.70 %;
  negative-control D_neg 1.3315 vs nominal 1.0 (absorbs D_pos offset);
  kinetics j0 errors 28.15 %/24.54 % with correlation −0.998; electrolyte
  errors 19.4–68.5 % (thermodynamic factor at upper bound); microstructure
  separator 33.8 %, pos conductivity 35.1 %. Held-out RMSE baseline 42.24 →
  staged 3.76 mV (noise floor 1.77 mV); adding D_neg estimate changes
  held-out by −0.515 mV (< declared 2 mV absolute noise threshold, −13.7 %
  relative) — error compensation, not identifiability (rule 7).
- **Not-assessed checks**: the 4 registry-`not_assessed` entries
  (`neg/pos_activation_energy`, `neg/pos_reaction_rate`) have no installed
  Chen2020 key and empty registry `pybamm_names`; reported as
  `not_assessable_current_model`, never invented/fitted.
  Docs: `docs/SENSITIVITY_STUDY.md` §9; CHANGELOG updated.

### V2.6 closed-loop bounded demo under owner override (2026-12-21)

- Implemented `pybamm_closed_loop.closed_loop` (diagnosis, targeted evidence
  requests, deterministic retrieval/extraction/validation, explicit approval-gated
  recalibration requests, hash-chained replayable iteration log) and `parallm loop`.
- Added an auditable **SYNTHETIC** demo over 5 parameters with replayable log:
  `results/v2/closed_loop_demo/` (2 synthetic recalibrations executed via the
  calibration adapter; approvals labelled `SYNTHETIC_DEMO_APPROVER`, not real
  scientific approval; no registry writes).
- Recorded owner gate override (2026-12-21): V2.6 work proceeded despite V2.5
  being formally closed-unmet (frozen v27 0.398 / 0.067 vs >= 0.5 / 0.000). V2.5
  status/thresholds/frozen results are unchanged.

### Documentation and artifact provenance refresh (2026-12-17)

- Added a navigation entry for the V2.5 closed-unmet record and a documentation
  maintenance checklist for version, rubric, benchmark, test-count, and artifact
  provenance updates.
- Added `results/README.md` to distinguish scientific snapshots, synthetic
  studies, private-v4 aggregates, and operational deployment records, with
  source scripts/configs and current regeneration guidance.
- Corrected current setup and suite-count references to use the actual repository
  lockfile paths and measured core-environment scope. Historical test counts remain
  labeled by their original date and environment.

### Private v4 real-retrieval LLM arm run (owner-approved, 2026-12-13)

- Ran the previously unrun `retrieval` arm of the private v4 benchmark under
  the owner's explicit approval, with the frozen protocol unchanged
  (`mimo-v2.6-flash`, prompt v27, 30 items, 3 repeats, BM25 k=8). Association
  numbers are an offline re-score of the same raw outputs; per-item rows stay
  private, public aggregates under `results/v2/v4_retrieval_v27_all{,_assoc}/`.
- Result (mean ± pstdev): association condition **0.481 ± 0.036**, invented
  **0.089 ± 0.042**, value accuracy **0.244 ± 0.016** vs frozen oracle-located
  v27 association 0.398 / 0.067 / 0.456. Real retrieval raises completeness
  above the probe window but roughly halves value accuracy; abstention is
  near zero. Recorded post-closure; V2.5 stays closed (see
  `docs/issues/V2.5_exit_criterion_not_met.md`).
- Also added `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1) and GitHub issue
  templates.

### Coverage pass: measure, fill trust-path gaps, remove dead code (2026-12-13)

- Measured statement coverage of the scoped suite: **83.7%** baseline. Added
  64 tests targeting the riskiest gaps — `registry/model.py` and
  `registry/mapping.py` schema/mapping refusal branches (now 100%), `cli.py`
  exception-to-exit-code paths (76% → 96%), `literature/evidence.py` table
  detection/header context (76% → 89%), `promote` unit/verdict branches
  (80% → 84%). Scoped suite now **926 passed, 8 skipped, 3 deselected, 1
  xfailed**; bare suite **929 passed, 8 skipped, 1 xfailed**; coverage
  **85.2%**. Baseline and the environment-gated modules recorded in
  `docs/ARCHITECTURE.md`; CI now reports coverage (report-only, no gate).
- Removed dead code found by the pass: `registry/model.py::_schema_ok` had no
  callers (`validate_extraction_schema` does its own checks).
- Findings pinned as tests, not silently changed: the signal-2 preceding-
  header walk in `detect_table_blocks` is dead (two-line numeric tables are
  never detected even with a header) — recorded as a known limitation in
  `tests/unit/test_evidence_tables.py`; the `len(values) > 1` guards in
  `promote._quote_supports` are defence-in-depth behind
  `_associated_values`' deduplication contract.
- Verified the PyBOP-gated modules in the ecosystem env (not untested):
  `fitting.py` 85%, `synthetic.py` 90%, `identifiability.py` 95%.

### Multi-chemistry assembly evidence + dependency licence audit (2026-12-13)

- Ran the committed registry through the rubric (v6, `--p2-results
  results/p2`) for the two v3 targets that had no assembly evidence and
  recorded decision counts in `docs/V3_CHEMISTRY_COVERAGE.md`: NMC811/ORegan2022
  FIX 19 / REVIEW 52 / USE 25 (SiOx-variant measurements kept — the target
  states the variant; no CALIBRATE because the P2 observability join is
  Chen2020-specific); Li-metal/Xu2019 FIX 15 / REJECT 41 / REVIEW 33 / USE 7
  (graphite negative-electrode parameters correctly blocked on chemistry;
  `neg_bruggeman_electrode` REVIEW via unstated-chemistry escalation, recorded
  as observed). No value, threshold or rubric rule changed.
- Dependency licence audit of both environments (core 77 packages, ecosystem
  120): **no GPL/AGPL anywhere**; exceptions are `casadi` LGPL-3.0-or-later
  (transitive solver library, unmodified) and MPL-2.0 `certifi`/`pathspec`
  (file-level). MIT distribution is licence-clean. Recorded in
  `docs/INSTALLATION.md`.

### Delegated owner decisions taken and enacted (2026-12-13)

All open owner decisions were researched and decided under the owner's
delegation; the full options/evidence/rationale record is
`docs/DECISION_RECORD_2026-12-13.md`.

- **D-1 PyPI version: `0.2.0b2`, not `0.2.0`.** v0.2 scope is incomplete
  (V2.5 criterion unmet, V2.6 not started), so a final would misrepresent
  completeness. Upload/tag/Zenodo remain a single owner action (credentials).
- **D-2 D4 dataset: acquired for feasibility only.** The Brosa Planella (2021)
  LG M50 25 °C set (BSD-3-Clause) is archived locally via the new
  `scripts/fetch_tec_dataset.py` (verify-then-archive against the pinned
  `v1.0` commit `978f8c38…`, 16 files, sha256-pinned; raw CSVs gitignored under
  `data/experimental/tec_lgm50_2021/`). Committed manifest:
  `data/registry/dataset_tec_lgm50_2021.json`. Not calibration or validation
  data; no fitting performed; the Chen2020 author-request path stays primary.
- **D-3 V2.5 stays closed**; reopening is a new milestone. V2.6 hard-gated.
- **D-4 graphite-SiOx → LFP transfer, rubric v6.** `neg_activation_energy`,
  `neg_bruggeman_electrode`, `neg_particle_diffusivity`, `neg_reaction_rate`
  escalate `USE`/`FIX` → `REVIEW` on the graphite-only LFP target (measured
  properties of the SiOx-doped active material do not transfer). Kept:
  `neg_electrode_ocp` + `neg_exchange_current_density` stay `USE` (the
  installed Prada2013 set adopts exactly these Chen2020 LG M50 functions —
  verified by introspection of PyBaMM 26.8.0.0), plus the zero-assumptions and
  topology at `FIX`. LFP decision counts: FIX 14→12, USE 7→5, REVIEW 66→70;
  LG M50 unchanged. Default rubric bumped `rubric-v5` → `rubric-v6`; v5 stays
  reproducible. Tests: `tests/unit/test_siox_variant_transfer.py` (7 tests).
- **D-5 `D_neg` stays `MEASURE`** until the four conditional-CALIBRATE gates
  are recorded (the TEC dataset has no GITT block, so gate 1 stays open).
- **D-6 `REJECTED` export override: none, ever.** Skip-with-reason is terminal;
  recorded in `docs/JSON_EXPORT_TRUST_MODEL.md`.
- Test fixtures no longer hardcode the rubric version (they derive it from the
  CLI default): the export binding check correctly rejected gates stamped
  `rubric-v5` against `rubric-v6` assemblies when the default was bumped.

### Test hermeticity fix + release-checklist verification (2026-12-13)

- Added `tests/conftest.py` with an autouse fixture that isolates `Path.home()`
  and clears `PARALLM_CONFIG` for every test. The CLI resolves its user config
  from `~/.config/parallm/config.toml`, so a developer-created config changed
  which validation checks are available: `test_runner_validate_json_marks_
  unavailable_checks` passed with no user config and failed once `parallm init`
  had created one (the CLI behaviour is correct — the check legitimately runs
  when a registry is configured — the test was not hermetic). With the fixture
  the bare suite is fully green: **858 passed, 8 skipped, 1 xfailed** (867
  items, CPython 3.14.10), scoped run unchanged at **855 passed, 8 skipped, 3
  deselected, 1 xfailed**.
- `docs/CLI_RELEASE_CHECKLIST.md` completed as a verification pass: every item
  checked with recorded evidence (offline CLI smoke, import compatibility, ruff,
  secret scan, both pytest scopes, assemble/export regressions, scientific-
  honesty assertions, docs/packaging items). Left genuinely outstanding:
  cross-platform smoke (macOS/Windows, owner) and the owner-gated release
  actions (PyPI upload, tag/release, Zenodo deposit).
- `CITATION.cff` `date-released` corrected from 2026-11-08 to the `0.2.0b1`
  release date 2026-11-27. `docs/STEP4_TRANSFER_REVIEW.md` added to the MkDocs
  nav. All three GitHub workflow files re-validated by YAML parse.

### D4 dataset candidate audit (documentation only, 2026-12-13)

- Added `docs/D4_DATASET_CANDIDATE_TEC.md`: a **candidate, not selected**
  licence-cleared LG M50 dataset (Brosa Planella, Sheikh & Widanage 2021,
  *Electrochimica Acta* 388:138524; GitHub `v1.0` BSD-3-Clause, Zenodo v1.0
  `10.5281/zenodo.4864437`) found in the D4 search. Read-only audit of all
  sixteen 25 °C CSVs verified LG M50 identity, C/10–C/2–1C–2C discharges,
  2.5–4.2 V, CC-CV charge (~1.67 A), 25 °C chamber, time-synchronised V/I/T
  and measurement IDs 6310–6325, with per-file sha256 prefixes recorded.
- Caveats stated with the candidate: cell temperature reaches 33.9 °C at 1C
  and 57.7 °C at 2C (isothermal 25 °C fitting defensible only at C/10/C/2);
  cell lot/generation equivalence to the Chen2020 set is unverified; no GITT
  block exists for the `D_neg` gate. **No data was imported or fitted, and no
  selection was made.** Linked from the docs nav, SCIENTIFIC_LIMITATIONS §2
  and P5_DATA_ACQUISITION. The existing "no eligible dataset in-repo"
  conclusion is unchanged.

### Build metadata: pin PyBOP to the verified 26.10 stack (2026-12-13)

- Limited the `ecosystem` extra to `pybop==26.10` (was `>=26.10,<27`): 26.12
  replaced the dict-backed `Dataset.data` with a polars `LazyFrame`. The
  touched read paths are version-safe, but the pinned stack is only verified
  at 26.10. Replaced the deprecated license table/classifier with SPDX
  `license = "MIT"`. Verified: warning-free sdist/wheel build, clean-venv
  install, `parallm --help` / `--version`; core suite 855 passed, 8 skipped,
  3 deselected, 1 xfailed; ruff clean.

### V2.5 formally closed — exit criterion NOT met (owner decision, 2026-12-13)

- V2.5 (evidence layer) is **closed with its exit criterion unmet**. The frozen
  v27 arm stands as the final measurement: condition completeness (association)
  **0.398 ± 0.020** against ≥ 0.5, false extraction **0.067 ± 0.033** against
  0.000 (private v4, 30 items, 3 repeats, `mimo-v2.6-flash`). The criterion was
  **never relaxed**; no further test-half run was performed and no post-hoc
  threshold change was made (owner decision 2026-11-27 to stop after v27;
  formal closure recorded 2026-12-13).
- **V2.6 (closed loop) remains hard-gated and not started**: closing V2.5 with
  the criterion unmet does not unlock the automated loop. Reopening V2.5 is a
  new milestone requiring explicit owner assignment; the tracked candidate
  work package (evidence flags + multi-stage source-tracked extraction +
  deterministic verifier) and the open owner decisions (SI re-extraction for
  the 7 unreachable temperatures; cell-header windowing) are recorded in
  `docs/issues/V2.5_exit_criterion_not_met.md`.
- Roadmap, execution plan and the tracking issue updated accordingly. The
  2026-11-28 real-retrieval run (value 0.573 vs 0.968 oracle; false extraction
  0.137) independently reinforces the evidence-layer finding and is cited in
  the issue note.

> **Archival note (2026-12-13).** Older entries below reference
> `docs/HANDOFF.md` and `docs/REMAINING_TASKS.md`. Both were intentionally
> removed from `docs/` in `5cb1091` ("docs: clean repository layout and refresh
> README", 2026-11-24); untracked copies live under the gitignored
> `local_archive/docs/`. Those changelog entries are kept as historical records
> and are not dangling links to current documentation.

### Real-retrieval LLM run committed (2026-12-13)

- Preserved the 2026-11-28 live run under `results/real_retrieval/`: 8 dev + 87
  + 87 eval calls (`mimo-v2.6-flash`, 3 repeats per eval arm) comparing real
  BM25 retrieval with the oracle-located probe window on the public 37-item v3
  fixture. Raw model outputs, per-repeat reports, aggregates and the run report
  (`REPORT.md`) are committed verbatim; no prompt, scorer, retrieval setting or
  gold answer was changed.
- Eval-split result (mean ± std, 29 items): value extraction **0.573 ± 0.037**
  vs **0.968 ± 0.001** (oracle), provenance **0.605 ± 0.012** vs **0.935 ±
  0.002**, false extraction **0.137 ± 0.016** vs **0.000**, abstention **0.600**
  vs **1.000**; gold-passage recall@8 **0.448** (16/29 gold passages absent from
  the top-8). Public benchmark, one model, not a blind held-out estimate; the
  report separates gold-not-retrieved from retrieved-but-extracted-wrongly
  failures.
- Merged the `eval/real-retrieval` runner support (`--out-dir` artifact
  confinement, live-metadata keyword-collision fix) into the trust-layer branch.
- Updated README, `docs/BENCHMARK_RESULTS.md`, `docs/P5_RETRIEVAL_ABLATION.md`,
  `docs/SCIENTIFIC_LIMITATIONS.md` (§4d) and `docs/ROADMAP_V0.2.md` with the
  measured gap; refreshed stale test counts in README, QUICKSTART and
  ARCHITECTURE, and removed stray heredoc markers from
  `docs/STEP4_TRANSFER_REVIEW.md`.

### Promotion value/unit fix (2026-12-13)

- `promote` reads a candidate value in its own stated unit and converts once; a
  canonical value paired with a non-canonical unit is refused (0.25 % is
  0.0025, not 25 %). Quote values are deduplicated by exact value instead of
  `round(value, 12)`, which collapsed small numbers such as 3.3e-14 to zero.
- Regression fixtures updated and CLI-level regressions added; core suite
  **855 passed, 8 skipped, 3 deselected, 1 xfailed**; ruff clean.

## [0.2.0b1] — 2026-11-27

v0.2 "Parameter Assembly" beta. All content below was previously under
[Unreleased] and is released as-is: scientific caveats (synthetic-only
results, rules 7/8/10, V2.5/V2.6 gated status) are unchanged by the release.

Scope, exit criteria, risks and decisions: `docs/ROADMAP_V0.2.md`.
Positioning/competitive scan: `docs/POSITIONING.md`. Milestone plan:
`docs/V2_EXECUTION_PLAN.md`.

### v0.3 milestones integrated (2026-11-27, three isolated worktrees merged)

Three ungated v0.3 TODO items landed on `main` via separate worktrees
(`v03-multichem` `c80c320`, `v03-observables` `94e2858`, `v03-param-set`
`561a848`; merge commits `65f2e61`/`315f0bb`). Conflicts in `mkdocs.yml`
and `pybamm_engine/{__init__,engine}.py` resolved by keeping all three
sets of exports/helpers.

- **First-party parameter set candidate** (`scripts/v03/build_param_set.py`,
  `configs/v03/param_set.yaml`, `results/v03/param_set/`): a deterministic,
  provenance-carrying artifact with 27 fields (11 documented Chen2020
  discrepancies + 16 documented set-extension families). Every field records
  source/locator/status; unsourced fields carry `NOT_RECORDED` /
  `NOT_APPLICABLE` sentinels, never invented values. `exportable: false`:
  no human gate, no registry writes, no named PyBaMM set registered.
  `docs/FIRST_PARTY_PARAMETER_SET.md` clarifies the 11-vs-16 distinction and
  states that operative values come from PyBaMM/Chen2020, not literature
  validation or identifiability.
- **Multi-chemistry coverage** (`configs/v3/`, `specifications/targets.py`,
  `docs/V3_CHEMISTRY_COVERAGE.md`): declarative target specs for LFP/graphite
  (`Prada2013`), NMC811/LG M50 (`ORegan2022`) and Li-metal/NMC (`Xu2019`),
  plus coverage metadata. All set names, chemistry fields and OCP identifiers
  are introspected from installed PyBaMM 26.8.0.0. No `NMC811`-named set and
  no LMO set exist in the pinned install — recorded as `UNRESOLVED`, not
  fabricated. `Prada2013` lacks a graphite OCP (PyBaMM substitutes a Chen2020
  fit, documented). v0.2 LG M50 behaviour unchanged.
- **Forward observables** (`pybamm_engine/observables.py`,
  `calibration/identifiability.py::multi_observable_fim`,
  `benchmarks/observables/run_forward_observables.py`, `results/observables/`,
  `docs/FORWARD_OBSERVABLES.md`): EIS, OCV-vs-SOC, dQ/dV and GITT-D helpers
  with all PyBaMM 26.8.0.0 API signatures verified by introspection. PyBaMM
  has no dedicated OCV-SOC/GITT/dQ-dV APIs, so these are composed from
  verified primitives (`EISSimulation`, `Experiment`/`Simulation`/`step`,
  stoichiometries). Stacked-FIM diagnostics are synthetic-only; a successful
  fit is still not proof of identifiability and no real-data claim is made
  (D4). Real-data noise robustness remains untested.

### Observable-augmented observability diagnostic (2026-11-27)

- Added `benchmarks/observables/diffusivity_multi_observable_fim.py`,
  `configs/v03/observable_identifiability.yaml` and SYNTHETIC-labelled
  artifacts `results/observables/diffusivity_multi_observable_fim.{json,md}`.
  The study perturbs the `Negative particle diffusivity [m2.s-1]` scale factor
  (2 % central difference, same device as the committed feasibility study) and
  stacks voltage, GITT-D and EIS Jacobians through `multi_observable_fim` with
  declared per-observable noise.
- **Corrected result (2026-11-27; numbers superseded by the unit correction
  below):** voltage-only FIM 9.029e4 → augmented **1.796e5** (implied relative
  SE 0.333 % → 0.236 %; SE reduction factor **1.41**). The low-SOC GITT pulse
  drop (mean |S| 0.082) and sqrt(t) relaxation slope (0.100) clear the recorded
  0.05 bar, so the verdict flips from `UNOBSERVABLE` to `OBSERVABLE` under the
  declared conjunction rule. The committed baseline is still reproduced exactly
  (Δ = 0.0 at 0.5C/1C/2C).
- **Correction:** the first committed run used the PyBaMM default **100 % SOC**
  for GITT, where the graphite OCP is flat. Its "no flip" conclusion was a
  protocol artefact, not a transport result. The committed protocol now starts
  at 20 % SOC / 0.2C, chosen a priori; a validity grid over SOC 0.15–0.30 and
  0.1–0.2C showed every low-SOC point clears the bar, and 0.15 SOC at 0.5C was
  rejected because V_min = 3.03 V approaches the 3.0 V cutoff. A
  `gitt_protocol_warnings()` guard now flags full-charge GITT runs, and an
  integration test pins the corrected protocol's signal. The EIS null is
  unchanged and remains a PyBaMM 26.8.0.0 formulation limitation.
- **Joint collinearity check (2026-11-27; numbers superseded by the unit
  correction below):** added a three-parameter joint FIM
  (`D_neg`, `j0_neg`, `D_e` free together) to the same benchmark; artifact
  `results/observables/joint_diffusivity_fim.{json,md}`. `D_neg` marginal
  relative SE **0.263 %** (single-parameter reference 0.236 %; variance
  inflation **1.25**), correlations 0.153 (`j0_neg`) and −0.444 (`D_e`), all
  below the declared 0.9 warning. The classification stays `OBSERVABLE` and
  the collinearity check passes; the joint fit gains **1.79×** in `D_neg` SE
  over the voltage-only joint fit. A 0.5/1/5 % finite-difference step sweep
  leaves the classification unchanged (max SE deviation 0.59 %, max
  correlation deviation 0.006). Honest nuance: the voltage-only joint set
  already meets the relative-SE limb but not the per-block |S| limb (0.0476),
  so the flip is a **conservative classification flip**, not evidence that
  voltage data are uninformative.
- **Unit correction (2026-11-27):** the first two runs built the FIM from
  dimensionless sensitivities divided by a noise **in volts**, so every
  implied SE was scaled by its own observable's `y_scale` and the
  information-gain figures were meaningless (this was found by the recovery
  dry-run, whose raw-voltage SE disagreed by two orders of magnitude). The
  FIM now uses raw sensitivities against noise in observable units; GITT
  feature noises are propagated from the 1 mV per-sample noise (end-of-rest
  σ, pulse drop √2·σ, sqrt(t) slope σ/√Sxx in V·s^−½). **Corrected numbers:**
  voltage-only FIM 857.2 → augmented 869.1, true relative SE 3.42 % → 3.39 %,
  SE reduction **1.007×**; joint `D_neg` marginal SE **4.52 %** (single
  3.39 %, variance inflation **1.78**), correlations 0.36 / −0.655 / −0.657.
  The `UNOBSERVABLE → OBSERVABLE` verdict **survives** but is decided entirely
  by the per-block mean-|S| limb (0.0476 vs 0.100): GITT changes the label,
  not the precision. The joint `OBSERVABLE` label has 0.5 percentage points of
  margin against the recorded 5 % rule and is threshold-sensitive.
- **Limits of the flip:** only three parameters are free; function-valued
  `j0_neg`/`D_e` are perturbed by a constant multiplier, so their functional
  form is assumed known; other parameters remain fixed. The GITT features
  include ohmic/kinetic overpotential; this is a local synthetic FIM, not an
  identifiability proof (rules 7/8). The dossier action stays `MEASURE`
  pending owner review (rule 10).
- **Recovery + profile dry-run (2026-11-27, synthetic):**
  `benchmarks/observables/diffusivity_gitt_recovery.py` +
  `configs/v03/diffusivity_recovery.yaml`, artifact
  `results/observables/diffusivity_gitt_recovery.{json,md}`. Joint weighted
  least squares of the three scale factors on §2.7 GITT raw voltage (four
  declared starts, declared truth 0.5 / 0.7 / 1.3, seed 20261127) plus a
  profile likelihood over `D_neg` (11-point grid, χ² = 3.841 rule). `j0_neg`
  recovers (z = 0.23); `D_neg`/`D_e` fail the multi-start spread rule
  (1.15 / 1.12 > 1.05) on a shallow valley (ρ = −0.899 GITT-only); the
  profile is closed at [0.35, 0.82] (95 %) — bounded, not pinned. Parameters
  touching a FIM null space are reported as unconstrained with infinite SE and
  never counted as recovered (pinned by an SPM integration test). Synthetic
  only (rules 7/8); gates 2/3 of `docs/D_NEG_ACTION_DECISION.md` remain
  unsatisfied until re-run on real data.
- **Deliverables (2026-11-27):** a measurement specification for an
  experimental GITT dataset (`docs/EXPERIMENTAL_DATA_REQUIREMENTS.md` §2.7:
  20 % SOC start, 0.2C, 120 s pulse / 180 s rest × 5, feature list and
  acceptance criteria for the T6 search) and the owner decision package for the
  `MEASURE` vs `CALIBRATE` action (`docs/D_NEG_ACTION_DECISION.md`). **No
  decision was taken**: the deterministic observability join
  (`assembly/observability.py`) still reads only the voltage-only P2 artifact
  and the dossier action stays `MEASURE` (rule 10). **Owner decision
  (2026-11-27): option C — conditional `CALIBRATE`.** The action stays
  `MEASURE` until all four gates are recorded: a §2.7-compliant licensed
  dataset, synthetic joint parameter recovery on it, a closed profile
  likelihood for `D_neg`, and a pre-declared calibration/validation split.
- Recorded tool finding: PyBaMM 26.8.0.0 EIS does not respond to solid
  diffusivity (100× change gives ~8e-5 relative Re(Z) change) while responding
  to kinetics (~0.37 for 10× exchange-current density). A positive control and
  a pinned integration test make this explicit, and fail if a future PyBaMM
  release changes it.
- No calibration objective, registry record or dossier decision changed
  (rule 10); rules 7/8 guard the interpretation. Unit tests cover the pure
  helpers; an ecosystem-free integration test runs a tiny protocol under the
  pinned PyBaMM.

**V2.6 remains blocked** by the owner decision to keep D9 and the
2026-11-22/27 holds in force (V2.5 exit criterion still open). Experimental
dataset acquisition remains blocked on licensing; local-model experimentation
remains blocked on D3's revisit condition. Verification: `ruff` clean,
`mkdocs build --strict` clean, core scope **738 passed, 9 skipped, 3
deselected, 1 xfailed**.

### V2.5 owner decision: stop after v27 (2026-11-27)

- Kept the frozen **v27 all-30 result (0.398 / 0.067)** as the final V2.5
  measurement. V2.5 remains open; V2.6 stays gated. No threshold or criterion
  was relaxed and the test half was not run again.
- Dev-only explorations recorded but **not** promoted: v28 prompt (0.454 /
  0.000), opt-in `v25+ctx` evidence expansion (0.457 / 0.022 vs control
  0.451 / 0.067), and the label-free `entailment` discipline (a measured
  no-op on frozen v27 raws). None closes the ≥0.5 gate.
- Details: `docs/V2_PRIVATE_V4_BENCHMARK.md` §4.6.

### V2.5 v27 final measurement (2026-11-26)

- Froze the v27 prompt and both value-local association abstention rules on
  dev only, then evaluated the **test half once** with the same MiMo V2.6 Flash
  extractor (3 repeats, no further changes).
- Final all-30 result: condition accuracy **0.398 ± 0.020** (association) and
  **0.384 ± 0.038** (trace); invented rate **0.067 ± 0.033** (association).
  This improves on the frozen v25 association 0.254 / 0.044, with chemistry
  0.143 → 0.455, but **V2.5 still fails both gates** (≥0.5 / 0.000).
- No rule was changed against the test half; the residual invented claims
  stand as measured. Details: `docs/V2_PRIVATE_V4_BENCHMARK.md` §4.5.

### V2.5 prompt arm v26 — over-abstention fix (2026-11-26)

- Diagnosed the remaining v4 gap from the frozen v25 raw outputs: **5 of 6
  category-E items return `[]`** even though the value is verbatim in the
  evidence. The model is over-abstaining when conditions are absent, not
  failing to retrieve the value.
- Added an opt-in **v26** extraction prompt: the frozen v25 prompt plus one
  paragraph that separates “no parameter value” from “no conditions”. The
  schema, evidence builder, scorer and discipline are unchanged; `v25` remains
  the default and byte-for-byte frozen.
- Added `--prompt-version {v25,v26}` to the v4 runner, a `_v26` raw/rows
  suffix, and separate `--private-out` handling so new runs cannot clobber the
  frozen v25 raws. Public summaries now record the prompt version.
- Added unit tests that pin v26 to “v25 + exactly one paragraph” and reject
  unknown prompt versions. Verification: ruff clean; core scope **585 passed,
  8 skipped**.
- **Measured dev result (3 repeats, MiMo V2.6 Flash, 2026-11-26):** abstention
  0.507 → 0.400 and value-found 0.396 → 0.489 versus frozen v25 dev, but
  condition accuracy did not improve (0.200 trace / 0.216 association vs
  0.226 / 0.234) and invented conditions worsened (0.200 / 0.067 vs 0.096 /
  0.022). The A/B is confounded by the extractor change (quote verification
  0.882 vs 1.000), so no prompt-only effect is claimed. Category-E recovery
  was partial (E4 2/3, E6 1/3, E5 0/3). **The test half was not run.** Details:
  `docs/V2_PRIVATE_V4_BENCHMARK.md` §4.3.

### V2.5 evidence reachability audit (2026-11-26)

- Added `scripts/v2/audit_v4_reachability.py` and the additive
  `gold_condition_reachable` / `evidence_ceiling` diagnostics. No model calls;
  the scorer, fixture, evidence builder and threshold are untouched.
- Measured the **upper bound** implied by the frozen v25 evidence windows:
  177/210 gold fields reachable (0.843; dev 0.829, test 0.857). Per field:
  chemistry/SOC/method 1.000, protocol/format 0.900, temperature 0.767,
  **cell 0.333** — the cell-product header is outside the probe window for
  20 of 30 items. The headroom is therefore chemistry, SOC and method, not
  cell. Public summary is aggregate only; per-item gaps stay under
  `data/private_v4/`.
- Added unit tests for the reachability helpers; core scope re-run: 590 passed,
  8 skipped. This is reported as a scientific limitation, not used to relax
  the V2.5 exit criterion.

### Production CLI frontend (2026-11-23)

- Added `parallm` as a Typer/Rich frontend over the existing engine: workspace
  setup (`init`, `status`, `project`), diagnostics (`doctor`), extraction,
  validation, evidence/provenance (`evidence`, `explain`), assembly,
  synthetic-only calibration reporting/fitting, approved-only export and
  pinned PyBaMM simulation.
- Preserved the historical `main(argv)`/`load_target` API and the four
  `parallm assemble` outputs. Added `python -m pybamm_closed_loop`.
- Added a shared terminal design system, a source-derived capability matrix,
  command documentation and a release checklist under `docs/`.
- Scientific boundaries unchanged: extraction produces candidates, validation
  is deterministic, export requires human approval, and no real-data fitting
  command was added.

### Deferred live runs — supplement text restored locally (2026-11-22)

- Restored the Chen2020 supplement corpus locally from retained git history
  (raw text blob `d7b4ccad…`, sha `80f2c08b…` verified against
  `ACQUISITION.md`; segments blob `1a95b7ad…`; manifest entry from
  `7e1c54d…`). Store files stay gitignored; only the `documents.json` entry
  is tracked.
- Live-guard dry-run now covers the full **37 v3 items / 111 calls** (~1.528M
  prompt tokens) and 30 v4 items / 90 calls. Live runs remain deferred until
  the owner exports `PYCL_LLM_*` and says go; no model call was made.

### Milestone decisions (2026-11-22)

- **V2.6 held (owner):** the closed loop does not start until the V2.5 exit
  criterion closes (≥0.5 completeness / 0.000 invented; current best
  0.310 / 0.044), even though all four gate milestones (V2.1–V2.4) now meet
  their exit criteria. No V2.6 implementation starts before then.

### V2.2 traceability close-out (owner-confirmed provenance)

- Recorded the owner-confirmed Chen2020 article PDF sha256
  (`99d8f38a383e367aba5a8c3de74fdaf6ca9051842b0ddd75ca3ef1a238afb551`)
  in `docs/DATA_PROVENANCE.md` and the supplement PDF sha256
  (`ab629418ba0edc3f81122354e3fc7b02b58f1bbe8bb0a86073f8ea7b1a05f022`)
  in `data/raw_documents/chen2020_supplement/ACQUISITION.md`; the
  owner-supplied PDF was ingested locally with `scripts/fetch_chen2020.py`
  (hash-verified; not redistributed at the time).
- **Redistribution decision (owner, final 2026-11-22):** the PDF was briefly
  tracked in commit `b6c2b36` and then **untracked** at HEAD — the owner
  reversed the tracking decision over licensing concerns. The licence stays
  verified CC BY-NC-ND 4.0, but the fetched-only policy is restored: derived
  text extracts and the supplement stay gitignored/fetched-only. `.gitignore`,
  README and the provenance/ingestion docs were updated accordingly. The PDF
  blob remains reachable in git history from `b6c2b36` (no history rewrite
  per the hard operating rule).
- **Licence verified** from the article PDF's own first page: **CC BY-NC-ND
  4.0** (verbatim statement recorded in `docs/DATA_PROVENANCE.md`), resolving
  the earlier UNVERIFIED status; the redistribution policy stays fetched-only
  pending an owner decision.
- **Text-extract discrepancy (disclosed):** the pypdf extraction of the
  owner-supplied PDF (`4c1bc8cd…`) does not reproduce the recorded text
  extract (`dffc1f9f…`; inline-formula glyph handling; `pdftotext` variants
  also fail). The historical extract — the corpus of record behind every
  committed v3 result and registry quote — is retained in git history and
  restored locally as the store corpus and quote-verification archive.
- **17 traceability flags closed** by backfilling verbatim quotes from the
  archived article text (`scripts/backfill_chen2020_quotes.py` + probes in
  `registry/sources.py`; deterministic `extract_quote`, re-verified before
  write, revision-logged in `revisions.jsonl`; values/units/conditions/
  statuses untouched). `parallm assemble` now reports **traceability
  ok=96 / warn=0 / fail=0** and **53/53** recorded quotes verify. A fresh
  seed reproduces the quotes (the probes are part of the seed specs).
- Path-bug fixes: `scripts/fetch_chen2020.py` resolved `REPO_ROOT` one level
  too high (`parents[2]` → `parents[1]`), and `literature/availability.py`
  likewise (`parents[2]` → `parents[3]`) — `article_source_text_available()`
  had silently always returned False, so article-dependent tests skipped.
- Verification: ruff clean; `mkdocs build --strict` clean; core scope 462
  passed, 8 skipped, 3 deselected (6 new unit tests in
  `tests/unit/test_backfill_chen2020_quotes.py`; the real-registry
  integration test now runs instead of skipping).

### V2.5 association discipline (condition↔value association)

- Added the deterministic **association discipline** for v4 condition scoring
  (`src/pybamm_closed_loop/eval/association.py`, opt-in
  `--discipline association`; `trace` stays the default and reproduces the
  committed canonical metrics exactly, regression checked). A condition must
  be supported inside the **local scope of the candidate's verified quote** —
  the table row plus table caption/column-header region, or the quote sentence
  plus one adjacent condition-bearing sentence — instead of merely occurring
  somewhere in the evidence. Document-level fallback is allowed only for
  temperature/cell/chemistry/format and only from explicitly global
  statements (the `EXPERIMENT CONDITIONS` block, table caption/column-header
  regions, `all experiments`-style sentences); SOC and protocol stay
  value-local (the document's GITT C/10 statement may attach to a
  GITT-method value only). `Experiment` column labels are rejected as
  methods; only recognised method families are accepted. Every verdict
  records scope + rule (`association_rule_counts`,
  `association_fallback_rate`).
- Runner: `benchmarks/v2/run_v4_evaluation.py` gains `--discipline
  {trace,association}`, `--split {all,dev,test}` (seeded split in
  `configs/retrieval/dev_test_split.json`) and `--private-out`. The shared
  trace matcher moved to `literature/evidence.py::condition_in_text`
  (behaviour unchanged).
- Offline re-score of the frozen raw outputs (no model calls), rules frozen on
  the dev half then the test half evaluated once: invented-condition rate
  0.108 → **0.044** (all 30), 0.096 → 0.022 (dev), 0.120 → **0.067** (test);
  condition-field accuracy flat (0.249 → 0.254); method accuracy 0.51 → 0.58.
  Trade-offs (chemistry 0.11 → 0.09; strict local-method rule in the `v25`
  multi-window arm) are disclosed in `docs/SCIENTIFIC_LIMITATIONS.md` §4c.
  Results: `results/v2/v4_association{,_dev,_test}/`, trace baselines
  `results/v2/v4_trace_all|_dev|_test/`; design
  `docs/V2_PRIVATE_V4_BENCHMARK.md` §4.2/§7.6. Verification: ruff clean;
  34 new unit tests; core scope 440 passed, 15 skipped, 3 deselected.

### V2.1 owner-reviewed applicability labels

- Recorded the owner's 2026-11-20 approval on all 24 applicability cases
  (`reviewed_by="owner"`, `reviewed_on="2026-11-20"`; private case set
  otherwise unchanged). Re-ran `benchmarks/v2/run_applicability.py`: agreement
  remains **0.958** (24 cases, 1 mismatch), now reported as 24 reviewed /
  0 drafted, so the V2.1 exit criterion is met. Updated ROADMAP, execution
  plan, handoff, remaining-tasks, scientific-limitations and README status.
  Verification: ruff clean; core scope 406 passed, 15 skipped, 3 deselected.

### V2.7 v4a applicability mini-benchmark

- Added the v4a conflict-resolution mini-benchmark (`docs/V4A_MINI_BENCHMARK.md`):
  7 public same-source-conflict cases built deterministically from the
  committed registry, a private drafted answer key, a frozen dev/test split
  and a scorer that reports decision/choice agreement. Gold rule `v4a-gold-1`
  is evidence-grounded (adopt the source's operative value), not an
  independent expert judgement. Verification: ruff clean; core scope 405
  passed, 15 skipped, 3 deselected.

### V2.7 docs site and examples gallery

- Added the MkDocs documentation site (`mkdocs.yml`, `docs/index.md`,
  `docs/examples.md`, `requirements/docs.txt`) and a GitHub Pages workflow
  (`/.github/workflows/docs.yml`) that builds with `mkdocs build --strict`.
- Added the examples gallery (`examples/`): three deterministic offline
  examples with unit tests (v3 retrieval recall, synthetic-validation figure,
  dossier assembly). Outputs are gitignored under `examples/output/`.
- README links the documentation site. Verification: `mkdocs build --strict`
  clean; ruff clean; core scope 400 passed, 15 skipped, 3 deselected.

### Owner decisions recorded (documentation only)

- Owner decisions (2026-11-20) applied to `docs/REMAINING_TASKS.md` and
  `docs/HANDOFF.md`: the 24 drafted applicability labels are approved; V2.5
  continues with evidence-layer work; the prepared live runs are approved but
  blocked on `PYCL_LLM_*` env vars; git history is retained (no rewrite);
  Zenodo 4032561 is not eligible as independent validation. The Chen2020
  article PDF and licence remain open. No code or results changed.

### Remaining-tasks checklist refreshed with decision evidence (documentation only)

- `docs/REMAINING_TASKS.md` now carries the exact owner-decision evidence:
  the Chen2020 article PDF is absent, the supplement PDF sha256 is computed for
  owner confirmation, the 17 traceability parameters are listed, and the live
  run call counts are stated. No code or results changed.

### Synthetic-validation figure, CI clean-checkout fix and oracle-label sync

- Added `scripts/plot_synthetic_validation.py` and unit tests; regenerated the
  missing V2.4 headline figure
  `results/v2/synthetic_validation/heldout_rmse.png` from the committed reports
  (left: 5-seed 4.4 → 1.1 → 4.4 mV; right: 18-run mismatch). Labelled SYNTHETIC;
  no simulation, model download or network access.
- Fixed CI: the v4 dry-run planner and v4 split-coverage tests now skip when
  the git-ignored `data/private_v4/fixture/` is absent; the v3 split gate still
  runs. CI run 44710982968 is green on all five jobs.
- README oracle label corrected to "location oracle, not a performance upper
  bound" (561 vs 43,371/45,640 chars, ~81x); `ORACLE_LABEL` and current docs
  now use the clarified wording, while historical CHANGELOG entries, the
  superseded `offline_side_by_side.py` script and committed results remain
  untouched.
- Verification: ruff clean; core scope 397 passed, 15 skipped, 3 deselected.

### Remaining-tasks checklist (documentation only)

- Added `docs/REMAINING_TASKS.md` with the owner decisions, gated engineering
  items and prepared live commands; linked from `docs/HANDOFF.md`. No code or
  results changed. Verification: ruff clean; core scope 392 passed,
  15 skipped, 3 deselected.

### Retrieval improvement — oracle-label clarification and live-run planner

- Measured evidence volume from the committed raw rows
  (`results/v2/retrieval_improvement/offline_side_by_side_v2.{json,md}`,
  script `benchmarks/v2/offline_side_by_side_v2.py`): oracle compact supplies
  mean **561 chars** (one probe window), BM25 baseline **43,371 chars** and
  tuned BM25 **45,640 chars** (8 segments each) — about **81x** more text.
  The oracle arm is therefore a *location* oracle, **not a performance upper
  bound** when evidence volume differs. The label is now
  "oracle-located (probe window; NOT a performance upper bound)" in the new
  results file and in `docs/V2_PRIVATE_V4_BENCHMARK.md` §7.5. The old
  `offline_side_by_side.{json,md}` was left untouched.
- **v4 side-by-side by split** (same new file): dev (n=15) value found
  0.200 oracle / 0.400 BM25 / 0.533 tuned; condition accuracy 0.181 / 0.257 /
  0.257. Test (n=15) value found 0.333 / 0.733 / 0.733; condition accuracy
  0.190 / 0.248 / 0.257; invented conditions 0.133 / 0.000 / 0.000.
- Added tuned LLM arms (`retrieval_bm25_tuned_strict` in P5,
  `retrieval_tuned` in v4) and `benchmarks/v2/prepare_live_retrieval.py`,
  which has **no model client**: `--dry-run` prints prompts, item/call counts
  and char/4 token estimates. No live command was executed. Dry-run estimates
  at the current checkout: v3 22 locally available items, 66 calls, ~158.5k
  prompt tokens/run (~475.5k total); v4 30 items, 90 calls, ~366.2k tokens/run
  (~1.099M total). The v3 live run needs the local Chen2020 article ingest
  first, after which it covers 37 items / 111 calls; re-run the dry-run for
  the exact post-ingest token estimate.
- Tests for the clarified parser, arm wiring and planner (3 new).
  Verification: ruff clean; core scope 392 passed, 15 skipped, 3 deselected.

### Retrieval improvement — offline arm wiring and side-by-side

- Added the selected retrieval configuration (tuned BM25 `b=0.5, k1=1.5`) as
  clearly labelled **offline-only** arms: P5 condition `offline_bm25_tuned`
  ("deterministic offline (real retrieval (BM25, tuned b=0.5))") and v4 mode
  `offline_bm25_tuned` (same label). The v4 runner also accepts `--offline-all`
  to run any requested mode with the deterministic extractor, so oracle and
  baseline BM25 could be measured without a live call; no `--live` is needed
  for those runs. Oracle arms remain labelled "oracle-located (upper bound)".
- New result files only: `results/p5/benchmark_v3/{report,aggregate,raw_outputs}_offline_bm25_tuned*`,
  `results/v2/v4_offline_{oracle,bm25,tuned}/`, and the script-generated
  side-by-side table `results/v2/retrieval_improvement/offline_side_by_side.{json,md}`.
  The committed `results/p5/benchmark_v3/summary.md` was restored after the
  runner regenerated it; no existing results file was changed.
- **v4 offline side-by-side (30 private items, same 8-document full store):**
  parameter value accuracy oracle 0.267 → BM25 0.567 → tuned 0.633;
  condition-field accuracy 0.186 → 0.252 → 0.257; invented-condition rate
  0.133 → 0.000 → 0.000. v3's committed oracle/BM25 aggregates are 37 items
  while the tuned arm covers only the 22 locally available items, so those
  columns are explicitly marked **not comparable** in the table.
- Tests for arm labels, tuned-index parameters and the nested aggregate parser
  (3 new). Verification: ruff clean; core scope 389 passed, 15 skipped,
  3 deselected. No LLM or live API call was made.

### Retrieval improvement — corpus-size scaling

- `benchmarks/v2/corpus_scaling.py` reports v4 gold-passage recall vs corpus
  size using the committed tuned BM25 config and frozen split. Points:
  4 docs (private v4 store), 8 docs (current combined local store, since the
  Chen2020 article/supplement are not tracked), then synthetic distractor
  documents that re-use only existing licence-evidenced main-store segments
  to reach 10, 20 and 40 documents. **No new documents were fetched and no
  gold passage was duplicated**; the extra corpora are stress tests, not real
  paper collections.
- Measured test recall@1/3/5/10
  (`results/v2/retrieval_improvement/corpus_scaling.md`): 4 docs
  0.333/0.800/0.933/1.000; 8 docs 0.267/0.533/0.867/0.933; 10 docs
  0.267/0.533/0.800/0.933; 20 docs 0.200/0.400/0.533/0.933; 40 docs
  0.200/0.333/0.400/0.600. Figure:
  `results/v2/retrieval_improvement/corpus_scaling.png` (script-generated).
  Config log now has 46 entries. The v4 corpus is small and private; these
  numbers are not comparable with v3.
- Tests for deterministic, unique, gold-free distractor construction (3 new).
  Verification: ruff clean; core scope 386 passed, 15 skipped, 3 deselected.

### Retrieval improvement — dense/hybrid measurement (NULL RESULT)

- Owner-approved setup completed under the stated conditions: fresh
  `.venv-dense` (Python 3.12.16) with `torch==2.15.0+cpu` from the CPU-only
  index and `sentence-transformers==5.7.0`; model
  `sentence-transformers/all-MiniLM-L6-v2` pinned to HF commit
  `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` (90,868,376-byte safetensors,
  apache-2.0). The revision is part of the embedding cache path and payload,
  and is recorded in both run files.
- **Segment-length preflight** (`results/v2/retrieval_improvement/segment_length_preflight.{json,md}`):
  model max sequence length 256 (budget 254 after CLS/SEP). Over-length
  fractions: v3/full 48/196 = 0.245, v4/small 58/121 = 0.479, v4/full
  106/317 = 0.334 (longest 2450 tokens). Over-length segments are split into
  token windows and pooled; nothing is silently truncated.
- Dev was evaluated before test (`hybrid_dev.{json,md}`), test **once**
  (`hybrid.{json,md}`), with BM25 leg using the committed tuned config
  `b=0.5, k1=1.5`. All 36 configurations tried (6 TASK 1 baselines, 11 TASK 2
  lexical variants + 1 TASK 2 test, 9 dense/hybrid dev + 9 test) are in
  `results/v2/retrieval_improvement/config_log.jsonl`.
- **Plain result: hybrid does not beat tuned BM25 on test.** Test
  recall@1/3/5/10: v3/full BM25 0.158/0.263/0.368/0.421 vs hybrid
  0.000/0.263/0.316/0.474; v4/small 0.333/0.800/0.933/1.000 vs
  0.333/0.733/0.867/1.000; v4/full 0.267/0.533/0.867/0.933 vs
  0.333/0.533/0.667/0.867. Dense alone is worse everywhere (e.g. v4/full
  recall@1 0.067). Bootstrap CIs overlap. No tuning was performed after test;
  this is a null result, not a failure to try hard enough.
- The v4 corpus is small and private; v3 and v4 results are not comparable.
  No further model or network downloads were made. Verification: ruff clean;
  core scope 383 passed, 15 skipped, 3 deselected.

### Retrieval improvement — optional dense scaffolding (AWAITING OWNER APPROVAL)

- Added an **optional** `retrieval-dense` extra in `pyproject.toml`
  (`sentence-transformers>=3,<6`); the core install and CI are unchanged.
  `literature/dense.py` imports nothing heavy on module import, loads weights
  only inside `DenseEncoder`, caches embeddings per document keyed by model id
  and the recorded document sha256, and provides deterministic cosine search,
  reciprocal-rank fusion and hybrid ids. `benchmarks/v2/hybrid_retrieval.py`
  evaluates bm25 / dense / hybrid with the frozen split and metrics, but
  **refuses to run without an existing cache** and downloads nothing itself.
- Model proposed for approval (metadata from the Hugging Face API, no weights
  downloaded): `sentence-transformers/all-MiniLM-L6-v2`, `model.safetensors`
  **90,868,376 bytes**, licence **apache-2.0**. The extra also pulls PyTorch
  (not currently installed in either venv); that dependency footprint needs
  approval too. No cross-encoder was downloaded or enabled.
- **No dense/hybrid numbers were produced** — the comparison is blocked on the
  owner's model-download approval. Tests use a fake encoder and skip the real
  model smoke test when the extra is absent (8 tests: 7 pass, 1 skip).
  Verification: ruff clean; core scope 382 passed, 15 skipped, 3 deselected.

### Retrieval improvement — cheap lexical ablation (dev-only tuning)

- Added optional, declared-only lexical features in `literature/lexical.py`:
  public registry PyBaMM-name aliases, unit spellings via `registry/units.py`,
  symbol variants keyed by the existing `SYNONYMS` groups, table/caption and
  number+unit segment multipliers, plus a `BM25Index.score_terms` method that
  leaves the default `search` behaviour unchanged. No model call, no new
  dependency, no gold text in any query path.
- `benchmarks/v2/lexical_ablation.py` tried **11 variants on v4/small dev only**
  and logged all of them (plus the single test evaluation) in
  `results/v2/retrieval_improvement/config_log.jsonl`. **Plain lexical
  expansion did not help:** dev recall@1 baseline 0.333 vs registry aliases
  0.400 (tie), unit terms 0.333, symbols 0.267, query_all 0.200; table boost
  hurt (0.133). Chosen by dev recall@1 then MRR: **BM25 b=0.5, k1=1.5**
  (dev 0.400 / MRR 0.611), saved to `configs/retrieval/lexical_config.json`.
- Test was evaluated **once** for that configuration
  (`results/v2/retrieval_improvement/lexical_ablation.{json,md}`): recall@1/3/5/10
  v3/full 0.158/0.263/0.368/0.421 vs baseline 0.158/0.211/0.316/0.421;
  v4/full 0.267/0.533/0.867/0.933 vs 0.200/0.333/0.600/0.933; v4/small
  0.333/0.800/0.933/1.000 vs 0.267/0.800/0.867/1.000. **Bootstrap 95% CIs
  overlap heavily** on these small test sets (v3 19, v4 15 items), so this is
  not evidence of a significant gain; v3 and v4 are not comparable and the v4
  corpus is small and private.
- Leakage tests extended to the new expansion/search functions (10 new tests).
  Verification: ruff clean; core scope 375 passed, 14 skipped, 3 deselected.

### Retrieval improvement — evaluation protocol and BM25 baseline

- No retrieval code changed. Froze a stratified dev/test split of v3 (37) and
  v4 (30) by document × parameter type, seed **20261119**, in the committed
  `configs/retrieval/dev_test_split.json` (v3 18/19, v4 15/15).
  `benchmarks/v2/evaluate_retrieval.py` measures recall@1/3/5/10, MRR and
  **document-level** recall separately, with 95% bootstrap CIs over items
  (`numpy.random.default_rng`, n=2000), and appends every configuration tried
  (successes and failures) to `results/v2/retrieval_improvement/config_log.jsonl`
  (6 entries so far). Gold labels are taken from the frozen audit files only
  *after* retrieval; queries matched those audits on all measured items
  (0 mismatches). v4 per-item rows stay private.
- **Measured baseline** (`results/v2/retrieval_improvement/baseline.{json,md}`):
  v3 full dev/test recall@1/3/5/10 = 0.167/0.222/0.222/0.333 and
  0.158/0.211/0.316/0.421; v4 small = 0.333/0.933/0.933/1.000 and
  0.267/0.800/0.867/1.000; v4 full = 0.200/0.400/0.867/1.000 and
  0.200/0.333/0.600/0.933. MRR and document recall are in the same files.
  These differ from the older committed v3/v4 figures because the current
  local stores have 4 (v3) and 8 (v4 full) documents after the Chen2020 text
  and supplement were untracked; the baseline file states this explicitly.
- **Leakage guard** (`tests/unit/test_retrieval_leakage.py`): AST check that the
  query builders and `expand_query` never reference `probe`, `passage_probe`,
  `gold*`, `target_document_id`, `document_id` or `notes`, plus a runtime item
  whose forbidden attributes raise. Protocol tests cover split determinism,
  balance, disjointness and bootstrap determinism (9 new tests).
- Docs note that the v4 corpus is small/private and v3/v4 results are not
  comparable. Verification: ruff clean; core scope 365 passed, 14 skipped,
  3 deselected.

### Integration branch `integration/v0.2-cleanup`

- Merged all eight task branches (A→B→C→D→E→1→2→3) with normal merge
  commits; no history rewrite. Resolved overlapping CHANGELOG insertions by
  keeping both entries, repaired the P3 runner import block and duplicated
  `main()` created by the merge of the live-guard and local-ingest changes, and
  removed the stale duplicate README licence section. The two P3 live-guard
  tests skip explicitly when the locally fetched Chen2020 article text is
  absent (no check is weakened when it is present).
- README Results now also cites the distractor recall
  (`results/v2/v4/retrieval_recall_distractors.md`) and the hardened synthetic
  mismatch result (`results/v2/synthetic_validation_mismatch/summary.md`); the
  core test count is the measured integrated value **356 passed, 14 skipped**.
  Verification: ruff clean; core 356 passed / 14 skipped / 3 deselected;
  ecosystem 375 passed / 8 skipped / 6 deselected.

### README rewritten for v0.2 (documentation only)

- Replaced the marketing tagline with a scoped, non-overclaiming one; reframed
  the document around the v0.2 pipeline (literature evidence → applicability/
  conflict assembly → per-parameter dossier + human gate → observability-based
  CALIBRATE/FIX/MEASURE). Kept it short and sourced every figure in the Results
  section from a committed `results/` file, cited inline.
- Replaced the stale "184 passed / 201 passed" (release commit `bec653d`)
  counts with a measurement at the current HEAD: **334 passed, 7 skipped**
  (3 characterization tests deselected), core `.venv`, CPython 3.14.8, command
  `.venv/bin/python -m pytest -q -m "not benchmark and not characterization"`.
  The brief's stated "332 passed / 9 skipped" could not be reproduced in any
  local env; it differs by exactly 2 passes → skips and is **not written into
  docs** because it is not from a committed results file or a command run here.
- Added the required oracle-located vs real-BM25 side-by-side (v3 deterministic
  extractor), the v3/v4 recall table, an explicit "oracle = upper bound"
  statement, the v4 easy-corpus caveat, and the synthetic-only V2.4 result.
  Limitations now state: no experimental validation, synthetic mismatch only,
  private v4 not reproducible, scorer revised post-hoc (not pre-registered),
  observability limited to protocols in `results/p2/`.
- Contradictions fixed (all in README.md): (1) old tagline "Parameters — not a
  problem anymore" removed (marketing overclaim already dropped from the package
  description); (2) "184/201 passed" + release-commit scope → measured counts;
  (3) "retrieval + strict" described as a ±260-char probe window but presented
  as retrieval → relabelled **oracle-located (upper bound)** throughout;
  (4) milestone naming reconciled — v0.2 work is V2.x (ROADMAP §9), not P6+;
  (5) future-tense "What's next" framing of dossiers, rubric, human gate,
  observability and synthetic validation → implemented status (V2.1–V2.4
  landed), with V2.5/V2.6/V2.7 status; (6) "public beta v0.1.0-beta.1" only
  status → v0.1 beta released + v0.2 in progress; (7) `retrieval_strict` arm
  label in the v3 table → "oracle-located (upper bound): retrieval_strict";
  (8) duplicated "Where PARALLM fits" / "What's next" sections condensed.
  No other files changed; no scientific number changed.
### Live-run guard and raw-output safety (2026-11-19)

- **Live model calls are now opt-in.** All four runners that can construct a
  model client (`benchmarks/p3/run_extraction_benchmark.py`, `p4/run_llm_evaluation.py`,
  `p5/run_ablation.py`, `v2/run_v4_evaluation.py`) refuse to run a live arm
  without `--live`; they exit with a clear message before any client is built.
  `--rescore`/`--replay` (and p5's `--summary-only`/`--repair-metadata`, v4's
  `--aggregate-only`) stay network-free and need no API key. Offline arms are
  unaffected. No live API call was made while implementing this.
- **Raw outputs are never silently clobbered.** Shared `eval/run_guard.py`:
  `LiveRunPolicy.raw_path()` redirects a live run to a fresh `live_<UTC-stamp>/`
  directory when the target raw file already exists and `--overwrite` was not
  given; `find_raw()` lets replay locate either the original or a redirected
  file. `--force` on v4 remains an alias for `--overwrite`.
- **Live run metadata records the exact model id, base URL, date and git
  commit** (`LiveRunPolicy.metadata()` uses `git rev-parse HEAD`; `None` outside
  a checkout). Added to P3/P4/P5 run metadata and the v4 `extractor` block; the
  raw path actually used is recorded for traceability.
- **Replay is available for every model-calling runner.** P3 gained a verbatim
  raw-output cache and `rescore_benchmark()` (`eval/benchmark.py`) so its
  `--replay` re-scores frozen extractions with no client, network or key; P4/P5/v4
  accept `--replay` as an alias of `--rescore`.
- **Tests** (`tests/unit/test_live_run_guard.py`, 13 new): fake clients prove no
  client is constructed or called without `--live` in any runner; redirected vs
  overwritten raw paths; metadata fields; replay without an API key; and a live
  P3 run with a fake client proving a second run creates a timestamped directory
  instead of clobbering. Verification: ruff clean; core scope 347 passed,
  7 skipped (3 characterization deselected), core `.venv` CPython 3.14.8.
### No global numpy RNG state (2026-11-19)

- **Removed all `np.random.seed()` calls** from library code and the synthetic
  benchmark. New `calibration/rng.py` provides `isolated_numpy_seed(seed)` (a
  context manager that saves/restores `np.random.get_state()`) and
  `legacy_seed(rng)` for third-party APIs that expose no generator argument.
- `calibration/synthetic.py`: `generate_dataset` / `generate_datasets` accept an
  explicit `rng: numpy.random.Generator`; a `default_rng` is derived from the
  per-condition seed otherwise. `pybop.add_noise` (verified against PyBOP
  26.10 to use global `np.random.normal`) runs under the isolated seed; the
  historical bit stream is preserved and `rng_seed_used` is recorded.
- `calibration/identifiability.py`: `sobol_indices` accepts an explicit `rng`;
  SALib 1.6.0's `saltelli.sample` exposes no seed argument, so it runs under the
  isolated seed. `benchmarks/identifiability/run_identifiability.py` wraps the
  PINTS MCMC draw the same way.
- **Tests**: `tests/unit/test_rng_isolation.py` (5 core tests: state restored on
  success and on exception, explicit-generator reproducibility, SALib isolation
  via a fake module) and 2 pybop-gated tests in `test_calibration_synthetic.py`
  (global state unchanged, explicit generator reproducible). The existing
  same-seed / different-condition-noise tests continue to pass.
- **Characterization checked, not regenerated**: `test_char_p2_recovery.py`
  produces byte-identical numeric values before (main `e43910f`) and after this
  change in `.venv-ecosystem312` (estimate 0.7377946795097997, final_cost
  3.986404e-04, etc.); only runtimes differ. The two characterization failures
  are pre-existing on main. Verification: ruff clean; core scope 339 passed,
  7 skipped (3 deselected); ecosystem scope 359 passed, 6 deselected.
### Hardened V2.4 SYNTHETIC validation — inverse crime removed (2026-11-19)

- Added `--mismatch` to `benchmarks/v2/run_synthetic_validation.py`: data are
  generated with `pybamm.CasadiSolver` (safe, rtol 1e-6 / atol 1e-8), coarse
  mesh `x_n/x_s/x_p=12, r_n/r_p=10`, and `Positive particle diffusivity` scaled
  x1.10 from its recorded registry value (4e-15 m2.s-1; a parameter neither
  control fits). Fits still use the nominal model. Three drawn truths (scales
  0.75/1.0/1.25 of the recorded offset), two recorded noise levels (1e-3 V from
  the V2.4 artifact, 2e-3 V from `configs/p2/recovery_single_1C.yaml`) and three
  seeds give 18 runs; the old fixed-truth configuration is re-run as a
  comparison arm. Every artifact is labelled SYNTHETIC; no experimental claim.
- `calibration/synthetic.py` `SyntheticSpec` gained optional `solver` / `var_pts`
  (verified against PyBaMM 26.8.0.0 `Simulation.__init__`); all-fits use the
  default path unchanged.
- **Measured (source: `results/v2/synthetic_validation_mismatch/summary.md`,
  generated by the script, not hand-edited):** held-out RMSE mean ± std [min,
  max] in V — baseline 0.0026 ± 0.0004 [0.0019, 0.0033]; positive control
  0.0018 ± 0.0008 [0.0009, 0.0035]; negative control 0.0026 ± 0.0004
  [0.0019, 0.0033]. Positive beats baseline **15/18**, negative does not
  **18/18**, both **15/18**; all fits converged. The positive control fails at
  seed 20261118 under 2e-3 V noise on all three truths (disclosed, not hidden).
  Old fixed-truth comparison: baseline 0.0046 V, positive 0.0010 V, negative
  0.0046 V. **95% CI coverage is not available**: PyBOP 26.10's
  SciPyMinimize/L-BFGS-B result exposes no covariance or standard errors, so no
  CI was computed; the report records this explicitly rather than inventing
  uncertainty.
- **Tests** (`tests/unit/test_hardened_synthetic.py`, 5 new): truth scaling,
  CI-coverage computation/N-A, aggregate counts/stats and SYNTHETIC labelling,
  and solver/mesh perturbation. Verification: ruff clean; core scope 339
  passed, 7 skipped, 3 deselected. The old `results/v2/synthetic_validation/`
  was not touched.
### Retrieval distractor stress test (2026-11-19, no LLM)

- `benchmarks/v2/report_retrieval_recall.py --benchmark v4 --stress` evaluates
  the exact same 30 parameter-name/unit queries twice: against the small private
  v4 store and against a full index containing **all** ingested documents
  (v4 store + `data/literature_store`: 10 documents / 472 segments instead of
  4 / 121). The probe remains a post-retrieval label only; no model call or API
  key is involved. `--stress` writes only new `*_distractors` files and no
  longer rewrites the committed small-corpus recall artifacts.
- **Measured (source: `results/v2/v4/retrieval_recall_distractors.md`, generated
  by the script):** recall@1/3/5/10 falls from 0.300 / 0.867 / 0.900 / 1.000
  (small) to **0.000 / 0.167 / 0.367 / 0.767** (full). The full-corpus per-item
  audit stays private at
  `data/private_v4/results/retrieval_recall_full_audit.json`.
- Added §7.4 to `docs/V2_PRIVATE_V4_BENCHMARK.md`: a short note that
  small-corpus recall overstates retrieval quality because few distractors make
  the query easy; the v4 figures are an easy-setting upper bound.
- **Tests** (`tests/unit/test_retrieval_stress.py`, 3 new): side-by-side report
  contents, v4-only flag, and a fake-store BM25 check that added distractors
  lower recall. Verification: ruff clean; core scope 337 passed, 7 skipped,
  3 deselected. No committed results file was modified.
### Licence documentation reconciled (documentation only)

- **Chen2020 article licence: UNVERIFIED.** The publisher URL
  `https://iopscience.iop.org/article/10.1149/1945-7111/ab9050` returned HTTP
  500 on 2026-11-19; the DOI resolver `https://doi.org/10.1149/1945-7111/ab9050`
  returned citation metadata only (no licence statement). `docs/DATA_PROVENANCE.md`
  now carries one statement with both URLs, the original text retrieval date
  (2026-11-04) and the check date (2026-11-19), recording that Warwick's
  repository lists CC BY-NC-ND 4.0 (per project context, not independently
  verified) and that the file previously said "ECS ©".
  `docs/LITERATURE_INGESTION.md` no longer asserts CC BY-NC-ND as verified.
- **PyBaMM licence resolved to BSD 3-Clause** (the earlier "MIT" line in
  `docs/DATA_PROVENANCE.md` was wrong). Verified from the installed pinned
  version 26.8.0.0 in `.venv`:
  `.venv/lib/python3.14/site-packages/pybamm-26.8.0.0.dist-info/licenses/LICENSE.txt`
  begins "Copyright (c) 2018, the PyBaMM team. All rights reserved." and says
  "Redistribution and use in source and binary forms, with or without
  modification, are permitted provided that the following conditions are met:",
  followed by the three BSD conditions; metadata classifier is
  "License :: OSI Approved :: BSD License".
- `README.md` gained the requested "Data and third-party licences" section
  (per-document licence and tracked-vs-fetched status, MIT code-only sentence)
  and a note that git history still holds the removed files, with purging left
  to the owner. Verification: ruff clean; core scope 332 passed, 12 skipped,
  3 deselected (no behavioural change).

### Licensing: fetch + verify the Chen2020 article locally (normal commit)

- Untracked (normal `git rm`, no history rewrite):
  `data/raw_documents/chen2020_jes_167_080534/chen2020_jes_167_080534_fulltext.txt`,
  `data/literature_store/raw/chen2020_jes_167_080534.txt`,
  `data/literature_store/segments/chen2020_jes_167_080534.json`. Removed the
  article entry from `documents.json`; a command confirmed the remaining four
  entries are byte-identical and the JSON is valid. Added all four local paths
  to `.gitignore` (PDF, standalone text, raw text, segments).
- Added `scripts/fetch_chen2020.py`: the owner supplies a PDF path (no download
  or scraping); the script reads the expected sha256 from
  `docs/DATA_PROVENANCE.md`, refuses to ingest on a mismatch or while the hash
  is owner-to-fill, and otherwise uses `DocumentStore.ingest_pdf`. No PDF hash
  was recorded in the repo or the Task F report, so
  `docs/DATA_PROVENANCE.md` carries `Chen2020 article PDF sha256: TODO (owner to
  fill)` and the script refuses until it is a real 64-hex value. The previously
  tracked text hash `dffc1f9f…` is recorded for checking the regenerated text.
- `literature/availability.py` gained article equivalents of the supplement
  skip helpers; P4/P5-v3/v3-recall/condition-coverage now drop article items
  with a printed reason when the local text is absent, and P3's runner exits
  with a clear skip message. Tests requiring the archived text skip explicitly
  (module-level where applicable): `tests/integration/test_p3_pipeline.py`,
  `tests/integration/test_p4_pipeline.py`,
  `tests/characterization/test_char_p3_offline.py`, two tests in
  `tests/unit/test_evidence_v2.py`, and
  `tests/integration/test_assembly_report.py::test_cli_over_real_registry`.
  No check is weakened when the text is present.
- **Minimal verbatim spans kept (unchanged, counted locally):** 6 probes in
  `data/eval/extraction_benchmark_v1.jsonl`, 13 in `extraction_benchmark_v2.jsonl`
  and 13 in `extraction_benchmark_v3.jsonl` (article items), plus 36 verbatim
  registry quotes across 29 records in `data/registry/registry.json`. No gold
  label or fixture was edited; no new spans were hand-created.
- `docs/BENCHMARK_RESULTS.md` §5 states that committed numbers require the
  local ingest and gives the exact commands. **Tests** (6 new): hash parsing,
  owner-TODO/mismatch refusal, verified ingest via a fake store, no network
  imports, and article-item filtering. Verification: ruff clean; core scope
  332 passed, 12 skipped (the five additional skips above), 3 deselected.

### Licensing: untrack Chen2020 supplement derivatives (normal commit)

- Untracked (normal `git rm`, no history rewrite):
  `data/literature_store/raw/chen2020_supplement_s1.txt` and
  `data/literature_store/segments/chen2020_supplement_s1.json`. Removed their
  entry from `data/literature_store/documents.json`; verified with a command
  that all other entries are byte-identical and the JSON is valid (5 entries).
  The locally acquired, gitignored PDF is untouched.
- `data/raw_documents/chen2020_supplement/ACQUISITION.md` now gives the obtain
  path, an ingest command using the existing `DocumentStore.ingest_pdf`, and the
  expected extracted-text sha256 `80f2c08bc079ebe63070d181a46a23e68f837cfdbacb6f657f7381bd062e81dd`
  (recorded in `documents.json` before untracking). No PDF sha256 was recorded
  anywhere in the repo or the Task F report, so it is an explicit owner TODO.
- New `literature/availability.py` (`without_supplement_items`) drops the two
  supplement fixture items with an explicit reason when the local text is
  absent and keeps every check intact when present. Applied to P4, P5 v3, the
  v3 recall report and the condition-coverage script; P4's `ensure_documents`
  skips the missing supplement PDF instead of raising.
- Quote verification now stamps
  `quote_verification_state = "source text not present locally"` (with
  `quote_verified = None`) when the source text is unavailable, and `"verified"`
  / `"failed verbatim check"` otherwise; the manifest records `n_no_text` and
  the same state string. No registry record cites the supplement (verified by
  searching `data/registry/registry.json`), so no record was edited or deleted.
- **Tests** (6 new): availability/filtering, P4 PDF-skip, and the three quote
  verification states. Verification: ruff clean; core scope 340 passed,
  7 skipped, 3 deselected. No results/ file was edited.

### Retrieval arms (2026-11-19)

- **Oracle vs real retrieval separated.** The probe-based evidence path is now
  labelled **oracle-located (upper bound)** in the harness, public summaries and
  docs; it is not described as retrieval. Added a real BM25 arm that queries the
  complete document store from v3 `RetrievalFacets` or v4 parameter name/unit
  only — no probe, target document, printed/gold value or gold condition enters
  the query or evidence selection.
- **BM25 indexing:** deduplicated expanded terms and added an inverted index
  without changing ranking on the existing tests; tightened multi-word alias
  triggering so a generic shared token cannot expand an unrelated synonym group.
- **Recall reporting:** new no-API script
  `benchmarks/v2/report_retrieval_recall.py` (gold probe used only as a
  post-retrieval label). v3 recall@1/3/5/10 = **0.189 / 0.351 / 0.459 / 0.486**;
  private v4 = **0.300 / 0.867 / 0.900 / 1.000**. Per-item v4 audit remains
  private; public aggregates are in `results/{p5/benchmark_v3,v2/v4}/retrieval_recall.*`.
- **End-to-end side-by-side:** added `offline_bm25` (deterministic extractor,
  no API) and the LLM `retrieval_bm25_strict` / v4 `retrieval` arms. Replay is
  offline via `--rescore` and records model, base URL and date in run metadata.
  The deterministic v3 oracle→real comparison shows value extraction
  **0.500 → 0.386**, provenance **1.000 → 0.773**, false extraction
  **0.000 → 0.195**. The LLM real-retrieval arms are implemented but **not run**
  (no live API call made); no LLM oracle-vs-real extraction numbers are claimed.

### Landed so far (2026-11-17)

- **V2.5 (third slice) — verification pass + `not_stated` discipline**
  (`eval/benchmark_v4.py`): every candidate's quote is checked against the
  evidence actually shown; a stated condition with no trace in the evidence is
  replaced by `not_stated` (temperature within 1 K of an extracted temperature;
  chemistry/cell/format/method tokens present; SOC/protocol numbers as
  standalone tokens). Shared verbatim by the live runner and the new offline
  `run_v4_evaluation.py --rescore` path (no model calls). Scored twice: the
  disciplined verdict plus `raw_*` verdicts, so the effect is measured.
  **Measured effect (disclosed):** it fires (3.5–14.7 conditions/item dropped,
  quote verification 0.991–1.000) but removed **none** of the 119 invented
  claims (their tokens do occur in the evidence) and slightly *lowered*
  condition accuracy (19 verdicts changed, all losing). Also landed: cell
  identification evidence (`cell_tokens`, `cell_identification_sentences`) and
  the SOC numeric false-positive fix (`50` inside `INR21700-50E`).
- **Private v4 re-scored** (same raw outputs, corrected fixture chemistry gold
  labels, discipline pass; canonical source of truth
  `results/v2/v4/summary.md`): condition-field accuracy **0.144 ± 0.016
  (compact) → 0.294 ± 0.018 (expanded) → 0.310 ± 0.022 (v25)** [raw,
  pre-discipline: 0.165 / 0.300 / 0.320]; value found 0.389 → 0.389 → 0.583;
  invented conditions **0.067 → 0.200 → 0.058** (richer windows raise
  invention from compact to expanded; the v25 table context lowers it below
  compact). The earlier "chemistry never recovered" finding reflects the
  pre-correction fixture; corrected chemistry is 0.000 / 0.178 / 0.143.
  Roadmap exit criterion (≥0.5 completeness, false extraction 0.000) **not
  met**. The pre-scorer-fix numbers are superseded (see 2026-11-19 below).
  Aggregates: `results/v2/v4/`.
- **V2.1 — applicability rubric v2** (`assembly/rubric.py`,
  `configs/v2/rubric_v2.yaml`): new `cell_product` and `electrolyte`
  dimensions (sum still 1.00; `ELECTROLYTE_WEIGHTS` variant for
  electrolyte-family parameters; blocking rule for cell-specific cell-product
  mismatches). `configs/v2/rubric_v1.yaml` removed; the target spec records
  the cell product and electrolyte families.
- **V2.1 — expert-agreement case set + benchmark**: 24 labelled
  conflict/applicability cases (**private**, git-ignored; labels drafted,
  pending owner review) scored by `benchmarks/v2/run_applicability.py`:
  decision agreement **0.958** (≥80% exit threshold), 1 mismatch
  (`APP-AMB-exchange-current-density`, ambiguous class 1/2). Public aggregates:
  `results/v2/applicability/`.
- **Assembly resolve/report fixes**: evidence-dimension checks now require
  *all* blockers evidence-related (was *any*); a single surviving candidate
  with rejections is no longer reported conflict-free; non-numeric single
  survivors no longer crash the ranking; per-case agreement now reports
  distinct sources instead of a constant conflict count.
- **Docs: external corroboration cited.** The v4 negative findings (trace
  check cannot remove invented conditions; counteracting needs condition↔value
  association) are now referenced against the published literature —
  cross-context numeric contamination as a known LLM failure mode
  (Yaghi-group LLM comparison), source-tracked multi-stage extraction as the
  documented remedy (MetMINE, *RSC Digital Discovery* 2026; arXiv:2510.05142),
  and condition binding as the bottleneck for value+condition tuples (Phi et
  al., WASP 2025). Citations, quoted findings and an explicit
  non-comparability caveat: `docs/V2_PRIVATE_V4_BENCHMARK.md` §9 and
  `docs/ROADMAP_V0.2.md` §3.2.
- **V2.2 — dossier & assembly report CLI**: `parallm assemble` (`cli.py`,
  new `[project.scripts]` entry) renders the 9-field per-parameter dossiers
  as JSON + Markdown + a PyBaMM-style export + a reproducibility manifest
  (tool versions, rubric version, registry/config SHA-256, quote-verification
  counts). Deterministic quote verification against the archived full texts
  (`verify_record_quotes`) and a `check_traceability` acceptance gate (a
  selected value must trace to a *verified* quote or carry an explicit status
  flag). The mandatory human gate (D6) is enforced: without a gate file the
  export is empty by design. Measured on the real 96-record registry:
  decisions 29 USE / 67 FIX (7 same-source conflicts preserved), **all 36
  recorded quotes verify**, traceability **79 ok / 17 fail** — the 17 flags
  are `LITERATURE_DERIVED` values with no recorded quote (owner decision:
  backfill quotes or correct statuses; listed in `report.json`).
- **V2.3 — identifiability (observability) join**: `assembly/observability.py`
  deterministically joins the recorded P2 artifacts (`results/p2/`:
  per-protocol normalized sensitivities; parametric-bootstrap std, FIM
  condition numbers, profiles, Sobol) into dossier field 7 and a
  fit/fix/measure action matrix, and upgrades decisions (rule-firing recorded
  in the rationale): observable → `CALIBRATE`; unobservable → `FIX` or
  `MEASURE` when explicitly `--accuracy-critical`; REJECT/REVIEW never
  upgraded; uncovered parameters stay `not_assessed`. Explicit recorded
  thresholds (assumptions, in every assessment + manifest): mean |normalized
  sensitivity| < 0.05 → unobservable; bootstrap relative std > 5 % →
  unobservable. **Acceptance met**: the report reproduces the P2 finding —
  `neg_particle_diffusivity` UNOBSERVABLE under 0.5C/1C/2C (mean |S| =
  0.011/0.021/0.048) → FIX, or MEASURE when accuracy-critical. Measured on
  the real registry: 7/96 assessed (6 CALIBRATE, 1 MEASURE/FIX), 89 explicit
  `not_assessed`.
- **V2.4 — synthetic end-to-end validation**: `benchmarks/v2/run_synthetic_validation.py`
  (run under `.venv-ecosystem312`; committed run in
  `results/v2/synthetic_validation/`, labelled SYNTHETIC): assemble (real
  registry + observability join) → deliberately mismatched synthetic ground
  truth → seeded synthetic data at 0.5C/1C/2C → baseline held-out validation
  → positive control (fit the CALIBRATE-action observable pair on 1C) →
  negative control (fit the unobservable `neg_particle_diffusivity` on 1C,
  violating the decision). Measured (5 seeds): held-out mean voltage RMSE
  **4.4 ± 0.1 mV baseline → 1.1 ± 0.1 mV positive (4×) → 4.4 ± 0.1 mV
  negative (no gain)**; all fits converged; **prediction reproduced on 5/5
  seeds** (V2.6 gate "stable across repeats" item). Not experimental
  validation and not proof of identifiability (rules 7/8).

### Landed so far (2026-11-16)

- **V2.5 (second slice) — private v4 condition benchmark**: 30 items over three
  CC BY papers (Schmitt 2023 JES, Tuchel 2026 JES, Wheeler 2024 Batteries),
  categories A–E (separated conditions, table-dependent interpretation, multiple
  conditions, same-parameter/different-value, condition genuinely absent).
  Corpus, fixture and per-item results stay **private** (git-ignored); only the
  harness, the scorer and the aggregates are public. Frozen scorer: a gold
  `not_stated` field is matched only when the extraction reports nothing there;
  transport failures are excluded (not counted as abstentions); printed values
  are coerced to numbers by a deterministic rule applied to every arm.
- **V2.5 evidence layer, second slice**: table-aware chunking (caption/header/
  footnotes with the rows), top-k de-duplicated multi-window retrieval.
- **Private v4 first-pass result** (superseded by the 2026-11-17 re-score and
  the 2026-11-19 scorer fix; current numbers in the 2026-11-17 entry),
  3 repeats/arm (extractor `gemini-flash-lite-latest`, free tier; arms
  comparable with each other, **not** with the v0.1/v3 numbers):
  condition-field accuracy **0.111 ± 0.009 (compact) → 0.240 ± 0.004 (expanded)
  → 0.249 ± 0.022 (v25)**; value found 0.389 → 0.389 → 0.583; temperature
  0.059 → 0.479 → 0.591; format 0.219 → 0.980 → 0.976. Negative findings
  disclosed: **chemistry never recovered (0.000 in every arm — later corrected
  with the fixture's chemistry gold labels, see 2026-11-17)**, protocol ≤ 0.091,
  `v25` regresses on cell identity (0.360 → 0.186), and invented conditions
  **rise** with richer evidence under the pre-fix scorer (0.411 → 0.500 →
  0.439; superseded — current 0.067 → 0.200 → 0.058). Design + results:
  `docs/V2_PRIVATE_V4_BENCHMARK.md`.

### Landed so far (2026-11-08)
- **V2.5 (first slice) — evidence engineering**: condition-aware evidence window
  (±900 chars + condition-bearing sentences) and document-level experimental-setup
  retrieval, verbatim and deterministic (`literature/evidence.py`); wired into the
  P5 harness as `--evidence-mode {compact,expanded}` (default `compact` — the
  committed v3 results stay reproducible). Deterministic evidence-side metric
  (`benchmarks/v2/measure_condition_coverage.py`): temperature availability
  0.108 → 0.838, SOC 0.108 → 0.757, chemistry 0.243 → 0.838, method 0.649 → 1.000
  (share of the 37 v3 items whose evidence block contains each condition class).
  The LLM-side effect is still to be measured on a private v4.
- **V2.1/V2.2 (prototypes) — assembly layer**: auditable hand-set rubric with
  blocking rules (chemistry-family mismatch, failed quote verification,
  non-declarable parameter), same-source vs cross-source conflict resolution,
  and the **per-parameter dossier as the central artifact** (nine mandatory
  fields: selected value · original literature value · verified quotation and
  page · experimental conditions · alternatives/conflicts · applicability
  rationale · identifiability assessment · final recommendation · human approval
  status) plus the mandatory human approval gate. Over the real 96-record
  registry: 96 dossiers, 7 same-source conflicts all resolved to the source's
  operative value with the alternative preserved, no spurious escalations.

### Fixed (2026-11-17)

- **`registry/units.py`**: removed the silent `"C" -> ("K", 1.0)` mapping, which
  misread Celsius as kelvin and collided with coulomb / C-rate; `to_canonical("C")`
  now raises an explicit KeyError (units table is multiplicative-only, so Celsius
  cannot be expressed without an offset).
- **`validation/checks.py`**: parameter-name matching is token-based (tokens of
  length > 2, stopword-filtered, subset either direction) instead of bidirectional
  substring matching, so short names (e.g. `"D"`) no longer match arbitrary
  records; ambiguous mappings (one extraction → multiple registry records) are
  reported as warnings instead of being silently resolved to the first record.
- **`literature/ingest.py`**: heading detection fixed — table/figure captions are
  tracked, short title-like lines are headings, but full sentences ending in
  sentence punctuation are no longer mistaken for headings.
- **`calibration/synthetic.py`**: noise is drawn under a per-condition seed
  derived deterministically from `spec.seed` and the condition name (recorded as
  `noise_seed` alongside `seed`), so conditions get independent noise instead of
  reusing the same global draw.
- **`calibration/identifiability.py`**: `fim_diagnostics` accepts parameter
  values `x` and scales the Jacobian to dimensionless sensitivities before the
  FIM, so eigenvalues and condition number are comparable across units
  (`run_identifiability` passes `x_hat`; `correlation` was already scale-invariant).
- **`calibration/fitting.py`**: `run_fit_with_result` records the optimiser
  success flag and status from the wrapped scipy result (`success`/`status` in
  the report) instead of comparing `final_cost` blindly; the recovery benchmark
  prefers converged multi-start runs.

### Fixed (2026-11-19)

- **V2.4 multi-seed stability**: `run_stability()` + `--n-seeds` (default 5);
  the synthetic validation's predicted pattern reproduces on **5/5 seeds**
  (held-out RMSE baseline 4.4 ± 0.1 mV → positive control 1.1 ± 0.1 mV →
  negative control 4.4 ± 0.1 mV, all fits converged) — closes the V2.6
  "stable across repeats" gate item.
- **V2.5 scorer false-positive — protocol claims from abstaining contexts**
  (`eval/benchmark_v4.py`): any non-empty free-text context counted as a
  protocol claim, so the model's explicit abstentions ("measurement protocol
  are not stated") were scored as invented conditions — **94 of 110**
  invented claims under the old rule. `_context_slice` now requires a
  protocol cue (C-rate/GITT/EIS/pulse/rest/cutoffs/…) and rejects negated
  claims; affects scoring and the `not_stated` discipline identically.
  Offline re-score of the canonical run: invented rate **0.411 → 0.500 →
  0.439 becomes 0.067 → 0.200 → 0.058**, protocol field **0.000/0.080/0.091
  becomes 0.607/0.619/0.743**, condition accuracy **0.095/0.251/0.256
  becomes 0.144/0.294/0.310** (abstentions now correctly matched). The old
  numbers are superseded in `results/v2/v4/` and all docs.
- **Private v4 raw-data discipline**: an unauthorised live re-run
  (2026-11-17 14:03–14:49) had overwritten 8 of 9 raw files (one left with 12
  rate-limit/DNS transport errors). The clobbered run is preserved untouched
  under `data/private_v4/results_rogue_20261117/`; the canonical run was
  restored md5-identical from the pre-chemfix backup and every subsequent
  re-score runs against it (transport errors back to compact 0 / expanded 0 /
  v25 6).
- **Evidence-section lock-in test**: expanded/v25 evidence blocks always
  carry the `CELL IDENTIFICATION` and `EXPERIMENT CONDITIONS` sections
  (mechanism behind the v4 cell condition; the v25 cell regression's LLM-side
  effect is measurable only on a live re-run, pending the extractor decision).
- **V2.7 scaffolding — CI + packaging**: `.github/workflows/ci.yml` (lint +
  test matrix on Python 3.10/3.11/3.12; ecosystem job for the pybop stack on
  3.12; package job builds sdist/wheel, installs the wheel in a clean venv and
  smoke-tests `parallm --help`). `pyproject.toml` gains readme/license
  (MIT)/classifiers/keywords and `ruff` in `dev`; `python -m build` verified
  locally; `__version__` synced to `0.1.0b1`. PyPI **publish** stays an owner
  action (credentials + version decision); docs site, gallery and v4a remain
  open.
- **CI hardening after the first Actions run**: environment-pinned
  characterization gates (`test_char_baseline.py` P0 at rtol=atol=1e-12 and
  `test_char_p2_recovery.py` at 1e-4) are now tagged `characterization` and
  excluded from CI — their baselines are documented same-machine/same-venv
  gates (runtime `aot_compile` and BLAS kernels make the last bits
  environment-dependent), so they stay in the local default run only. The
  PyProBE Neware audit test skips when the git-ignored
  `data/external/pyprobe_sample/neware/` fixture is absent (previously a hard
  `FileNotFoundError` on any clean checkout). Pytest failures are now emitted
  as check annotations (JUnit XML) so red runs are diagnosable without log
  access.

### Documentation (2026-11-19)

- **Stale v4 numbers and status contradictions fixed**: the 2026-11-17 entry
  now quotes the canonical re-scored aggregate (`results/v2/v4/summary.md`:
  condition accuracy 0.144 / 0.294 / 0.310, invented 0.067 / 0.200 / 0.058);
  the v0.2 execution plan and the private-v4 write-up no longer cite the
  superseded 0.256 / 0.439 values. Milestone naming is reconciled (PRD phases
  P0–P8 vs shipped milestones P0–P5), the v0.2 "proposal / not implemented"
  labels are corrected, and the package description drops the marketing
  tagline. README now discloses that the v4 scorer and the fixture's chemistry
  gold labels were revised *after* the first results were seen (not
  pre-registered). The P5 v3 summary records the real extractor
  (`mimo-v2.6-flash`) for the no-retrieval arms instead of
  "deterministic (no LLM)", falling back to the provider tags in the preserved
  raw outputs when older run metadata is empty. No result value changed.

### Planned (v0.2 original scope; status as of 2026-11-19)
- **V2.1** Applicability & conflict engine — **landed** (expert-label review
  pending owner): auditable, hand-set rubric; decision taxonomy
  `USE / FIX / CALIBRATE / MEASURE / REJECT`; rule-firing transcript;
  conflicts preserved with alternatives.
- **V2.2** Parameter assembly report + CLI/API (`parallm assemble`) — **landed**
  (17 traceability flags pending owner decision): per-parameter dossier, set
  summary, JSON/Markdown/PyBaMM export.
- **V2.3** Observability join — **landed; acceptance met**: per-parameter
  identifiability (FIM/Sobol from P2) → fit/fix/measure action matrix.
- **V2.4** Synthetic end-to-end validation — **landed; acceptance met**
  (assemble → calibrate → validate on held-out rates) with a negative control;
  labelled *synthetic*, never experimental.
- **V2.5** Evidence engineering (P8′, replaces fine-tuning) — **slices landed;
  exit criterion not met**: multi-window retrieval, table-aware chunking,
  condition-window expansion, verification pass; target: condition completeness
  ≥0.5 on a **private v4** with false extraction still 0.000 (current best arm
  0.310 / 0.058).
- **V2.6** Closed loop (P7) — **gated, not started**: parameter-targeted flagged
  field → targeted evidence request → retrieval → extraction → validation →
  approval → recalibrate.
- **V2.7** Product/community — **CI + packaging landed; open**: PyPI publish
  (`parallm-pybamm`; owner action), docs site, examples gallery,
  conflict-resolution mini-benchmark (v4a).

### Decisions (2026-11-08)
D1 auditable hand-set rubric · D2 LG M50 only (multi-chemistry → TODO) ·
D3 no fine-tuning · D4 no real-data-dependent claims · D5 private benchmarks ·
D6 human gate mandatory · D7 LLM out of the numeric decision path.

## [0.1.0-beta.1] - 2026-11-08 (public beta)

First public beta. **No independent experimental validation is claimed.**

### Added
- **P0 — PyBaMM DFN baseline:** pinned PyBaMM (26.8.0.0) Chen2020 DFN, 1C
  discharge to 2.5 V (IDAKLU), deterministic manifests, figures, and tests.
- **P1 — Ecosystem audit:** verified compatibility for PyBOP 26.10 /
  PyProBE-Data 2.6.1 on CPython 3.12.16; revised architecture and integration
  plan.
- **P2 — Estimation & identifiability (PyBOP):** synthetic data generation,
  bounded fitting, sensitivity/identifiability, and a synthetic parameter
  recovery benchmark (synthetic recovery ≠ experimental validation).
- **P3 — Literature & provenance:** document ingestion/store, deterministic
  + optional LLM extraction, parameter registry with provenance/qualifiers,
  validation checks, dataset linkage.
- **P4 — LLM extraction evaluation:** benchmark v2 (20 items, 3 real docs,
  3 arms); Chen2020 discrepancy analysis; LG M50 dataset audit/feasibility
  (no fitting performed).
- **P5 — Reliability, v3 benchmark, retrieval ablation:** benchmark v3 (37
  items, 6 docs incl. 3 CC BY PDFs, 8 dev/29 eval, 6 abstention, 3 repeats
  per LLM arm, mean±std); retrieval_strict id 0.718±0.009, value
  0.946±0.022, provenance 0.928±0.026, condition 0.116±0.011 (weak),
  qualifier 0.741±0.033, false 0.000, abst 1.000; memory-without-evidence
  yields unsupported claims (prov 0.000, false 0.275); strict no-evidence
  abstains. Deterministic provenance diagnostics. Real-data experiment
  designed (not run; eligible dataset unresolved).
- Release-quality docs, MIT software license with third-party scope
  note, data-provenance separation, and reproducibility/limitation
  disclosure.

### Security / compliance
- LLM API keys read from environment only; no secrets committed.
- Copyrighted Chen2020 supplement PDF removed from git tracking (acquire
  separately); CC BY sources redistributed with attribution and recorded
  license evidence.

### Known limitations
- No independent experimental validation; experimental-condition extraction
  is weak (condition completeness 0.116 all / 0.035 eval under retrieval);
  eligible Chen2020-aligned multi-rate validation dataset unresolved.
