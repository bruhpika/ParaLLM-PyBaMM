"""Unit tests for the TEC LG M50 forward-feasibility helpers and artifacts."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/v03/run_tec_feasibility.py"
CONFIG = ROOT / "configs/v03/tec_feasibility.yaml"
REPORT = ROOT / "results/v03/tec_feasibility/report.json"
MANIFEST = ROOT / "results/v03/tec_feasibility/manifest.json"
SUMMARY = ROOT / "results/v03/tec_feasibility/summary.md"
ARCHIVE = ROOT / "data/experimental/tec_lgm50_2021"
pytestmark = pytest.mark.skipif(
    not (ARCHIVE / "Cell781_0p1C_25degC.csv").is_file(),
    reason="TEC LG M50 raw archive not present (gitignored local data)",
)

_spec = importlib.util.spec_from_file_location("run_tec_feasibility_v03", SCRIPT)
assert _spec and _spec.loader
MOD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(MOD)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_parse_discharge_csv_cycle1_cell785() -> None:
    parsed = MOD.parse_discharge_csv(
        ARCHIVE / "Cell785_0p5C_25degC.csv",
        cycle="1",
        status="DCH",
        diagnostic_temperature_channel="LogTempMid",
    )
    assert parsed["metadata"]["Battery Name"] == "LG M50"
    assert parsed["n_rows"] == len(parsed["time_s"])
    assert parsed["time_s"][0] == 0.0
    assert np.all(np.diff(parsed["time_s"]) > 0)
    assert np.all(parsed["current_A"] < 0)
    assert abs(parsed["median_current_A"] + 2.5) < 0.01
    assert abs(parsed["capacity_exp_Ah"] - 4.842) < 0.01
    assert parsed["temperature_channel"] == "LogTempMid"
    assert abs(parsed["temp_max_C"] - 29.2) < 0.05
    assert parsed["temperature_channel_stats"]["LogTempMid"]["max_C"] == pytest.approx(
        29.2, abs=0.05
    )


def test_parse_collapses_duplicate_timestamps_and_keeps_last_row() -> None:
    parsed = MOD.parse_discharge_csv(
        ARCHIVE / "Cell789_1C_25degC.csv",
        cycle="1",
        status="DCH",
        diagnostic_temperature_channel="LogTempMid",
    )
    assert parsed["n_duplicate_timestamps"] > 0
    assert np.all(np.diff(parsed["time_s"]) > 0)
    assert parsed["temperature_channel"] == "LogTempMid"
    assert abs(parsed["temp_max_C"] - 33.6) < 0.05
    # Single-channel files are not substituted for the cell-mid channel.
    other = MOD.parse_discharge_csv(
        ARCHIVE / "Cell790_1C_25degC.csv",
        cycle="1",
        status="DCH",
        diagnostic_temperature_channel="LogTempMid",
    )
    assert other["temperature_channel"] is None
    assert other["temperature_C"] is None
    assert other["temp_max_C"] is None
    assert "LogTemp001" in other["temperature_channel_stats"]
    assert abs(other["temperature_channel_stats"]["LogTemp001"]["max_C"] - 37.3) < 0.1


def test_parse_rejects_missing_cycle_and_bad_cycle() -> None:
    with pytest.raises(ValueError):
        MOD.parse_discharge_csv(
            ARCHIVE / "Cell796_2C_25degC.csv", cycle="2", status="DCH"
        )
    with pytest.raises(ValueError):
        MOD.parse_discharge_csv(
            ARCHIVE / "Cell796_2C_25degC.csv", cycle="1", status="NOPE"
        )


def test_verify_dataset_archive_checks_hashes(tmp_path: Path) -> None:
    manifest_path = ROOT / "data/registry/dataset_tec_lgm50_2021.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    ok = tmp_path / "archive"
    ok.mkdir()
    for entry in manifest["files"]:
        (ok / entry["file"]).write_bytes(
            (ARCHIVE / entry["file"]).read_bytes()
        )
    verified_manifest, verified = MOD.verify_dataset_archive(manifest_path, ok)
    assert verified_manifest["dataset_id"] == "tec_lgm50_2021"
    assert len(verified) == 16

    bad_file = ok / manifest["files"][0]["file"]
    bad_file.write_bytes(bad_file.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="sha256 mismatch"):
        MOD.verify_dataset_archive(manifest_path, ok)


def test_voltage_and_temperature_metrics() -> None:
    t_exp = np.array([0.0, 10.0, 20.0, 30.0])
    v_exp = np.array([4.0, 3.9, 3.8, 3.7])
    t_sim = np.array([0.0, 5.0, 10.0, 15.0, 20.0])
    v_sim = np.array([4.0, 4.0, 3.9, 3.9, 3.8])
    m = MOD.voltage_metrics(t_exp, v_exp, t_sim, v_sim)
    assert m["n_points"] == 3
    assert m["t_window_end_s"] == 20.0
    assert m["coverage_fraction"] == pytest.approx(20.0 / 30.0)
    assert m["voltage_rmse_mV"] == pytest.approx(0.0, abs=1e-12)
    assert m["voltage_max_abs_mV"] == pytest.approx(0.0, abs=1e-12)
    assert m["voltage_mean_bias_mV"] == pytest.approx(0.0, abs=1e-12)

    shifted = MOD.voltage_metrics(t_exp, v_exp, t_sim, v_sim + 0.01)
    assert shifted["voltage_rmse_mV"] == pytest.approx(10.0)
    assert shifted["voltage_mean_bias_mV"] == pytest.approx(10.0)

    temp = MOD.temperature_metrics(
        t_exp,
        np.array([25.0, 26.0, 27.0, 28.0]),
        t_sim,
        np.array([298.15, 298.15, 298.15, 298.15, 298.15]),
    )
    assert temp["temperature_sim_max_C"] == pytest.approx(25.0)
    assert temp["temperature_exp_max_C"] == pytest.approx(28.0)
    assert temp["temperature_rmse_K"] > 0

    agg = MOD.aggregate_cell_metrics(
        {"a": {"voltage_rmse_mV": 1.0}, "b": {"voltage_rmse_mV": 3.0}}
    )
    assert agg["voltage_rmse_mV"]["mean"] == pytest.approx(2.0)
    assert agg["voltage_rmse_mV"]["n"] == 2
    assert agg["voltage_rmse_mV"]["std"] == pytest.approx(np.sqrt(2.0))


def test_config_guardrails_reject_fitting_and_validation(tmp_path: Path) -> None:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    ok = tmp_path / "ok.yaml"
    ok.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    assert MOD.load_config(ok)["status"] == "forward_simulation_feasibility_only"

    for key, bad_value in (
        ("fitting_authorized", True),
        ("validation_claimed", True),
        ("parameter_writes", True),
    ):
        modified = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
        modified["scientific_scope"][key] = bad_value
        path = tmp_path / f"bad_{key}.yaml"
        path.write_text(yaml.safe_dump(modified), encoding="utf-8")
        with pytest.raises(ValueError):
            MOD.load_config(path)


def test_committed_artifacts_are_clearly_feasibility_only() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    summary = SUMMARY.read_text(encoding="utf-8").lower()
    assert report["status"] == "forward_simulation_feasibility_only"
    assert "zero parameter fitting" in report["scientific_note"].lower()
    assert "no validation claim" in report["scientific_note"].lower()
    assert report["dataset"]["archive_integrity_verified"] is True
    assert report["dataset"]["n_files_verified"] == 16
    assert report["dataset"]["n_files_with_diagnostic_temperature_channel"] == 4
    assert set(report["models"]) == {
        "chen2020_isothermal",
        "oregan2022_isothermal",
        "oregan2022_lumped_thermal",
    }
    for rate in ("C/10", "C/2", "1C", "2C"):
        assert report["dataset"]["rates"][rate]["n_cells"] == 4
        for model in report["models"].values():
            assert rate in model["rates"]
            sim = model["rates"][rate]["simulation"]
            assert sim["parameter_set_modified"] is False
            assert sim["numerics"]["solver"] == "IDAKLUSolver"
            assert sim["numerics"]["var_pts_overrides"]["x_n"] == 60
            assert np.isfinite(
                model["rates"][rate]["aggregate"]["voltage_rmse_mV"]["mean"]
            )
    assert manifest["scope_flags"] == {
        "forward_simulation_feasibility_only": True,
        "parameter_fitting_performed": False,
        "parameter_writes_performed": False,
        "validation_claimed": False,
        "split_executed": False,
    }
    for filename, digest in manifest["outputs"]["sha256"].items():
        assert _sha(REPORT.parent / filename) == digest
    assert "forward-simulation feasibility only" in summary
    assert "zero parameter fitting" in summary
    assert "no validation claimed" in summary
    assert "split declaration" in summary
