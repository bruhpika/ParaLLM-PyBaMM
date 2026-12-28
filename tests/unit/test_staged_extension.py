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


def test_profile_scale_block_quadratic_identifies_one_param() -> None:
    from pybamm_closed_loop.calibration.staged import profile_scale_block

    # residual = sqrt weights * (x - truth); chi2 min at truth, profile parabolic
    truth = np.array([1.1, 0.9])
    names = ["a", "b"]

    def residual(x):
        return (np.asarray(x) - truth) * 10.0

    out = profile_scale_block(
        residual,
        names=names,
        bounds_lo=[0.5, 0.5],
        bounds_hi=[1.5, 1.5],
        start_rows=[[1.0, 1.0], [0.8, 1.2]],
        fix_index=0,
        grid=np.linspace(0.8, 1.4, 13),
        max_nfev=50,
    )
    assert out["parameter"] == "a"
    assert out["identifiability_class"] == "bounded"
    assert out["ci95_interval_within_grid"] is not None
    lo, hi = out["ci95_interval_within_grid"]
    assert lo <= 1.1 <= hi
    # minimum near truth
    best = min(out["profile"], key=lambda r: r["chi_square"])
    assert abs(best["fixed_value"] - 1.1) < 0.15

def test_aggregate_multiseed_reports_mean_std() -> None:
    import importlib.util, sys
    from pathlib import Path as _P
    path = _P(__file__).resolve().parents[2] / "benchmarks" / "sensitivity" / "staged_fit_extension.py"
    spec = importlib.util.spec_from_file_location("staged_fit_extension", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    aggregate_multiseed_reports = mod.aggregate_multiseed_reports
    # minimal synthetic report shape
    def mk(seed, errs, rmse, corr, cond):
        return {
            "config": {"seed": seed},
            "truth_scale_factors": {"a": 1.0, "b": 1.0},
            "calibrate_recovery": {"a": {"rel_error_pct": errs[0]}, "b": {"rel_error_pct": errs[1]}},
            "stages": {
                "stage_g_held_out": {"arms": {"staged": {"mean_rmse_V": rmse}}},
                "stage_d_kinetics": {"fit": {"jacobian": {"max_abs_offdiag_correlation": corr, "condition_number": cond}}},
            },
        }
    out = aggregate_multiseed_reports([mk(1,[2.0,20.0],0.002,0.6,10.0), mk(2,[4.0,30.0],0.004,0.8,12.0)])
    assert out["n_seeds"] == 2
    assert out["summary"]["n_mean_within_10pct"] == 1
    assert out["summary"]["n_mean_within_25pct"] == 2
    rows = {r["name"]: r for r in out["parameters"]}
    assert abs(rows["a"]["rel_error_pct_mean"] - 3.0) < 1e-9
    assert abs(rows["b"]["rel_error_pct_std"] - 5.0) < 1e-9


def test_profile_scale_block_steep_profile_reports_grid_misses_ci() -> None:
    from pybamm_closed_loop.calibration.staged import profile_scale_block

    truth = np.array([1.1, 0.9])

    def residual(x: np.ndarray) -> np.ndarray:
        return (np.asarray(x, dtype=float) - truth) * 10.0

    out = profile_scale_block(
        residual,
        names=["a", "b"],
        bounds_lo=[0.5, 0.5],
        bounds_hi=[1.5, 1.5],
        start_rows=[[1.0, 1.0], [1.1, 0.9]],
        fix_index=0,
        grid=np.linspace(1.35, 1.5, 4),
        max_nfev=50,
    )
    # steep cost: every grid point sits outside the 95% region, so the coarse
    # grid missed the CI — this is an unresolved grid diagnostic, not flatness
    assert out["identifiability_class"] == "unresolved_grid_misses_ci"
    assert out["identifiability_class"] != "unbounded_or_flat"
    assert out["ci95_interval_within_grid"] is None
    assert out["max_delta_chi2"] > out["threshold_delta_chi2_95pct_1dof"]
    assert out["n_grid_points"] == 4
    assert out["n_converged_points"] == 4


def test_profile_scale_block_flat_profile_reports_unbounded_or_flat() -> None:
    from pybamm_closed_loop.calibration.staged import profile_scale_block

    def residual(x: np.ndarray) -> np.ndarray:
        # cost independent of the scales: genuinely flat over the grid
        return np.array([1.0, -2.0])

    out = profile_scale_block(
        residual,
        names=["a", "b"],
        bounds_lo=[0.5, 0.5],
        bounds_hi=[1.5, 1.5],
        start_rows=[[1.0, 1.0], [1.1, 0.9]],
        fix_index=0,
        grid=np.linspace(0.8, 1.4, 7),
        max_nfev=50,
    )
    assert out["identifiability_class"] == "unbounded_or_flat"
    assert out["identifiability_class"] != "flat_over_grid"
    assert out["max_delta_chi2"] <= out["threshold_delta_chi2_95pct_1dof"]
    assert out["n_converged_points"] == out["n_grid_points"] == 7
    assert out["ci95_interval_within_grid"] is not None


def test_profile_scale_block_all_grid_fits_raise_is_unresolved() -> None:
    from pybamm_closed_loop.calibration.staged import profile_scale_block

    truth = np.array([1.1, 0.9])

    def residual(x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        # model undefined for fixed scales above 2; the bounded global fit
        # never leaves [0.5, 1.5] while the whole grid sits above 2
        if x[0] > 2.0:
            raise ValueError("residual undefined for fixed scale > 2")
        return (x - truth) * 10.0

    out = profile_scale_block(
        residual,
        names=["a", "b"],
        bounds_lo=[0.5, 0.5],
        bounds_hi=[1.5, 1.5],
        start_rows=[[1.0, 1.0], [1.1, 0.9]],
        fix_index=0,
        grid=[5.0, 6.0],
        max_nfev=50,
    )
    assert out["identifiability_class"] == "unresolved_no_converged_points"
    assert out["ci95_interval_within_grid"] is None
    assert out["n_converged_points"] == 0
    assert out["n_grid_points"] == 2


def test_profile_scale_block_reports_grid_convergence_counts() -> None:
    from pybamm_closed_loop.calibration.staged import profile_scale_block

    truth = np.array([1.1, 0.9])

    def residual(x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        # residual undefined below 1.0: the first two grid points fail while
        # the global fit (started at/above 1.1) stays in the defined region
        if x[0] < 1.0:
            raise ValueError("residual undefined for fixed scale < 1")
        return (x - truth) * 10.0

    out = profile_scale_block(
        residual,
        names=["a", "b"],
        bounds_lo=[0.5, 0.5],
        bounds_hi=[1.5, 1.5],
        start_rows=[[1.2, 1.0], [1.1, 0.9]],
        fix_index=0,
        grid=[0.95, 0.98, 1.05, 1.4],
        max_nfev=50,
    )
    assert out["n_grid_points"] == 4
    assert out["n_converged_points"] == 2
    finite_rows = [r for r in out["profile"] if np.isfinite(r["delta_chi2"])]
    assert len(finite_rows) == 2
    # one converged point within the CI, one far outside: interval branch intact
    assert out["identifiability_class"] == "bounded"
    assert out["ci95_interval_within_grid"] == pytest.approx([1.05, 1.05])
