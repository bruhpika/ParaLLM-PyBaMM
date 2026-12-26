"""Integration test: staged-fit extension smoke run (SYNTHETIC only).

Runs the benchmark entry point on a reduced short-duration configuration and
checks that all 14 CALIBRATE parameters are covered, the 4 not_assessed
registry records are assessed against the installed model without invention,
and the held-out validation / negative-control fields are present.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = REPO_ROOT / "benchmarks" / "sensitivity" / "staged_fit_extension.py"

CONFIG = """
run_id: staged_ext_smoke
parameter_set: Chen2020
model_name: DFN
noise_sigma_V: 0.002
seed: 20261226
assembly_report: results/sensitivity/assembly_lgm50/report.json
not_assessed_ids:
  - neg_activation_energy
  - pos_activation_energy
  - neg_reaction_rate
  - pos_reaction_rate
truth_scale_factors:
  Maximum concentration in positive electrode [mol.m-3]: 0.95
  Positive electrode OCP [V]: 1.02
  Negative electrode OCP [V]: 1.05
  Positive particle diffusivity [m2.s-1]: 1.10
  Positive electrode exchange-current density [A.m-2]: 1.20
  Negative electrode exchange-current density [A.m-2]: 0.85
  Electrolyte diffusivity [m2.s-1]: 1.25
  Electrolyte conductivity [S.m-1]: 0.80
  Cation transference number: 1.15
  Thermodynamic factor: 1.20
  Negative electrode Bruggeman coefficient (electrolyte): 1.20
  Positive electrode Bruggeman coefficient (electrolyte): 0.90
  Separator Bruggeman coefficient (electrolyte): 1.10
  Positive electrode conductivity [S.m-1]: 0.75
stage_b_thermodynamics:
  parameters:
    - Maximum concentration in positive electrode [mol.m-3]
    - Positive electrode OCP [V]
    - Negative electrode OCP [V]
  conditions:
    - name: C20_thermo
      steps: ["Discharge at C/20 for 600 s"]
      t_query: [0.0, 600.0, 11]
  bounds_scale:
    Maximum concentration in positive electrode [mol.m-3]: [0.7, 1.3]
    Positive electrode OCP [V]: [0.8, 1.2]
    Negative electrode OCP [V]: [0.8, 1.2]
  multi_start:
    - [1.0, 1.0, 1.0]
  max_nfev: 2
stage_c_particle_transport:
  positive_parameter: Positive particle diffusivity [m2.s-1]
  negative_control_parameter: Negative particle diffusivity [m2.s-1]
  gitt:
    current_A: 1.0
    pulse_duration_s: 30.0
    rest_duration_s: 60.0
    n_pulses: 1
    period_s: 30.0
    initial_soc: 0.20
  scale_bounds: [0.1, 10.0]
  multi_start:
    - [1.0]
  max_nfev: 2
stage_d_kinetics:
  parameters:
    - Positive electrode exchange-current density [A.m-2]
    - Negative electrode exchange-current density [A.m-2]
  conditions:
    - name: 3C_kinetics
      steps: ["Discharge at 3C for 30 s"]
      t_query: [0.0, 30.0, 6]
  bounds_scale: [0.5, 2.0]
  multi_start:
    - [1.0, 1.0]
  max_nfev: 2
stage_e_electrolyte_transport:
  parameters:
    - Electrolyte diffusivity [m2.s-1]
    - Electrolyte conductivity [S.m-1]
    - Cation transference number
    - Thermodynamic factor
  conditions:
    - name: 0p5C_electrolyte
      steps: ["Discharge at 0.5C for 60 s"]
      t_query: [0.0, 60.0, 6]
    - name: 1C_electrolyte
      steps: ["Discharge at 1C for 30 s"]
      t_query: [0.0, 30.0, 6]
    - name: 2C_electrolyte
      steps: ["Discharge at 2C for 20 s"]
      t_query: [0.0, 20.0, 6]
  bounds_scale: [0.5, 2.0]
  multi_start:
    - [1.0, 1.0, 1.0, 1.0]
  max_nfev: 2
stage_f_microstructure:
  parameters:
    - Negative electrode Bruggeman coefficient (electrolyte)
    - Positive electrode Bruggeman coefficient (electrolyte)
    - Separator Bruggeman coefficient (electrolyte)
    - Positive electrode conductivity [S.m-1]
  conditions:
    - name: 0p5C_microstructure
      steps: ["Discharge at 0.5C for 60 s"]
      t_query: [0.0, 60.0, 6]
    - name: 1C_microstructure
      steps: ["Discharge at 1C for 30 s"]
      t_query: [0.0, 30.0, 6]
    - name: 2C_microstructure
      steps: ["Discharge at 2C for 20 s"]
      t_query: [0.0, 20.0, 6]
  bounds_scale: [0.5, 2.0]
  multi_start:
    - [1.0, 1.0, 1.0, 1.0]
  max_nfev: 2
stage_g_held_out:
  held_out:
    - name: "0.5C"
      steps: ["Discharge at 0.5C for 30 s"]
      t_query: [0.0, 30.0, 6]
    - name: "1C"
      steps: ["Discharge at 1C for 15 s"]
      t_query: [0.0, 15.0, 6]
    - name: "2C"
      steps: ["Discharge at 2C for 10 s"]
      t_query: [0.0, 10.0, 6]
  tolerance: 0.99
"""


@pytest.mark.integration
@pytest.mark.slow
def test_staged_fit_extension_smoke(tmp_path: Path) -> None:
    config_path = tmp_path / "smoke.yaml"
    config_path.write_text(CONFIG, encoding="utf-8")
    out_dir = tmp_path / "results"
    proc = subprocess.run(
        [
            sys.executable,
            str(BENCHMARK),
            "--config", str(config_path),
            "--out", str(out_dir),
        ],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        timeout=600,
    )
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"

    report_dir = out_dir / "staged_ext_smoke"
    report = json.loads((report_dir / "report.json").read_text(encoding="utf-8"))
    assert report["label"].startswith("SYNTHETIC")
    assert report["environment"]["pybamm_version"]
    assert report["assembly"]["n_calibrate"] == 14
    assert report["assembly"]["all_14_calibrate_covered"] is True
    stages = report["stages"]
    assert set(stages) == {
        "stage_b_thermodynamics",
        "stage_c_particle_transport",
        "stage_d_kinetics",
        "stage_e_electrolyte_transport",
        "stage_f_microstructure",
        "stage_g_held_out",
    }
    assert set(stages["stage_b_thermodynamics"]["estimate_scales"]) == {
        "Maximum concentration in positive electrode [mol.m-3]",
        "Positive electrode OCP [V]",
        "Negative electrode OCP [V]",
    }
    for key in (
        "stage_d_kinetics",
        "stage_e_electrolyte_transport",
        "stage_f_microstructure",
    ):
        assert stages[key]["estimate_scales"]
        assert stages[key]["fit"]["jacobian"]["singular_values"]
        for rec in stages[key]["recovery"].values():
            assert rec["truth_scale"] > 0
            assert rec["estimate_scale"] > 0
    assert stages["stage_c_particle_transport"]["n_feature_points"] > 0
    assert stages["stage_c_particle_transport"]["negative_control_fit"]["estimate_scales"]

    held = stages["stage_g_held_out"]
    assert set(held["arms"]) == {
        "baseline", "staged", "staged_plus_unobservable"
    }
    for arm in held["arms"].values():
        assert arm["mean_rmse_V"] >= 0.0
        assert set(arm["rmse_V"]) == {"0.5C", "1C", "2C"}
    assert isinstance(held["verdicts"]["prediction_reproduced"], bool)
    assert isinstance(held["verdicts"]["staged_improves_held_out"], bool)

    assert len(report["calibrate_recovery"]) == 14
    counts = report["recovery_counts"]
    assert counts["n_calibrate"] == 14
    assert 0 <= counts["within_10pct"] <= counts["within_25pct"] <= 14
    assert len(counts["within_10pct_names"]) == counts["within_10pct"]
    assert len(counts["not_within_10pct_names"]) == 14 - counts["within_10pct"]

    assessments = report["assembly"]["not_assessed_assessment"]
    assert {a["canonical_id"] for a in assessments} == {
        "neg_activation_energy",
        "pos_activation_energy",
        "neg_reaction_rate",
        "pos_reaction_rate",
    }
    assert all(a["assessment"] == "not_assessable_current_model" for a in assessments)
    assert all(a["installed_in_parameter_set"] is False for a in assessments)

    manifest = json.loads((report_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["scope_flags"]["synthetic_only"] is True
    assert manifest["scope_flags"]["registry_values_written"] is False
    assert manifest["scope_flags"]["dossier_decisions_changed"] is False
    assert manifest["scope_flags"]["all_14_calibrate_covered"] is True
    summary = (report_dir / "summary.md").read_text(encoding="utf-8").lower()
    assert "synthetic" in summary
    assert "not-assessed" in summary
    assert "key finding" in summary
    assert "does not mean recovering" in summary
