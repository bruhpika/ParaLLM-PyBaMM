# Protocol convergence gate — protocol_convergence_staged_extension

- **Label:** SYNTHETIC — forward-only mesh/solver convergence gate on the exact staged-extension protocols; model-generated clean observables with no noise and no fit; not experimental validation (scientific rules 7 and 8)
- **Source staged config:** `configs/p2/staged_fit_extension.yaml`
- **Reference level:** `reference` (gate level: `mesh_60`)
- **Thresholds:** trace RMSE ≤ 0.5 mV / max ≤ 2.0 mV; GITT features RMSE ≤ 0.5 mV / max ≤ 2.0 mV; EIS RMSE ≤ 5e-05 Ohm / max ≤ 0.0002 Ohm; weak = ×2.0
- **Gate verdict:** **UNRESOLVED_MESH_NOT_CONVERGED** (mesh_60_converged = False)
- **EIS solver tolerance assessed:** False (mesh-only comparison)

## Per-condition metrics vs reference

| condition | kind | level | metrics | verdict |
|---|---|---|---|---|
| C20_thermo | trace | `default` | rmse 0.0271 mV, max 0.0912 mV | pass |
| C20_thermo | trace | `mesh_60` | rmse 0.0050 mV, max 0.0147 mV | pass |
| C20_thermo | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| GITT_stage_c | gitt | `default` | rmse 0.2098 mV, max 0.4597 mV; features rmse 0.0511 mV, max 0.0556 mV | pass |
| GITT_stage_c | gitt | `mesh_60` | rmse 0.0168 mV, max 0.0358 mV; features rmse 0.0032 mV, max 0.0054 mV | pass |
| GITT_stage_c | gitt | `reference` | rmse 0.0000 mV, max 0.0000 mV; features rmse 0.0000 mV, max 0.0000 mV | pass |
| 3C_kinetics | trace | `default` | rmse 8.3276 mV, max 22.8265 mV | fail |
| 3C_kinetics | trace | `mesh_60` | rmse 0.6688 mV, max 3.2334 mV | weak |
| 3C_kinetics | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| EIS_stage_d | eis | `default` | rmse 6.187e-04 Ohm, max 1.408e-03 Ohm | fail |
| EIS_stage_d | eis | `mesh_60` | rmse 8.243e-05 Ohm, max 1.749e-04 Ohm | weak |
| EIS_stage_d | eis | `reference` | rmse 0.000e+00 Ohm, max 0.000e+00 Ohm | pass |
| 0p5C_electrolyte | trace | `default` | rmse 0.9381 mV, max 3.6652 mV | weak |
| 0p5C_electrolyte | trace | `mesh_60` | rmse 0.0638 mV, max 0.2156 mV | pass |
| 0p5C_electrolyte | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 1C_electrolyte | trace | `default` | rmse 2.1612 mV, max 8.5260 mV | fail |
| 1C_electrolyte | trace | `mesh_60` | rmse 0.1300 mV, max 0.5011 mV | pass |
| 1C_electrolyte | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 2C_electrolyte | trace | `default` | rmse 4.0891 mV, max 14.3618 mV | fail |
| 2C_electrolyte | trace | `mesh_60` | rmse 0.2686 mV, max 0.9573 mV | pass |
| 2C_electrolyte | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 0p5C_microstructure | trace | `default` | rmse 0.9381 mV, max 3.6652 mV | weak |
| 0p5C_microstructure | trace | `mesh_60` | rmse 0.0638 mV, max 0.2156 mV | pass |
| 0p5C_microstructure | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 1C_microstructure | trace | `default` | rmse 2.1612 mV, max 8.5260 mV | fail |
| 1C_microstructure | trace | `mesh_60` | rmse 0.1300 mV, max 0.5011 mV | pass |
| 1C_microstructure | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 2C_microstructure | trace | `default` | rmse 4.0891 mV, max 14.3618 mV | fail |
| 2C_microstructure | trace | `mesh_60` | rmse 0.2686 mV, max 0.9573 mV | pass |
| 2C_microstructure | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 0.5C | trace | `default` | rmse 0.7012 mV, max 3.6652 mV | weak |
| 0.5C | trace | `mesh_60` | rmse 0.0472 mV, max 0.2156 mV | pass |
| 0.5C | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 1C | trace | `default` | rmse 1.6541 mV, max 8.5260 mV | fail |
| 1C | trace | `mesh_60` | rmse 0.0989 mV, max 0.5011 mV | pass |
| 1C | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 2C | trace | `default` | rmse 3.6688 mV, max 16.4578 mV | fail |
| 2C | trace | `mesh_60` | rmse 0.2523 mV, max 1.2362 mV | pass |
| 2C | trace | `reference` | rmse 0.0000 mV, max 0.0000 mV | pass |

_Forward-only numerical convergence gate: agreement between mesh/solver levels on the declared synthetic protocols does not prove parameter identifiability (rule 7) and is not experimental validation (rule 8). No parameter is fitted, no noise is generated, no parameter value is written and no dossier decision is changed (rule 10)._
