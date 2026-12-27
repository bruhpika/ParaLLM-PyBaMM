# Stage-E protocol ablation (synthetic)

**Label:** SYNTHETIC — Stage E protocol ablation (rule 7/8; not identifiability/validation proof)

| design | max err % | mean err % | max|corr| | cond | runtime_s |
|---|---:|---:|---:|---:|---:|
| cc_baseline | 10.19 | 4.94 | 0.963 | 62.43 | 128.5 |
| pulse_rest | 2.89 | 2.30 | 0.957 | 41.41 | 102.1 |
| combined | 5.10 | 2.38 | 0.962 | 62.61 | 213.6 |

## Per-parameter error %

| param | cc_baseline | pulse_rest | combined |
|---|---:|---:|---:|
| Electrolyte diffusivity [m2.s-1] | 2.69 | 2.89 | 0.14 |
| Electrolyte conductivity [S.m-1] | 0.29 | 0.74 | 5.10 |
| Cation transference number | 10.19 | 2.80 | 2.53 |
| Thermodynamic factor | 6.59 | 2.75 | 1.76 |

## Notes

- Earlier stages (B-D) held at declared truth to isolate Stage E. Synthetic only (rules 7/8).
- No auto-apply to extension config; recommendation requires human review.
