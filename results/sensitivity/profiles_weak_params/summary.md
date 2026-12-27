# 1D cost profiles (synthetic)

**Label:** SYNTHETIC — 1D re-optimised cost profiles (rule 7/8; not identifiability/validation proof)

| param | stage | class | 95% interval (grid) | max Δchi2 | runtime_s |
|---|---|---|---:|---:|---:|
| Cation transference number | stage_e_electrolyte_transport | bounded | [0.8750, 1.2500] | 40.112 | 361.9 |
| Separator Bruggeman coefficient (electrolyte) | stage_f_microstructure | one_sided | [0.5000, 1.6250] | 11.670 | 355.3 |
| Negative particle diffusivity [m2.s-1] | stage_c_particle_transport_negative_control | unbounded_or_flat | none | 720.715 | 29.8 |
| Positive particle diffusivity [m2.s-1] | stage_c_particle_transport_positive | unbounded_or_flat | none | 249.354 | 31.8 |

## Notes

- Δchi2 threshold 3.84 (95%, 1 dof). Local re-optimised profiles; multimodality not excluded.
- Synthetic method diagnostic only (rules 7/8). No registry/dossier/gate writes.
