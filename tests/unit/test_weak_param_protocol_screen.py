"""Unit tests for the weak-parameter protocol screen (no PyBaMM solve).

Covers: pre-declared config values, local FIM diagnostics (marginal relative
SE, singular values, block aggregation) and the deterministic scoring/ranking
rule. The synthetic numerical study itself lives in benchmarks/.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

import numpy as np
import pytest

pytest.importorskip("yaml")

REPO_ROOT = Path(__file__).resolve().parents[2]
BENCH = REPO_ROOT / "benchmarks" / "sensitivity" / "weak_param_protocol_screen.py"
CONFIG = REPO_ROOT / "configs" / "p2" / "weak_param_protocol_screen.yaml"

WEAK_PARAMS = [
    "Cation transference number",
    "Separator Bruggeman coefficient (electrolyte)",
    "Thermodynamic factor",
    "Electrolyte diffusivity [m2.s-1]",
]


def load_module():
    spec = importlib.util.spec_from_file_location("weak_param_protocol_screen_bench", BENCH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def mod():
    return load_module()


@pytest.fixture(scope="module")
def cfg(mod) -> dict[str, Any]:
    return mod.load_config(CONFIG)


def test_config_declares_precommitted_screen(cfg: dict[str, Any]) -> None:
    assert cfg["run_id"] == "weak_param_protocol_screen"
    assert cfg["extension_config"] == "configs/p2/staged_fit_extension_converged.yaml"
    assert float(cfg["noise_sigma_V"]) == 0.002
    assert cfg["seed"] == 20261226
    assert list(cfg["weak_parameters"]) == WEAK_PARAMS
    assert cfg["numerics"] == {
        "var_pts": {"x_n": 60, "x_s": 60, "x_p": 60, "r_n": 60, "r_p": 60},
        "rtol": 1.0e-4,
        "atol": 1.0e-6,
    }
    assert cfg["scoring_rule"]["primary_metric"] == "max_marginal_relative_se_pct"
    assert cfg["scoring_rule"]["primary_direction"] == "lower_is_better"
    assert cfg["scoring_rule"]["secondary_metric"] == "condition_number"
    names = [str(d["name"]) for d in cfg["designs"]]
    assert names == [
        "cc_baseline",
        "low_soc_pulse_rest",
        "long_relaxation_pulse_rest",
        "combined",
    ]
    for design in cfg["designs"]:
        assert design["conditions"]
        for cond in design["conditions"]:
            assert set(cond) == {"name", "steps", "t_query"}


def test_scope_flags(mod: Any) -> None:
    assert mod.SCOPE_FLAGS == {
        "synthetic_only": True,
        "experimental_validation_claimed": False,
        "identifiability_proven": False,
        "registry_values_written": False,
        "dossier_decisions_changed": False,
    }


def test_local_fim_diagnostics_analytic(mod: Any) -> None:
    jac = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
    names = ["a", "b"]
    truth = {"a": 2.0, "b": 0.5}
    sigma = 0.002
    diag = mod.local_fim_diagnostics(jac, names, truth, sigma)
    assert diag["rank"] == 2
    expected_se = 100.0 * np.sqrt(2.0 / 3.0)
    assert diag["per_parameter"]["a"]["marginal_relative_se_pct"] == pytest.approx(
        expected_se / 2.0
    )
    assert diag["per_parameter"]["b"]["marginal_relative_se_pct"] == pytest.approx(
        expected_se / 0.5
    )
    assert diag["max_marginal_relative_se_pct"] == pytest.approx(expected_se / 0.5)
    # mean |J| column = 2/3, scaled by sigma (V) * 1000 -> mV per unit scale.
    expected_s = (2.0 / 3.0) * sigma * 1000.0
    assert diag["per_parameter"]["a"]["mean_abs_sensitivity_mV_per_unit_scale"] == (
        pytest.approx(expected_s)
    )
    assert diag["max_abs_offdiag_correlation"] == pytest.approx(0.5)
    assert diag["condition_number"] == pytest.approx(float(np.linalg.cond(jac)))


def test_block_summary(mod: Any) -> None:
    per_param = {
        "a": {
            "mean_abs_sensitivity_mV_per_unit_scale": 2.0,
            "marginal_relative_se_pct": 10.0,
        },
        "b": {
            "mean_abs_sensitivity_mV_per_unit_scale": 4.0,
            "marginal_relative_se_pct": 30.0,
        },
    }
    blocks = mod.block_summary(per_param, {"block1": ["a", "b"], "block2": ["b"]})
    assert blocks["block1"]["n_parameters"] == 2
    assert blocks["block1"]["mean_abs_sensitivity_mV_per_unit_scale"] == pytest.approx(3.0)
    assert blocks["block1"]["max_marginal_relative_se_pct"] == pytest.approx(30.0)
    assert blocks["block2"]["mean_abs_sensitivity_mV_per_unit_scale"] == pytest.approx(4.0)


def test_rank_designs_deterministic(mod: Any) -> None:
    rule = {
        "primary_metric": "max_marginal_relative_se_pct",
        "primary_direction": "lower_is_better",
        "secondary_metric": "condition_number",
        "secondary_direction": "lower_is_better",
    }
    rows = [
        {"design": "b", "metrics": {"max_marginal_relative_se_pct": 20.0, "condition_number": 5.0}},
        {"design": "a", "metrics": {"max_marginal_relative_se_pct": 10.0, "condition_number": 9.0}},
        {"design": "c", "metrics": {"max_marginal_relative_se_pct": 10.0, "condition_number": 3.0}},
    ]
    out = mod.rank_designs(rows, rule)
    assert out["winning_design"] == "c"
    assert [r["design"] for r in out["ranking"]] == ["c", "a", "b"]
    assert [r["rank"] for r in out["ranking"]] == [1, 2, 3]
