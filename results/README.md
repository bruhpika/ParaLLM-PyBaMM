# Committed Results Index

This directory contains reproducible scientific outputs, benchmark snapshots,
documentation summaries, and a small number of operational/deployment records.
Treat committed arrays and reports as evidence only with the accompanying config,
script, environment, provenance, and scientific limitations.

## Current entry points

| Area | Config / script | Output | Status |
|---|---|---|---|
| P0 DFN baseline | `configs/baseline_dfn.yaml` + `scripts/run_baseline.py` | `results/baseline/` | Deterministic software baseline |
| P2 synthetic recovery | `configs/p2/` + `benchmarks/parameter_recovery/run_recovery_benchmark.py` | `results/p2/recovery_*` | Synthetic only |
| P2 identifiability | `configs/p2/identifiability.yaml` + `benchmarks/identifiability/run_identifiability.py` | `results/p2/identifiability_*` | Synthetic/local diagnostics |
| Forward observables | `configs/v03/observable_identifiability.yaml` + `benchmarks/observables/` | `results/observables/` | Synthetic only |
| P3 offline extraction | `benchmarks/p3/run_extraction_benchmark.py --provider offline` | `results/p3/` | Deterministic reference run |
| P5 public v3 benchmark | `benchmarks/p5/run_ablation.py` + `compute_consistency.py` | `results/p5/benchmark_v3/` | Public fixture; not held out |
| Real BM25 retrieval | `benchmarks/v2/prepare_live_retrieval.py` and public v3/v4 runners | `results/real_retrieval/` | One model; not experimental validation |
| V2 applicability | `configs/v2/rubric_v2.yaml` + assembly benchmark scripts | `results/v2/applicability*` | Rubric-v2 historical labels |
| V2 private v4 | `benchmarks/v2/run_v4_evaluation.py` and private fixture tooling | `results/v2/v4*` | Frozen/private aggregate artifacts |
| V2 synthetic mismatch | `benchmarks/v2/run_synthetic_validation.py` | `results/v2/synthetic_validation*` | Synthetic only |
| V3 chemistry coverage | `configs/v3/` + `parallm assemble` | `docs/V3_CHEMISTRY_COVERAGE.md` and assembly artifacts | Multi-chemistry coverage diagnostic |
| V03 first-party candidate | `scripts/v03/build_param_set.py` | `results/v03/param_set/` | Candidate only; not approved/exportable |
| OAT sensitivity screen | `configs/p2/sensitivity_oat.yaml` + `benchmarks/sensitivity/oat_screen.py` | `results/sensitivity/sensitivity_oat/` | Screening only; no estimation |
| M3 staged synthetic fit | `configs/p2/staged_fit.yaml` + `benchmarks/sensitivity/staged_fit.py` (ecosystem env) | `results/sensitivity/staged_fit/` | Synthetic method check |
| Convergence check | `configs/p2/convergence.yaml` + `benchmarks/sensitivity/convergence_check.py` | `results/sensitivity/convergence_check/` | Numerical verification only |
| Staged recovery extension (14 CALIBRATE) | `configs/p2/staged_fit_extension.yaml` + `benchmarks/sensitivity/staged_fit_extension.py` | `results/sensitivity/staged_fit_extension/` | Synthetic; coverage ≠ recovery (rule 7) |
| Kinetics EIS method comparison | `configs/p2/kinetics_eis.yaml` + `benchmarks/sensitivity/kinetics_eis.py` | `results/sensitivity/kinetics_eis/` | Synthetic; EIS separates j0 pair better than 3C trace |
| Staged recovery extension + EIS kinetics (P1) | `configs/p2/staged_fit_extension.yaml` (`run_id staged_fit_extension_eis`) + `benchmarks/sensitivity/staged_fit_extension.py` | `results/sensitivity/staged_fit_extension_eis/` | Synthetic; EIS+3C fixes j0 collinearity; 9/14≤10% (rule 7 still applies) |
| P1b profiles (weak params) | `configs/p2/profile_weak_params.yaml` + `benchmarks/sensitivity/profile_weak_params.py` | `results/sensitivity/profiles_weak_params/` | Synthetic 1D cost profiles (rule 7/8); coarse/lean run |
| Converged 1D cost profiles (companion re-optimised) | `configs/p2/profile_weak_params_converged.yaml` (`60777dd5…`) over `configs/p2/staged_fit_extension_converged.yaml` (`eb7a01e8…`) + `benchmarks/sensitivity/profile_weak_params_converged.py` | `results/sensitivity/profiles_weak_params_converged/` (`report.json`, `summary.md`, `manifest.json`) | Synthetic; 36/36 grid points converged; `D_neg` one_sided [1.09,10.0], `D_pos` bounded [1.09,2.08]; config/output sha256s verified (rules 7/8/9/10; no identifiability/validation claim) |
| Weak-param protocol-design screen | `configs/p2/weak_param_protocol_screen.yaml` (`5125e888…`) over `configs/p2/staged_fit_extension_converged.yaml` (`eb7a01e8…`) + `benchmarks/sensitivity/weak_param_protocol_screen.py` | `results/sensitivity/weak_param_protocol_screen/` (`report.json`, `summary.md`, `manifest.json`) | Synthetic local-FIM protocol screen; `low_soc_pulse_rest` 12.20 % max marginal rel SE < `combined` 15.66 % < `cc_baseline` 18.70 % < `long_relaxation_pulse_rest` 48.46 %; hashes verified; protocol-design signal only, no identifiability/validation claim, no config change applied (rules 7/8/9/10) |
| Five-seed staged fit with low-SOC pulse-rest Stage E | `configs/p2/staged_fit_extension_multiseed_pulse_rest.yaml` (`edd21790…`) over `configs/p2/staged_fit_extension_pulse_rest.yaml` (`f169cd51…`) + `benchmarks/sensitivity/staged_fit_extension_multiseed.py` | `results/sensitivity/staged_fit_extension_multiseed_pulse_rest/` (`report.json`, `summary.md`, `manifest.json`, `seeds/seed<seed>/*`, `report_seed<seed>.json`) | SYNTHETIC protocol-design comparison; `low_soc_pulse_rest` Stage E vs committed baseline: common 4/14 within 10 % (same) / 6/14 within 25 % (vs 8/14), held-out RMSE 3.62 ± 1.27 mV (vs 3.73 ± 1.33); 22 output + config hashes verified; no identifiability/validation claim, no config auto-applied (rules 7/8/9/10) |
| P1b Stage-E ablation | `configs/p2/stage_e_ablation.yaml` + `benchmarks/sensitivity/stage_e_ablation.py` | `results/sensitivity/stage_e_ablation/` | Synthetic; pulse-rest outperforms CC on diagnostic |
| P1b multiseed stability (N=2) | `configs/p2/staged_fit_extension_multiseed.yaml` + `benchmarks/sensitivity/staged_fit_extension_multiseed.py` | `results/sensitivity/staged_fit_extension_multiseed_2seed/` | Synthetic; shows seed sensitivity (rule 7) |
| Calibration readiness (historical) | `src/pybamm_closed_loop/calibration/readiness.py` | `results/sensitivity/calibration_readiness.{json,md}` | Reporting-only single-seed join; retained untouched, superseded for readiness by the 2026-12-31 rebuild |
| P6 calibration-readiness observability rebuild | `src/pybamm_closed_loop/calibration/readiness.py::build_multiseed_readiness_report` + `scripts/sensitivity/build_calibration_readiness.py` | `results/sensitivity/calibration_readiness_converged.{json,md,manifest.json}` | Reporting-only deterministic synthetic join; observability 14/14 from `assembly_lgm50`; 5-seed mean 5/14≤10% · 10/14≤25%, common 4/14 · 8/14 (rules 7/8/10; no gate/registry writes) |
| LG M50 assembly + resolutions + approved gate | `parallm assemble --gate gate.approved.json` (see `docs/SENSITIVITY_STUDY.md` §7) | `results/sensitivity/assembly_lgm50/` incl. `lgm50_approved_parameters.{json,py}` | Owner-approved baseline export (82 values); NOT calibrated/validated; 14 CALIBRATE excluded |
| TEC LG M50 forward feasibility | `configs/v03/tec_feasibility.yaml` + `scripts/v03/run_tec_feasibility.py` | `results/v03/tec_feasibility/` | Simulation-only; zero fitting; feasibility, not validation |
| P1c-T1 exact-protocol convergence gate | `configs/p2/protocol_convergence.yaml` (`85f6805b…`) + `benchmarks/sensitivity/protocol_convergence.py` | `results/sensitivity/protocol_convergence_staged_extension/` + `manifest.json` | Synthetic forward-only; `UNRESOLVED_MESH_NOT_CONVERGED`; EIS mesh-only (rules 7/8/10) |
| P1c-T1b pre-declared finer convergence gate | `configs/p2/protocol_convergence_fine.yaml` (`f026e6c5…`) + `benchmarks/sensitivity/protocol_convergence.py` | `results/sensitivity/protocol_convergence_fine/` (`report.json`, `summary.md`, `manifest.json`) | Synthetic forward-only; `UNRESOLVED_MESH_NOT_CONVERGED` (`gate_level: mesh_80`); EIS mesh-only (rules 7/8/10); "mesh-insensitive" reading corrected in T1c |
| P1c-T1c `r_p` radial-mesh diagnostic | `configs/p2/rp_mesh_diagnostic.yaml` (`83e1a933…`) + `benchmarks/sensitivity/protocol_convergence.py` | `results/sensitivity/rp_mesh_diagnostic/` (`report.json`, `summary.md`, `manifest.json`) | Synthetic forward-only; `MESH_CONVERGED` at `rp_480` (2 weak conditions, unrelaxed thresholds); EIS mesh-only (rules 7/8/10) |
| P1c-T1c full 13-condition confirmation | `configs/p2/protocol_convergence_converged.yaml` (`e19d525b…`) + `benchmarks/sensitivity/protocol_convergence.py` | `results/sensitivity/protocol_convergence_converged/` (`report.json`, `summary.md`, `manifest.json`) | Synthetic forward-only; `MESH_CONVERGED` 13/13 at `rp_480` (unrelaxed thresholds; config/output hashes match manifests); EIS mesh-only (rules 7/8/10) |
| P1c-T2 stage-D `rp_320` convergence confirmation | `configs/p2/protocol_convergence_rp320.yaml` (`d494e96a…`) + `benchmarks/sensitivity/protocol_convergence.py` | `results/sensitivity/protocol_convergence_rp320/` (`report.json`, `summary.md`, `manifest.json`) | Synthetic forward-only; `MESH_CONVERGED` 13/13 at `rp_320` vs `rp_640` (unrelaxed thresholds); EIS mesh-only (rules 7/8/10) |
| P1c-T2 five-seed converged staged fit | `configs/p2/staged_fit_extension_multiseed_converged.yaml` (`46239ee2…`) over `configs/p2/staged_fit_extension_converged.yaml` (`eb7a01e8…`) + `benchmarks/sensitivity/staged_fit_extension_multiseed.py` | `results/sensitivity/staged_fit_extension_multiseed_converged/` (`report.json`, `summary.md`, `manifest.json`, `seeds/seed<seed>/*`, `report_seed<seed>.json`) | SYNTHETIC; `manifest.json` verifies 22 hash-matched outputs + both config hashes; 4/14 common within 10% / 8/14 within 25% across all 5 seeds (rules 7/8/9/10) |

## Provenance rules

- A JSON/Markdown pair is not sufficient without the source config/script and the
  environment used to generate it. Read the adjacent `run_manifest.json`,
  `summary.md`, or report metadata first.
- Preserve historical labels. Older applicability results may be rubric-v2, while
  current CLI assembly uses rubric-v6. Do not mix those counts or present older
  expert-agreement values as validation of the current rubric.
- Synthetic parameter recovery and forward-observable studies do not establish
  real-cell identifiability or experimental validity.
- P1b artifacts carry provenance caveats (`docs/SENSITIVITY_STUDY.md` §12.4):
  `staged_fit_extension_multiseed_2seed/` was generated from `/tmp/ms2.yaml`
  (hash mismatch with the committed multiseed config; only 1 additional
  independent seed), `calibration_readiness.json` is historical
  single-seed/reporting-only with `observability: null` (retained untouched;
  superseded for readiness reporting by
  `calibration_readiness_converged.{json,md,manifest.json}`, which joins
  `assembly_lgm50` observability 14/14 and uses the converged 5-seed errors:
  mean-based 5/14≤10% / 10/14≤25%, common-intersection 4/14 / 8/14; reporting
  only, no gate/registry writes, rules 7/8/10), and `staged_fit_extension/`
  reflects an older config hash (`9ee357…` vs current `0cdf423…`). Treat
  their counts as indicative synthetic diagnostics only (rules 7/8).
- Private-v4 per-item fixture data and rows are not committed. Only aggregate
  public summaries may be cited outside the project.
- Missing Chen2020 text/PDF data must produce an explicit abstention or failure.
  Do not replace it with inferred values or a weakened benchmark.

## Operational records

`results/deployment_cleanup_manifest.json` records GitHub Pages deployment cleanup.
It is a deployment audit artifact, not scientific evidence. The live documentation
source is `docs/` and the build configuration is `mkdocs.yml`.

## Rebuild checklist

1. Start from a clean, declared environment: core or ecosystem as required.
2. Use the source config and script listed above.
3. Preserve raw inputs and do not overwrite immutable source documents.
4. Record PyBaMM/package versions, solver settings, seeds, and relevant timestamps.
5. Run the focused software tests that cover changed code, then the relevant strict
   MkDocs build for documentation changes.
6. Update this index and the scientific disclosure page when an artifact's status,
   rubric, split, or regeneration path changes.
