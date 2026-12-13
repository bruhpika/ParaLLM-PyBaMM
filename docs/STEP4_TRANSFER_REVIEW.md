# Step 4 — current/capacity transfer review

## Decision counts

From the repository root, where `--p2-results results/p2` is present:

```
.venv/bin/parallm --quiet --json assemble --target configs/v2/target_lgm50.yaml --registry data/registry/registry.json --out /tmp/step5/LGd
LG M50  {"CALIBRATE": 6, "FIX": 18, "REVIEW": 52, "USE": 20}

.venv/bin/parallm --quiet --json assemble --target configs/v3/target_lfp_graphite_prada2013.yaml --registry data/registry/registry.json --out /tmp/step5/LFPd
LFP     {"FIX": 14, "REJECT": 9, "REVIEW": 66, "USE": 7}
```

| Target | Corrected rubric-v5 counts | rubric-v6 counts (2026-12-13) |
|---|---|---|
| NMC / LG M50 (`configs/v2/target_lgm50.yaml`) | CALIBRATE 6, FIX 18, REVIEW 52, USE 20 | **unchanged** (CALIBRATE 6, FIX 18, REVIEW 52, USE 20) |
| LFP / Prada2013 (`configs/v3/target_lfp_graphite_prada2013.yaml`) | FIX 14, REJECT 9, REVIEW 66, USE 7 | **FIX 12, REJECT 9, REVIEW 70, USE 5** |

The earlier table said LG M50 FIX 19 / USE 25 with no CALIBRATE. That was
wrong: it omitted the observability join from `results/p2`, which reclassifies
six parameters as `CALIBRATE`. The counts above are from the command output.

The rubric-v5 → rubric-v6 change (2026-12-13) is the build-material transfer
rule recorded in the last section: four SiOx-variant measurements escalate to
`REVIEW` on the LFP target (`neg_activation_energy`, `neg_bruggeman_electrode`,
`neg_particle_diffusivity`, `neg_reaction_rate`). The LG M50 target is
unchanged. The v5 decision set remains reproducible via
`--rubric-version rubric-v5`.

The only change is `current_function`: `USE` → `REVIEW` on the LFP target.
It is unchanged (`USE`) on the LG M50 target because that target's stated cell
build matches the candidate's stated LG M50 conditions.

**Why the version was bumped to `rubric-v5`:** the `is_cell_specific`
classification is a rubric input, and adding `current_function` changes a
decision. The weights and scoring rules are unchanged; the bump makes the
decision set auditable. The lexicon change also affects rubric-v4 if that
version is requested explicitly, because `stated_transfer_matches()` reads the
same classification at every version.

## `current_function`

The LG M50 value is `5.0` A with stated conditions
`cell = LG M50 21700 cylindrical cell`, no chemistry family, temperature not
stated. On the LFP target it is now `REVIEW` (cell-specific value without a
stated target-cell match); on LG M50 it remains `USE`.

## Other capacity- or current-dependent parameters (LFP v5 decisions)

| Parameter | Decision |
|---|---|
| current_function | REVIEW |
| nominal_cell_capacity | REVIEW |
| number_of_cells_connected_in_series_to_make_a_battery | FIX |
| number_of_electrodes_connected_in_parallel_to_make_a_cell | FIX |
| neg_exchange_current_density | USE |
| neg_reaction_rate | USE |
| pos_exchange_current_density | REJECT |
| pos_reaction_rate | REJECT |
| neg/pos_activation_energy | USE / REJECT |
| neg/pos_current_collector_thickness | REVIEW / REVIEW |
| *_current_collector_{conductivity,density,specific_heat_capacity,thermal_conductivity} | REVIEW |
| *_electrode_{double_layer_capacity,specific_heat_capacity} | REVIEW / REVIEW |
| sei_kinetic_rate_constant, sei_reaction_exchange_current_density | REVIEW |
| separator_specific_heat_capacity | REVIEW |
| contact_resistance | FIX |

These were reviewed, not silently reclassified. Only `current_function` was
changed in this step.

## LFP `USE`/`FIX` values sourced from graphite-SiOx (owner decision taken 2026-12-13)

Graphite vs graphite-SiOx matching was **not** changed at the family level.
These are the LFP `USE`/`FIX` values whose stated conditions mention
graphite-SiOx / bi-component graphite, with those conditions verbatim. The
owner decision (delegated, 2026-12-13) is recorded per row, with the evidence
used:

| Parameter | rubric-v5 | **rubric-v6 decision** | Value | Stated conditions |
|---|---|---|---|---|
| contact_resistance | FIX | **FIX** (assumption, transfers) | 0 Ohm | cell: LG M50 21700 cylindrical cell (70.00 mm x 21.00 mm, 68.38 g with can); chemistry: NMC 811 / bi-component graphite-SiOx negative (10 wt% SiOx); T 298.15 K |
| neg_activation_energy | USE | **REVIEW** (SiOx-variant measurement) | 35000 J mol-1 | cell: graphite-SiOx half cell (Li counter); T 303.15–333.15 K |
| neg_bruggeman_electrode | FIX | **REVIEW** (SiOx-variant measurement; contradicted by target set) | 0 dimensionless | cell: LG M50 21700 cylindrical cell; chemistry: NMC 811 / bi-component graphite-SiOx (10 wt% SiOx); T 298.15 K |
| neg_electrode_ocp | USE | **USE** (target set adopts the same function) | graphite_LGM50_ocp_Chen2020 | cell: graphite-SiOx half cell and three-electrode full cell; T 298.15 K |
| neg_entropic_change | FIX | **FIX** (assumption; matches the target set's own 0 V.K-1) | 0 V.K-1 | cell: LG M50 21700 cylindrical cell; chemistry: NMC 811 / bi-component graphite-SiOx (10 wt% SiOx); T 298.15 K |
| neg_exchange_current_density | USE | **USE** (target set adopts the same function) | graphite_LGM50_electrolyte_exchange_current_density_Chen2020 | cell: graphite-SiOx half cell (Li counter), from LG M50; T 298.15 K |
| neg_particle_diffusivity | FIX | **REVIEW** (SiOx-variant measurement; contradicted by target set) | 3.3e-14 m2.s-1 | cell: graphite-SiOx half cell (Li counter), from LG M50; T 298.15 K |
| neg_reaction_rate | USE | **REVIEW** (SiOx-variant measurement; different parameterisation of the same kinetics) | 6.48e-7 A m-2 (m3 mol-1)1.5 | cell: graphite-SiOx half cell (Li counter); T 298.15 K |
| negative_electrode_reaction_driven_lam_factor | FIX | **FIX** (assumption, transfers) | 0 m3.mol-1 | cell: LG M50 21700 cylindrical cell; chemistry: NMC 811 / bi-component graphite-SiOx (10 wt% SiOx); T 298.15 K |
| number_of_cells_connected_in_series_to_make_a_battery | FIX | **FIX** (topology, transfers) | 1 dimensionless | cell: LG M50 21700 cylindrical cell; chemistry: NMC 811 / bi-component graphite-SiOx (10 wt% SiOx); T 298.15 K |
| number_of_electrodes_connected_in_parallel_to_make_a_cell | FIX | **FIX** (topology, transfers) | 1 dimensionless | cell: LG M50 21700 cylindrical cell; chemistry: NMC 811 / bi-component graphite-SiOx (10 wt% SiOx); T 298.15 K |

### Rationale (decision rule, applied consistently)

A silicon-oxide-doped graphite (LG M50: 10 wt% SiOx) is a **different active
material** from plain graphite: diffusivity, kinetics and microstructure all
depend on the dopant. A *measured* property of that material does not transfer
to a graphite-only target unless the target states the same variant →
`REVIEW` (a human decides). Everything else stays:

- **Assumptions transfer** (`contact_resistance` 0 Ohm, `neg_entropic_change`
  0 V.K-1, `negative_electrode_reaction_driven_lam_factor` 0 m3.mol-1): these
  are modelling assumptions, not SiOx measurements, and are labelled ASSUMED.
- **Topology transfers** (`number_of_cells…` 1, `number_of_electrodes…` 1):
  single-cell build facts.
- **`neg_electrode_ocp` and `neg_exchange_current_density` stay `USE`** — not
  on material-equivalence grounds, but because the installed Prada2013 target
  set **itself** adopts exactly these Chen2020 LG M50 graphite functions for
  those two keys (verified by introspection of PyBaMM 26.8.0.0, 2026-12-13:
  `Negative electrode OCP = graphite_LGM50_ocp_Chen2020`, `Negative electrode
  exchange-current density = graphite_LGM50_electrolyte_exchange_current_
  density_Chen2020`). USE is the target's own documented parameterisation.
- **Contradiction evidence** for the two FIX→REVIEW demotions: the same
  introspection shows Prada2013 carries its own `Negative electrode Bruggeman
  coefficient (electrode) = 1.5` (vs the candidate's 0) and `Negative particle
  diffusivity = 3e-15 m2.s-1` (vs the candidate's 3.3e-14). Fixing the
  candidate's values over the target's own would silently change physics.

### Enforcement (rubric v6, 2026-12-13)

The rule is deterministic and auditable, not a silent edit: `rubric.py::
stated_transfer_matches` returns "no stated match" when a
`BUILD_MATERIAL_VARIANT_PARAMETERS` candidate states the SiOx variant and the
target does not, and `_final_decision` escalates USE/FIX → `REVIEW` (the same
mechanism as `current_function` in rubric v4). Version bumped
`rubric-v5` → `rubric-v6` (default in the CLI and config); v5 remains
reproducible via `--rubric-version rubric-v5`. Regression tests:
`tests/unit/test_siox_variant_transfer.py` (7 tests). Evidence artifacts are
the assembled dossiers themselves, regenerated with
`--p2-results results/p2` as above.