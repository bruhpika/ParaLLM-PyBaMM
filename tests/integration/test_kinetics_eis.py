"""Integration smoke: EIS-kinetics method comparison (SYNTHETIC only)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "benchmarks" / "sensitivity" / "kinetics_eis.py"

CONFIG = """
run_id: kinetics_eis_smoke
parameter_set: Chen2020
model_name: DFN
seed: 20261226
noise_sigma_Z_Ohm: 1.0e-4
noise_sigma_V: 0.002
truth_scale_factors:
  Positive electrode exchange-current density [A.m-2]: 1.20
  Negative electrode exchange-current density [A.m-2]: 0.85
eis:
  frequencies_Hz: [1.0e-1, 1.0e+3, 8]
  initial_soc: 0.5
trace:
  steps: ["Discharge at 3C for 30 s"]
  t_query: [0.0, 30.0, 11]
bounds_scale: [0.5, 2.0]
multi_start:
  - [1.0, 1.0]
max_nfev: 2
arms: [trace_3c, eis, eis_plus_trace]
"""


@pytest.mark.integration
@pytest.mark.slow
def test_kinetics_eis_smoke(tmp_path: Path) -> None:
    cfg = tmp_path / "cfg.yaml"
    cfg.write_text(CONFIG, encoding="utf-8")
    out = tmp_path / "out"
    proc = subprocess.run(
        [sys.executable, str(BENCH), "--config", str(cfg), "--out", str(out)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=600,
    )
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    report = json.loads((out / "kinetics_eis_smoke" / "report.json").read_text(encoding="utf-8"))
    assert report["label"].startswith("SYNTHETIC")
    arms = report["arms"]
    assert set(arms) == {"trace_3c", "eis", "eis_plus_trace"}
    for arm in arms.values():
        rec = arm["recovery"]
        assert len(rec) == 2
        assert arm["max_abs_correlation"] >= 0
        assert arm["condition_number"] > 0
    v = report["verdicts"]
    assert isinstance(v["eis_reduces_correlation"], bool)
    assert isinstance(v["eis_plus_trace_reduces_further"], bool)
    manifest = json.loads((out / "kinetics_eis_smoke" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["scope_flags"]["synthetic_only"] is True
    assert manifest["scope_flags"]["registry_values_written"] is False
