# EIS-kinetics identifiability comparison (SYNTHETIC)

**Label:** SYNTHETIC — model-generated data with declared noise and seed; not experimental validation (scientific rules 7 and 8)

Question: can the EIS observable separate the positive/negative j0 scale pair better than a single short 3C discharge? Prior-free synthetic design; declared truth pos x1.20 / neg x0.85.

| arm | pos j0 err | neg j0 err | max \|corr\| | cond | spread (pos/neg) |
|---|---:|---:|---:|---:|---|
| trace_3c | 13.08 % | 10.80 % | 0.996 | 22.6 | 1.0003 / 1.0003 |
| eis | 0.90 % | 0.01 % | 0.796 | 24.7 | 1.0000 / 1.0000 |
| eis_plus_trace | 0.27 % | 0.05 % | 0.598 | 10.8 | 1.0000 / 1.0000 |

Reference (staged extension Stage D, under staged priors): max |corr| **0.998**; the Stage-D errors are not directly comparable (priors + full-truth data), the collinearity is the same structural problem.

## Verdicts

- EIS reduces the j0 pair correlation vs the 3C trace alone: **True** (|corr| 0.996 -> 0.796).
- Combining EIS with the 3C trace reduces it further: **True** (|corr| 0.598).
- Every arm recovers both scales within 13.1 % in this noise realization (prior-free; the Stage-D 28 %/25 % errors were prior bias moving along the collinear direction).

## Interpretation and limits

- The correlation and condition numbers are **design properties** of the data design, not noise realizations; the recovery errors are single-realization and would vary with the seed.
- EIS is a small-signal observable at one operating point (initial_soc=0.5); other SOC points may separate differently.
- The impedance noise model is a simple Gaussian on Z (no Kramers-Kronig or instrument model); the voltage noise is the same 2 mV convention as the staged studies.
- Prior-free synthetic method comparison for the j0 scale pair. The correlation/condition metrics are design properties, not noise realizations; recovery errors are single-realization. NOT experimental validation (rule 8) and NOT a general identifiability proof (rule 7). No registry value or dossier decision is written (rule 10).
