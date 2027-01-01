"""Integration test: tiny protocol-convergence gate run (1 trace, 2 levels).

Runs the benchmark entry point end-to-end on a short 1C discharge with the
default and reference levels only, and checks report/manifest structure, the
SYNTHETIC label, scope flags and sha256 hash matching. Numerical verification
only — no fitting, no noise, no PyBaMM parameter write. The gate level
(mesh_60) is intentionally absent from the smoke config, so the gate verdict
must honestly report UNRESOLVED_MESH_NOT_CONVERGED.

The config guard refuses configs outside the repo or in temp-named dirs, so
the smoke config is written inside the repo (regenerable results/ area) and
removed afterwards.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = REPO_ROOT / "benchmarks" / "sensitivity" / "protocol_convergence.py"

SMOKE_DIR = REPO_ROOT / "results" / "sensitivity" / "_smoke"
SMOKE_CONFIG = SMOKE_DIR / "protocol_convergence_smoke.yaml"

CONFIG = """
run_id: protocol_convergence_smoke
description: integration smoke protocol convergence gate
model_name: DFN
parameter_set: Chen2020
source_staged_config: configs/p2/staged_fit_extension.yaml
seed: 20261226
noise_sigma_V: 0.002
noise_sigma_Z_Ohm: 1.0e-4
reference_level: reference
weak_multiplier: 2.0
thresholds:
  trace_rmse_mV: 5.0
  trace_max_abs_mV: 10.0
  gitt_feature_rmse_mV: 5.0
  gitt_feature_max_abs_mV: 10.0
  eis_rmse_Ohm: 1.0e-3
  eis_max_abs_Ohm: 1.0e-3
levels:
  - name: default
    var_pts: null
    rtol: null
    atol: null
  - name: reference
    var_pts: {x_n: 24, x_s: 24, x_p: 24, r_n: 24, r_p: 24}
    rtol: 1.0e-6
    atol: 1.0e-6
conditions:
  - name: smoke_1C
    kind: trace
    steps: ["Discharge at 1C for 30 s"]
    t_query: [1.0, 30.0, 5]
"""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.integration
def test_protocol_convergence_smoke(tmp_path: Path) -> None:
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)
    SMOKE_CONFIG.write_text(CONFIG, encoding="utf-8")
    try:
        out = tmp_path / "results"
        start = time.perf_counter()
        proc = subprocess.run(
            [
                sys.executable,
                str(BENCHMARK),
                "--config",
                str(SMOKE_CONFIG),
                "--out",
                str(out),
            ],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
            timeout=120,
        )
        elapsed = time.perf_counter() - start
        assert proc.returncode == 0, (
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
        assert elapsed < 60.0, f"smoke run took {elapsed:.1f} s"

        report_dir = out / "protocol_convergence_smoke"
        report_path = report_dir / "report.json"
        summary_path = report_dir / "summary.md"
        manifest_path = report_dir / "manifest.json"
        assert report_path.is_file()
        assert summary_path.is_file()
        assert manifest_path.is_file()

        report = json.loads(report_path.read_text(encoding="utf-8"))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        # SYNTHETIC label and scope flags
        assert report["run_id"] == "protocol_convergence_smoke"
        assert report["label"].startswith("SYNTHETIC")
        assert report["synthetic_only"] is True
        assert report["experimental_validation_claimed"] is False
        assert report["identifiability_proven"] is False
        assert report["registry_values_written"] is False
        assert report["dossier_decisions_changed"] is False
        assert "rule 7" in report["scientific_note"]
        assert "rule 8" in report["scientific_note"]

        # config path guard + hash matching
        expected_rel = "results/sensitivity/_smoke/protocol_convergence_smoke.yaml"
        assert report["config_path"] == expected_rel
        assert report["config_sha256"] == _sha256(SMOKE_CONFIG)
        assert manifest["inputs"]["config"]["path"] == expected_rel
        assert manifest["inputs"]["config"]["sha256"] == _sha256(SMOKE_CONFIG)

        # environment provenance
        assert report["environment"]["pybamm_version"]
        assert manifest["pybamm_version"] == report["environment"]["pybamm_version"]
        assert manifest["python_version"] == report["environment"]["python"]

        # results and verdicts
        assert set(report["results"]) == {"smoke_1C"}
        levels = report["results"]["smoke_1C"]["levels"]
        assert set(levels) == {"default", "reference"}
        for entry in levels.values():
            assert entry["error"] is None
            assert entry["metrics"]["rmse_mV"] >= 0.0
        assert levels["reference"]["metrics"]["rmse_mV"] == 0.0
        verdicts = report["verdicts"]
        assert verdicts["reference_level"] == "reference"
        assert set(verdicts["per_level"]) == {"default", "reference"}
        # No mesh_60 level in the smoke config: the gate must say so honestly.
        assert verdicts["gate_level_present"] is False
        assert verdicts["mesh_60_converged"] is False
        assert verdicts["gate_verdict"] == "UNRESOLVED_MESH_NOT_CONVERGED"
        assert verdicts["solver_tolerance_assessed"] is False
        assert verdicts["eis_comparison"] == "mesh_only"
        assert verdicts["per_level"]["reference"]["all_pass"] is True

        # thresholds copied verbatim from the declared config
        declared = yaml.safe_load(CONFIG)["thresholds"]
        assert report["thresholds"] == declared

        # output hashes recorded in the manifest
        assert manifest["outputs"]["report.json"] == _sha256(report_path)
        assert manifest["outputs"]["summary.md"] == _sha256(summary_path)
        assert manifest["scope_flags"]["synthetic_only"] is True
        assert manifest["scope_flags"]["experimental_validation_claimed"] is False
        assert manifest["scope_flags"]["identifiability_proven"] is False
        assert manifest["scope_flags"]["registry_values_written"] is False
        assert manifest["scope_flags"]["dossier_decisions_changed"] is False
        assert set(manifest["files"]) == {
            "report.json",
            "summary.md",
            "manifest.json",
        }
        assert "SYNTHETIC" in summary_path.read_text(encoding="utf-8")
    finally:
        SMOKE_CONFIG.unlink(missing_ok=True)
        with contextlib.suppress(OSError):
            SMOKE_DIR.rmdir()
