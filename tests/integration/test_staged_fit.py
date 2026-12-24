"""Ecosystem-gated integration test: synthetic staged parametrization (M3).

Skipped unless PyBOP is importable (use the .venv-ecosystem312 interpreter).
Runs the real benchmark entry point on a reduced smoke configuration and checks
that every stage produces a structurally complete, JSON-serialisable report.
Everything is model-generated (SYNTHETIC); this is a workflow check, never
experimental validation (scientific rules 7 and 8).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("pybop")
pytest.importorskip("pybamm")

REPO_ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = REPO_ROOT / "benchmarks" / "sensitivity" / "staged_fit.py"

# Reduced smoke configuration: short protocols, one start, few iterations.
CONFIG = """
run_id: staged_fit_smoke
parameter_set: Chen2020
model_name: DFN
noise_sigma_V: 0.002
seed: 20261224
truth_scale_factors:
  Maximum concentration in positive electrode [mol.m-3]: 0.95
  Initial concentration in positive electrode [mol.m-3]: 1.05
  Positive particle diffusivity [m2.s-1]: 1.10
stage_b:
  name: thermodynamic_low_rate
  steps: ["Discharge at C/20 for 14400 s"]
  fit_parameters:
    - Maximum concentration in positive electrode [mol.m-3]
    - Initial concentration in positive electrode [mol.m-3]
  bounds_scale: [0.7, 1.3]
  multi_start:
    - [1.0, 1.0]
  maxiter: 6
stage_c:
  name: gitt_transport
  gitt:
    current_A: 1.0
    pulse_duration_s: 120.0
    rest_duration_s: 180.0
    n_pulses: 2
    period_s: 30.0
    initial_soc: 0.20
  positive_parameter: Positive particle diffusivity [m2.s-1]
  negative_control_parameter: Negative particle diffusivity [m2.s-1]
  scale_bounds: [0.1, 10.0]
  multi_start:
    - [1.0]
  max_nfev: 60
stage_d:
  held_out:
    - name: "1C"
      steps: ["Discharge at 1C for 300 s"]
    - name: "2C"
      steps: ["Discharge at 2C for 150 s"]
  tolerance: 0.99
"""


@pytest.mark.integration
@pytest.mark.slow
def test_staged_fit_end_to_end(tmp_path: Path) -> None:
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
        timeout=900,
    )
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"

    report_path = out_dir / "staged_fit_smoke" / "report.json"
    assert report_path.is_file()
    report = json.loads(report_path.read_text(encoding="utf-8"))

    # Stage A: geometry fixed, never fitted
    fixed = report["stage_a"]["fixed_geometry"]
    assert fixed, "expected at least one fixed geometry parameter"
    assert all(e["decision"] == "FIX" for e in fixed)
    assert all(e["value"] is not None for e in fixed)

    # Stage B: both thermodynamic parameters estimated
    fitted_b = report["stage_b"]["fitted_values"]
    assert set(fitted_b) == {
        "Maximum concentration in positive electrode [mol.m-3]",
        "Initial concentration in positive electrode [mol.m-3]",
    }
    assert report["stage_b"]["fit"]["final_cost"] >= 0.0

    # Stage C: positive + negative diffusivity scale fits reported, using the
    # thermo-insensitive rest-relaxation observable
    assert "rest-relaxation" in report["stage_c"]["observable"]
    assert report["stage_c"]["n_feature_points"] > 0
    for key in ("positive_fit", "negative_control_fit"):
        fit = report["stage_c"][key]
        assert fit["truth_scale"] > 0.0
        assert fit["estimate_scale"] > 0.0
        assert fit["success"] is True
        # multi-start spread reported so an unpinned parameter is visible (rule 7)
        assert fit["multi_start_spread_ratio"] is not None
        assert fit["multi_start_spread_ratio"] >= 1.0
    # D_neg is not offset in truth (fix-insensitive-params design) -> nominal 1.0
    assert report["stage_c"]["negative_control_fit"]["truth_scale"] == 1.0

    # Stage D: three arms + verdicts, all finite RMSE
    arms = report["stage_d"]["arms"]
    assert set(arms) == {"baseline", "staged", "staged_plus_unobservable"}
    for arm in arms.values():
        assert arm["mean_rmse_V"] >= 0.0
        assert all(v == v for v in arm["rmse_V"].values())  # finite
    verdicts = report["stage_d"]["verdicts"]
    assert isinstance(verdicts["prediction_reproduced"], bool)
    assert isinstance(verdicts["sensitive_improves_held_out"], bool)
    assert isinstance(verdicts["unobservable_adds_nothing"], bool)

    # Labelled synthetic throughout
    assert "SYNTHETIC" in report["label"]
    assert report["environment"]["pybamm_version"]
