"""Integration test: tiny convergence-check run (1 trace condition, 2 levels).

Checks that the benchmark entry point runs end-to-end on a short protocol,
compares against a declared reference level and records trace, elasticity and
verdict fields. Numerical verification only (no fitting).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = REPO_ROOT / "benchmarks" / "sensitivity" / "convergence_check.py"

CONFIG = """
run_id: convergence_smoke
description: integration smoke convergence check
model_name: DFN
parameter_set: Chen2020
rel_perturbation: 0.05
reference_level: reference
thresholds:
  voltage_rmse_mV: 5.0
  voltage_max_abs_mV: 10.0
  sensitivity_rel: 0.10
  sensitivity_abs: 0.01
levels:
  - name: default
    var_pts: null
    rtol: null
    atol: null
  - name: reference
    var_pts: {x_n: 28, x_s: 28, x_p: 28, r_n: 28, r_p: 28}
    rtol: 1e-6
    atol: 1e-6
conditions:
  - name: "1C"
    kind: trace
    steps: ["Discharge at 1C for 30 s"]
    t_query: [1.0, 30.0, 5]
sensitivity_check:
  condition: "1C"
  parameters:
    - name: Maximum concentration in positive electrode [mol.m-3]
      kind: scalar
    - name: Positive electrode OCP [V]
      kind: function
"""


def test_convergence_check_smoke(tmp_path: Path) -> None:
    config = tmp_path / "smoke.yaml"
    config.write_text(CONFIG, encoding="utf-8")
    out = tmp_path / "results"
    proc = subprocess.run(
        [sys.executable, str(BENCHMARK), "--config", str(config), "--out", str(out)],
        capture_output=True, text=True, cwd=str(REPO_ROOT), timeout=600,
    )
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    report_dir = out / "convergence_smoke"
    report = json.loads((report_dir / "report.json").read_text(encoding="utf-8"))
    assert report["run_id"] == "convergence_smoke"
    assert report["environment"]["pybamm_version"]
    assert report["scientific_note"]
    assert "1C" in report["baselines"]
    levels = report["baselines"]["1C"]["levels"]
    assert set(levels) == {"default", "reference"}
    assert levels["reference"]["rmse_mV"] == 0.0
    assert levels["default"]["rmse_mV"] >= 0.0
    sens = report["sensitivity"]
    assert sens["condition"] == "1C"
    assert set(sens["parameters"]) == {
        "Maximum concentration in positive electrode [mol.m-3]",
        "Positive electrode OCP [V]",
    }
    assert sens["comparisons"]["reference"]["Maximum concentration in positive electrode [mol.m-3]"]["pass"] is True
    verdicts = report["verdicts"]
    assert verdicts["reference_level"] == "reference"
    assert verdicts["per_level"]["reference"]["converged"] is True
    assert isinstance(verdicts["default_converged"], bool)
    assert (report_dir / "summary.md").is_file()
    assert (report_dir / "traces.json").is_file()
