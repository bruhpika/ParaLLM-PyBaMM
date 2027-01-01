# Converged 1D cost profiles (synthetic)

**Label:** SYNTHETIC — converged 1D re-optimised cost profiles (rule 7/8; not identifiability/validation proof)

Threshold Δχ² = 3.841 (95%, 1 dof; not relaxed). n_grid=7; max_nfev=40 (Stage C: n_grid=11, max_nfev=100). Config `configs/p2/profile_weak_params_converged.yaml` (sha256 `60777dd5…`); extension `configs/p2/staged_fit_extension_converged.yaml` (sha256 `eb7a01e8…`).

| param | stage | class | 95% interval (grid) | max Δchi2 | success / grid | converged / grid | runtime_s |
|---|---|---|---:|---:|---:|---:|---:|
| Cation transference number | stage_e_electrolyte_transport | bounded | [1.0000, 1.2500] | 38.968 | 7/7 | 7/7 | 1351.0 |
| Separator Bruggeman coefficient (electrolyte) | stage_f_microstructure | one_sided | [0.5000, 1.7500] | 12.216 | 7/7 | 7/7 | 1578.5 |
| Negative particle diffusivity [m2.s-1] | stage_c_particle_transport_negative_control | one_sided | [1.0900, 10.0000] | 389.340 | 11/11 | 11/11 | 1124.9 |
| Positive particle diffusivity [m2.s-1] | stage_c_particle_transport_positive | bounded | [1.0900, 2.0800] | 754.098 | 11/11 | 11/11 | 1237.8 |

## Notes

- Δchi2 threshold 3.841 (95%, 1 dof); local re-optimised profiles; multimodality not excluded.
- Stage-C companion diffusivity is genuinely re-optimised at every grid point.
- Converged stage-specific numerics from the P1c gate (mesh_60 non-Stage-D; Stage-D if used).
- Synthetic method diagnostic only (rules 7/8). No registry/dossier/gate writes.
- Total runtime: 5301.0 s.
