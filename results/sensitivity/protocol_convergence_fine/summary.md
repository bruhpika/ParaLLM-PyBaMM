# Protocol convergence gate — protocol_convergence_fine

- **Label:** SYNTHETIC — forward-only mesh/solver convergence gate on the exact staged-extension protocols; model-generated clean observables with no noise and no fit; not experimental validation (scientific rules 7 and 8)
- **Source staged config:** `configs/p2/staged_fit_extension.yaml`
- **Reference level:** `fine_reference` (gate level: `mesh_80`)
- **Thresholds:** trace RMSE ≤ 0.5 mV / max ≤ 2.0 mV; GITT features RMSE ≤ 0.5 mV / max ≤ 2.0 mV; EIS RMSE ≤ 5e-05 Ohm / max ≤ 0.0002 Ohm; weak = ×2.0
- **Gate verdict:** **UNRESOLVED_MESH_NOT_CONVERGED** (gate_level = `mesh_80`, gate_converged = False)
- **EIS solver tolerance assessed:** False (mesh-only comparison)

## Per-condition metrics vs reference

| condition | kind | level | metrics | verdict |
|---|---|---|---|---|
| C20_thermo | trace | `default` | rmse 0.0294 mV, max 0.0958 mV | pass |
| C20_thermo | trace | `mesh_60` | rmse 0.0066 mV, max 0.0170 mV | pass |
| C20_thermo | trace | `mesh_80` | rmse 0.0027 mV, max 0.0083 mV | pass |
| C20_thermo | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| GITT_stage_c | gitt | `default` | rmse 0.2202 mV, max 0.4821 mV; features rmse 0.0529 mV, max 0.0576 mV | pass |
| GITT_stage_c | gitt | `mesh_60` | rmse 0.0272 mV, max 0.0563 mV; features rmse 0.0034 mV, max 0.0068 mV | pass |
| GITT_stage_c | gitt | `mesh_80` | rmse 0.0106 mV, max 0.0223 mV; features rmse 0.0018 mV, max 0.0021 mV | pass |
| GITT_stage_c | gitt | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV; features rmse 0.0000 mV, max 0.0000 mV | pass |
| 3C_kinetics | trace | `default` | rmse 8.8285 mV, max 25.4460 mV | fail |
| 3C_kinetics | trace | `mesh_60` | rmse 1.1984 mV, max 5.8529 mV | fail |
| 3C_kinetics | trace | `mesh_80` | rmse 0.5281 mV, max 2.6186 mV | weak |
| 3C_kinetics | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| EIS_stage_d | eis | `default` | rmse 6.741e-04 Ohm, max 1.493e-03 Ohm | fail |
| EIS_stage_d | eis | `mesh_60` | rmse 1.633e-04 Ohm, max 3.393e-04 Ohm | fail |
| EIS_stage_d | eis | `mesh_80` | rmse 8.352e-05 Ohm, max 1.737e-04 Ohm | weak |
| EIS_stage_d | eis | `fine_reference` | rmse 0.000e+00 Ohm, max 0.000e+00 Ohm | pass |
| 0p5C_electrolyte | trace | `default` | rmse 0.9815 mV, max 3.8197 mV | weak |
| 0p5C_electrolyte | trace | `mesh_60` | rmse 0.1072 mV, max 0.3700 mV | pass |
| 0p5C_electrolyte | trace | `mesh_80` | rmse 0.0439 mV, max 0.1535 mV | pass |
| 0p5C_electrolyte | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 1C_electrolyte | trace | `default` | rmse 2.2643 mV, max 8.9156 mV | fail |
| 1C_electrolyte | trace | `mesh_60` | rmse 0.2343 mV, max 0.8907 mV | pass |
| 1C_electrolyte | trace | `mesh_80` | rmse 0.1051 mV, max 0.3917 mV | pass |
| 1C_electrolyte | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 2C_electrolyte | trace | `default` | rmse 4.2958 mV, max 15.0458 mV | fail |
| 2C_electrolyte | trace | `mesh_60` | rmse 0.4760 mV, max 1.6413 mV | pass |
| 2C_electrolyte | trace | `mesh_80` | rmse 0.2057 mV, max 0.6777 mV | pass |
| 2C_electrolyte | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 0p5C_microstructure | trace | `default` | rmse 0.9815 mV, max 3.8197 mV | weak |
| 0p5C_microstructure | trace | `mesh_60` | rmse 0.1072 mV, max 0.3700 mV | pass |
| 0p5C_microstructure | trace | `mesh_80` | rmse 0.0439 mV, max 0.1535 mV | pass |
| 0p5C_microstructure | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 1C_microstructure | trace | `default` | rmse 2.2643 mV, max 8.9156 mV | fail |
| 1C_microstructure | trace | `mesh_60` | rmse 0.2343 mV, max 0.8907 mV | pass |
| 1C_microstructure | trace | `mesh_80` | rmse 0.1051 mV, max 0.3917 mV | pass |
| 1C_microstructure | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 2C_microstructure | trace | `default` | rmse 4.2958 mV, max 15.0458 mV | fail |
| 2C_microstructure | trace | `mesh_60` | rmse 0.4760 mV, max 1.6413 mV | pass |
| 2C_microstructure | trace | `mesh_80` | rmse 0.2057 mV, max 0.6777 mV | pass |
| 2C_microstructure | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 0.5C | trace | `default` | rmse 0.7359 mV, max 3.8197 mV | weak |
| 0.5C | trace | `mesh_60` | rmse 0.0819 mV, max 0.3700 mV | pass |
| 0.5C | trace | `mesh_80` | rmse 0.0357 mV, max 0.1535 mV | pass |
| 0.5C | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 1C | trace | `default` | rmse 1.7375 mV, max 8.9156 mV | fail |
| 1C | trace | `mesh_60` | rmse 0.1829 mV, max 0.8907 mV | pass |
| 1C | trace | `mesh_80` | rmse 0.0852 mV, max 0.3917 mV | pass |
| 1C | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |
| 2C | trace | `default` | rmse 3.8648 mV, max 17.3510 mV | fail |
| 2C | trace | `mesh_60` | rmse 0.4493 mV, max 2.1294 mV | weak |
| 2C | trace | `mesh_80` | rmse 0.1962 mV, max 0.8896 mV | pass |
| 2C | trace | `fine_reference` | rmse 0.0000 mV, max 0.0000 mV | pass |

_Forward-only numerical convergence gate: agreement between mesh/solver levels on the declared synthetic protocols does not prove parameter identifiability (rule 7) and is not experimental validation (rule 8). No parameter is fitted, no noise is generated, no parameter value is written and no dossier decision is changed (rule 10)._
