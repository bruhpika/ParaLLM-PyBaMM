# Numerical convergence check — convergence_check

- **Reference level:** `reference`
- **Thresholds:** trace RMSE ≤ 0.5 mV, max |ΔV| ≤ 2.0 mV; elasticity |ΔS| ≤ max(0.005, 0.05·|S_ref|)
- **Default level converged:** **False**
- **First converged level:** `mesh_60`

## Baseline trace differences vs reference (mV)

| condition | level | RMSE | max abs | pass |
|---|---|---:|---:|---|
| 0.5C | `default` | 1.0744 | 4.9458 | no |
| 0.5C | `mesh_30` | 0.5012 | 2.3046 | no |
| 0.5C | `mesh_40` | 0.2610 | 1.1912 | yes |
| 0.5C | `mesh_60` | 0.0700 | 0.3096 | yes |
| 0.5C | `tol_tight` | 1.0760 | 4.9510 | no |
| 0.5C | `reference` | 0.0000 | 0.0000 | yes |
| 1C | `default` | 1.9318 | 8.5260 | no |
| 1C | `mesh_30` | 0.8866 | 3.9143 | no |
| 1C | `mesh_40` | 0.4601 | 2.0040 | no |
| 1C | `mesh_60` | 0.1181 | 0.5011 | yes |
| 1C | `tol_tight` | 1.9328 | 8.5196 | no |
| 1C | `reference` | 0.0000 | 0.0000 | yes |
| 2C | `default` | 3.0718 | 10.3335 | no |
| 2C | `mesh_30` | 1.3667 | 4.5089 | no |
| 2C | `mesh_40` | 0.6885 | 2.2124 | no |
| 2C | `mesh_60` | 0.2025 | 0.5851 | yes |
| 2C | `tol_tight` | 3.0744 | 10.3334 | no |
| 2C | `reference` | 0.0000 | 0.0000 | yes |
| GITT_stage_c | `default` | 0.2098 | 0.4597 | yes |
| GITT_stage_c | `mesh_30` | 0.0920 | 0.2012 | yes |
| GITT_stage_c | `mesh_40` | 0.0497 | 0.1062 | yes |
| GITT_stage_c | `mesh_60` | 0.0168 | 0.0358 | yes |
| GITT_stage_c | `tol_tight` | 0.2081 | 0.4553 | yes |
| GITT_stage_c | `reference` | 0.0000 | 0.0000 | yes |

## ±5% elasticity stability on condition `1C`

| parameter | reference \|S\| | `default` | | `mesh_30` | | `mesh_40` | | `mesh_60` | | `tol_tight` | | `reference` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Maximum concentration in positive electrode [mol.m-3]` | 7.7391 | 7.6769 (ok) | 7.7119 (ok) | 7.7238 (ok) | 7.7353 (ok) | 7.6749 (ok) | 7.7391 (ok) |
| `Positive electrode OCP [V]` | 60.5350 | 59.8273 (ok) | 60.2211 (ok) | 60.3764 (ok) | 60.4932 (ok) | 59.8265 (ok) | 60.5350 (ok) |
| `Positive particle diffusivity [m2.s-1]` | 0.8550 | 0.8253 (ok) | 0.8422 (ok) | 0.8496 (ok) | 0.8553 (ok) | 0.8259 (ok) | 0.8550 (ok) |
| `Negative particle diffusivity [m2.s-1]` | 0.0217 | 0.0214 (ok) | 0.0215 (ok) | 0.0215 (ok) | 0.0225 (ok) | 0.0213 (ok) | 0.0217 (ok) |
| `Negative electrode Bruggeman coefficient (electrolyte)` | 0.8461 | 0.8233 (ok) | 0.8340 (ok) | 0.8389 (ok) | 0.8427 (ok) | 0.8231 (ok) | 0.8461 (ok) |
| `Electrolyte diffusivity [m2.s-1]` | 0.4700 | 0.4667 (ok) | 0.4681 (ok) | 0.4690 (ok) | 0.4683 (ok) | 0.4664 (ok) | 0.4700 (ok) |
| `Positive electrode exchange-current density [A.m-2]` | 0.2300 | 0.2275 (ok) | 0.2290 (ok) | 0.2292 (ok) | 0.2300 (ok) | 0.2275 (ok) | 0.2300 (ok) |
| `Bulk solvent concentration [mol.m-3]` | 0.0000 | 0.0000 (ok) | 0.0000 (ok) | 0.0000 (ok) | 0.0000 (ok) | 0.0000 (ok) | 0.0000 (ok) |

_Numerical verification only: convergence of the numerical solution and of the local ±5% screen elasticities does not prove parameter identifiability (rule 7) and is not experimental validation (rule 8). No parameter is fitted or written._
