# Staged extension multiseed stability (synthetic)

**Label:** SYNTHETIC multiseed aggregate (rule 7/8; not identifiability/validation proof)

Seeds: [20261226, 20261227, 20261228, 20261229, 20261230] (min_seeds=5)

## Summary

- n_params: 14
- n_mean_within_10pct: 5
- n_mean_within_25pct: 10
- held_out_staged_mean_rmse_V_mean: 0.003624168551192967
- held_out_staged_mean_rmse_V_std: 0.0012701780168022626
- stage_d_max_abs_corr_mean: 0.6254906434569107
- stage_d_condition_number_mean: 9.936808430978903

## Common intersection (within threshold in EVERY seed)

- n_common_within_10pct: 4 -> Maximum concentration in positive electrode [mol.m-3], Negative electrode OCP [V], Negative electrode exchange-current density [A.m-2], Positive electrode OCP [V]
- n_common_within_25pct: 6 -> Electrolyte conductivity [S.m-1], Maximum concentration in positive electrode [mol.m-3], Negative electrode Bruggeman coefficient (electrolyte), Negative electrode OCP [V], Negative electrode exchange-current density [A.m-2], Positive electrode OCP [V]
- per-seed within-10% counts: [12, 4, 5, 6, 9] (mean 7.20, std 2.93, max 12)
- per-seed within-25% counts: [14, 7, 8, 9, 12] (mean 10.00, std 2.61, max 14)

## Per-parameter (mean ± std rel_error_pct)

| name | mean % | std % | max % | seeds within 10% | seeds within 25% |
|---|---:|---:|---:|---:|---:|
| Maximum concentration in positive electrode [mol.m-3] | 0.14 | 0.05 | 0.20 | 5 | 5 |
| Positive electrode OCP [V] | 0.03 | 0.01 | 0.05 | 5 | 5 |
| Negative electrode OCP [V] | 1.45 | 0.84 | 2.49 | 5 | 5 |
| Positive particle diffusivity [m2.s-1] | 17.66 | 12.27 | 33.69 | 2 | 3 |
| Positive electrode exchange-current density [A.m-2] | 21.12 | 8.11 | 29.73 | 1 | 3 |
| Negative electrode exchange-current density [A.m-2] | 1.75 | 0.93 | 2.92 | 5 | 5 |
| Electrolyte diffusivity [m2.s-1] | 26.16 | 14.79 | 42.35 | 1 | 2 |
| Electrolyte conductivity [S.m-1] | 10.87 | 6.36 | 21.54 | 3 | 5 |
| Cation transference number | 48.67 | 26.28 | 73.73 | 1 | 1 |
| Thermodynamic factor | 41.38 | 21.86 | 66.67 | 0 | 1 |
| Negative electrode Bruggeman coefficient (electrolyte) | 4.79 | 4.09 | 10.23 | 4 | 5 |
| Positive electrode Bruggeman coefficient (electrolyte) | 14.53 | 10.00 | 26.43 | 2 | 4 |
| Separator Bruggeman coefficient (electrolyte) | 34.88 | 19.07 | 54.55 | 1 | 2 |
| Positive electrode conductivity [S.m-1] | 16.49 | 8.74 | 30.12 | 1 | 4 |

## Notes

- Synthetic only (rules 7/8). No registry/dossier/gate writes.
- Common-intersection counts are parameters recovered within the threshold in every seed; a parameter within threshold in only some seeds is seed-sensitive, not recovered (rule 7).
