# Weak-parameter protocol-design screening (synthetic)

**Label:** SYNTHETIC — weak-parameter protocol-design screening (local FIM at truth; rule 7/8; not identifiability/validation proof; no config change applied)

Config `configs/p2/weak_param_protocol_screen.yaml` (sha256 `5125e888…`); extension `configs/p2/staged_fit_extension_converged.yaml` (sha256 `eb7a01e8…`). Noise 2.0 mV, seed 20261226, `mesh_60` numerics, PyBaMM 26.8.0.0, Python 3.14.10.

## Pre-declared scoring rule

- Primary: `max_marginal_relative_se_pct` (lower_is_better); secondary: `condition_number` (lower_is_better).
- Local FIM = J^T J at declared truth, central difference relative step 0.01, four weak parameters jointly free; all other CALIBRATE parameters held at truth.
- No scoring metric, threshold or design was tuned after running.

## Design comparison

| design | max marginal rel SE % | condition number | min singular value | max |corr| | runtime_s |
|---|---:|---:|---:|---:|---:|
| cc_baseline | 18.70 | 61.04 | 3.899 | 0.884 | 24.7 |
| low_soc_pulse_rest | 12.20 | 79.62 | 5.189 | 0.902 | 25.2 |
| long_relaxation_pulse_rest | 48.46 | 34.99 | 1.363 | 0.982 | 33.1 |
| combined | 15.66 | 53.46 | 4.399 | 0.890 | 33.0 |

## Marginal relative SE % per parameter

| parameter | cc_baseline | low_soc_pulse_rest | long_relaxation_pulse_rest | combined |
|---|---:|---:|---:|---:|
| Cation transference number | 14.15 | 12.20 | 48.46 | 13.63 |
| Separator Bruggeman coefficient (electrolyte) | 18.70 | 11.78 | 17.38 | 15.66 |
| Thermodynamic factor | 5.99 | 6.01 | 40.05 | 6.96 |
| Electrolyte diffusivity [m2.s-1] | 4.30 | 4.20 | 6.69 | 4.16 |

## Mean |S| per parameter block (mV per unit scale)

| block | cc_baseline | low_soc_pulse_rest | long_relaxation_pulse_rest | combined |
|---|---:|---:|---:|---:|
| electrolyte_transport | 22.620 | 46.026 | 2.134 | 15.265 |
| microstructure | 7.974 | 11.934 | 0.595 | 5.408 |

## Verdict (comparative local protocol-design signal only)

- Pre-declared ranking winner: **low_soc_pulse_rest**.
- Ranking: 1. low_soc_pulse_rest (max_marginal_relative_se_pct=12.20 %, condition_number=79.62), 2. combined (max_marginal_relative_se_pct=15.66 %, condition_number=53.46), 3. cc_baseline (max_marginal_relative_se_pct=18.70 %, condition_number=61.04), 4. long_relaxation_pulse_rest (max_marginal_relative_se_pct=48.46 %, condition_number=34.99).

## Caveats and scope

- Synthetic model-generated traces with declared 2 mV noise; this is a local protocol-design signal, **not** experimental validation (rule 8) and **not** an identifiability proof (rule 7).
- Local linearisation at declared truth only; multimodality and global nonlinearity are not assessed.
- **No config change was applied**: no staged-fit config, parameter value, registry record, dossier decision or gate was written or changed (rule 10).
- Total runtime: 115.9 s.
