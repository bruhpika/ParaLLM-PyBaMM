# Staged extension multiseed stability (synthetic)

**Label:** SYNTHETIC multiseed aggregate (rule 7/8; not identifiability/validation proof)

Seeds: [20261226, 20261227, 20261228, 20261229, 20261230] (min_seeds=5)

## Summary

- n_params: 14
- n_mean_within_10pct: 5
- n_mean_within_25pct: 10
- held_out_staged_mean_rmse_V_mean: 0.0037295767672687686
- held_out_staged_mean_rmse_V_std: 0.0013307536465125348
- stage_d_max_abs_corr_mean: 0.6254906434569107
- stage_d_condition_number_mean: 9.936808430978903

## Common intersection (within threshold in EVERY seed)

- n_common_within_10pct: 4 -> Maximum concentration in positive electrode [mol.m-3], Negative electrode OCP [V], Negative electrode exchange-current density [A.m-2], Positive electrode OCP [V]
- n_common_within_25pct: 8 -> Electrolyte conductivity [S.m-1], Maximum concentration in positive electrode [mol.m-3], Negative electrode Bruggeman coefficient (electrolyte), Negative electrode OCP [V], Negative electrode exchange-current density [A.m-2], Positive electrode Bruggeman coefficient (electrolyte), Positive electrode OCP [V], Positive electrode conductivity [S.m-1]
- per-seed within-10% counts: [9, 4, 5, 9, 7] (mean 6.80, std 2.04, max 9)
- per-seed within-25% counts: [13, 8, 8, 11, 11] (mean 10.20, std 1.94, max 13)

## Per-parameter (mean ± std rel_error_pct)

| name | mean % | std % | max % | seeds within 10% | seeds within 25% |
|---|---:|---:|---:|---:|---:|
| Cation transference number | 52.18 | 14.29 | 72.67 | 0 | 0 |
| Electrolyte conductivity [S.m-1] | 10.42 | 8.08 | 23.88 | 3 | 5 |
| Electrolyte diffusivity [m2.s-1] | 30.39 | 9.09 | 42.36 | 0 | 1 |
| Maximum concentration in positive electrode [mol.m-3] | 0.14 | 0.05 | 0.20 | 5 | 5 |
| Negative electrode Bruggeman coefficient (electrolyte) | 3.77 | 3.46 | 10.03 | 4 | 5 |
| Negative electrode OCP [V] | 1.45 | 0.84 | 2.49 | 5 | 5 |
| Negative electrode exchange-current density [A.m-2] | 1.75 | 0.93 | 2.92 | 5 | 5 |
| Positive electrode Bruggeman coefficient (electrolyte) | 16.36 | 6.75 | 24.69 | 1 | 5 |
| Positive electrode OCP [V] | 0.03 | 0.01 | 0.05 | 5 | 5 |
| Positive electrode conductivity [S.m-1] | 15.18 | 9.18 | 23.57 | 2 | 5 |
| Positive electrode exchange-current density [A.m-2] | 21.12 | 8.11 | 29.73 | 1 | 3 |
| Positive particle diffusivity [m2.s-1] | 17.66 | 12.27 | 33.69 | 2 | 3 |
| Separator Bruggeman coefficient (electrolyte) | 37.78 | 22.03 | 57.14 | 1 | 2 |
| Thermodynamic factor | 34.97 | 18.76 | 66.67 | 0 | 2 |

## Notes

- Synthetic only (rules 7/8). No registry/dossier/gate writes.
- Common-intersection counts are parameters recovered within the threshold in every seed; a parameter within threshold in only some seeds is seed-sensitive, not recovered (rule 7).
