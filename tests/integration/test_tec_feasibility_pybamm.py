"""Integration test: TEC feasibility engine run + one-model smoke script.

Exercises the verified PyBaMM path (Chen2020 isothermal/lumped short discharge)
and runs the script end-to-end into tmp_path with a reduced one-model config.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from pybamm_closed_loop.pybamm_engine import (
    UnknownParameterSetError,
    run_galvanostatic_discharge,
)

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/v03/run_tec_feasibility.py"
CONFIG = ROOT / "configs/v03/tec_feasibility.yaml"
ARCHIVE = ROOT / "data/experimental/tec_lgm50_2021"

_spec = importlib.util.spec_from_file_location("run_tec_feasibility_v03_int", SCRIPT)
assert _spec and _spec.loader
MOD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(MOD)


def test_engine_galvanostatic_discharge_isothermal_and_lumped() -> None:
    iso = run_galvanostatic_discharge(
        "Chen2020",
        current_A=2.5,
        cutoff_V=4.0,
        thermal_option="isothermal",
        var_pts={k: 24 for k in ("x_n", "x_s", "x_p", "r_n", "r_p")},
        rtol=1e-5,
        atol=1e-6,
        output_period_s=5.0,
    )
    assert iso.time_s[0] == 0.0
    assert iso.t_end_s == pytest.approx(iso.time_s[-1])
    assert iso.capacity_Ah == pytest.approx(2.5 * iso.t_end_s / 3600.0)
    assert np.allclose(iso.temperature_K, 298.15)
    assert iso.metadata["effective_thermal_option"] == "isothermal"
    assert iso.metadata["parameter_set_modified"] is False
    assert iso.metadata["numerics"]["var_pts_overrides"]["x_n"] == 24
    assert iso.metadata["numerics"]["solver"] == "IDAKLUSolver"

    lumped = run_galvanostatic_discharge(
        "ORegan2022",
        current_A=2.5,
        cutoff_V=4.0,
        thermal_option="lumped",
        var_pts={k: 24 for k in ("x_n", "x_s", "x_p", "r_n", "r_p")},
        rtol=1e-5,
        atol=1e-6,
        output_period_s=10.0,
    )
    assert lumped.metadata["effective_thermal_option"] == "lumped"
    assert lumped.temperature_K[0] == pytest.approx(298.15)
    assert np.all(lumped.temperature_K >= 298.15 - 1e-9)
    assert lumped.temperature_K.max() > 298.15

    with pytest.raises(UnknownParameterSetError):
        run_galvanostatic_discharge("NotASet", current_A=1.0)
    with pytest.raises(ValueError):
        run_galvanostatic_discharge(
            "Chen2020", current_A=1.0, thermal_option="x-lumped-unknown"
        )
    with pytest.raises(ValueError):
        run_galvanostatic_discharge("Chen2020", current_A=-1.0)


@pytest.mark.skipif(
    not (ARCHIVE / "Cell781_0p1C_25degC.csv").is_file(),
    reason="TEC LG M50 raw archive not present (gitignored local data)",
)
def test_tec_feasibility_script_smoke_single_model(tmp_path: Path) -> None:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    cfg["run_id"] = "tec_feasibility_smoke"
    cfg["rates"] = [
        {"name": "C/2", "current_A": 2.5, "thermal_scope": "near_isothermal"}
    ]
    cfg["models"] = [
        {
            "id": "chen2020_isothermal",
            "label": "Chen2020 DFN isothermal",
            "parameter_set": "Chen2020",
            "model_name": "DFN",
            "thermal_option": "isothermal",
        }
    ]
    cfg["numerics"]["var_pts"] = {
        k: 24 for k in ("x_n", "x_s", "x_p", "r_n", "r_p")
    }
    cfg["numerics"]["rtol"] = 1e-5
    cfg["numerics"]["atol"] = 1e-6
    config_path = tmp_path / "tec_smoke.yaml"
    config_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    out_dir = tmp_path / "out"

    report, out_root = MOD.run(config_path, out_dir, force=True)
    assert out_root == out_dir
    assert report["status"] == "forward_simulation_feasibility_only"
    assert report["dataset"]["n_files_verified"] == 16
    assert report["dataset"]["rates"]["C/2"]["n_cells"] == 4
    assert set(report["models"]) == {"chen2020_isothermal"}
    block = report["models"]["chen2020_isothermal"]["rates"]["C/2"]
    assert block["simulation"]["parameter_set_modified"] is False
    agg = block["aggregate"]
    assert np.isfinite(agg["voltage_rmse_mV"]["mean"])
    assert agg["coverage_fraction"]["mean"] > 0
    assert agg["temperature_rmse_K"]["n"] == 1
    for filename in (
        "report.json",
        "summary.md",
        "manifest.json",
        "tec_voltage.svg",
        "tec_voltage.png",
        "tec_capacity.svg",
        "tec_capacity.png",
    ):
        assert (out_root / filename).is_file(), filename
    manifest = json.loads((out_root / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["scope_flags"]["parameter_fitting_performed"] is False
    assert manifest["scope_flags"]["validation_claimed"] is False
    assert manifest["outputs"]["sha256"]["report.json"]
    summary = (out_root / "summary.md").read_text(encoding="utf-8").lower()
    assert "forward-simulation feasibility only" in summary
    assert "zero parameter fitting" in summary
