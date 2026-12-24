"""Integration test: a small end-to-end ±5% OAT screen (3 params, 1 condition).

Runs the real benchmark entry point on a short protocol and checks that the
report is structurally complete, the duplicate-baseline noise control is
exactly zero (the DFN solve is deterministic) and every screened parameter
returns a finite elasticity.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = REPO_ROOT / "benchmarks" / "sensitivity" / "oat_screen.py"

CONFIG = """
run_id: sensitivity_smoke
description: integration smoke screen (short protocol, 3 parameters)
model_name: DFN
parameter_set: Chen2020
rel_perturbation: 0.05
noise_control: true
conditions:
  - name: "1C"
    steps: ["Discharge at 1C for 60 s"]
    t_query: [5.0, 55.0, 6]
study_parameters:
  - name: Negative particle diffusivity [m2.s-1]
    kind: scalar
  - name: Positive particle diffusivity [m2.s-1]
    kind: scalar
  - name: Electrolyte diffusivity [m2.s-1]
    kind: function
"""


@pytest.mark.integration
@pytest.mark.slow
def test_oat_screen_end_to_end(tmp_path: Path) -> None:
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

    report_path = out_dir / "sensitivity_smoke" / "report.json"
    assert report_path.is_file()
    report = json.loads(report_path.read_text(encoding="utf-8"))

    block = report["per_condition"]["1C"]
    assert block["errors"] == {}
    # duplicate-baseline control must be exactly zero for a deterministic solve
    assert block["noise_control"]["max_abs"] == 0.0

    for name in (
        "Negative particle diffusivity [m2.s-1]",
        "Positive particle diffusivity [m2.s-1]",
        "Electrolyte diffusivity [m2.s-1]",
    ):
        value = block["mean_abs_elasticity"][name]
        assert value is not None, f"no elasticity for {name}"
        assert value == value and value != float("inf")  # finite

    combined = report["combined"]
    assert len(combined["ranked_parameters"]) == 3
    assert combined["excluded_partial"] == []
    assert report["environment"]["pybamm_version"]

    # figures (optional, but generated on this env)
    for figure in ("sensitivity_ranking.png", "sensitivity_heatmap.png",
                   "sensitivity_correlation.png"):
        assert (out_dir / "sensitivity_smoke" / figure).is_file()
