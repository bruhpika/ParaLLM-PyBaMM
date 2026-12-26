# TEC LG M50 forward-simulation feasibility — `tec_feasibility`

> **STATUS: forward-simulation feasibility ONLY — zero parameter fitting, zero parameter writes, no calibration and no validation claimed.**

## Scope and protocol

- **Dataset:** `tec_lgm50_2021` (role `acquired_for_feasibility_only`; 16 files sha256-verified against the archived manifest).
- **Primary discharge:** cycle 1 (complete in all 16 files). Cycle 1 is used for all files: it is complete in all 16 archived files; cycle 2 is complete in 15/16 files (Cell796 ends during the post-discharge rest). Repeated logger timestamps inside a discharge segment are collapsed to the last row at that timestamp (recorded per cell); no values are edited.
- **Initial state / alignment:** unmodified parameter-set default initial state; simulated at 26.8.0.0 with 60 points per 1D domain and rtol=1e-06, atol=1e-06; time aligned at discharge onset.
- **Models compared:** `chen2020_isothermal` (Chen2020, isothermal), `oregan2022_isothermal` (ORegan2022, isothermal), `oregan2022_lumped_thermal` (ORegan2022, lumped).
- **Split declaration:** executed = false; the proposed future split is recorded but not used.

## Measured dataset summary (cycle 1 discharges)

| Rate | cells | measured capacity mean [A.h] (min–max) | measured LogTempMid max [°C] | scope |
|---|---:|---:|---:|---|
| C/10 | 4 | 4.945 (4.929–4.961) | 25.3 (n=1 cell) | `near_isothermal` |
| C/2 | 4 | 4.818 (4.781–4.842) | 29.2 (n=1 cell) | `near_isothermal` |
| 1C | 4 | 4.829 (4.783–4.850) | 33.6 (n=1 cell) | `self_heating_caveat` |
| 2C | 4 | 4.852 (4.825–4.866) | 57.6 (n=1 cell) | `self_heating_caveat` |

Temperature diagnostics below use only the `LogTempMid` channel (4 of 16 files, one cell per rate). Single-channel `LogTemp001`/`LogTemp002` recordings are kept in `report.json` with their own maxima and are not substituted or mixed.

## Voltage comparison (mean ± std across cells; common time window)

| Rate | Model | RMSE [mV] | max abs [mV] | mean bias [mV] | coverage | Capacity sim vs exp [A.h] | Cap. error [A.h] |
|---|---|---:|---:|---:|---:|---:|---:|
| C/10 | Chen2020 DFN isothermal | 101.87 ± 5.69 | 412.96 | 73.85 | 1.000 | 5.080 vs 4.945 | 0.136 |
| C/10 | ORegan2022 DFN isothermal | 49.01 ± 3.76 | 334.74 | -18.24 | 0.981 | 4.855 vs 4.945 | -0.090 |
| C/10 | ORegan2022 DFN lumped thermal | 48.59 ± 3.15 | 334.05 | -18.06 | 0.982 | 4.856 vs 4.945 | -0.088 |
| C/2 | Chen2020 DFN isothermal | 145.24 ± 10.54 | 442.98 | 100.33 | 1.000 | 5.015 vs 4.818 | 0.197 |
| C/2 | ORegan2022 DFN isothermal | 57.85 ± 8.57 | 291.39 | -19.15 | 0.976 | 4.705 vs 4.818 | -0.113 |
| C/2 | ORegan2022 DFN lumped thermal | 49.12 ± 11.17 | 257.47 | -9.54 | 0.981 | 4.725 vs 4.818 | -0.093 |
| 1C | Chen2020 DFN isothermal | 64.86 ± 7.26 | 254.85 | 53.14 | 1.000 | 4.938 vs 4.829 | 0.109 |
| 1C | ORegan2022 DFN isothermal | 76.88 ± 4.28 | 427.98 | -24.09 | 0.944 | 4.560 vs 4.829 | -0.269 |
| 1C | ORegan2022 DFN lumped thermal | 51.49 ± 3.61 | 343.63 | 17.10 | 0.961 | 4.642 vs 4.829 | -0.187 |
| 2C | Chen2020 DFN isothermal | 47.97 ± 3.92 | 178.77 | -9.25 | 0.975 | 4.731 vs 4.852 | -0.121 |
| 2C | ORegan2022 DFN isothermal | 160.49 ± 3.39 | 548.62 | -94.31 | 0.808 | 3.923 vs 4.852 | -0.929 |
| 2C | ORegan2022 DFN lumped thermal | 78.56 ± 1.75 | 373.94 | 58.12 | 0.906 | 4.395 vs 4.852 | -0.457 |

## Temperature diagnostic (not fitted; not a thermal validation)

| Rate | Model | sim max T [°C] | exp max T mean [°C] | T RMSE [K] (mean) | channel(s) |
|---|---|---:|---:|---:|---|
| C/10 | Chen2020 DFN isothermal | 25.00 | 25.30 | 0.65 | LogTempMid |
| C/10 | ORegan2022 DFN isothermal | 25.00 | 25.30 | 0.68 | LogTempMid |
| C/10 | ORegan2022 DFN lumped thermal | 26.22 | 25.30 | 0.92 | LogTempMid |
| C/2 | Chen2020 DFN isothermal | 25.00 | 29.20 | 1.93 | LogTempMid |
| C/2 | ORegan2022 DFN isothermal | 25.00 | 29.20 | 1.50 | LogTempMid |
| C/2 | ORegan2022 DFN lumped thermal | 31.44 | 29.20 | 1.82 | LogTempMid |
| 1C | Chen2020 DFN isothermal | 25.00 | 33.60 | 4.85 | LogTempMid |
| 1C | ORegan2022 DFN isothermal | 25.00 | 33.60 | 4.61 | LogTempMid |
| 1C | ORegan2022 DFN lumped thermal | 39.19 | 33.60 | 2.90 | LogTempMid |
| 2C | Chen2020 DFN isothermal | 25.00 | 57.60 | 21.62 | LogTempMid |
| 2C | ORegan2022 DFN isothermal | 25.00 | 57.60 | 19.31 | LogTempMid |
| 2C | ORegan2022 DFN lumped thermal | 53.12 | 57.60 | 4.39 | LogTempMid |

## Notes and caveats

- Forward-simulation feasibility only: zero parameter fitting, zero parameter writes, no calibration and no validation claim. Disagreement or agreement with measured curves is diagnostic, not identifiability proof (rule 7) and not experimental validation (rule 9).
- Temperature comparison is diagnostic only and uses the LogTempMid channel only (present in 4/16 files, one cell per rate). Files with only LogTemp001/LogTemp002 record single channels with unidentified sensor locations; their per-channel maxima are retained in report.json and are not mixed into the cell-mid diagnostic. The lumped thermal model is not a spatial thermal validation and no thermal parameter is fitted.
- High-rate cells self-heat substantially; the isothermal simulations cannot represent that and are diagnostic comparisons only.
- The near-isothermal scope (`C/10`, `C/2`) follows the D4 dataset audit; even there the cells are not strictly isothermal.
- Parameter-set identity/lot equivalence with the Chen2020 cells is not established and is not assumed.

## Figures

- `tec_voltage.svg` — voltage vs discharge capacity by rate.
- `tec_capacity.svg` — capacity and capacity error.
