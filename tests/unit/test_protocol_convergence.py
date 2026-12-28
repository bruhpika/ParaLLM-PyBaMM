"""Unit tests for the protocol-convergence gate (no PyBaMM solve).

Covers: config loading, exact protocol agreement with the committed
configs/p2/staged_fit_extension.yaml, pass/weak/fail verdict logic, the
mesh_60 gate, threshold immutability in the report, the config-path guard
and the SYNTHETIC/scope flags. Pure configuration/logic tests only — the
numerical study itself lives in benchmarks/.
"""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
from typing import Any

import pytest
import yaml

pytest.importorskip("pybamm")

REPO_ROOT = Path(__file__).resolve().parents[2]
BENCH = REPO_ROOT / "benchmarks" / "sensitivity" / "protocol_convergence.py"
PROTOCOL_CONFIG = REPO_ROOT / "configs" / "p2" / "protocol_convergence.yaml"
STAGED_CONFIG = REPO_ROOT / "configs" / "p2" / "staged_fit_extension.yaml"


def load_module():
    spec = importlib.util.spec_from_file_location("protocol_convergence_bench", BENCH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def mod():
    return load_module()


@pytest.fixture(scope="module")
def cfg(mod) -> dict[str, Any]:
    return mod.load_config(PROTOCOL_CONFIG)


@pytest.fixture(scope="module")
def staged() -> dict[str, Any]:
    return yaml.safe_load(STAGED_CONFIG.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# config loading and declared values
# ---------------------------------------------------------------------------
def test_config_loads_with_required_keys(cfg: dict[str, Any]) -> None:
    assert cfg["run_id"] == "protocol_convergence_staged_extension"
    assert cfg["model_name"] == "DFN"
    assert cfg["parameter_set"] == "Chen2020"
    assert cfg["source_staged_config"] == "configs/p2/staged_fit_extension.yaml"
    assert cfg["seed"] == 20261226
    assert float(cfg["noise_sigma_V"]) == 0.002
    assert float(cfg["noise_sigma_Z_Ohm"]) == 1.0e-4
    assert cfg["reference_level"] == "reference"
    assert float(cfg["weak_multiplier"]) == 2.0
    assert cfg["description"]


def test_levels_match_declared_numerics(cfg: dict[str, Any]) -> None:
    levels = {str(level["name"]): level for level in cfg["levels"]}
    assert list(levels) == ["default", "mesh_60", "reference"]
    assert levels["default"]["var_pts"] is None
    assert levels["default"]["rtol"] is None
    assert levels["default"]["atol"] is None
    expected_60 = {"x_n": 60, "x_s": 60, "x_p": 60, "r_n": 60, "r_p": 60}
    expected_80 = {"x_n": 80, "x_s": 80, "x_p": 80, "r_n": 80, "r_p": 80}
    assert levels["mesh_60"]["var_pts"] == expected_60
    assert float(levels["mesh_60"]["rtol"]) == 1.0e-4
    assert float(levels["mesh_60"]["atol"]) == 1.0e-6
    assert levels["reference"]["var_pts"] == expected_80
    assert float(levels["reference"]["rtol"]) == 1.0e-8
    assert float(levels["reference"]["atol"]) == 1.0e-8


def test_thresholds_match_declared_values(cfg: dict[str, Any]) -> None:
    assert cfg["thresholds"] == {
        "trace_rmse_mV": 0.5,
        "trace_max_abs_mV": 2.0,
        "gitt_feature_rmse_mV": 0.5,
        "gitt_feature_max_abs_mV": 2.0,
        "eis_rmse_Ohm": 5.0e-5,
        "eis_max_abs_Ohm": 2.0e-4,
    }


# ---------------------------------------------------------------------------
# conditions must match the exact staged-extension protocols
# ---------------------------------------------------------------------------
def _assert_trace_matches(condition: dict[str, Any], staged_cond: dict[str, Any]) -> None:
    assert condition["kind"] == "trace"
    assert condition["steps"] == staged_cond["steps"]
    assert condition["t_query"] == staged_cond["t_query"]


def test_conditions_match_staged_protocols(
    cfg: dict[str, Any], staged: dict[str, Any]
) -> None:
    conditions = {str(c["name"]): c for c in cfg["conditions"]}
    kinds = [str(c.get("kind", "trace")) for c in cfg["conditions"]]
    assert len(cfg["conditions"]) == 13  # 11 trace + 1 gitt + 1 eis
    assert kinds.count("trace") == 11
    assert kinds.count("gitt") == 1
    assert kinds.count("eis") == 1

    # Stage B — C/20 thermodynamics
    stage_b = staged["stage_b_thermodynamics"]["conditions"][0]
    assert stage_b["name"] in conditions
    _assert_trace_matches(conditions[stage_b["name"]], stage_b)

    # Stage D — 3C kinetics trace
    stage_d = staged["stage_d_kinetics"]["conditions"][0]
    assert stage_d["name"] in conditions
    _assert_trace_matches(conditions[stage_d["name"]], stage_d)

    # Stage E / Stage F — multi-rate traces
    for stage_key in ("stage_e_electrolyte_transport", "stage_f_microstructure"):
        for staged_cond in staged[stage_key]["conditions"]:
            assert staged_cond["name"] in conditions
            _assert_trace_matches(conditions[staged_cond["name"]], staged_cond)

    # Stage G — held-out traces (names verbatim: "0.5C", "1C", "2C")
    for staged_cond in staged["stage_g_held_out"]["held_out"]:
        assert staged_cond["name"] in conditions
        _assert_trace_matches(conditions[staged_cond["name"]], staged_cond)


def test_gitt_condition_matches_staged(cfg: dict[str, Any], staged: dict[str, Any]) -> None:
    gitt_conditions = [c for c in cfg["conditions"] if c.get("kind") == "gitt"]
    assert len(gitt_conditions) == 1
    staged_gitt = staged["stage_c_particle_transport"]["gitt"]
    for key in (
        "current_A",
        "pulse_duration_s",
        "rest_duration_s",
        "n_pulses",
        "period_s",
        "initial_soc",
    ):
        assert gitt_conditions[0][key] == staged_gitt[key]


def test_eis_condition_matches_staged(
    mod, cfg: dict[str, Any], staged: dict[str, Any]
) -> None:
    eis_conditions = [c for c in cfg["conditions"] if c.get("kind") == "eis"]
    assert len(eis_conditions) == 1
    staged_eis = staged["stage_d_kinetics"]["eis"]
    assert eis_conditions[0]["frequencies_Hz"] == staged_eis["frequencies_Hz"]
    assert eis_conditions[0]["initial_soc"] == staged_eis["initial_soc"]
    assert eis_conditions[0]["noise_sigma_Z_Ohm"] == staged_eis["noise_sigma_Z_Ohm"]
    # Exact staged frequency count: [1e-2, 1e4, 40] -> 40 log-spaced points.
    frequencies = mod.parse_freq_grid(eis_conditions[0]["frequencies_Hz"])
    assert frequencies.size == 40


# ---------------------------------------------------------------------------
# verdict logic: pass / weak / fail / error
# ---------------------------------------------------------------------------
def _thresholds() -> dict[str, float]:
    return {
        "trace_rmse_mV": 0.5,
        "trace_max_abs_mV": 2.0,
        "gitt_feature_rmse_mV": 0.5,
        "gitt_feature_max_abs_mV": 2.0,
        "eis_rmse_Ohm": 5.0e-5,
        "eis_max_abs_Ohm": 2.0e-4,
    }


def test_classify_metrics_pass_weak_fail(mod) -> None:
    th = _thresholds()
    weak = 2.0
    # trace
    assert mod.classify_metrics(
        {"rmse_mV": 0.1, "max_abs_mV": 1.0}, "trace", th, weak
    ) == "pass"
    assert mod.classify_metrics(
        {"rmse_mV": 0.9, "max_abs_mV": 3.0}, "trace", th, weak
    ) == "weak"
    assert mod.classify_metrics(
        {"rmse_mV": 2.0, "max_abs_mV": 1.0}, "trace", th, weak
    ) == "fail"
    # gitt: all four metrics (trace + features) must be within bounds
    assert mod.classify_metrics(
        {
            "rmse_mV": 0.1,
            "max_abs_mV": 1.0,
            "feature_rmse_mV": 0.9,
            "feature_max_abs_mV": 3.0,
        },
        "gitt",
        th,
        weak,
    ) == "weak"
    assert mod.classify_metrics(
        {
            "rmse_mV": 0.1,
            "max_abs_mV": 1.0,
            "feature_rmse_mV": 1.5,
            "feature_max_abs_mV": 1.0,
        },
        "gitt",
        th,
        weak,
    ) == "fail"
    # eis (Ohm thresholds)
    assert mod.classify_metrics(
        {"rmse_Ohm": 1.0e-5, "max_abs_Ohm": 1.0e-4}, "eis", th, weak
    ) == "pass"
    assert mod.classify_metrics(
        {"rmse_Ohm": 8.0e-5, "max_abs_Ohm": 3.0e-4}, "eis", th, weak
    ) == "weak"
    assert mod.classify_metrics(
        {"rmse_Ohm": 2.0e-4, "max_abs_Ohm": 1.0e-4}, "eis", th, weak
    ) == "fail"
    # missing / non-finite metrics are errors, never silent passes
    assert mod.classify_metrics({"rmse_mV": 0.1}, "trace", th, weak) == "error"
    assert mod.classify_metrics(None, "trace", th, weak) == "error"
    assert mod.classify_metrics(
        {"rmse_mV": float("nan"), "max_abs_mV": 1.0}, "trace", th, weak
    ) == "error"


# ---------------------------------------------------------------------------
# gate logic: mesh_60_converged only on all-pass at mesh_60
# ---------------------------------------------------------------------------
def _metrics(kind: str, verdict: str) -> dict[str, float] | None:
    if verdict == "error":
        return None
    table: dict[str, dict[str, dict[str, float]]] = {
        "trace": {
            "pass": {"rmse_mV": 0.1, "max_abs_mV": 1.0},
            "weak": {"rmse_mV": 0.9, "max_abs_mV": 3.0},
            "fail": {"rmse_mV": 2.0, "max_abs_mV": 1.0},
        },
        "gitt": {
            "pass": {
                "rmse_mV": 0.1,
                "max_abs_mV": 1.0,
                "feature_rmse_mV": 0.1,
                "feature_max_abs_mV": 1.0,
            },
            "weak": {
                "rmse_mV": 0.9,
                "max_abs_mV": 3.0,
                "feature_rmse_mV": 0.9,
                "feature_max_abs_mV": 3.0,
            },
            "fail": {
                "rmse_mV": 0.1,
                "max_abs_mV": 1.0,
                "feature_rmse_mV": 1.5,
                "feature_max_abs_mV": 1.0,
            },
        },
        "eis": {
            "pass": {"rmse_Ohm": 1.0e-5, "max_abs_Ohm": 1.0e-4},
            "weak": {"rmse_Ohm": 8.0e-5, "max_abs_Ohm": 3.0e-4},
            "fail": {"rmse_Ohm": 2.0e-4, "max_abs_Ohm": 1.0e-4},
        },
    }
    return dict(table[kind][verdict])


def _results(
    cfg: dict[str, Any], verdict_for
) -> dict[str, Any]:
    results: dict[str, Any] = {}
    for condition in cfg["conditions"]:
        kind = str(condition.get("kind", "trace"))
        levels: dict[str, Any] = {}
        for level in cfg["levels"]:
            level_name = str(level["name"])
            verdict = verdict_for(str(condition["name"]), level_name)
            levels[level_name] = {
                "metrics": _metrics(kind, verdict),
                "error": "boom" if verdict == "error" else None,
                "runtime_s": 0.0,
                "solver_tolerance_applied": kind != "eis",
            }
        results[str(condition["name"])] = {"kind": kind, "levels": levels}
    return results


def test_gate_all_pass_at_mesh_60(mod, cfg: dict[str, Any]) -> None:
    verdicts = mod.build_verdicts(cfg, _results(cfg, lambda c, level: "pass"))
    assert verdicts["gate_level"] == "mesh_60"
    assert verdicts["gate_level_present"] is True
    assert verdicts["mesh_60_converged"] is True
    assert verdicts["gate_verdict"] == "MESH_60_CONVERGED"
    assert verdicts["solver_tolerance_assessed"] is False
    assert verdicts["eis_comparison"] == "mesh_only"
    assert verdicts["per_level"]["mesh_60"]["n_pass"] == 13
    assert verdicts["per_level"]["mesh_60"]["all_pass"] is True


def test_gate_weak_at_mesh_60_is_unresolved(mod, cfg: dict[str, Any]) -> None:
    verdicts = mod.build_verdicts(
        cfg,
        _results(
            cfg,
            lambda c, level: "weak" if level == "mesh_60" else "pass",
        ),
    )
    assert verdicts["mesh_60_converged"] is False
    assert verdicts["gate_verdict"] == "UNRESOLVED_MESH_NOT_CONVERGED"
    assert verdicts["per_level"]["mesh_60"]["n_weak"] == 13
    assert verdicts["per_level"]["default"]["all_pass"] is True


def test_gate_fail_or_error_at_mesh_60_is_unresolved(
    mod, cfg: dict[str, Any]
) -> None:
    fail_verdicts = mod.build_verdicts(
        cfg,
        _results(
            cfg,
            lambda c, level: "fail" if (c == "C20_thermo" and level == "mesh_60")
            else "pass",
        ),
    )
    assert fail_verdicts["mesh_60_converged"] is False
    assert fail_verdicts["gate_verdict"] == "UNRESOLVED_MESH_NOT_CONVERGED"
    assert fail_verdicts["per_level"]["mesh_60"]["n_fail"] == 1

    error_verdicts = mod.build_verdicts(
        cfg,
        _results(
            cfg,
            lambda c, level: "error" if (c == "EIS_stage_d" and level == "mesh_60")
            else "pass",
        ),
    )
    assert error_verdicts["mesh_60_converged"] is False
    assert error_verdicts["gate_verdict"] == "UNRESOLVED_MESH_NOT_CONVERGED"
    assert error_verdicts["per_level"]["mesh_60"]["n_error"] == 1


def test_gate_level_absent_is_unresolved(mod, cfg: dict[str, Any]) -> None:
    cfg_no_gate = copy.deepcopy(cfg)
    cfg_no_gate["levels"] = [
        level for level in cfg_no_gate["levels"] if str(level["name"]) != "mesh_60"
    ]
    verdicts = mod.build_verdicts(
        cfg_no_gate, _results(cfg_no_gate, lambda c, level: "pass")
    )
    assert verdicts["gate_level_present"] is False
    assert verdicts["mesh_60_converged"] is False
    assert verdicts["gate_verdict"] == "UNRESOLVED_MESH_NOT_CONVERGED"


# ---------------------------------------------------------------------------
# report assembly: thresholds immutable, SYNTHETIC label, scope flags
# ---------------------------------------------------------------------------
def _report(mod, cfg: dict[str, Any]) -> dict[str, Any]:
    return mod.assemble_report(
        cfg,
        config_path="configs/p2/protocol_convergence.yaml",
        config_sha256="0" * 64,
        results={},
        verdicts={},
        environment={"python": "3.x", "pybamm_version": "26.8.0.0", "packages": {}},
        runtime_s=0.0,
    )


def test_thresholds_immutable_in_report(mod, cfg: dict[str, Any]) -> None:
    cfg_copy = copy.deepcopy(cfg)
    report = _report(mod, cfg_copy)
    declared = yaml.safe_load(PROTOCOL_CONFIG.read_text(encoding="utf-8"))[
        "thresholds"
    ]
    assert report["thresholds"] == declared
    # Mutating the live config after assembly must not touch the report.
    cfg_copy["thresholds"]["trace_rmse_mV"] = 999.0
    cfg_copy["thresholds"]["eis_rmse_Ohm"] = 999.0
    assert report["thresholds"]["trace_rmse_mV"] == 0.5
    assert report["thresholds"]["eis_rmse_Ohm"] == 5.0e-5


def test_report_synthetic_label_and_scope_flags(mod, cfg: dict[str, Any]) -> None:
    report = _report(mod, cfg)
    assert report["label"].startswith("SYNTHETIC")
    assert report["synthetic_only"] is True
    assert report["experimental_validation_claimed"] is False
    assert report["identifiability_proven"] is False
    assert report["registry_values_written"] is False
    assert report["dossier_decisions_changed"] is False
    assert report["scope_flags"] == {
        "synthetic_only": True,
        "experimental_validation_claimed": False,
        "identifiability_proven": False,
        "registry_values_written": False,
        "dossier_decisions_changed": False,
    }
    note = report["scientific_note"]
    assert "rule 7" in note and "rule 8" in note
    assert report["config_path"] == "configs/p2/protocol_convergence.yaml"


# ---------------------------------------------------------------------------
# config path guard
# ---------------------------------------------------------------------------
def test_guard_rejects_path_outside_repo(mod, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="outside the repository"):
        mod.resolve_config_path(tmp_path / "cfg.yaml")


def test_guard_rejects_temp_directories(mod) -> None:
    with pytest.raises(ValueError, match="temp directory"):
        mod.resolve_config_path(REPO_ROOT / "tmp" / "cfg.yaml")
    with pytest.raises(ValueError, match="temp directory"):
        mod.resolve_config_path(REPO_ROOT / "results" / "temp" / "cfg.yaml")


def test_guard_accepts_committed_config(mod) -> None:
    resolved = mod.resolve_config_path(PROTOCOL_CONFIG)
    assert resolved == PROTOCOL_CONFIG.resolve()
    assert resolved.is_file()


def test_main_fails_fast_before_creating_out_dir(mod, tmp_path: Path) -> None:
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="outside the repository"):
        mod.main(["--config", str(tmp_path / "cfg.yaml"), "--out", str(out)])
    assert not out.exists()
