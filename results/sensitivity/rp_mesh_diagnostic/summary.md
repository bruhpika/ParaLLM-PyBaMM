# Protocol convergence gate — rp_mesh_diagnostic

- **Label:** SYNTHETIC — forward-only mesh/solver convergence gate on the exact staged-extension protocols; model-generated clean observables with no noise and no fit; not experimental validation (scientific rules 7 and 8)
- **Source staged config:** `configs/p2/staged_fit_extension.yaml`
- **Reference level:** `rp_640` (gate level: `rp_480`)
- **Thresholds:** trace RMSE ≤ 0.5 mV / max ≤ 2.0 mV; GITT features RMSE ≤ 0.5 mV / max ≤ 2.0 mV; EIS RMSE ≤ 5e-05 Ohm / max ≤ 0.0002 Ohm; weak = ×2.0
- **Gate verdict:** **MESH_CONVERGED** (gate_level = `rp_480`, gate_converged = True)
- **EIS solver tolerance assessed:** False (mesh-only comparison)

## Per-condition metrics vs reference

| condition | kind | level | metrics | verdict |
|---|---|---|---|---|
| 3C_kinetics | trace | `base_80` | rmse 0.8286 mV, max 4.5528 mV | fail |
| 3C_kinetics | trace | `rp_160` | rmse 0.2025 mV, max 1.1091 mV | pass |
| 3C_kinetics | trace | `rp_240` | rmse 0.0836 mV, max 0.4561 mV | pass |
| 3C_kinetics | trace | `rp_320` | rmse 0.0401 mV, max 0.2160 mV | pass |
| 3C_kinetics | trace | `rp_480` | rmse 0.0078 mV, max 0.0461 mV | pass |
| 3C_kinetics | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| EIS_stage_d | eis | `base_80` | rmse 1.954e-04 Ohm, max 3.767e-04 Ohm | fail |
| EIS_stage_d | eis | `rp_160` | rmse 8.879e-05 Ohm, max 1.742e-04 Ohm | weak |
| EIS_stage_d | eis | `rp_240` | rmse 5.072e-05 Ohm, max 1.017e-04 Ohm | weak |
| EIS_stage_d | eis | `rp_320` | rmse 3.084e-05 Ohm, max 6.291e-05 Ohm | pass |
| EIS_stage_d | eis | `rp_480` | rmse 1.032e-05 Ohm, max 2.159e-05 Ohm | pass |
| EIS_stage_d | eis | `rp_640` | rmse 0.000e+00 Ohm, max 0.000e+00 Ohm | pass |

_Forward-only numerical convergence gate: agreement between mesh/solver levels on the declared synthetic protocols does not prove parameter identifiability (rule 7) and is not experimental validation (rule 8). No parameter is fitted, no noise is generated, no parameter value is written and no dossier decision is changed (rule 10)._
