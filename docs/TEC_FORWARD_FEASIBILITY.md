# TEC LG M50 forward-simulation feasibility pilot (v0.3, simulation-only)

> **STATUS: forward-simulation feasibility ONLY.** Zero parameter fitting, zero
> parameter writes, no calibration and **no validation claim**. Agreement or
> disagreement with measured curves is a diagnostic, not parameter
> identifiability proof (AGENTS.md rule 7) and not experimental validation
> (rules 8–9).

## Purpose

This pilot executes the pre-declared feasibility comparison recommended in
`docs/D4_DATASET_CANDIDATE_TEC.md` and `docs/V0.3_UNSTALL_PLAN.md` (Phase 4)
before any fitting or validation is authorised. It compares unmodified
installed PyBaMM parameter sets against the archived Warwick TEC LG M50 25 °C
constant-current discharges:

- `Chen2020` DFN, isothermal (the project's operative demonstrator set);
- `ORegan2022` DFN, isothermal (same cell family, temperature-dependent
  transport/kinetics);
- `ORegan2022` DFN, lumped thermal (`options={"thermal": "lumped"}`), with the
  parameter set's own thermal properties and ambient/initial temperature.

Dataset status remains `acquired_for_feasibility_only` (decision D-2,
2026-12-13). Raw CSVs are read-only and sha256-verified against
`data/registry/dataset_tec_lgm50_2021.json` before any run.

## Pre-declared protocol

`configs/v03/tec_feasibility.yaml` was declared before running:

- **Cycle selection:** cycle 1 for all 16 files (complete in all 16; cycle 2 is
  complete in 15/16 because `Cell796_2C_25degC.csv` ends during the post-
  discharge rest). Only `Status == DCH` rows are used.
- **Timestamps:** repeated logger timestamps inside a discharge segment
  (1–22 per file) collapse to the last row at that timestamp; no values are
  edited. The count is recorded per cell in `report.json`.
- **Alignment:** discharge onset (`Step Time == 0`); simulated arrays are
  linearly interpolated onto the measured time grid over the common window
  (coverage is reported because `ORegan2022` discharges can end before the
  measured 2.5 V cutoff).
- **Initial state:** each parameter set's unmodified default initial state;
  no SOC or parameter tuning.
- **Numerics:** 60 points in every 1D domain (`x_n`, `x_s`, `x_p`, `r_n`,
  `r_p`), `IDAKLUSolver(rtol=1e-6, atol=1e-6)`, 10 s output interval. The mesh
  choice follows the convergence study in `docs/SENSITIVITY_STUDY.md` §8
  (`mesh_60` was the first level passing all declared trace thresholds).
- **Thermal scope:** C/10 and C/2 are labelled `near_isothermal` per the D4
  audit; 1C and 2C are labelled `self_heating_caveat` and isothermal
  comparisons there are diagnostic only.
- **Temperature diagnostics:** only the `LogTempMid` channel is compared with
  the model's `X-averaged cell temperature [K]` (4/16 files, one cell per
  rate). Files with only single `LogTemp001`/`LogTemp002` channels have
  unidentified sensor locations; their per-channel maxima are retained
  separately in `report.json` and are not mixed into the cell-mid comparison.
  For example, `Cell791_1C_25degC.csv` records a `LogTemp001` excursion to
  57.4 °C that falls to 27.5 °C while still discharging (`Cell790`/`Cell792`
  reach 37.0–37.3 °C); its location/artefact status is unresolved.
- **Split declaration (not executed):** cells 781/782, 785/786, 789/790,
  793/794 are recorded as proposed future calibration candidates and
  783/784, 787/788, 791/792, 795/796 as proposed future validation candidates.
  No fitting or validation is performed or authorised by this pilot.

## Results (cycle 1, 4 cells per rate; RMSE ± std across cells)

| Rate | Model | Voltage RMSE [mV] | max abs [mV] | mean bias [mV] | Capacity sim − exp [A.h] | Sim max T [°C] |
|---|---|---:|---:|---:|---:|---:|
| C/10 | Chen2020 isothermal | 101.87 ± 5.69 | 412.96 | +73.85 | +0.136 | 25.00 |
| C/10 | ORegan2022 isothermal | 49.01 ± 3.76 | 334.74 | −18.24 | −0.090 | 25.00 |
| C/10 | ORegan2022 lumped thermal | 48.59 ± 3.15 | 334.05 | −18.06 | −0.088 | 26.22 |
| C/2 | Chen2020 isothermal | 145.24 ± 10.54 | 442.98 | +100.33 | +0.197 | 25.00 |
| C/2 | ORegan2022 isothermal | 57.85 ± 8.57 | 291.39 | −19.15 | −0.113 | 25.00 |
| C/2 | ORegan2022 lumped thermal | 49.12 ± 11.17 | 257.47 | −9.54 | −0.093 | 31.44 |
| 1C | Chen2020 isothermal | 64.86 ± 7.26 | 254.85 | +53.14 | +0.109 | 25.00 |
| 1C | ORegan2022 isothermal | 76.88 ± 4.28 | 427.98 | −24.09 | −0.269 | 25.00 |
| 1C | ORegan2022 lumped thermal | 51.49 ± 3.61 | 343.63 | +17.10 | −0.187 | 39.19 |
| 2C | Chen2020 isothermal | 47.97 ± 3.92 | 178.77 | −9.25 | −0.121 | 25.00 |
| 2C | ORegan2022 isothermal | 160.49 ± 3.39 | 548.62 | −94.31 | −0.929 | 25.00 |
| 2C | ORegan2022 lumped thermal | 78.56 ± 1.75 | 373.94 | +58.12 | −0.457 | 53.12 |

Measured cycle-1 capacities (mean across 4 cells): C/10 4.945 A·h, C/2
4.818 A·h, 1C 4.829 A·h, 2C 4.852 A·h. Measured `LogTempMid` maxima: 25.3,
29.2, 33.6 and 57.6 °C respectively. Full per-cell metrics, coverage fractions,
temperatures and CSV metadata are in `results/v03/tec_feasibility/report.json`.

## Descriptive observations (not calibration conclusions)

1. **Near-isothermal rates (C/10, C/2):** unmodified `ORegan2022` has roughly
   half the voltage RMSE of `Chen2020` (49 vs 102 mV at C/10; 49–58 vs 145 mV
   at C/2) and a slightly smaller capacity bias (≈ −0.09 to −0.11 Ah vs
   +0.14 to +0.20 Ah). This is a forward-set comparison, not a result of
   fitting either parameter set.
2. **High-rate thermal effect:** isothermal `ORegan2022` degrades sharply at
   2C (RMSE 160 mV, capacity −0.93 Ah, coverage 0.81), while the lumped
   thermal variant reduces the 2C error to 79 mV / −0.46 Ah and yields
   53.1 °C simulated versus 57.6 °C measured `LogTempMid`. Adding thermal
   physics improves the high-rate diagnostic; it still does not match the
   data exactly and is not a thermal-model validation.
3. **Temperature diagnostic:** the lumped model qualitatively tracks the
   measured self-heating (e.g. 2C: 53.1 °C sim vs 57.6 °C cell-mid;
   1C: 39.2 vs 33.6 °C), but a single lumped node cannot be expected to match
   spatially distributed thermocouple measurements.
4. **Capacity/provenance caveat:** the measured capacity (~4.85 A·h cycle 1) is
   below the 5.0 A·h nominal label; both parameter sets are from the same
   research group/cell type, but lot/generation equivalence with the Chen2020
   cells is **not established** and must not be assumed.

## Artifacts and reproduction

- Protocol: `configs/v03/tec_feasibility.yaml`
- Script: `scripts/v03/run_tec_feasibility.py`
- PyBaMM touchpoint: `src/pybamm_closed_loop/pybamm_engine/forward_runs.py`
  (`run_galvanostatic_discharge`, exported from `pybamm_engine`); no direct
  PyBaMM call occurs in the script.
- Results: `results/v03/tec_feasibility/`
  - `report.json` — full metrics, dataset audit, protocol and environment;
  - `summary.md` — human-readable tables;
  - `manifest.json` — input/output sha256 hashes, versions, scope flags;
  - `tec_voltage.svg/.png`, `tec_capacity.svg/.png` — figures (explicitly
    labelled feasibility-only).
- Reproduce (deterministic given the pinned PyBaMM 26.8.0.0 and archived
  CSVs):

  ```bash
  .venv/bin/python scripts/v03/run_tec_feasibility.py \
      --config configs/v03/tec_feasibility.yaml --force
  ```

- Tests: `tests/unit/test_tec_feasibility.py` (CSV parsing, sha256
  verification, metrics, config guardrails, committed-artifact honesty) and
  `tests/integration/test_tec_feasibility_pybamm.py` (engine run and one-model
  script smoke test into `tmp_path`).

## Explicitly not claimed

- No parameter was fitted, calibrated, updated or written to the registry.
- No calibration/validation split was executed; the proposed split is only
  recorded for future owner consideration.
- No experimental validation is claimed. This is a forward feasibility
  comparison of unmodified installed parameter sets, and therefore does not
  lift the D4 validation blocker or unlock the `D_neg` GITT gate.
- No statement about parameter identifiability follows from these voltage
  errors (rule 7).
