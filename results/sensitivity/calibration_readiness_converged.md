# Calibration readiness — observability + multiseed join (CALIBRATE params)

**Label:** SYNTHETIC-AWARE reporting only (not identifiability/validation proof; rule 7/8)

Source: `staged_fit_extension_multiseed_converged (5-seed synthetic) + assembly_lgm50 observability`

Reporting-only synthetic join: no registry/dossier/gate writes, no parameter
values, no identifiability or experimental-validation claim (rules 7/8/10).

## Summary

- n_params: 14
- n_seeds: 5
- n_observability_joined: 14
- n_synthetic_recovered_le_10pct (mean-based): 5
- n_synthetic_recovered_le_25pct (mean-based): 10
- n_common_within_10pct (every seed): 4
- n_common_within_25pct (every seed): 8
- n_synthetic_weak_gt_25pct: 4
- n_not_evaluated: 0
- n_with_data_gap_note: 14

Multiseed context:

- held-out staged mean RMSE (V): 0.00372958 ± 0.00133075
- Stage-D max |corr| mean: 0.6254906434569107
- Stage-D condition number mean: 9.936808430978903

## Parameters

| name | canonical_id | observability | rel_error_pct (mean ± std) | seeds within 10% | seeds within 25% | readiness | data gap |
|---|---|---|---:|---:|---:|---|---|
| Cation transference number | cation_transference_number | OBSERVABLE | 52.18 ± 14.29 | 0/5 | 0/5 | synthetic_weak_gt_25pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Electrolyte conductivity [S.m-1] | electrolyte_conductivity | OBSERVABLE | 10.42 ± 8.08 | 3/5 | 5/5 | synthetic_recovered_le_25pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Electrolyte diffusivity [m2.s-1] | electrolyte_diffusivity | OBSERVABLE | 30.39 ± 9.09 | 0/5 | 1/5 | synthetic_weak_gt_25pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Maximum concentration in positive electrode [mol.m-3] | pos_max_concentration | OBSERVABLE | 0.14 ± 0.05 | 5/5 | 5/5 | synthetic_recovered_le_10pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Negative electrode Bruggeman coefficient (electrolyte) | neg_bruggeman_electrolyte | OBSERVABLE | 3.77 ± 3.46 | 4/5 | 5/5 | synthetic_recovered_le_10pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Negative electrode OCP [V] | neg_electrode_ocp | OBSERVABLE | 1.45 ± 0.84 | 5/5 | 5/5 | synthetic_recovered_le_10pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Negative electrode exchange-current density [A.m-2] | neg_exchange_current_density | OBSERVABLE | 1.75 ± 0.93 | 5/5 | 5/5 | synthetic_recovered_le_10pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Positive electrode Bruggeman coefficient (electrolyte) | pos_bruggeman_electrolyte | OBSERVABLE | 16.36 ± 6.75 | 1/5 | 5/5 | synthetic_recovered_le_25pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Positive electrode OCP [V] | pos_electrode_ocp | OBSERVABLE | 0.03 ± 0.01 | 5/5 | 5/5 | synthetic_recovered_le_10pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Positive electrode conductivity [S.m-1] | pos_electrode_conductivity | OBSERVABLE | 15.18 ± 9.18 | 2/5 | 5/5 | synthetic_recovered_le_25pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Positive electrode exchange-current density [A.m-2] | pos_exchange_current_density | OBSERVABLE | 21.12 ± 8.11 | 1/5 | 3/5 | synthetic_recovered_le_25pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Positive particle diffusivity [m2.s-1] | pos_particle_diffusivity | OBSERVABLE | 17.66 ± 12.27 | 2/5 | 3/5 | synthetic_recovered_le_25pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Separator Bruggeman coefficient (electrolyte) | sep_bruggeman_electrolyte | OBSERVABLE | 37.78 ± 22.03 | 1/5 | 2/5 | synthetic_weak_gt_25pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |
| Thermodynamic factor | thermodynamic_factor | OBSERVABLE | 34.97 ± 18.76 | 0/5 | 2/5 | synthetic_weak_gt_25pct | No approved experimental calibration/validation dataset in-repo; TEC is forward-feasibility only (D-2). Synthetic recovery only (rules 7/8). |

## Notes

- Mean-based readiness counts use `rel_error_pct_mean`; the conservative common-intersection counts require every seed within the threshold and are reported separately.
- Observability is joined from `results/sensitivity/assembly_lgm50/report.json` (`identifiability.status` as `observability`, plus `action` and `protocols`) via the read-only `registry.seed.SPEC` name inversion.
- Data-gap notes are passed through verbatim from the historical `results/sensitivity/calibration_readiness.json`; no gaps were invented.
- The historical single-seed `results/sensitivity/calibration_readiness.{json,md}` is retained untouched.
- Reporting only; synthetic recovery != identifiability/validation (rules 7/8); no registry/dossier/gate writes.
