# Protocol convergence gate — protocol_convergence_rp320

- **Label:** SYNTHETIC — forward-only mesh/solver convergence gate on the exact staged-extension protocols; model-generated clean observables with no noise and no fit; not experimental validation (scientific rules 7 and 8)
- **Source staged config:** `configs/p2/staged_fit_extension.yaml`
- **Reference level:** `rp_640` (gate level: `rp_320`)
- **Thresholds:** trace RMSE ≤ 0.5 mV / max ≤ 2.0 mV; GITT features RMSE ≤ 0.5 mV / max ≤ 2.0 mV; EIS RMSE ≤ 5e-05 Ohm / max ≤ 0.0002 Ohm; weak = ×2.0
- **Gate verdict:** **MESH_CONVERGED** (gate_level = `rp_320`, gate_converged = True)
- **EIS solver tolerance assessed:** False (mesh-only comparison)

## Per-condition metrics vs reference

| condition | kind | level | metrics | verdict |
|---|---|---|---|---|
| C20_thermo | trace | `rp_320` | rmse 0.0027 mV, max 0.0121 mV | pass |
| C20_thermo | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| GITT_stage_c | gitt | `rp_320` | rmse 0.0013 mV, max 0.0033 mV; features rmse 0.0008 mV, max 0.0015 mV | pass |
| GITT_stage_c | gitt | `rp_640` | rmse 0.0000 mV, max 0.0000 mV; features rmse 0.0000 mV, max 0.0000 mV | pass |
| 3C_kinetics | trace | `rp_320` | rmse 0.0401 mV, max 0.2160 mV | pass |
| 3C_kinetics | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| EIS_stage_d | eis | `rp_320` | rmse 3.084e-05 Ohm, max 6.291e-05 Ohm | pass |
| EIS_stage_d | eis | `rp_640` | rmse 0.000e+00 Ohm, max 0.000e+00 Ohm | pass |
| 0p5C_electrolyte | trace | `rp_320` | rmse 0.0028 mV, max 0.0101 mV | pass |
| 0p5C_electrolyte | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 1C_electrolyte | trace | `rp_320` | rmse 0.0086 mV, max 0.0385 mV | pass |
| 1C_electrolyte | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 2C_electrolyte | trace | `rp_320` | rmse 0.0157 mV, max 0.0544 mV | pass |
| 2C_electrolyte | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 0p5C_microstructure | trace | `rp_320` | rmse 0.0028 mV, max 0.0101 mV | pass |
| 0p5C_microstructure | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 1C_microstructure | trace | `rp_320` | rmse 0.0086 mV, max 0.0385 mV | pass |
| 1C_microstructure | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 2C_microstructure | trace | `rp_320` | rmse 0.0157 mV, max 0.0544 mV | pass |
| 2C_microstructure | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 0.5C | trace | `rp_320` | rmse 0.0026 mV, max 0.0101 mV | pass |
| 0.5C | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 1C | trace | `rp_320` | rmse 0.0063 mV, max 0.0385 mV | pass |
| 1C | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 2C | trace | `rp_320` | rmse 0.0138 mV, max 0.0676 mV | pass |
| 2C | trace | `rp_640` | rmse 0.0000 mV, max 0.0000 mV | pass |

_Forward-only numerical convergence gate: agreement between mesh/solver levels on the declared synthetic protocols does not prove parameter identifiability (rule 7) and is not experimental validation (rule 8). No parameter is fitted, no noise is generated, no parameter value is written and no dossier decision is changed (rule 10)._
