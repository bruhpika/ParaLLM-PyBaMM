# PARALLM parameter assembly — lgm50_chen2020_dfn

Decisions: CALIBRATE=14, FIX=73, USE=9

## ambient_temperature

- **decision:** FIX
- **selected value:** 298.15 K
- **literature value (as printed):** 298.15 K
- **basis:** experimental condition (chamber set at 25 C)
- **quotation / page:** "For the latter, three different cells were cycled in a chamber set at 25 °C and the terminal voltage was recorded." — chen2020_jes_167_080534, section "Electrochemical properties and parameterization" (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.486 (chemistry=0.00, temperature=1.00, method=0.50, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** FIX: single applicable candidate 298.15 K (rubric score 0.486, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## bulk_solvent_concentration

- **decision:** FIX
- **selected value:** 2636.0 mol.m-3
- **literature value (as printed):** 2636.0 mol.m-3
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 2636.0 mol.m-3 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 2636.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## cation_transference_number

- **decision:** CALIBRATE
- **selected value:** 0.2594 dimensionless
- **literature value (as printed):** 0.2594 dimensionless
- **basis:** Nyman et al. 2008 fitted expression (their Eq. 25) evaluated at 1 mol dm-3; simplified to a constant
- **quotation / page:** "Therefore, we evaluate 25 at the initial electrolyte concentration of 1 mol dm−3, which yields t+= 0.2594." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=None, chemistry=None, format=None, T=298.15 K, SOC=None
- **applicability:** total 0.548 (chemistry=0.00, temperature=1.00, method=0.70, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.00, electrolyte=1.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** USE: single applicable candidate 0.2594 dimensionless (rubric score 0.548, method class fitted)
- **rationale:** decision upgraded USE -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## cell_cooling_surface_area

- **decision:** FIX
- **selected value:** 0.00531 m2
- **literature value (as printed):** 0.00531 m2
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 0.00531 m2 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 0.00531 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## cell_electrode_height

- **decision:** FIX
- **selected value:** 0.065 m
- **literature value (as printed):** 0.065 m
- **basis:** Vernier caliper at teardown
- **quotation / page:** "Electrode width m 6.5·10−2" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.446 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** USE: single applicable candidate 0.065 m (rubric score 0.446, method class measured)
- **rationale:** decision upgraded USE -> FIX by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## cell_electrode_width

- **decision:** FIX
- **selected value:** 1.58 m
- **literature value (as printed):** 1.58 m
- **basis:** Vernier caliper and foil-layer lengths at teardown (Table II: 79/79 cm per side for the positive electrode)
- **quotation / page:** "Electrode length m 1.58" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.446 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** USE: single applicable candidate 1.58 m (rubric score 0.446, method class measured)
- **rationale:** decision upgraded USE -> FIX by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## cell_thermal_expansion_coefficient

- **decision:** FIX
- **selected value:** 1.1e-06 m.K-1
- **literature value (as printed):** 1.1e-06 m.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 1.1e-06 m.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 1.1e-06 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## cell_volume

- **decision:** FIX
- **selected value:** 2.42e-05 m3
- **literature value (as printed):** 2.42e-05 m3
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 2.42e-05 m3 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 2.42e-05 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## contact_resistance

- **decision:** FIX
- **selected value:** 0 Ohm
- **literature value (as printed):** 0 Ohm
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.702 (chemistry=1.00, temperature=1.00, method=0.50, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** FIX: single applicable candidate 0 Ohm (rubric score 0.702, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## current_function

- **decision:** FIX
- **selected value:** 5.0 A
- **literature value (as printed):** 5.0 A
- **basis:** calculated: 1C current = rated capacity 5 Ah / 1 h
- **quotation / page:** "At 1C (5 A) we have that the applied current density is  A m−2." — chen2020_jes_167_080534, Table VII (label retained in retrieved text) (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.414 (chemistry=0.00, temperature=0.00, method=0.80, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** USE: single applicable candidate 5.0 A (rubric score 0.414, method class calculated)
- **rationale:** decision upgraded USE -> FIX by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## ec_diffusivity

- **decision:** FIX
- **selected value:** 2e-18 m2.s-1
- **literature value (as printed):** 2e-18 m2.s-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 2e-18 m2.s-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 2e-18 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## ec_initial_concentration_in_electrolyte

- **decision:** FIX
- **selected value:** 4541.0 mol.m-3
- **literature value (as printed):** 4541.0 mol.m-3
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.546 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 4541.0 mol.m-3 (rubric score 0.546, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 4541.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## electrolyte_conductivity

- **decision:** CALIBRATE
- **selected value:** electrolyte_conductivity_Nyman2008
- **literature value (as printed):** electrolyte_conductivity_Nyman2008
- **basis:** fitted expression from Nyman et al. 2008 (electrolyte R&D 281)
- **quotation / page:** "Electrolyte ionic conductivity () S m−1   See 24" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=None, chemistry=None, format=None, T=298.15 K, SOC=None
- **applicability:** total 0.548 (chemistry=0.00, temperature=1.00, method=0.70, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.00, electrolyte=1.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** USE: single applicable candidate electrolyte_conductivity_Nyman2008  (rubric score 0.548, method class fitted)
- **rationale:** decision upgraded USE -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## electrolyte_diffusivity

- **decision:** CALIBRATE
- **selected value:** electrolyte_diffusivity_Nyman2008
- **literature value (as printed):** electrolyte_diffusivity_Nyman2008
- **basis:** fitted expression from Nyman et al. 2008 (electrolyte R&D 281: 1 mol dm-3 LiPF6 in EC:EMC 3:7); the exact electrolyte of the commercial cell is unknown
- **quotation / page:** "Electrolyte Electrolyte ionic diffusivity () m2 s−1   See 23" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=None, chemistry=None, format=None, T=298.15 K, SOC=None
- **applicability:** total 0.548 (chemistry=0.00, temperature=1.00, method=0.70, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.00, electrolyte=1.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one protocol above threshold -> observable
- **rationale:** USE: single applicable candidate electrolyte_diffusivity_Nyman2008  (rubric score 0.548, method class fitted)
- **rationale:** decision upgraded USE -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## initial_electrolyte_concentration

- **decision:** USE
- **selected value:** 1000.0 mol.m-3
- **literature value (as printed):** 1000.0 mol.m-3
- **basis:** experimental electrolyte composition (R&D 281); the exact commercial electrolyte is unknown
- **quotation / page:** "This electrolyte contains 1 mol dm−3 LiPF6 in EC/EMC (3/7 V/V) with 1 wt% VC." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=None, chemistry=None, format=None, T=None K, SOC=None
- **applicability:** total 0.38 (chemistry=0.00, temperature=0.00, method=0.40, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.00, electrolyte=1.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** REVIEW: single applicable candidate 1000.0 mol.m-3 (rubric score 0.380, method class unknown)
- **rationale:** human resolution by bruhpika: Adopt Chen2020/LG M50 value for this exact target as baseline; conditions metadata gap in record, not a real target mismatch. Sensitive/fit-list parameter — to be refined by staged calibration (not by this resolution).
- **rationale:** human evidence: Chen2020 LG M50 target match; selected value 1000.0  is the registry's operative value.
- **recommendation:** human-resolved USE: adopt the resolved value
- **approval:** pending [rubric rubric-v6]

## initial_sei_thickness

- **decision:** FIX
- **selected value:** 5e-09 m
- **literature value (as printed):** 5e-09 m
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 5e-09 m (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 5e-09 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## initial_temperature

- **decision:** FIX
- **selected value:** 298.15 K
- **literature value (as printed):** 298.15 K
- **basis:** model assumption (isothermal)
- **quotation / page:** "This model is isothermal, therefore the temperature of the system  is a constant too which we set to 298." — chen2020_jes_167_080534, Table VII (label retained in retrieved text) (verified: None)
- **conditions:** cell=None, chemistry=None, format=None, T=None K, SOC=None
- **applicability:** total 0.206 (chemistry=0.00, temperature=0.00, method=0.50, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** FIX: single applicable candidate 298.15 K (rubric score 0.206, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## lithium_interstitial_reference_concentration

- **decision:** FIX
- **selected value:** 15.0 mol.m-3
- **literature value (as printed):** 15.0 mol.m-3
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 15.0 mol.m-3 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 15.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## lower_voltage_cutoff

- **decision:** FIX
- **selected value:** 2.5 V
- **literature value (as printed):** 2.5 V
- **basis:** manufacturer SOC reference (2.5 V at C/50 = 0% SOC) and validation protocol voltage window
- **quotation / page:** "The cells were cycled at C/3 CC-CV charge and various CC discharge rates (C/2, 1C and 1.5C) between 2.5 V and 4.2 V." — chen2020_jes_167_080534, section "Electrochemical properties and parameterization" (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.35 (chemistry=0.00, temperature=0.00, method=0.40, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 2.5 V (rubric score 0.350, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at LG M50/Chen2020 operating-window value; target-defining, not a fit parameter.
- **rationale:** human evidence: LG M50 operating window value 2.5 V (Chen2020).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## neg_activation_energy

- **decision:** USE
- **selected value:** 35000.0 J mol-1
- **literature value (as printed):** 35000.0 J mol-1
- **basis:** Arrhenius fit of EIS-derived exchange currents at 30-60 C (paper Fig. 16); paper states it is 'not utilized in the model supplied here'
- **quotation / page:** "not stated" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VI. Charge transfer resistance and exchange current densities of NMC and graphite-SiOx electrodes at different temperature. (verified: None)
- **conditions:** cell=None, chemistry=graphite, format=None, T=None K, SOC=None
- **applicability:** total 0.518 (chemistry=0.60, temperature=0.70, method=0.80, evidence=0.40, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.60, electrolyte=0.00)
- **identifiability:** not_assessed — requires the identifiability assessment (V2.3)
- **rationale:** USE: single applicable candidate 35000.0 J mol-1 (rubric score 0.518, method class calculated)
- **recommendation:** adopt the assembled value; whether this parameter may be re-fitted under a given protocol requires the identifiability assessment (V2.3)
- **approval:** pending [rubric rubric-v6]

## neg_bruggeman_electrode

- **decision:** FIX
- **selected value:** 0 dimensionless
- **literature value (as printed):** 0 dimensionless
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.682 (chemistry=1.00, temperature=1.00, method=0.50, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** FIX: single applicable candidate 0 dimensionless (rubric score 0.682, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## neg_bruggeman_electrolyte

- **decision:** CALIBRATE (conflict: same_source)
- **selected value:** 1.5 dimensionless
- **literature value (as printed):** 1.5 dimensionless
- **basis:** calculated from FIB-SEM tortuosity (Table II lists 2.92/2.90 for the two sides; Table VII averages to 2.91)
- **quotation / page:** "The Bruggeman coefficients are set to the theoretical value of 1.5 for packed spheres,59 given that the P2D model assumes this geometry for the electrodes." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.462 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.50, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** CONFLICT (same source): the source's operative value is adopted because what is being parameterised is that source's model; the alternative value is preserved as a conflict with its method.
- **rationale:** adopted 1.5 dimensionless (source=10.1149/1945-7111/ab9050, method class assumed, rubric score 0.386)
- **rationale:** decision upgraded FIX -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **alternative values / conflicts:**
  - 2.91 - — measured — chen2020_jes_167_080534
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## neg_charge_transfer_coefficient

- **decision:** FIX
- **selected value:** 0.5 dimensionless
- **literature value (as printed):** 0.5 dimensionless
- **basis:** model assumption (symmetric Butler-Volmer, alpha = 0.5)
- **quotation / page:** "The four conservation laws are coupled together by the intercalation reaction which is modelled using the Butler–Volmer equation and we assume the reaction to be symmetric." — chen2020_jes_167_080534, Table VII (label retained in retrieved text) (verified: None)
- **conditions:** cell=None, chemistry=None, format=None, T=None K, SOC=None
- **applicability:** total 0.206 (chemistry=0.00, temperature=0.00, method=0.50, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW (rubric rubric-v6): neg_charge_transfer_coefficient is cell/chemistry-specific and the selected candidate has no stated, matching condition for this target; a specific value cannot be transferred on unstated conditions - a human must decide.
- **rationale:** REVIEW: single applicable candidate 0.5 dimensionless (rubric score 0.206, method class assumed)
- **rationale:** human resolution by bruhpika: Fix at conventional assumed value 0.5; assumed, not exercised/identifiable here. Keep as assumed unless a sourced value is provided (rule 5).
- **rationale:** human evidence: Conventional assumed transfer coefficient 0.5; no sourced alternative in registry.
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## neg_current_collector_thickness

- **decision:** FIX
- **selected value:** 1.2e-05 m
- **literature value (as printed):** 1.2e-05 m
- **basis:** measured at teardown with an incremental length gauge (Heidenhain)
- **quotation / page:** "The current collector thickness was measured to be 16 μm and 12 μm for aluminum (positive electrode) and copper (negative electrode) respectively." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.446 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** USE: single applicable candidate 1.2e-05 m (rubric score 0.446, method class measured)
- **rationale:** decision upgraded USE -> FIX by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## neg_electrode_active_material_volume_fraction

- **decision:** FIX
- **selected value:** 0.75 dimensionless
- **literature value (as printed):** 0.75 dimensionless
- **basis:** derived from electrode mass/loading and theoretical crystal densities (paper assumes 100% active material; binder and conductive additive omitted)
- **quotation / page:** "Active material volume fraction () % 66.5 — 75" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.434 (chemistry=0.00, temperature=0.00, method=0.80, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 1C, 0.5C+1C+2C — parameter is pinned by the recorded synthetic recovery study (bootstrap std relative to the estimate); a successful fit alone does not prove identifiability; overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `bootstrap_observability`: bootstrap rel std within threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** USE: single applicable candidate 0.75 dimensionless (rubric score 0.434, method class calculated)
- **rationale:** decision upgraded USE -> FIX by the observability join: OBSERVABLE under 1C/0.5C+1C+2C (rule: bootstrap_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## neg_electrode_conductivity

- **decision:** FIX
- **selected value:** 215.0 S.m-1
- **literature value (as printed):** 215.0 S.m-1
- **basis:** four-point probe on delaminated electrode lamina (Ossila); conductivity = 1/resistivity; averages of the measured range used
- **quotation / page:** "Averages were taken, and the values 0.18 S m−1 and 215 S m−1 were used for the positive electrode and negative electrode during simulations." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.566 (chemistry=0.00, temperature=1.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** USE: single applicable candidate 215.0 S.m-1 (rubric score 0.566, method class measured)
- **rationale:** decision upgraded USE -> FIX by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## neg_electrode_ocp

- **decision:** CALIBRATE
- **selected value:** graphite_LGM50_ocp_Chen2020
- **literature value (as printed):** graphite_LGM50_ocp_Chen2020
- **basis:** GITT-OCV (half-cell and three-electrode; relaxation limit dE/dt < 0.1 mV/h); PyBaMM carries an interpolated fit of the measured curve
- **quotation / page:** "This model is isothermal, therefore the temperature of the system  is a constant too which we set to 298." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=None, chemistry=graphite, format=None, T=298.15 K, SOC=None
- **applicability:** total 0.61 (chemistry=0.60, temperature=1.00, method=1.00, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.60, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** USE: single applicable candidate graphite_LGM50_ocp_Chen2020  (rubric score 0.610, method class measured)
- **rationale:** decision upgraded USE -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## neg_electrode_porosity

- **decision:** FIX
- **selected value:** 0.25 dimensionless
- **literature value (as printed):** 0.25 dimensionless
- **basis:** average of two independent estimates: density-based (23%) and FIB-SEM 3D reconstruction (27%)
- **quotation / page:** "Given the different estimations of the electrolyte volume fraction obtained from each method, we take the average between them as our parameter values." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.446 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** USE: single applicable candidate 0.25 dimensionless (rubric score 0.446, method class measured)
- **rationale:** decision upgraded USE -> FIX by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## neg_electrode_thickness

- **decision:** FIX
- **selected value:** 8.52e-05 m
- **literature value (as printed):** 8.52e-05 m
- **basis:** measured with an incremental length gauge (Heidenhain) at different positions on the delaminated lamina
- **quotation / page:** "The single sided thicknesses of the positive and negative electrode laminae are 75.6 μm and 85.2 μm respectively." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.446 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** USE: single applicable candidate 8.52e-05 m (rubric score 0.446, method class measured)
- **rationale:** decision upgraded USE -> FIX by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## neg_entropic_change

- **decision:** FIX
- **selected value:** 0.0 V.K-1
- **literature value (as printed):** 0.0 V.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.682 (chemistry=1.00, temperature=1.00, method=0.50, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** FIX: single applicable candidate 0.0 V.K-1 (rubric score 0.682, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## neg_exchange_current_density

- **decision:** CALIBRATE
- **selected value:** graphite_LGM50_electrolyte_exchange_current_density_Chen2020
- **literature value (as printed):** graphite_LGM50_electrolyte_exchange_current_density_Chen2020
- **basis:** derived from EIS charge-transfer resistance at 50% SOC (potentiostatic EIS, 10 mV amplitude, 10 mHz-500 kHz, equivalent-circuit fit) converted to a symmetric reaction-rate constant; j0 at 50% SOC rises from 2.95e-2 (25 C) to 1.30e-1 mA cm-2 (60 C)
- **quotation / page:** "Using the room temperature values for the exchange current and the initial electrolyte concentration (1 mol dm−3) we find that the reaction rates are 3.42·10−6 A m−2 (m3 mol−1)1." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=LG M50, chemistry=graphite, format=None, T=298.15 K, SOC=50%
- **applicability:** total 0.826 (chemistry=1.00, temperature=1.00, method=1.00, evidence=0.60, soc=1.00, format=0.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one protocol above threshold -> observable
- **rationale:** USE: single applicable candidate graphite_LGM50_electrolyte_exchange_current_density_Chen2020  (rubric score 0.826, method class measured)
- **rationale:** decision upgraded USE -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## neg_initial_concentration

- **decision:** USE
- **selected value:** 29866.0 mol.m-3
- **literature value (as printed):** 29866.0 mol.m-3
- **basis:** least-squares fitting of full-cell negative-electrode OCV features to map half-cell OCV to stoichiometry (paper assumes full lithiation at low voltage and zero lithium on delithiation)
- **quotation / page:** "Through least squares fitting of the features of the negative electrode OCV obtained from a full cell, we can calculate the minimum and maximum lithium stoichiometry to be 0." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.414 (chemistry=0.00, temperature=0.00, method=0.80, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** REVIEW (rubric rubric-v6): neg_initial_concentration is cell/chemistry-specific and the selected candidate has no stated, matching condition for this target; a specific value cannot be transferred on unstated conditions - a human must decide.
- **rationale:** REVIEW: single applicable candidate 29866.0 mol.m-3 (rubric score 0.414, method class calculated)
- **rationale:** human resolution by bruhpika: Adopt Chen2020/LG M50 value for this exact target as baseline; conditions metadata gap in record, not a real target mismatch. Sensitive/fit-list parameter — to be refined by staged calibration (not by this resolution).
- **rationale:** human evidence: Chen2020 LG M50 target match; selected value 29866.0  is the registry's operative value.
- **recommendation:** human-resolved USE: adopt the resolved value
- **approval:** pending [rubric rubric-v6]

## neg_max_concentration

- **decision:** USE (conflict: same_source)
- **selected value:** 33133.0 mol.m-3
- **literature value (as printed):** 33133.0 mol.m-3
- **basis:** calculated from electrode specific capacity per unit area, coating thickness and active material volume fraction (paper Eqs. 5-7)
- **quotation / page:** "2 μm) and  (75%) from Table VII, we obtain a maximum lithium concentration in the negative electrode active material of 29603 mol m−3." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.41 (chemistry=0.00, temperature=0.00, method=0.80, evidence=0.60, soc=0.00, format=1.00, agreement=0.50, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** CONFLICT (same source): the source's operative value is adopted because what is being parameterised is that source's model; the alternative value is preserved as a conflict with its method.
- **rationale:** adopted 33133.0 mol.m-3 (source=10.1149/1945-7111/ab9050, method class calibrated, rubric score 0.382)
- **rationale:** REVIEW (rubric rubric-v6): neg_max_concentration is cell/chemistry-specific and the selected candidate has no stated, matching condition for this target; a specific value cannot be transferred on unstated conditions - a human must decide.
- **rationale:** human resolution by bruhpika: Adopt Chen2020 operative (model-parameterised) value 33133 mol/m3 for LG M50 target; same-source conflict with calculated 29583 is preserved in the dossier (do not drop). Conditions metadata gap noted; value is the correct Chen2020/LG M50 operative one.
- **rationale:** human evidence: Chen2020 (LG M50) operative neg_max_concentration=33133; alternative 29583 (calculated, same source) retained as conflict; target is LG M50.
- **alternative values / conflicts:**
  - 29583 mol m-3 — calculated — chen2020_jes_167_080534
- **recommendation:** human-resolved USE: adopt the resolved value
- **approval:** pending [rubric rubric-v6]

## neg_particle_diffusivity

- **decision:** FIX (conflict: same_source)
- **selected value:** 3.3e-14 m2.s-1
- **literature value (as printed):** 3.3e-14 m2.s-1
- **basis:** Sand-equation fit to the voltage transient during GITT current pulses (C/10, 2.5 min pulses); average over the full SOC range; last ten points of each pulse used
- **quotation / page:** "In addition, in the positive electrode the first five data points in the discharge are neglected when fitting  in the positive electrode as they capture transient effects which are not related to lith…" — chen2020_jes_167_080534, Table V (label retained in retrieved text); Table V. Diffusion coefficients calculated for positive electrode and negative electrode. (verified: None)
- **conditions:** cell=LG M50, chemistry=graphite, format=None, T=298.15 K, SOC=None
- **applicability:** total 0.714 (chemistry=1.00, temperature=1.00, method=0.70, evidence=0.60, soc=0.00, format=0.00, agreement=0.50, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable under the studied protocols (0.5C/1C/2C); a literature value must be held, not fitted
  - rule `sensitivity_observability`: all studied protocols below threshold -> unobservable
- **rationale:** CONFLICT (same source): the source's operative value is adopted because what is being parameterised is that source's model; the alternative value is preserved as a conflict with its method.
- **rationale:** adopted 3.3e-14 m2.s-1 (source=10.1149/1945-7111/ab9050, method class calibrated, rubric score 0.702)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **alternative values / conflicts:**
  - 1.74e-15 m2 s-1 — fitted — chen2020_jes_167_080534
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## neg_particle_radius

- **decision:** FIX
- **selected value:** 5.86e-06 m
- **literature value (as printed):** 5.86e-06 m
- **basis:** SEM top-down image particle-size analysis (ImageJ); particles assumed spherical
- **quotation / page:** "The average particle radii for NMC, graphite and silicon are 5.22, 5.86 and 1.52 μm respectively." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.566 (chemistry=0.00, temperature=1.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** REVIEW (rubric rubric-v6): neg_particle_radius is cell/chemistry-specific and the selected candidate has no stated, matching condition for this target; a specific value cannot be transferred on unstated conditions - a human must decide.
- **rationale:** REVIEW: single applicable candidate 5.86e-06 m (rubric score 0.566, method class measured)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 5.86e-06 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## neg_reaction_rate

- **decision:** USE
- **selected value:** 6.48e-7 A m-2 (m3 mol-1)1.5
- **literature value (as printed):** 6.48e-7 A m-2 (m3 mol-1)1.5
- **basis:** derived from EIS exchange current at 50% SOC and room temperature (see neg_exchange_current_density)
- **quotation / page:** "Using the room temperature values for the exchange current and the initial electrolyte concentration (1 mol dm−3) we find that the reaction rates are 3.42·10−6 A m−2 (m3 mol−1)1." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=None, chemistry=graphite, format=None, T=298.15 K, SOC=None
- **applicability:** total 0.61 (chemistry=0.60, temperature=1.00, method=1.00, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.60, electrolyte=0.00)
- **identifiability:** not_assessed — requires the identifiability assessment (V2.3)
- **rationale:** USE: single applicable candidate 6.48e-7 A m-2 (m3 mol-1)1.5 (rubric score 0.610, method class measured)
- **recommendation:** adopt the assembled value; whether this parameter may be re-fitted under a given protocol requires the identifiability assessment (V2.3)
- **approval:** pending [rubric rubric-v6]

## negative_current_collector_conductivity

- **decision:** FIX
- **selected value:** 58411000.0 S.m-1
- **literature value (as printed):** 58411000.0 S.m-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 58411000.0 S.m-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 58411000.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## negative_current_collector_density

- **decision:** FIX
- **selected value:** 8960.0 kg.m-3
- **literature value (as printed):** 8960.0 kg.m-3
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 8960.0 kg.m-3 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 8960.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## negative_current_collector_specific_heat_capacity

- **decision:** FIX
- **selected value:** 385.0 J.kg-1.K-1
- **literature value (as printed):** 385.0 J.kg-1.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 385.0 J.kg-1.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 385.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## negative_current_collector_thermal_conductivity

- **decision:** FIX
- **selected value:** 401.0 W.m-1.K-1
- **literature value (as printed):** 401.0 W.m-1.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 401.0 W.m-1.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 401.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## negative_electrode_density

- **decision:** FIX
- **selected value:** 1657.0 kg.m-3
- **literature value (as printed):** 1657.0 kg.m-3
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 1657.0 kg.m-3 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 1657.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## negative_electrode_double_layer_capacity

- **decision:** FIX
- **selected value:** 0.2 F.m-2
- **literature value (as printed):** 0.2 F.m-2
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 0.2 F.m-2 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 0.2 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## negative_electrode_reaction_driven_lam_factor

- **decision:** FIX
- **selected value:** 0.0 m3.mol-1
- **literature value (as printed):** 0.0 m3.mol-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.702 (chemistry=1.00, temperature=1.00, method=0.50, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** FIX: single applicable candidate 0.0 m3.mol-1 (rubric score 0.702, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## negative_electrode_specific_heat_capacity

- **decision:** FIX
- **selected value:** 700.0 J.kg-1.K-1
- **literature value (as printed):** 700.0 J.kg-1.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 700.0 J.kg-1.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 700.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## negative_electrode_thermal_conductivity

- **decision:** FIX
- **selected value:** 1.7 W.m-1.K-1
- **literature value (as printed):** 1.7 W.m-1.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 1.7 W.m-1.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 1.7 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## nominal_cell_capacity

- **decision:** USE
- **selected value:** 5.0 A.h
- **literature value (as printed):** 5.0 A.h
- **basis:** cited from the manufacturer data sheet; normalized to 4.87 mAh cm-2 using the positive electrode plating area 1027 cm2
- **quotation / page:** "2 V is cited to be 5 Ah." — chen2020_jes_167_080534, section "Electrochemical properties and parameterization"; Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.35 (chemistry=0.00, temperature=0.00, method=0.40, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** REVIEW: single applicable candidate 5.0 A.h (rubric score 0.350, method class unknown)
- **rationale:** human resolution by bruhpika: Adopt Chen2020/LG M50 value for this exact target as baseline; conditions metadata gap in record, not a real target mismatch. Sensitive/fit-list parameter — to be refined by staged calibration (not by this resolution).
- **rationale:** human evidence: Chen2020 LG M50 target match; selected value 5.0  is the registry's operative value.
- **recommendation:** human-resolved USE: adopt the resolved value
- **approval:** pending [rubric rubric-v6]

## number_of_cells_connected_in_series_to_make_a_battery

- **decision:** FIX
- **selected value:** 1.0 dimensionless
- **literature value (as printed):** 1.0 dimensionless
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.702 (chemistry=1.00, temperature=1.00, method=0.50, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** FIX: single applicable candidate 1.0 dimensionless (rubric score 0.702, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## number_of_electrodes_connected_in_parallel_to_make_a_cell

- **decision:** FIX
- **selected value:** 1.0 dimensionless
- **literature value (as printed):** 1.0 dimensionless
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.702 (chemistry=1.00, temperature=1.00, method=0.50, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** FIX: single applicable candidate 1.0 dimensionless (rubric score 0.702, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## ocv_at_0pct_soc

- **decision:** FIX
- **selected value:** 2.5 V
- **literature value (as printed):** 2.5 V
- **basis:** manufacturer SOC definition (2.5 V at C/50 = 0% SOC)
- **quotation / page:** "2 V is cited to be 5 Ah." — chen2020_jes_167_080534, section "Electrochemical properties and parameterization" (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.35 (chemistry=0.00, temperature=0.00, method=0.40, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 2.5 V (rubric score 0.350, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at LG M50/Chen2020 operating-window value; target-defining, not a fit parameter.
- **rationale:** human evidence: LG M50 operating window value 2.5 V (Chen2020).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## ocv_at_100pct_soc

- **decision:** FIX
- **selected value:** 4.2 V
- **literature value (as printed):** 4.2 V
- **basis:** manufacturer SOC definition
- **quotation / page:** "Electrochemical properties and parameterizationThe rated capacity of the LGM50 cell between 2.5–4.2 V is cited to be 5 Ah." — chen2020_jes_167_080534, section "Electrochemical properties and parameterization" (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.35 (chemistry=0.00, temperature=0.00, method=0.40, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 4.2 V (rubric score 0.350, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at LG M50/Chen2020 operating-window value; target-defining, not a fit parameter.
- **rationale:** human evidence: LG M50 operating window value 4.2 V (Chen2020).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## pos_activation_energy

- **decision:** USE
- **selected value:** 17800.0 J mol-1
- **literature value (as printed):** 17800.0 J mol-1
- **basis:** Arrhenius fit of EIS-derived exchange currents at 30-60 C (paper Fig. 16)
- **quotation / page:** "not stated" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VI. Charge transfer resistance and exchange current densities of NMC and graphite-SiOx electrodes at different temperature. (verified: None)
- **conditions:** cell=None, chemistry=NMC, format=None, T=None K, SOC=None
- **applicability:** total 0.518 (chemistry=0.60, temperature=0.70, method=0.80, evidence=0.40, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.60, electrolyte=0.00)
- **identifiability:** not_assessed — requires the identifiability assessment (V2.3)
- **rationale:** USE: single applicable candidate 17800.0 J mol-1 (rubric score 0.518, method class calculated)
- **recommendation:** adopt the assembled value; whether this parameter may be re-fitted under a given protocol requires the identifiability assessment (V2.3)
- **approval:** pending [rubric rubric-v6]

## pos_bruggeman_electrode

- **decision:** FIX
- **selected value:** 0 dimensionless
- **literature value (as printed):** 0 dimensionless
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.682 (chemistry=1.00, temperature=1.00, method=0.50, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** FIX: single applicable candidate 0 dimensionless (rubric score 0.682, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## pos_bruggeman_electrolyte

- **decision:** CALIBRATE (conflict: same_source)
- **selected value:** 1.5 dimensionless
- **literature value (as printed):** 1.5 dimensionless
- **basis:** calculated from FIB-SEM tortuosity (Taufactor/Simpleware) via the Bruggeman relation
- **quotation / page:** "The Bruggeman coefficients are set to the theoretical value of 1.5 for packed spheres,59 given that the P2D model assumes this geometry for the electrodes." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.462 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.50, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** CONFLICT (same source): the source's operative value is adopted because what is being parameterised is that source's model; the alternative value is preserved as a conflict with its method.
- **rationale:** adopted 1.5 dimensionless (source=10.1149/1945-7111/ab9050, method class assumed, rubric score 0.386)
- **rationale:** decision upgraded FIX -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **alternative values / conflicts:**
  - 2.43 - — measured — chen2020_jes_167_080534
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## pos_charge_transfer_coefficient

- **decision:** FIX
- **selected value:** 0.5 dimensionless
- **literature value (as printed):** 0.5 dimensionless
- **basis:** model assumption (symmetric Butler-Volmer, alpha = 0.5)
- **quotation / page:** "The four conservation laws are coupled together by the intercalation reaction which is modelled using the Butler–Volmer equation and we assume the reaction to be symmetric." — chen2020_jes_167_080534, Table VII (label retained in retrieved text) (verified: None)
- **conditions:** cell=None, chemistry=None, format=None, T=None K, SOC=None
- **applicability:** total 0.206 (chemistry=0.00, temperature=0.00, method=0.50, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW (rubric rubric-v6): pos_charge_transfer_coefficient is cell/chemistry-specific and the selected candidate has no stated, matching condition for this target; a specific value cannot be transferred on unstated conditions - a human must decide.
- **rationale:** REVIEW: single applicable candidate 0.5 dimensionless (rubric score 0.206, method class assumed)
- **rationale:** human resolution by bruhpika: Fix at conventional assumed value 0.5; assumed, not exercised/identifiable here. Keep as assumed unless a sourced value is provided (rule 5).
- **rationale:** human evidence: Conventional assumed transfer coefficient 0.5; no sourced alternative in registry.
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## pos_current_collector_thickness

- **decision:** FIX
- **selected value:** 1.6e-05 m
- **literature value (as printed):** 1.6e-05 m
- **basis:** measured at teardown with an incremental length gauge (Heidenhain)
- **quotation / page:** "The current collector thickness was measured to be 16 μm and 12 μm for aluminum (positive electrode) and copper (negative electrode) respectively." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.446 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** USE: single applicable candidate 1.6e-05 m (rubric score 0.446, method class measured)
- **rationale:** decision upgraded USE -> FIX by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## pos_electrode_active_material_volume_fraction

- **decision:** FIX
- **selected value:** 0.665 dimensionless
- **literature value (as printed):** 0.665 dimensionless
- **basis:** derived from electrode mass/loading and theoretical crystal densities (paper assumes 100% active material; binder and conductive additive omitted)
- **quotation / page:** "Active material volume fraction () % 66.5 — 75" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.434 (chemistry=0.00, temperature=0.00, method=0.80, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 1C, 0.5C+1C+2C — parameter is pinned by the recorded synthetic recovery study (bootstrap std relative to the estimate); a successful fit alone does not prove identifiability; overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `bootstrap_observability`: bootstrap rel std within threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** USE: single applicable candidate 0.665 dimensionless (rubric score 0.434, method class calculated)
- **rationale:** decision upgraded USE -> FIX by the observability join: OBSERVABLE under 1C/0.5C+1C+2C (rule: bootstrap_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## pos_electrode_conductivity

- **decision:** CALIBRATE
- **selected value:** 0.18 S.m-1
- **literature value (as printed):** 0.18 S.m-1
- **basis:** four-point probe on delaminated electrode lamina (Ossila); conductivity = 1/resistivity; averages of the measured range used
- **quotation / page:** "Averages were taken, and the values 0.18 S m−1 and 215 S m−1 were used for the positive electrode and negative electrode during simulations." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.566 (chemistry=0.00, temperature=1.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** USE: single applicable candidate 0.18 S.m-1 (rubric score 0.566, method class measured)
- **rationale:** decision upgraded USE -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## pos_electrode_ocp

- **decision:** CALIBRATE
- **selected value:** nmc_LGM50_ocp_Chen2020
- **literature value (as printed):** nmc_LGM50_ocp_Chen2020
- **basis:** GITT-OCV (half-cell and three-electrode; relaxation limit dE/dt < 0.1 mV/h); PyBaMM carries an interpolated fit of the measured curve
- **quotation / page:** "Reaction Open Circuit Voltages () V see Fig. 12 or 8  — see Fig. 12 or 9" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=None, chemistry=NMC, format=None, T=298.15 K, SOC=None
- **applicability:** total 0.61 (chemistry=0.60, temperature=1.00, method=1.00, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.60, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** USE: single applicable candidate nmc_LGM50_ocp_Chen2020  (rubric score 0.610, method class measured)
- **rationale:** decision upgraded USE -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## pos_electrode_porosity

- **decision:** FIX
- **selected value:** 0.335 dimensionless
- **literature value (as printed):** 0.335 dimensionless
- **basis:** average of two independent estimates: density-based (32%) and FIB-SEM 3D reconstruction (35%)
- **quotation / page:** "Given the different estimations of the electrolyte volume fraction obtained from each method, we take the average between them as our parameter values." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.446 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** USE: single applicable candidate 0.335 dimensionless (rubric score 0.446, method class measured)
- **rationale:** decision upgraded USE -> FIX by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## pos_electrode_thickness

- **decision:** FIX
- **selected value:** 7.56e-05 m
- **literature value (as printed):** 7.56e-05 m
- **basis:** measured with an incremental length gauge (Heidenhain) at different positions on the delaminated lamina
- **quotation / page:** "The single sided thicknesses of the positive and negative electrode laminae are 75.6 μm and 85.2 μm respectively." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.446 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** USE: single applicable candidate 7.56e-05 m (rubric score 0.446, method class measured)
- **rationale:** decision upgraded USE -> FIX by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## pos_entropic_change

- **decision:** FIX
- **selected value:** 0.0 V.K-1
- **literature value (as printed):** 0.0 V.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.682 (chemistry=1.00, temperature=1.00, method=0.50, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** FIX: single applicable candidate 0.0 V.K-1 (rubric score 0.682, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## pos_exchange_current_density

- **decision:** CALIBRATE
- **selected value:** nmc_LGM50_electrolyte_exchange_current_density_Chen2020
- **literature value (as printed):** nmc_LGM50_electrolyte_exchange_current_density_Chen2020
- **basis:** derived from EIS charge-transfer resistance at 50% SOC (potentiostatic EIS, 10 mV amplitude, 10 mHz-500 kHz, equivalent-circuit fit) converted to a symmetric reaction-rate constant; j0 at 50% SOC rises from 2.80e-1 (25 C) to 6.02e-1 mA cm-2 (60 C)
- **quotation / page:** "Using the room temperature values for the exchange current and the initial electrolyte concentration (1 mol dm−3) we find that the reaction rates are 3.42·10−6 A m−2 (m3 mol−1)1." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC, format=None, T=298.15 K, SOC=50%
- **applicability:** total 0.826 (chemistry=1.00, temperature=1.00, method=1.00, evidence=0.60, soc=1.00, format=0.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one protocol above threshold -> observable
- **rationale:** USE: single applicable candidate nmc_LGM50_electrolyte_exchange_current_density_Chen2020  (rubric score 0.826, method class measured)
- **rationale:** decision upgraded USE -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## pos_initial_concentration

- **decision:** USE
- **selected value:** 17038.0 mol.m-3
- **literature value (as printed):** 17038.0 mol.m-3
- **basis:** stoichiometry mapping from half-cell/three-electrode GITT-OCV; the 100% SOC positive stoichiometry was one of the eight tuned parameters
- **quotation / page:** "not stated" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.39 (chemistry=0.00, temperature=0.00, method=0.80, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** REVIEW (rubric rubric-v6): pos_initial_concentration is cell/chemistry-specific and the selected candidate has no stated, matching condition for this target; a specific value cannot be transferred on unstated conditions - a human must decide.
- **rationale:** REVIEW: single applicable candidate 17038.0 mol.m-3 (rubric score 0.390, method class calculated)
- **rationale:** human resolution by bruhpika: Adopt Chen2020/LG M50 value for this exact target as baseline; conditions metadata gap in record, not a real target mismatch. Sensitive/fit-list parameter — to be refined by staged calibration (not by this resolution).
- **rationale:** human evidence: Chen2020 LG M50 target match; selected value 17038.0  is the registry's operative value.
- **recommendation:** human-resolved USE: adopt the resolved value
- **approval:** pending [rubric rubric-v6]

## pos_max_concentration

- **decision:** CALIBRATE (conflict: same_source)
- **selected value:** 63104.0 mol.m-3
- **literature value (as printed):** 63104.0 mol.m-3
- **basis:** calculated from coating mass per unit area, molecular mass of lithiated active material, thickness and active material volume fraction (paper Eq. 5); cross-checked against crystal density 4.95 g/cm3 (theoretical 51545 mol m-3)
- **quotation / page:** "99 mg cm−2 (max Li content in active material), we find that the maximum concentration in the positive electrode active material is 51765 mol m−3." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC, format=21700, T=None K, SOC=None
- **applicability:** total 0.63 (chemistry=1.00, temperature=0.00, method=0.80, evidence=0.60, soc=0.00, format=1.00, agreement=0.50, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** CONFLICT (same source): the source's operative value is adopted because what is being parameterised is that source's model; the alternative value is preserved as a conflict with its method.
- **rationale:** adopted 63104.0 mol.m-3 (source=10.1149/1945-7111/ab9050, method class calibrated, rubric score 0.602)
- **rationale:** decision upgraded FIX -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **alternative values / conflicts:**
  - 51765 mol m-3 — calculated — chen2020_jes_167_080534
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## pos_particle_diffusivity

- **decision:** CALIBRATE (conflict: same_source)
- **selected value:** 4e-15 m2.s-1
- **literature value (as printed):** 4e-15 m2.s-1
- **basis:** Sand-equation fit to the voltage transient during GITT current pulses (C/10, 2.5 min pulses); average over the full SOC range
- **quotation / page:** "In addition, in the positive electrode the first five data points in the discharge are neglected when fitting  in the positive electrode as they capture transient effects which are not related to lith…" — chen2020_jes_167_080534, Table V (label retained in retrieved text); Table V. Diffusion coefficients calculated for positive electrode and negative electrode. (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC, format=None, T=298.15 K, SOC=None
- **applicability:** total 0.714 (chemistry=1.00, temperature=1.00, method=0.70, evidence=0.60, soc=0.00, format=0.00, agreement=0.50, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one protocol above threshold -> observable
- **rationale:** CONFLICT (same source): the source's operative value is adopted because what is being parameterised is that source's model; the alternative value is preserved as a conflict with its method.
- **rationale:** adopted 4e-15 m2.s-1 (source=10.1149/1945-7111/ab9050, method class calibrated, rubric score 0.702)
- **rationale:** decision upgraded FIX -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **alternative values / conflicts:**
  - 1.48e-15 m2 s-1 — fitted — chen2020_jes_167_080534
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## pos_particle_radius

- **decision:** FIX
- **selected value:** 5.22e-06 m
- **literature value (as printed):** 5.22e-06 m
- **basis:** SEM top-down image particle-size analysis (ImageJ); particles assumed spherical
- **quotation / page:** "The average particle radii for NMC, graphite and silicon are 5.22, 5.86 and 1.52 μm respectively." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.566 (chemistry=0.00, temperature=1.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** REVIEW (rubric rubric-v6): pos_particle_radius is cell/chemistry-specific and the selected candidate has no stated, matching condition for this target; a specific value cannot be transferred on unstated conditions - a human must decide.
- **rationale:** REVIEW: single applicable candidate 5.22e-06 m (rubric score 0.566, method class measured)
- **rationale:** human resolution by bruhpika: Fix at measured/Chen2020 LG M50 value; measurable geometry/material property — do not fit (professor's staged method / fix geometry). Conditions metadata gap noted.
- **rationale:** human evidence: Chen2020 LG M50 value 5.22e-06 ; measurable property.
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## pos_reaction_rate

- **decision:** USE
- **selected value:** 3.42e-6 A m-2 (m3 mol-1)1.5
- **literature value (as printed):** 3.42e-6 A m-2 (m3 mol-1)1.5
- **basis:** derived from EIS exchange current at 50% SOC and room temperature (see pos_exchange_current_density)
- **quotation / page:** "Using the room temperature values for the exchange current and the initial electrolyte concentration (1 mol dm−3) we find that the reaction rates are 3.42·10−6 A m−2 (m3 mol−1)1." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=None, chemistry=NMC, format=None, T=298.15 K, SOC=None
- **applicability:** total 0.61 (chemistry=0.60, temperature=1.00, method=1.00, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.60, electrolyte=0.00)
- **identifiability:** not_assessed — requires the identifiability assessment (V2.3)
- **rationale:** USE: single applicable candidate 3.42e-6 A m-2 (m3 mol-1)1.5 (rubric score 0.610, method class measured)
- **recommendation:** adopt the assembled value; whether this parameter may be re-fitted under a given protocol requires the identifiability assessment (V2.3)
- **approval:** pending [rubric rubric-v6]

## positive_current_collector_conductivity

- **decision:** FIX
- **selected value:** 36914000.0 S.m-1
- **literature value (as printed):** 36914000.0 S.m-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 36914000.0 S.m-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 36914000.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## positive_current_collector_density

- **decision:** FIX
- **selected value:** 2700.0 kg.m-3
- **literature value (as printed):** 2700.0 kg.m-3
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 2700.0 kg.m-3 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 2700.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## positive_current_collector_specific_heat_capacity

- **decision:** FIX
- **selected value:** 897.0 J.kg-1.K-1
- **literature value (as printed):** 897.0 J.kg-1.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 897.0 J.kg-1.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 897.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## positive_current_collector_thermal_conductivity

- **decision:** FIX
- **selected value:** 237.0 W.m-1.K-1
- **literature value (as printed):** 237.0 W.m-1.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 237.0 W.m-1.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 237.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## positive_electrode_density

- **decision:** FIX
- **selected value:** 3262.0 kg.m-3
- **literature value (as printed):** 3262.0 kg.m-3
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 3262.0 kg.m-3 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 3262.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## positive_electrode_double_layer_capacity

- **decision:** FIX
- **selected value:** 0.2 F.m-2
- **literature value (as printed):** 0.2 F.m-2
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 0.2 F.m-2 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 0.2 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## positive_electrode_reaction_driven_lam_factor

- **decision:** FIX
- **selected value:** 0.0 m3.mol-1
- **literature value (as printed):** 0.0 m3.mol-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.702 (chemistry=1.00, temperature=1.00, method=0.50, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** FIX: single applicable candidate 0.0 m3.mol-1 (rubric score 0.702, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## positive_electrode_specific_heat_capacity

- **decision:** FIX
- **selected value:** 700.0 J.kg-1.K-1
- **literature value (as printed):** 700.0 J.kg-1.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 700.0 J.kg-1.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 700.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## positive_electrode_thermal_conductivity

- **decision:** FIX
- **selected value:** 2.1 W.m-1.K-1
- **literature value (as printed):** 2.1 W.m-1.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 2.1 W.m-1.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 2.1 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## ratio_of_lithium_moles_to_sei_moles

- **decision:** FIX
- **selected value:** 2.0 dimensionless
- **literature value (as printed):** 2.0 dimensionless
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 2.0 dimensionless (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 2.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## reference_temperature

- **decision:** FIX
- **selected value:** 298.15 K
- **literature value (as printed):** 298.15 K
- **basis:** model assumption (isothermal); validation experiments performed in a chamber at 25 C
- **quotation / page:** "This model is isothermal, therefore the temperature of the system  is a constant too which we set to 298." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.486 (chemistry=0.00, temperature=1.00, method=0.50, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** FIX: single applicable candidate 298.15 K (rubric score 0.486, method class assumed)
- **rationale:** decision FIX confirmed by the observability join: UNOBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** adopt and hold the literature value (FIX): unobservable under the stated protocol; if accuracy is required, specify an identifying experiment (MEASURE)
- **approval:** pending [rubric rubric-v6]

## sei_electron_conductivity

- **decision:** FIX
- **selected value:** 8.95e-14 S.m-1
- **literature value (as printed):** 8.95e-14 S.m-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 8.95e-14 S.m-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 8.95e-14 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## sei_growth_activation_energy

- **decision:** FIX
- **selected value:** 0.0 J.mol-1
- **literature value (as printed):** 0.0 J.mol-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 0.0 J.mol-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 0.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## sei_kinetic_rate_constant

- **decision:** FIX
- **selected value:** 1e-12 m.s-1
- **literature value (as printed):** 1e-12 m.s-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 1e-12 m.s-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 1e-12 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## sei_lithium_interstitial_diffusivity

- **decision:** FIX
- **selected value:** 1e-20 m2.s-1
- **literature value (as printed):** 1e-20 m2.s-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 1e-20 m2.s-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 1e-20 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## sei_open_circuit_potential

- **decision:** FIX
- **selected value:** 0.4 V
- **literature value (as printed):** 0.4 V
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 0.4 V (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 0.4 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## sei_partial_molar_volume

- **decision:** FIX
- **selected value:** 9.585e-05 m3.mol-1
- **literature value (as printed):** 9.585e-05 m3.mol-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 9.585e-05 m3.mol-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 9.585e-05 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## sei_reaction_exchange_current_density

- **decision:** FIX
- **selected value:** 1.5e-07 A.m-2
- **literature value (as printed):** 1.5e-07 A.m-2
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 1.5e-07 A.m-2 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 1.5e-07 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## sei_resistivity

- **decision:** FIX
- **selected value:** 200000.0 Ohm.m
- **literature value (as printed):** 200000.0 Ohm.m
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 200000.0 Ohm.m (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 200000.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## sei_solvent_diffusivity

- **decision:** FIX
- **selected value:** 2.5e-22 m2.s-1
- **literature value (as printed):** 2.5e-22 m2.s-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 2.5e-22 m2.s-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 2.5e-22 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## sep_bruggeman_electrolyte

- **decision:** CALIBRATE (conflict: same_source)
- **selected value:** 1.5 dimensionless
- **literature value (as printed):** 1.5 dimensionless
- **basis:** calculated from FIB-SEM tortuosity via the Bruggeman relation
- **quotation / page:** "The Bruggeman coefficients are set to the theoretical value of 1.5 for packed spheres,59 given that the P2D model assumes this geometry for the electrodes." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.462 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.50, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** CONFLICT (same source): the source's operative value is adopted because what is being parameterised is that source's model; the alternative value is preserved as a conflict with its method.
- **rationale:** adopted 1.5 dimensionless (source=10.1149/1945-7111/ab9050, method class assumed, rubric score 0.386)
- **rationale:** decision upgraded FIX -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **alternative values / conflicts:**
  - 2.57 - — measured — chen2020_jes_167_080534
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## separator_density

- **decision:** FIX
- **selected value:** 397.0 kg.m-3
- **literature value (as printed):** 397.0 kg.m-3
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 397.0 kg.m-3 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 397.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## separator_porosity

- **decision:** FIX
- **selected value:** 0.47 dimensionless
- **literature value (as printed):** 0.47 dimensionless
- **basis:** physical/porosimetry analysis of the extracted separator (paper Table II row 'Electrolyte volume fraction')
- **quotation / page:** "Electrolyte volume fraction % 33.5 25 47" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.35 (chemistry=0.00, temperature=0.00, method=0.40, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** REVIEW: single applicable candidate 0.47 dimensionless (rubric score 0.350, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at measured/Chen2020 LG M50 value; measurable geometry/material property — do not fit (professor's staged method / fix geometry). Conditions metadata gap noted.
- **rationale:** human evidence: Chen2020 LG M50 value 0.47 ; measurable property.
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## separator_specific_heat_capacity

- **decision:** FIX
- **selected value:** 700.0 J.kg-1.K-1
- **literature value (as printed):** 700.0 J.kg-1.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 700.0 J.kg-1.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 700.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## separator_thermal_conductivity

- **decision:** FIX
- **selected value:** 0.16 W.m-1.K-1
- **literature value (as printed):** 0.16 W.m-1.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 0.16 W.m-1.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 0.16 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## separator_thickness

- **decision:** FIX
- **selected value:** 1.2e-05 m
- **literature value (as printed):** 1.2e-05 m
- **basis:** measured with an incremental length gauge (Heidenhain)
- **quotation / page:** "The separator was ascertained to be a ceramic coated polymer with a thickness ca. 12 μm, this approximation was due to a non-uniform thickness at different parts of the separator." — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table II. Geometrical measurements for the negative electrode and positive electrode from a disassembled LGM50. (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.446 (chemistry=0.00, temperature=0.00, method=1.00, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → FIX under 0.5C, 1C, 2C — overridden to FIX (directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement))
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
  - rule `fix_override`: override to FIX: directly measurable (geometry) or an operating condition: fix at the measured value and do not fit, even though it is voltage-observable (professor's staged method; COBRAPRO fixes A/l/eps/R/brugg from measurement)
- **rationale:** USE: single applicable candidate 1.2e-05 m (rubric score 0.446, method class measured)
- **rationale:** decision upgraded USE -> FIX by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability, fix_override)
- **recommendation:** fix at the measured value and do not fit: directly measurable (geometry) or an operating condition, even though it is voltage-observable (see the fix_override rule)
- **approval:** pending [rubric rubric-v6]

## thermodynamic_factor

- **decision:** CALIBRATE
- **selected value:** 1.0 dimensionless
- **literature value (as printed):** 1.0 dimensionless
- **basis:** model assumption (ideal electrolyte; Nyman et al. activity-coefficient values deliberately not used)
- **quotation / page:** "We point out that, in the definition of the model in Table I we do not include the activity coefficient as we assumed an ideal electrolyte so that the coefficient it is independent of the electrolyte …" — chen2020_jes_167_080534, Table VII (label retained in retrieved text); Table VII. Parameter set for the Newman P2D model. (verified: None)
- **conditions:** cell=None, chemistry=None, format=None, T=None K, SOC=None
- **applicability:** total 0.206 (chemistry=0.00, temperature=0.00, method=0.50, evidence=0.60, soc=0.00, format=0.00, agreement=0.60, model=0.60, cell_product=0.00, electrolyte=0.00)
- **identifiability:** OBSERVABLE → CALIBRATE under 0.5C, 1C, 2C — 
  - rule `sensitivity_observability`: at least one screened condition above threshold -> observable
- **rationale:** FIX: single applicable candidate 1.0 dimensionless (rubric score 0.206, method class assumed)
- **rationale:** decision upgraded FIX -> CALIBRATE by the observability join: OBSERVABLE under 0.5C/1C/2C (rule: sensitivity_observability)
- **recommendation:** free this parameter for estimation under the stated protocol (observability supports identification)
- **approval:** pending [rubric rubric-v6]

## total_heat_transfer_coefficient

- **decision:** FIX
- **selected value:** 10.0 W.m-2.K-1
- **literature value (as printed):** 10.0 W.m-2.K-1
- **quotation / page:** "not stated" — pybamm-26.8.0.0:chen2020-defaults (verified: None)
- **conditions:** cell=LG M50, chemistry=NMC,graphite, format=21700, T=298.15 K, SOC=None
- **applicability:** total 0.686 (chemistry=1.00, temperature=1.00, method=0.40, evidence=0.40, soc=0.00, format=1.00, agreement=0.60, model=1.00, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 10.0 W.m-2.K-1 (rubric score 0.686, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at Chen2020/PyBaMM-default value; zero-sensitivity / not exercised by the default DFN configuration. Provenance unresolved in registry — holding the default is harmless here; re-review if SEI/thermal/aging options are enabled.
- **rationale:** human evidence: Default/Chen2020 value 10.0 ; screen sensitivity 0 (not exercised).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]

## upper_voltage_cutoff

- **decision:** FIX
- **selected value:** 4.2 V
- **literature value (as printed):** 4.2 V
- **basis:** manufacturer voltage window and validation protocol
- **quotation / page:** "The cells were cycled at C/3 CC-CV charge and various CC discharge rates (C/2, 1C and 1.5C) between 2.5 V and 4.2 V." — chen2020_jes_167_080534, section "Electrochemical properties and parameterization" (verified: None)
- **conditions:** cell=LG M50, chemistry=None, format=21700, T=None K, SOC=None
- **applicability:** total 0.35 (chemistry=0.00, temperature=0.00, method=0.40, evidence=0.60, soc=0.00, format=1.00, agreement=0.60, model=0.60, cell_product=1.00, electrolyte=0.00)
- **identifiability:** UNOBSERVABLE → FIX under 0.5C, 1C, 2C — unobservable from the ±5% OAT screen under 0.5C/1C/2C; a literature value must be held, not fitted (zero sensitivity: parameter is not exercised by this model configuration, so this is not a physical insensitivity claim)
  - rule `sensitivity_observability`: all screened conditions below threshold -> unobservable
- **rationale:** REVIEW: single applicable candidate 4.2 V (rubric score 0.350, method class unknown)
- **rationale:** human resolution by bruhpika: Fix at LG M50/Chen2020 operating-window value; target-defining, not a fit parameter.
- **rationale:** human evidence: LG M50 operating window value 4.2 V (Chen2020).
- **recommendation:** human-resolved FIX: hold the resolved value; do not fit
- **approval:** pending [rubric rubric-v6]
