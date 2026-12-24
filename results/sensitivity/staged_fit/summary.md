# M3 — synthetic staged parametrization

**Label:** SYNTHETIC — model-generated data with declared noise and seed; not experimental validation (scientific rules 7 and 8)

## Stage A — geometry fixed

- 19 geometry parameters held at their installed/registry values (decision `FIX`, not fitted).

## Stage B — thermodynamics at C/20

- fit: Maximum concentration in positive electrode [mol.m-3], Initial concentration in positive electrode [mol.m-3]
- final cost 5.1511e-04, success True, evaluations 13

| parameter | truth | estimate | rel err |
|---|---:|---:|---:|
| Maximum concentration in positive electrode [mol.m-3] | 5.995e+04 | 6.011e+04 | 0.26 % |
| Initial concentration in positive electrode [mol.m-3] | 1.789e+04 | 1.795e+04 | 0.32 % |

## Stage C — transport from low-SOC GITT

- thermodynamics held at Stage-B result: {'Maximum concentration in positive electrode [mol.m-3]': 60106.74543881299, 'Initial concentration in positive electrode [mol.m-3]': 17947.391285709975}
- protocol: {'current_A': 1.0, 'pulse_duration_s': 120.0, 'rest_duration_s': 180.0, 'n_pulses': 5, 'period_s': 30.0, 'initial_soc': 0.2}

| arm | truth scale | estimate scale | rel err | converged |
|---|---:|---:|---:|---|
| positive (D_pos) | 1.100 | 0.924 | 16.0 % | True |
| negative control (D_neg) | 1.500 | 0.613 | 59.1 % | True |

## Stage D — held-out validation (0.5C / 1C / 2C)

| arm | mean RMSE [mV] |
|---|---:|
| baseline | 43.834 |
| staged | 6.477 |
| staged_plus_unobservable | 6.288 |

- sensitive params improve held-out: **True**
- adding unobservable D_neg changes held-out by -0.1885 mV (-2.910 %) -> adds nothing: **True**
- prediction reproduced: **True**

## Limits

- Staged synthetic recovery validates the workflow under the assumptions of the generating model. It is NOT experimental validation and does NOT prove parameter identifiability (scientific rules 7 and 8). Geometry is fixed, not fitted; no registry record or dossier decision is changed (rule 10).
- Stage B/C fit synthetic data generated from a deliberately offset truth; recovery error is measured against that declared truth.
- Stage C uses thermodynamics from Stage B (staged error accumulation), and each diffusivity is fitted separately so the controls stay isolated.
