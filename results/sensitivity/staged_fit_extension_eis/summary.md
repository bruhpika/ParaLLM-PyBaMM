# M3 extension — synthetic staged recovery of the 14 CALIBRATE parameters

**Label:** SYNTHETIC — model-generated data with declared noise and seed; not experimental validation (scientific rules 7 and 8)

## Coverage

- Assembly report: `results/sensitivity/assembly_lgm50/report.json` (14 `CALIBRATE` decisions verified; the config truth scale set matches exactly).
- Stages:
  - `stage_b_thermodynamics`: Maximum concentration in positive electrode [mol.m-3], Positive electrode OCP [V], Negative electrode OCP [V]
  - `stage_c_particle_transport`: Positive particle diffusivity [m2.s-1], Negative particle diffusivity [m2.s-1]
  - `stage_d_kinetics`: Positive electrode exchange-current density [A.m-2], Negative electrode exchange-current density [A.m-2]
  - `stage_e_electrolyte_transport`: Electrolyte diffusivity [m2.s-1], Electrolyte conductivity [S.m-1], Cation transference number, Thermodynamic factor
  - `stage_f_microstructure`: Negative electrode Bruggeman coefficient (electrolyte), Positive electrode Bruggeman coefficient (electrolyte), Separator Bruggeman coefficient (electrolyte), Positive electrode conductivity [S.m-1]

## Synthetic recovery by stage

| stage | parameter | truth scale | estimate scale | rel err | multi-start spread | stage cond. |
|---|---|---:|---:|---:|---:|---:|
| stage_b_thermodynamics | Maximum concentration in positive electrode [mol.m-3] | 0.9500 | 0.9510 | 0.11 % | 1.0002 | 225.8 |
| stage_b_thermodynamics | Positive electrode OCP [V] | 1.0200 | 1.0205 | 0.05 % | 1.0000 | 225.8 |
| stage_b_thermodynamics | Negative electrode OCP [V] | 1.0500 | 1.0725 | 2.14 % | 1.0014 | 225.8 |
| stage_c_particle_transport (positive_fit) | Positive particle diffusivity [m2.s-1] | 1.1000 | 1.1407 | 3.70 % | 1.0055 | 1.0 |
| stage_c_particle_transport (negative_control_fit) | Negative particle diffusivity [m2.s-1] | 1.0000 | 1.3315 | 33.15 % | 1.0115 | 1.0 |
| stage_d_kinetics | Positive electrode exchange-current density [A.m-2] | 1.2000 | 1.1264 | 6.13 % | 1.0000 | 9.7 |
| stage_d_kinetics | Negative electrode exchange-current density [A.m-2] | 0.8500 | 0.8546 | 0.55 % | 1.0000 | 9.7 |
| stage_e_electrolyte_transport | Electrolyte diffusivity [m2.s-1] | 1.2500 | 1.0608 | 15.14 % | 1.0000 | 40.4 |
| stage_e_electrolyte_transport | Electrolyte conductivity [S.m-1] | 0.8000 | 0.7649 | 4.38 % | 1.0005 | 40.4 |
| stage_e_electrolyte_transport | Cation transference number | 1.1500 | 1.4848 | 29.11 % | 1.0008 | 40.4 |
| stage_e_electrolyte_transport | Thermodynamic factor | 1.2000 | 1.3356 | 11.30 % | 1.0007 | 40.4 |
| stage_f_microstructure | Negative electrode Bruggeman coefficient (electrolyte) | 1.2000 | 1.1800 | 1.67 % | 1.0018 | 107.6 |
| stage_f_microstructure | Positive electrode Bruggeman coefficient (electrolyte) | 0.9000 | 1.0233 | 13.70 % | 1.0370 | 107.6 |
| stage_f_microstructure | Separator Bruggeman coefficient (electrolyte) | 1.1000 | 0.7916 | 28.04 % | 1.3496 | 107.6 |
| stage_f_microstructure | Positive electrode conductivity [S.m-1] | 0.7500 | 0.7801 | 4.01 % | 1.0753 | 107.6 |

- **Overall declared-truth recovery:** 9/14 parameters within 10 %, 12/14 within 25 %.
- **Stage B (thermo):** `Maximum concentration in positive electrode` error 0.11 %, `Positive electrode OCP` error 0.05 %, `Negative electrode OCP` error 2.14 % (max |corr| 0.797); the negative-OCP scale is weakly separated from the other thermo scales.
- **Stage C (particle transport):** D_pos error 3.70 %, multi-start spread 1.0055. The negative-control D_neg estimate is 1.3315 against nominal truth 1.0000: with D_pos held nominal in that isolated fit, D_neg absorbs the positive-diffusivity offset, so it is not a recovery of the negative control.
- **Stage D (kinetics, eis_plus_trace_least_squares_noise_weighted):** positive/negative j0 scale errors are 6.13 % / 0.55 % with max |Jacobian correlation| 0.622. Trace-only ablation (same truth/priors): pos/neg errors 28.15 % / 24.54 %, max |corr| 0.998.
- **Stage E (electrolyte transport):** errors span 4.38–29.11 % (max |corr| 0.923); parameters at a declared bound: none. The four electrolyte scales trade off against each other and against the biased Stage-D prior instead of recovering independently.
- **Stage F (microstructure/electronic):** separator Bruggeman error 28.04 % and positive conductivity error 4.01 %; multi-start spread is largest for those two parameters, while the negative Bruggeman scale is recovered within 10 %.

**Key finding:** covering all 14 `CALIBRATE` parameters in a staged fit does not mean recovering them. Terminal-voltage fit quality and held-out prediction improve strongly while several individual scales remain biased or trade off — a direct demonstration of scientific rule 7 (optimization success is not identifiability).

## Stage G — held-out validation (SYNTHETIC)

| arm | mean RMSE [mV] |
|---|---:|
| baseline | 42.241 |
| staged | 2.074 |
| staged_plus_unobservable | 1.945 |
| noise floor (truth prediction vs noisy data) | 1.772 |

- staged improves held-out: **True** (baseline -> staged is 20.4x lower RMSE; staged remains 1.17x the declared noise-floor reference)
- note: the staged arm still holds the error-compensating estimates of the poorly recovered stages above; low held-out RMSE does not validate those individual parameter values (rule 7).
- adding unobservable `Negative particle diffusivity [m2.s-1]` changes held-out by -0.1288 mV (-6.211 %) -> within the declared 2.0 mV absolute noise threshold: **True**
- prediction reproduced: **True**

## Not-assessed registry parameters (4)

| canonical id | installed PyBaMM key? | assessment | disposition |
|---|---|---|---|
| `neg_activation_energy` | False | `not_assessable_current_model` | keep not_assessed; no value invented or fitted; no registry/dossier change (rule 10) |
| `neg_reaction_rate` | False | `not_assessable_current_model` | keep not_assessed; no value invented or fitted; no registry/dossier change (rule 10) |
| `pos_activation_energy` | False | `not_assessable_current_model` | keep not_assessed; no value invented or fitted; no registry/dossier change (rule 10) |
| `pos_reaction_rate` | False | `not_assessable_current_model` | keep not_assessed; no value invented or fitted; no registry/dossier change (rule 10) |

## Limits

- Staged synthetic recovery is a workflow/method check under the generating model's assumptions. It is NOT experimental validation and does NOT prove parameter identifiability (rules 7 and 8). All 14 LG M50 CALIBRATE parameters are covered; no registry value or dossier decision is written or changed (rule 10).
- Progressive synthetic truth: stage data are generated with declared truth for that stage and earlier stages, later stages nominal; each fit holds earlier stages at their estimates (staged error propagation).
- Stage-F separator Bruggeman and other weakly pinned parameters are visible through the multi-start spread, Jacobian condition number and pairwise correlations; a low error is not an identifiability proof.
- All PyBaMM interaction is inside `pybamm_engine`; no registry value or dossier decision is written.
