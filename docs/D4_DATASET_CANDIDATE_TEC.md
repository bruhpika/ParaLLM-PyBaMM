# D4 dataset candidate — Brosa Planella et al. (2021) LG M50 validation data

**Status: ACQUIRED FOR FEASIBILITY ONLY (decision D-2, 2026-12-13). NOT
selected as calibration or validation data.** The sixteen 25 °C CSVs are
archived locally (gitignored) by `scripts/fetch_tec_dataset.py` against the
pinned `v1.0` commit, with the verified manifest committed at
`data/registry/dataset_tec_lgm50_2021.json`. Selection rationale:
`docs/DECISION_RECORD_2026-12-13.md`. This document is the audit record; it
does not override the existing audits (`docs/EXPERIMENTAL_DATA_AUDIT.md`,
`docs/P5_DATA_ACQUISITION.md`, `docs/REAL_DATA_FITTING_FEASIBILITY.md`) and
does not satisfy the D4 gate on its own.

## Why this candidate was investigated

`docs/EXPERIMENTAL_DATA_REQUIREMENTS.md` requires LG M50 cells at 25 °C with
0.5C/1C/2C galvanostatic discharge, CC-CV charge, documented metadata and a
clear licence, independent of the calibration data. Existing candidates are
ineligible (PyProBE LG M50 sample: C/10 charge only, 32.3 °C, unresolved
licence; Chen2020 raw validation traces: unresolved, author-request path).
The Dos Reis et al. review ("Lithium-ion battery data and where to find it",
2021) points to an openly licensed dataset from the **same Warwick group** as
Chen2020:

- F. Brosa Planella, M. Sheikh, W. D. Widanage, "Systematic derivation and
  validation of a reduced thermal-electrochemical model for lithium-ion
  batteries using asymptotic methods", *Electrochimica Acta* **388** (2021)
  138524, DOI `10.1016/j.electacta.2021.138524`.
- Code + data: `github.com/brosaplanella/TEC-reduced-model`, tag `v1.0`,
  Zenodo record `10.5281/zenodo.4864437` (v1.0, Faraday Institution
  community). The article's data-availability statement cites
  `10.5281/zenodo.4085227`, which resolves to the same v1.0 record.

## Licence record (verified from the upstream sources, not assumed)

- Repository `LICENSE`: **BSD 3-Clause**, copyright (c) 2020 Ferran Brosa
  Planella. Redistribution with notice and disclaimer permitted; no
  endorsement clause.
- Zenodo v1.0 record: resource type "Software", rights "Other (Open)", no
  further description; linked to the GH `v1.0` release. The explicit
  repo-level BSD-3-Clause notice is the clearest permission statement found.
- Required attribution: cite the Electrochimica Acta article (given above)
  and retain the BSD-3-Clause notice in any redistribution. Owner must confirm
  that this is acceptable for the intended use before any data is imported.

## What is actually in the dataset (read-only audit, 2026-12-13)

Cloned the public repository to a scratch directory and parsed the 25 °C CSVs
with the upstream `process_experimental_data.py` conventions (`skiprows =
range(15) + [16]`, `Voltage [V]`, `Current [A]`, `Time [s]`). Raw files were
**not** copied into this repo. Full per-file sha256 values are recorded by the
scratch audit script; summary below (first 12 hex digits):

| C-rate | cells | Program label | measured I range (A) | voltage (V) | t_end (s) | cell-mid T range (°C) |
|---|---|---|---|---|---|---|
| C/10 | 781–784 | `189 - MSM_Rate_C10` | −0.50 … 1.67 | 2.499–4.200 | ~119k | 24.0–26.1 (cell 781) |
| C/2 | 785–788 | `166 - MSM_Rate_05C` | −2.50 … 1.67 | 2.499–4.200 | ~61.5k | 24.2–29.2 (cell 785) |
| 1C | 789–792 | `167 - MSM_Rate_1C` | −5.00 … 1.67 | 2.497–4.200 | ~54.7k | 24.5–33.9 (cell 789) |
| 2C | 793–796 | `168 - MSM_Rate_2C` | −10.00 … 1.67 | 2.497–4.200 | ~51.4k | 24.2–57.7 (cell 793) |

Per-file header metadata includes `Battery Name = LG M50`, `Measurement ID`
(6310–6325), circuit, program and start/end timestamps (Aug 2020). Four cells
per rate at 25 °C; the upstream loader uses 1.67 A as the CC-CV charge current
(≈ C/3). Sampling is sparse at low rate (~0.05 Hz, step-time intervals) and
dense at 1C/2C (45–48k rows). No `GITT`/`Pulse` program label was found — so
this dataset does **not** address the `D_neg` §2.7 GITT gate.

Example hashes (full sha256 in the scratch audit):
`Cell781_0p1C_25degC.csv` `8a55538774f4…`,
`Cell785_0p5C_25degC.csv` `9be11091243a…`,
`Cell789_1C_25degC.csv` `641c89e6a522…`,
`Cell793_2C_25degC.csv` `a08459e63be8…`.

## Compliance against `docs/EXPERIMENTAL_DATA_REQUIREMENTS.md`

| Requirement | Verdict | Evidence / caveat |
|---|---|---|
| LG M50, ~5 Ah, documented identity | **PASS (with caveat)** | `Battery Name = LG M50`; measurement IDs and dates recorded. Lot/generation not stated in the CSV; must be verified against the article before claiming parameter-set equivalence. |
| 25 °C ± 1 K controlled | **PARTIAL** | Chamber/ambient at 25 °C; cell-mid temperature reaches 33.9 °C (1C) and **57.7 °C (2C)**. Isothermal 25 °C fitting is defensible only for C/10 and C/2; 1C/2C require a thermal model (the source paper is exactly about that). |
| 0.5C/1C/2C discharge | **PASS** | Four cells at each of C/10, C/2, 1C, 2C; −2.5/−5/−10 A currents confirm rates at 5 Ah reference. |
| CC-CV charge documented | **PASS (partial)** | Program labels `MSM_Rate_*`; 1.67 A CC charge and 4.2 V CV plateau observed; CV termination current not yet extracted from the traces. |
| Voltage window 2.5–4.2 V | **PASS** | Min/max across all 25 °C files 2.497–4.200 V. |
| Time-synchronised V/I/T | **PASS** | Columns `Time [s]`, `Voltage [V]`, `Current [A]`, three cell/ambient temperature channels in several files. |
| GITT/pulse block (`D_neg` gate) | **FAIL** | No GITT/pulse program found. |
| Licence permitting research use | **PASS, owner confirmation needed** | BSD-3-Clause in repo; Zenodo "Other (Open)". Attribution obligations recorded above. |
| Independent of calibration data | **PASS if selected** | Different experiment and paper from the Chen2020 calibration fixture; no overlap with P2 synthetic recovery or the PyProBE LG M50 sample. |

## Scientific limitations that remain even if selected

1. **Parameter-set provenance is not established.** This is the same research
   group (Brosa Planella is a Chen2020 co-author) and the same cell, but the
   cells are not proven to be the same lot/generation as the Chen2020
   characterization. Cell-identity equivalence must be documented, not
   assumed (AGENTS.md rules 4–6).
2. **Thermal mismatch at high rates.** The project's P0 model is isothermal at
   298.15 K. Only the C/10 and C/2 segments are near-isothermal; 1C/2C would
   either need a thermal model (not in scope) or be explicitly excluded. That
   weakens the multi-rate requirement for calibration/validation separation.
3. **No GITT data** — does not unlock the `D_neg` conditional CALIBRATE gate.
4. **Split discipline.** Calibration and validation subsets must be disjoint
   (rule 9). A defensible split here would use different *cells* (e.g. 785/786
   for calibration, 787/788 for validation at C/2), pre-declared before any
   fitting.
5. **This is not a blind validation.** The data accompanies a model-validation
   paper; selecting it because it matches our model still requires an
   a-priori protocol and split, and the result would be a diagnostic on one
   cell family, not universal validation.

## Recommendation / next steps (decision taken 2026-12-13, D-2)

- **Done:** the 25 °C subset (all 16 files) was acquired for feasibility via
  `scripts/fetch_tec_dataset.py` — verify-then-archive against the pinned
  `v1.0` commit, raw CSVs gitignored, manifest committed. No parameter fitting
  has been performed and none is authorised by this acquisition.
- **Next scientific work (needs its own approval before fitting):** (1)
  pre-declare a cell-level calibration/validation split (e.g. C/2 cells 785/786
  vs 787/788), (2) pre-declare the isothermal C/10+C/2 scope (1C/2C excluded
  from isothermal fitting; 33.9 °C / 57.7 °C cell temperature), (3) run a
  *feasibility* simulation comparison before any calibration claim, (4) verify
  the article's cell lot/generation description against the Chen2020 set.
- Keep the Chen2020 author-request path open in parallel: it remains the only
  direct match to the demonstrator parameter set. The author request itself is
  an owner correspondence action.
- `docs/EXPERIMENTAL_DATA_AUDIT.md` / `P5_DATA_ACQUISITION.md` remain the
  authoritative record that no dataset satisfies the validation target; nothing
  in this acquisition changes that.

## Forward-feasibility pilot executed (2026-12-26)

The pre-declared simulation-only comparison was run and is recorded in
`docs/TEC_FORWARD_FEASIBILITY.md` and `results/v03/tec_feasibility/`:
unmodified `Chen2020` (isothermal) vs `ORegan2022` (isothermal and lumped
thermal) on all 16 cycle-1 discharges, with cycle selection, timestamp
handling, temperature-channel policy and a proposed (not executed) cell split
declared in `configs/v03/tec_feasibility.yaml`. This remains feasibility-only:
no parameter fitting, no parameter writes, no calibration/validation claim, and
it does not lift the D4 validation blocker or the `D_neg` GITT gate. Any future
fitting or validation still needs explicit owner approval of the scope and
split.

## Sources

- `https://github.com/brosaplanella/TEC-reduced-model` (v1.0, BSD-3-Clause)
- `https://doi.org/10.1016/j.electacta.2021.138524` (paper)
- `https://doi.org/10.5281/zenodo.4864437` (v1.0 deposit; resolves also from
  the article's `10.5281/zenodo.4085227` citation)
- Dos Reis et al., *Lithium-ion battery data and where to find it*, section
  2.3.1 (candidate discovery)
