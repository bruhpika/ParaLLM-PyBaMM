# Approval gate review — lgm50_chen2020_dfn

- **Rubric:** rubric-v6
- **Generated:** 2026-12-26T01:33:46.538557+00:00
- **Pending entries:** 82 (all unapproved)
- **Authority:** `gate.pending.json` is the approval input; editing this Markdown sheet has no effect.

## How to approve

1. Copy `gate.pending.json` to a new file (for example `gate.json`).
2. For each decision you accept, set `approved: true`, a real `approver`, an ISO-8601 `timestamp`, and a short `note` (review reason). Leave anything you do not accept untouched.
3. Re-run `parallm assemble` with `--gate <your gate.json>` and the same join/resolution inputs; check `pybamm_export.json` and `blocked.json`.

No parameter is exported until a human approves it (rule 10 / D6).

## USE — 9 pending

| Parameter | Value | Basis | Source | Binding (sha256) |
|---|---:|---|---|---|
| `initial_electrolyte_concentration` | 1000.0 mol.m-3 | unknown | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. | `9565800c0feac2e4…` |
| `neg_activation_energy` | 35000.0 J mol-1 | calculated | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table VI. Charge transfer resistance and exchange current densities of NMC and graphite-SiOx electrodes at different temperature. | `00231b4089957fae…` |
| `neg_initial_concentration` | 29866.0 mol.m-3 | calculated | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `d20fb0ffa3039195…` |
| `neg_max_concentration` | 33133.0 mol.m-3 | calibrated | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `47f46aba57c47f0c…` |
| `neg_reaction_rate` | 6.48e-7 A m-2 (m3 mol-1)1.5 | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. | `e3fef984b7555608…` |
| `nominal_cell_capacity` | 5.0 A.h | unknown | 10.1149/1945-7111/ab9050 — section "Electrochemical properties and parameterization"; Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `decc6e298516b8d8…` |
| `pos_activation_energy` | 17800.0 J mol-1 | calculated | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table VI. Charge transfer resistance and exchange current densities of NMC and graphite-SiOx electrodes at different temperature. | `feb68f270bf5ecd9…` |
| `pos_initial_concentration` | 17038.0 mol.m-3 | calculated | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `ddd12d85db98041d…` |
| `pos_reaction_rate` | 3.42e-6 A m-2 (m3 mol-1)1.5 | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. | `31f20f8159593b36…` |

## FIX — 73 pending

| Parameter | Value | Basis | Source | Binding (sha256) |
|---|---:|---|---|---|
| `ambient_temperature` | 298.15 K | assumed | 10.1149/1945-7111/ab9050 — section "Electrochemical properties and parameterization" | `fe4101ec7250d111…` |
| `bulk_solvent_concentration` | 2636.0 mol.m-3 | unknown | pybamm-26.8.0.0:chen2020-defaults | `0f89c53fd7a8d122…` |
| `cell_cooling_surface_area` | 0.00531 m2 | unknown | pybamm-26.8.0.0:chen2020-defaults | `2153d7fd84269f0f…` |
| `cell_electrode_height` | 0.065 m | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `85fb95b8a97bebd8…` |
| `cell_electrode_width` | 1.58 m | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `2f84b9a03f5afa68…` |
| `cell_thermal_expansion_coefficient` | 1.1e-06 m.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `586c51a5280c396f…` |
| `cell_volume` | 2.42e-05 m3 | unknown | pybamm-26.8.0.0:chen2020-defaults | `4d8642596c134d35…` |
| `contact_resistance` | 0 Ohm | assumed | pybamm-26.8.0.0:chen2020-defaults | `68c6fdb4d43ca89c…` |
| `current_function` | 5.0 A | calculated | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text) | `88054d810ca184e3…` |
| `ec_diffusivity` | 2e-18 m2.s-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `bb2c7d41596446f2…` |
| `ec_initial_concentration_in_electrolyte` | 4541.0 mol.m-3 | unknown | pybamm-26.8.0.0:chen2020-defaults | `f94bbbc08413932d…` |
| `initial_sei_thickness` | 5e-09 m | unknown | pybamm-26.8.0.0:chen2020-defaults | `2da1542a78c41423…` |
| `initial_temperature` | 298.15 K | assumed | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text) | `308f60a2f7f80bc8…` |
| `lithium_interstitial_reference_concentration` | 15.0 mol.m-3 | unknown | pybamm-26.8.0.0:chen2020-defaults | `d66498565a9c4a56…` |
| `lower_voltage_cutoff` | 2.5 V | unknown | 10.1149/1945-7111/ab9050 — section "Electrochemical properties and parameterization" | `511b14c23d63c810…` |
| `neg_bruggeman_electrode` | 0 dimensionless | assumed | pybamm-26.8.0.0:chen2020-defaults | `3d678927184c5f65…` |
| `neg_charge_transfer_coefficient` | 0.5 dimensionless | assumed | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text) | `01896e33bd58f508…` |
| `neg_current_collector_thickness` | 1.2e-05 m | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. | `731ba9e08c399e93…` |
| `neg_electrode_active_material_volume_fraction` | 0.75 dimensionless | calculated | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `84a41d2b0b4df6e5…` |
| `neg_electrode_conductivity` | 215.0 S.m-1 | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `20584e6189d08532…` |
| `neg_electrode_porosity` | 0.25 dimensionless | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `c3dd5431b0482904…` |
| `neg_electrode_thickness` | 8.52e-05 m | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `3029ec8524bc6cfe…` |
| `neg_entropic_change` | 0.0 V.K-1 | assumed | pybamm-26.8.0.0:chen2020-defaults | `b6c9a4e9d2a60e66…` |
| `neg_particle_diffusivity` | 3.3e-14 m2.s-1 | calibrated | 10.1149/1945-7111/ab9050 — Table V (label retained in retrieved text); Table V. Diffusion coefficients calculated for positive electrode and negative electrode. | `9f423650c3cba472…` |
| `neg_particle_radius` | 5.86e-06 m | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `2ea2e8f85c8ac388…` |
| `negative_current_collector_conductivity` | 58411000.0 S.m-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `8dee041e8bc03072…` |
| `negative_current_collector_density` | 8960.0 kg.m-3 | unknown | pybamm-26.8.0.0:chen2020-defaults | `952b6d636e145d46…` |
| `negative_current_collector_specific_heat_capacity` | 385.0 J.kg-1.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `1674413ddc193269…` |
| `negative_current_collector_thermal_conductivity` | 401.0 W.m-1.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `d4db907862cf0244…` |
| `negative_electrode_density` | 1657.0 kg.m-3 | unknown | pybamm-26.8.0.0:chen2020-defaults | `22ad91ab6037b7dd…` |
| `negative_electrode_double_layer_capacity` | 0.2 F.m-2 | unknown | pybamm-26.8.0.0:chen2020-defaults | `4900faeb1facc5cb…` |
| `negative_electrode_reaction_driven_lam_factor` | 0.0 m3.mol-1 | assumed | pybamm-26.8.0.0:chen2020-defaults | `91219215bad46fe8…` |
| `negative_electrode_specific_heat_capacity` | 700.0 J.kg-1.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `ec0750103f1d7f73…` |
| `negative_electrode_thermal_conductivity` | 1.7 W.m-1.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `9fde51f67879a9a3…` |
| `number_of_cells_connected_in_series_to_make_a_battery` | 1.0 dimensionless | assumed | pybamm-26.8.0.0:chen2020-defaults | `e362736b459e41bb…` |
| `number_of_electrodes_connected_in_parallel_to_make_a_cell` | 1.0 dimensionless | assumed | pybamm-26.8.0.0:chen2020-defaults | `0323e3f664a927d5…` |
| `ocv_at_0pct_soc` | 2.5 V | unknown | 10.1149/1945-7111/ab9050 — section "Electrochemical properties and parameterization" | `bbad7d5b500f7489…` |
| `ocv_at_100pct_soc` | 4.2 V | unknown | 10.1149/1945-7111/ab9050 — section "Electrochemical properties and parameterization" | `ccb73ad8883ed3ee…` |
| `pos_bruggeman_electrode` | 0 dimensionless | assumed | pybamm-26.8.0.0:chen2020-defaults | `b9aebb798c60f87a…` |
| `pos_charge_transfer_coefficient` | 0.5 dimensionless | assumed | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text) | `7621dabdd98ad900…` |
| `pos_current_collector_thickness` | 1.6e-05 m | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. | `466b1563e48999dd…` |
| `pos_electrode_active_material_volume_fraction` | 0.665 dimensionless | calculated | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `2bd77f6a8baea34b…` |
| `pos_electrode_porosity` | 0.335 dimensionless | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `d8114842c31de775…` |
| `pos_electrode_thickness` | 7.56e-05 m | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `c23fe6f5eecb7004…` |
| `pos_entropic_change` | 0.0 V.K-1 | assumed | pybamm-26.8.0.0:chen2020-defaults | `f711d16971f3ab82…` |
| `pos_particle_radius` | 5.22e-06 m | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `a49e94cc175321d2…` |
| `positive_current_collector_conductivity` | 36914000.0 S.m-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `c0c3289023616060…` |
| `positive_current_collector_density` | 2700.0 kg.m-3 | unknown | pybamm-26.8.0.0:chen2020-defaults | `2183aeca6702ce9d…` |
| `positive_current_collector_specific_heat_capacity` | 897.0 J.kg-1.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `62bfb7c2d81c390b…` |
| `positive_current_collector_thermal_conductivity` | 237.0 W.m-1.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `f45673f2c71c5940…` |
| `positive_electrode_density` | 3262.0 kg.m-3 | unknown | pybamm-26.8.0.0:chen2020-defaults | `6ca5755a06f32aca…` |
| `positive_electrode_double_layer_capacity` | 0.2 F.m-2 | unknown | pybamm-26.8.0.0:chen2020-defaults | `30f8359731ae598d…` |
| `positive_electrode_reaction_driven_lam_factor` | 0.0 m3.mol-1 | assumed | pybamm-26.8.0.0:chen2020-defaults | `45b2273e67892df5…` |
| `positive_electrode_specific_heat_capacity` | 700.0 J.kg-1.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `96c43f9048091bd6…` |
| `positive_electrode_thermal_conductivity` | 2.1 W.m-1.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `0d55150864e55f37…` |
| `ratio_of_lithium_moles_to_sei_moles` | 2.0 dimensionless | unknown | pybamm-26.8.0.0:chen2020-defaults | `952307299a818f31…` |
| `reference_temperature` | 298.15 K | assumed | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. | `6efb3aee8ea752d0…` |
| `sei_electron_conductivity` | 8.95e-14 S.m-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `165402ee150eb770…` |
| `sei_growth_activation_energy` | 0.0 J.mol-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `e70a53c32c9439ec…` |
| `sei_kinetic_rate_constant` | 1e-12 m.s-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `3c82a321abe76642…` |
| `sei_lithium_interstitial_diffusivity` | 1e-20 m2.s-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `bf7c396beefc7082…` |
| `sei_open_circuit_potential` | 0.4 V | unknown | pybamm-26.8.0.0:chen2020-defaults | `851753d201a98ffb…` |
| `sei_partial_molar_volume` | 9.585e-05 m3.mol-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `6db65aff083c3fcc…` |
| `sei_reaction_exchange_current_density` | 1.5e-07 A.m-2 | unknown | pybamm-26.8.0.0:chen2020-defaults | `bbecf99093a1afd5…` |
| `sei_resistivity` | 200000.0 Ohm.m | unknown | pybamm-26.8.0.0:chen2020-defaults | `ccc19bc3b60ea41f…` |
| `sei_solvent_diffusivity` | 2.5e-22 m2.s-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `b6c219e754b61af6…` |
| `separator_density` | 397.0 kg.m-3 | unknown | pybamm-26.8.0.0:chen2020-defaults | `7314624c7472f65a…` |
| `separator_porosity` | 0.47 dimensionless | unknown | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `9fee668df65c4d4d…` |
| `separator_specific_heat_capacity` | 700.0 J.kg-1.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `5a6c9221b7fd75ee…` |
| `separator_thermal_conductivity` | 0.16 W.m-1.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `9f9eeceea0813b06…` |
| `separator_thickness` | 1.2e-05 m | measured | 10.1149/1945-7111/ab9050 — Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. | `c90ae3ca9f23a8c7…` |
| `total_heat_transfer_coefficient` | 10.0 W.m-2.K-1 | unknown | pybamm-26.8.0.0:chen2020-defaults | `1f2b5d5d4f7d9db8…` |
| `upper_voltage_cutoff` | 4.2 V | unknown | 10.1149/1945-7111/ab9050 — section "Electrochemical properties and parameterization" | `1101f7bbfdd1f9f2…` |

## Not in the gate — 14 parameter(s)

These decisions are **not exportable** until resolved/calibrated and re-assembled (they cannot be approved in `gate.json`):

| Parameter | Decision | Value | Next step |
|---|---|---:|---|
| `cation_transference_number` | CALIBRATE | 0.2594 dimensionless | free this parameter for estimation under the stated protocol (observability supports identification) |
| `electrolyte_conductivity` | CALIBRATE | electrolyte_conductivity_Nyman2008 | free this parameter for estimation under the stated protocol (observability supports identification) |
| `electrolyte_diffusivity` | CALIBRATE | electrolyte_diffusivity_Nyman2008 | free this parameter for estimation under the stated protocol (observability supports identification) |
| `neg_bruggeman_electrolyte` | CALIBRATE | 1.5 dimensionless | free this parameter for estimation under the stated protocol (observability supports identification) |
| `neg_electrode_ocp` | CALIBRATE | graphite_LGM50_ocp_Chen2020 | free this parameter for estimation under the stated protocol (observability supports identification) |
| `neg_exchange_current_density` | CALIBRATE | graphite_LGM50_electrolyte_exchange_current_density_Chen2020 | free this parameter for estimation under the stated protocol (observability supports identification) |
| `pos_bruggeman_electrolyte` | CALIBRATE | 1.5 dimensionless | free this parameter for estimation under the stated protocol (observability supports identification) |
| `pos_electrode_conductivity` | CALIBRATE | 0.18 S.m-1 | free this parameter for estimation under the stated protocol (observability supports identification) |
| `pos_electrode_ocp` | CALIBRATE | nmc_LGM50_ocp_Chen2020 | free this parameter for estimation under the stated protocol (observability supports identification) |
| `pos_exchange_current_density` | CALIBRATE | nmc_LGM50_electrolyte_exchange_current_density_Chen2020 | free this parameter for estimation under the stated protocol (observability supports identification) |
| `pos_max_concentration` | CALIBRATE | 63104.0 mol.m-3 | free this parameter for estimation under the stated protocol (observability supports identification) |
| `pos_particle_diffusivity` | CALIBRATE | 4e-15 m2.s-1 | free this parameter for estimation under the stated protocol (observability supports identification) |
| `sep_bruggeman_electrolyte` | CALIBRATE | 1.5 dimensionless | free this parameter for estimation under the stated protocol (observability supports identification) |
| `thermodynamic_factor` | CALIBRATE | 1.0 dimensionless | free this parameter for estimation under the stated protocol (observability supports identification) |
