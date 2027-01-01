"""Hermetic TEC feasibility plumbing tests using a SYNTHETIC placeholder fixture.

The local Warwick TEC LG M50 archive is gitignored, so the real-data tests in
``test_tec_feasibility.py`` stay skipped in CI. This module exercises only the
CSV parser, archive-manifest verification and feasibility metric plumbing on a
synthetic placeholder CSV (``tests/fixtures/tec_feasibility/``). It contains no
experimental data and asserts no physical/electrochemical parameter values.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/v03/run_tec_feasibility.py"
CONFIG = ROOT / "configs/v03/tec_feasibility.yaml"
SYNTHETIC_CSV = (
    ROOT / "tests/fixtures/tec_feasibility/SYNTHETIC_placeholder_discharge.csv"
)

_spec = importlib.util.spec_from_file_location("run_tec_feasibility_v03_synth", SCRIPT)
assert _spec and _spec.loader
MOD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(MOD)


def test_parse_synthetic_placeholder_csv_without_local_archive() -> None:
    parsed = MOD.parse_discharge_csv(
        SYNTHETIC_CSV,
        cycle="1",
        status="DCH",
        diagnostic_temperature_channel="LogTempMid",
    )
    assert parsed["metadata"]["Dataset"] == "SYNTHETIC_TEC_PARSER_FIXTURE"
    assert parsed["metadata"]["Battery Name"] == "SYNTHETIC-PLACEHOLDER-CELL"
    assert parsed["n_rows"] == 3
    assert parsed["n_duplicate_timestamps"] == 1
    assert parsed["time_s"][0] == 0.0
    assert np.all(np.diff(parsed["time_s"]) > 0)
    assert np.all(parsed["current_A"] < 0)
    assert parsed["temperature_channel"] == "LogTempMid"
    assert parsed["temp_max_C"] == pytest.approx(26.5)
    assert parsed["temperature_channel_stats"]["LogTempMid"]["min_C"] == pytest.approx(
        25.0
    )
    assert "LogTemp001" in parsed["temperature_channel_stats"]


def test_synthetic_parse_feeds_metric_plumbing() -> None:
    parsed = MOD.parse_discharge_csv(SYNTHETIC_CSV)
    voltage = MOD.voltage_metrics(
        parsed["time_s"],
        parsed["voltage_V"],
        parsed["time_s"],
        parsed["voltage_V"],
    )
    assert voltage["voltage_rmse_mV"] == pytest.approx(0.0, abs=1e-12)
    assert voltage["coverage_fraction"] == pytest.approx(1.0)
    temperature = MOD.temperature_metrics(
        parsed["time_s"],
        parsed["temperature_C"],
        parsed["time_s"],
        parsed["temperature_C"] + 273.15,
    )
    assert temperature["temperature_rmse_K"] == pytest.approx(0.0, abs=1e-12)


def test_verify_dataset_archive_with_synthetic_manifest(tmp_path: Path) -> None:
    archive = tmp_path / "archive"
    archive.mkdir()
    fixture_copy = archive / SYNTHETIC_CSV.name
    fixture_copy.write_bytes(SYNTHETIC_CSV.read_bytes())
    digest = hashlib.sha256(fixture_copy.read_bytes()).hexdigest()
    manifest_path = tmp_path / "synthetic_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "dataset_id": "SYNTHETIC_placeholder",
                "files": [{"file": SYNTHETIC_CSV.name, "sha256": digest}],
            }
        ),
        encoding="utf-8",
    )
    manifest, verified = MOD.verify_dataset_archive(manifest_path, archive)
    assert manifest["dataset_id"] == "SYNTHETIC_placeholder"
    assert len(verified) == 1
    assert verified[0]["verified_sha256"] == digest

    fixture_copy.write_bytes(fixture_copy.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="sha256 mismatch"):
        MOD.verify_dataset_archive(manifest_path, archive)


def test_config_guardrails_without_local_archive() -> None:
    assert MOD.load_config(CONFIG)["status"] == "forward_simulation_feasibility_only"
