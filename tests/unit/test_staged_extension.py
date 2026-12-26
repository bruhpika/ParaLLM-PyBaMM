"""Unit tests for staged synthetic scale-factor helpers (M3 extension)."""

from __future__ import annotations

import numpy as np
import pytest

from pybamm_closed_loop.calibration.sensitivity import build_inventory
from pybamm_closed_loop.calibration.staged import (
    build_scale_overrides,
    fit_scale_block,
    jacobian_diagnostics,
    noise_seed,
    parse_t_query,
    recovery_summary,
    resolve_bounds_scale,
    rest_relaxation_features,
    scale_overrides_for_stage,
    validate_stage_definition,
)
from pybamm_closed_loop.pybamm_engine import installed_scalar_values


def test_parse_t_query_valid_and_invalid() -> None:
    grid = parse_t_query([0.0, 10.0, 5])
    assert np.allclose(grid, np.linspace(0.0, 10.0, 5))
    with pytest.raises(ValueError, match="n"):
        parse_t_query([0.0, 10.0, 1])
    with pytest.raises(ValueError, match="stop"):
        parse_t_query([10.0, 0.0, 5])


def test_validate_stage_definition_rejects_missing_and_bad_starts() -> None:
    good = {
        "parameters": ["a", "b"],
        "conditions": [{"name": "c", "steps": ["x"], "t_query": [0, 1, 2]}],
        "bounds_scale": [0.5, 2.0],
        "multi_start": [[1.0, 1.0]],
    }
    validate_stage_definition(good)
    with pytest.raises(ValueError, match="missing"):
        validate_stage_definition({"parameters": ["a"]})
    bad = dict(good)
    bad["multi_start"] = [[1.0]]
    with pytest.raises(ValueError, match="wrong length"):
        validate_stage_definition(bad)


def test_resolve_bounds_scale_global_and_per_name() -> None:
    lo, hi = resolve_bounds_scale([0.5, 2.0], ["a", "b"])
    assert np.allclose(lo, [0.5, 0.5])
    assert np.allclose(hi, [2.0, 2.0])
    lo, hi = resolve_bounds_scale({"a": [0.7, 1.3], "b": [0.1, 10.0]}, ["a", "b"])
    assert np.allclose(lo, [0.7, 0.1])
    assert np.allclose(hi, [1.3, 10.0])
    with pytest.raises(ValueError, match="missing"):
        resolve_bounds_scale({"a": [0.7, 1.3]}, ["a", "b"])
    with pytest.raises(ValueError, match="0 < lo < hi"):
        resolve_bounds_scale([1.5, 1.0], ["a", "b"])


def test_build_scale_overrides_scalar_and_function_memory_only() -> None:
    inventory = {s.pybamm_name: s for s in build_inventory("Chen2020")}
    baseline = installed_scalar_values("Chen2020")
    scalar_name = "Cation transference number"
    func_name = "Positive electrode OCP [V]"
    overrides, funcs = build_scale_overrides(
        {scalar_name: 1.15, func_name: 1.02},
        inventory=inventory,
        baseline_scalars=baseline,
    )
    assert overrides[scalar_name] == pytest.approx(1.15 * baseline[scalar_name])
    assert funcs == {func_name: 1.02}
    # A unit function scale is omitted rather than wrapping a no-op.
    _, funcs_one = build_scale_overrides(
        {func_name: 1.0}, inventory=inventory, baseline_scalars=baseline
    )
    assert funcs_one == {}
    with pytest.raises(ValueError, match="positive"):
        build_scale_overrides(
            {scalar_name: 0.0}, inventory=inventory, baseline_scalars=baseline
        )
    with pytest.raises(KeyError, match="not in the installed"):
        build_scale_overrides(
            {"Not a parameter": 1.0}, inventory=inventory, baseline_scalars=baseline
        )


def test_scale_overrides_for_stage_is_serialisable() -> None:
    inventory = {s.pybamm_name: s for s in build_inventory("Chen2020")}
    baseline = installed_scalar_values("Chen2020")
    out = scale_overrides_for_stage(
        {"Thermodynamic factor": 1.2, "Electrolyte diffusivity [m2.s-1]": 1.25},
        inventory=inventory,
        baseline_scalars=baseline,
    )
    assert out["scale_factors"]["Thermodynamic factor"] == 1.2
    assert out["scalar_overrides"]["Thermodynamic factor"] == pytest.approx(
        1.2 * baseline["Thermodynamic factor"]
    )
    assert out["function_scale_factors"] == {"Electrolyte diffusivity [m2.s-1]": 1.25}


def test_noise_seed_is_deterministic_and_label_dependent() -> None:
    a = noise_seed(123, "stage:cond")
    assert a == noise_seed(123, "stage:cond")
    assert a != noise_seed(123, "stage:other")
    assert 0 <= a < 2**31 + 123


def test_rest_relaxation_features_definition() -> None:
    class Fake:
        voltage_V = np.array([4.0, 3.99, 3.98, 3.97, 3.96, 3.9, 3.88, 3.87])
        phase = ["rest", "rest", "rest", "pulse", "pulse", "rest", "rest", "rest"]
        titration_index = np.array([0, 0, 0, -1, -1, 1, 1, 1])

    feats = rest_relaxation_features(Fake())
    # first rest has 3 samples (differences 0, -0.01, -0.02); second rest has
    # 3 samples (differences 0, -0.02, -0.03)
    assert feats.shape == (6,)
    assert np.allclose(feats[:3], [0.0, -0.01, -0.02])
    assert np.allclose(feats[3:], [0.0, -0.02, -0.03])
    with pytest.raises(ValueError, match="no rest segment"):
        bad = Fake()
        bad.phase = ["pulse"] * 8
        rest_relaxation_features(bad)


def test_jacobian_diagnostics_identifiability() -> None:
    jac = np.array([[1.0, 2.0], [2.0, 4.0], [3.0, 6.0]])
    diag = jacobian_diagnostics(jac, ["a", "b"])
    assert diag["rank"] == 1
    assert diag["condition_number"] is not None
    assert diag["max_abs_offdiag_correlation"] == pytest.approx(1.0)
    assert diag["parameter_correlation_matrix"][0][0] == pytest.approx(1.0)
    with pytest.raises(ValueError, match="does not match"):
        jacobian_diagnostics(jac, ["a"])


def test_fit_scale_block_recovers_linear_scales_and_reports_spread() -> None:
    targets = np.array([1.2, 0.8])
    data = np.array([2.0, 4.0]) * targets[0] + np.array([3.0, 1.0]) * targets[1]

    def residual(x: np.ndarray) -> np.ndarray:
        return np.array([2.0, 4.0]) * x[0] + np.array([3.0, 1.0]) * x[1] - data

    fit = fit_scale_block(
        residual,
        names=["a", "b"],
        bounds_lo=[0.5, 0.5],
        bounds_hi=[2.0, 2.0],
        start_rows=[[1.0, 1.0], [1.1, 0.9]],
        max_nfev=20,
    )
    assert fit["estimate_scales"]["a"] == pytest.approx(1.2, abs=1e-8)
    assert fit["estimate_scales"]["b"] == pytest.approx(0.8, abs=1e-8)
    assert fit["best"]["success"] is True
    assert len(fit["all_start_estimates"]) == 2
    assert fit["multi_start_spread_ratio"]["a"] >= 1.0
    rec = recovery_summary(["a", "b"], fit["estimate_scales"], {"a": 1.2, "b": 0.8})
    assert rec["a"]["rel_error_pct"] == pytest.approx(0.0, abs=1e-6)
    with pytest.raises(ValueError, match="outside bounds"):
        fit_scale_block(
            residual, names=["a", "b"], bounds_lo=[0.5, 0.5], bounds_hi=[1.0, 1.0],
            start_rows=[[1.2, 0.8]], max_nfev=5,
        )
