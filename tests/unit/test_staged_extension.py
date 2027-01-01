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


# ---------------------------------------------------------------------------
# P1c-T1: numerics plumbing, in-memory seed override, multiseed provenance,
# common-intersection aggregation and scope flags. No PyBaMM solve anywhere.
# ---------------------------------------------------------------------------
_BENCH_MODULES: dict[str, object] = {}


def _load_bench(name: str):
    """Load a benchmark script as a module (cached; no main() is executed)."""
    import importlib.util as _ilu
    import sys as _sys
    from pathlib import Path as _P

    if name in _BENCH_MODULES:
        return _BENCH_MODULES[name]
    path = _P(__file__).resolve().parents[2] / "benchmarks" / "sensitivity" / f"{name}.py"
    spec = _ilu.spec_from_file_location(name, path)
    mod = _ilu.module_from_spec(spec)
    assert spec.loader is not None
    _sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    _BENCH_MODULES[name] = mod
    return mod


def test_validate_numerics_good_block_and_absent_defaults() -> None:
    ext = _load_bench("staged_fit_extension")
    good = ext.validate_numerics(
        {"var_pts": {"x_n": 40, "r_p": 60}, "rtol": 1e-6, "atol": 1e-9}
    )
    assert good["var_pts"] == {"x_n": 40, "r_p": 60}
    assert good["rtol"] == pytest.approx(1e-6)
    assert good["atol"] == pytest.approx(1e-9)
    # keys must be present in the installed DFN default mesh (verified, not assumed)
    assert set(good["var_pts"]) <= set(ext.dfn_default_var_pts())
    # absent numerics block: behaviour identical to before (no kwargs at all)
    assert ext.numerics_kwargs({}) == {}
    assert ext.eis_numerics_kwargs({}) == {}
    eff = ext.effective_numerics({})
    assert eff["source"] == "pybamm_default"
    assert eff["var_pts"] is None and eff["rtol"] is None and eff["atol"] is None
    # present block: full kwargs for time-domain/GITT runs ...
    full = ext.numerics_kwargs(
        {"numerics": {"var_pts": {"x_n": 40}, "rtol": 1e-6, "atol": 1e-9}}
    )
    assert full == {"var_pts": {"x_n": 40}, "rtol": 1e-6, "atol": 1e-9}
    eff2 = ext.effective_numerics({"numerics": {"rtol": 1e-6}})
    assert eff2["source"] == "config_numerics"
    assert eff2["rtol"] == pytest.approx(1e-6)
    assert eff2["var_pts"] is None
    # ... but EIS is mesh-only: rtol/atol are never passed to compute_eis
    eis_kw = ext.eis_numerics_kwargs(
        {"numerics": {"var_pts": {"x_n": 40}, "rtol": 1e-6, "atol": 1e-9}}
    )
    assert eis_kw == {"var_pts": {"x_n": 40}}


def test_validate_numerics_rejects_bad_config_loudly() -> None:
    ext = _load_bench("staged_fit_extension")
    with pytest.raises(ValueError, match="unknown keys"):
        ext.validate_numerics({"var_ptz": {"x_n": 20}})
    with pytest.raises(ValueError, match="not in the installed DFN"):
        ext.validate_numerics({"var_pts": {"x_typo": 20}})
    with pytest.raises(ValueError, match="positive integer"):
        ext.validate_numerics({"var_pts": {"x_n": 0}})
    with pytest.raises(ValueError, match="positive integer"):
        ext.validate_numerics({"var_pts": {"x_n": -3}})
    with pytest.raises(ValueError, match="positive integer"):
        ext.validate_numerics({"var_pts": {"x_n": 20.5}})
    with pytest.raises(ValueError, match="must not be empty"):
        ext.validate_numerics({"var_pts": {}})
    with pytest.raises(ValueError, match="positive finite"):
        ext.validate_numerics({"rtol": 0.0})
    with pytest.raises(ValueError, match="positive finite"):
        ext.validate_numerics({"atol": -1e-9})
    with pytest.raises(ValueError, match="mapping"):
        ext.validate_numerics("not a mapping")
    with pytest.raises(ValueError, match="mapping"):
        ext.validate_numerics(None)


def test_load_config_numerics_is_optional_and_strict(tmp_path) -> None:
    import yaml as _yaml
    from pathlib import Path as _P

    ext = _load_bench("staged_fit_extension")
    committed = (
        _P(__file__).resolve().parents[2] / "configs" / "p2" / "staged_fit_extension.yaml"
    )
    cfg = ext.load_config(committed)
    assert "numerics" not in cfg  # absent block: identical behaviour to pre-P1c

    raw = _yaml.safe_load(committed.read_text(encoding="utf-8"))
    assert isinstance(raw, dict)
    raw["numerics"] = {"var_pts": {"x_n": 40}, "rtol": 1e-6, "atol": 1e-9}
    good_path = tmp_path / "good.yaml"
    good_path.write_text(_yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    cfg2 = ext.load_config(good_path)
    assert cfg2["numerics"]["var_pts"] == {"x_n": 40}
    assert cfg2["numerics"]["rtol"] == pytest.approx(1e-6)

    raw["numerics"] = {"var_pts": {"nope": 20}}
    bad_path = tmp_path / "bad.yaml"
    bad_path.write_text(_yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="not in the installed DFN"):
        ext.load_config(bad_path)


def test_seed_override_is_in_memory_and_wrapper_writes_no_temp_config() -> None:
    import inspect
    from pathlib import Path as _P

    ext = _load_bench("staged_fit_extension")
    sig = inspect.signature(ext.run)
    assert "seed_override" in sig.parameters
    assert sig.parameters["seed_override"].default is None

    base = {"seed": 7, "run_id": "r"}
    out = ext.apply_seed_override(base, 42)
    assert out["seed"] == 42
    assert base["seed"] == 7  # input config untouched; no file written
    assert ext.apply_seed_override(base, None)["seed"] == 7
    with pytest.raises(ValueError, match="non-negative"):
        ext.apply_seed_override(base, -1)

    ms_path = (
        _P(__file__).resolve().parents[2]
        / "benchmarks"
        / "sensitivity"
        / "staged_fit_extension_multiseed.py"
    )
    src = ms_path.read_text(encoding="utf-8")
    assert "config_seed" not in src  # no per-seed temp YAML creation
    assert "tmp_cfg" not in src
    assert "/tmp" not in src
    assert "seed_override" in src  # seed applied in memory via ext.run


def test_multiseed_wrapper_requires_committed_configs(tmp_path) -> None:
    import tempfile as _tempfile
    from pathlib import Path as _P

    ms = _load_bench("staged_fit_extension_multiseed")
    ok = ms._require_committed_config(
        "configs/p2/staged_fit_extension_multiseed.yaml", "wrapper"
    )
    assert ok.is_file()
    # in-repo but not under configs/ is rejected
    with pytest.raises(ValueError, match="under configs/"):
        ms._require_committed_config("pyproject.toml", "wrapper")
    # outside the repository (e.g. a temp dir) is rejected
    outside = tmp_path / "outside.yaml"
    outside.write_text("run_id: x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="inside the repository"):
        ms._require_committed_config(outside, "wrapper")
    # a path under the system temp dir is rejected
    temp_cfg = _P(_tempfile.gettempdir()) / "ms2.yaml"
    with pytest.raises((ValueError, FileNotFoundError)):
        ms._require_committed_config(temp_cfg, "wrapper")
    # missing config fails fast
    with pytest.raises(FileNotFoundError):
        ms._require_committed_config("configs/p2/does_not_exist.yaml", "wrapper")


def _mk_report(seed: int, errs: list[float]) -> dict:
    return {
        "config": {"seed": seed},
        "truth_scale_factors": {"a": 1.0, "b": 1.0, "c": 1.0},
        "calibrate_recovery": {
            "a": {"rel_error_pct": errs[0]},
            "b": {"rel_error_pct": errs[1]},
            "c": {"rel_error_pct": errs[2]},
        },
        "stages": {
            "stage_g_held_out": {"arms": {"staged": {"mean_rmse_V": 0.002}}},
            "stage_d_kinetics": {
                "fit": {
                    "jacobian": {
                        "max_abs_offdiag_correlation": 0.5,
                        "condition_number": 10.0,
                    }
                }
            },
        },
    }


def test_aggregate_multiseed_common_intersection_and_min_seeds() -> None:
    ext = _load_bench("staged_fit_extension")
    reports = [
        _mk_report(1, [2.0, 20.0, 30.0]),  # <=10: {a}; <=25: {a,b}
        _mk_report(2, [4.0, 30.0, 5.0]),   # <=10: {a,c}; <=25: {a,c}
        _mk_report(3, [6.0, 24.0, 40.0]),  # <=10: {a}; <=25: {a,b}
    ]
    out = ext.aggregate_multiseed_reports(reports)
    # existing fields intact
    assert out["n_seeds"] == 3
    assert out["summary"]["n_mean_within_10pct"] == 1
    assert out["summary"]["n_mean_within_25pct"] == 3
    rows = {r["name"]: r for r in out["parameters"]}
    assert rows["a"]["rel_error_pct_mean"] == pytest.approx(4.0)
    # new common-intersection fields
    assert out["n_common_within_10pct"] == 1
    assert out["common_within_10pct_names"] == ["a"]
    assert out["n_common_within_25pct"] == 1
    assert out["common_within_25pct_names"] == ["a"]
    assert out["per_seed_within_10pct_counts"] == [1, 2, 1]
    assert out["per_seed_within_25pct_counts"] == [2, 2, 2]
    assert out["per_seed_within_10pct_stats"]["mean"] == pytest.approx(4.0 / 3.0)
    assert out["per_seed_within_10pct_stats"]["std"] == pytest.approx(
        float(np.std([1, 2, 1]))
    )
    assert out["per_seed_within_10pct_stats"]["max"] == 2
    assert out["per_seed_within_25pct_stats"]["mean"] == pytest.approx(2.0)
    # per-seed counts per parameter
    assert rows["a"]["n_within_10pct"] == 3
    assert rows["b"]["n_within_10pct"] == 0
    assert rows["b"]["n_within_25pct"] == 2
    assert rows["c"]["n_within_10pct"] == 1
    assert rows["c"]["n_within_25pct"] == 1
    # min_seeds enforcement (optional; absent = no enforcement, as before)
    with pytest.raises(ValueError, match="min_seeds"):
        ext.aggregate_multiseed_reports(reports, min_seeds=5)
    ok = ext.aggregate_multiseed_reports(reports, min_seeds=3)
    assert ok["min_seeds"] == 3
    with pytest.raises(ValueError, match="positive"):
        ext.aggregate_multiseed_reports(reports, min_seeds=0)
    with pytest.raises(ValueError, match="empty"):
        ext.aggregate_multiseed_reports([], min_seeds=1)


def test_scope_flags_present_on_every_report() -> None:
    from pathlib import Path as _P

    ext = _load_bench("staged_fit_extension")
    expected = {
        "synthetic_only": True,
        "experimental_validation_claimed": False,
        "identifiability_proven": False,
        "registry_values_written": False,
        "dossier_decisions_changed": False,
    }
    # SIM300 misreads the all-caps constant as a Yoda condition; keep natural
    # scientific read order.
    assert ext.SCOPE_FLAGS == expected  # noqa: SIM300
    out = ext.aggregate_multiseed_reports([_mk_report(1, [2.0, 20.0, 30.0])])
    assert "SYNTHETIC" in out["label"]
    assert out["scope_flags"] == expected

    bench_dir = _P(__file__).resolve().parents[2] / "benchmarks" / "sensitivity"
    ext_src = (bench_dir / "staged_fit_extension.py").read_text(encoding="utf-8")
    # run() payload and aggregate both carry the scope flags
    assert '"scope_flags": dict(SCOPE_FLAGS)' in ext_src
    assert '"label": LABEL_SYNTHETIC' in ext_src
    ms_src = (bench_dir / "staged_fit_extension_multiseed.py").read_text(encoding="utf-8")
    assert "dict(ext.SCOPE_FLAGS)" in ms_src  # manifest carries the flags
    assert '"pybamm_version"' in ms_src  # manifest records the PyBaMM version


def test_multiseed_run_plan_enforces_min_seeds_floor() -> None:
    ms = _load_bench("staged_fit_extension_multiseed")
    seeds, min_seeds = ms.resolve_run_plan({"seeds": [1, 2, 3, 4, 5]})
    assert seeds == [1, 2, 3, 4, 5]
    assert min_seeds == 5
    with pytest.raises(ValueError, match="must be >= 5"):
        ms.resolve_run_plan({"min_seeds": 3, "seeds": [1, 2, 3]})
    with pytest.raises(ValueError, match="min_seeds=5"):
        ms.resolve_run_plan({"seeds": [1, 2]})
    with pytest.raises(ValueError, match="non-empty"):
        ms.resolve_run_plan({"seeds": []})
    with pytest.raises(ValueError, match="duplicate"):
        ms.resolve_run_plan({"seeds": [1, 1, 2, 3, 4, 5]})
    assert ms.resolve_run_plan({"seeds": [1, 2, 3, 4, 5, 6], "min_seeds": 6}) == (
        [1, 2, 3, 4, 5, 6],
        6,
    )


def test_multiseed_wrapper_main_no_temp_config_and_full_manifest(
    tmp_path, monkeypatch
) -> None:
    """Wrapper main() with a stubbed engine: in-memory seeds, full manifest."""
    import hashlib as _hashlib
    import json as _json
    from pathlib import Path as _Path

    ms = _load_bench("staged_fit_extension_multiseed")
    ext = _load_bench("staged_fit_extension")

    class _StubExt:
        SCOPE_FLAGS = dict(ext.SCOPE_FLAGS)

        @staticmethod
        def installed_pybamm_version() -> str:
            return "0.0-stub"

        @staticmethod
        def run(config_path, out_root, seed_override=None):
            # The seed arrives in memory; no per-seed config file is involved.
            assert seed_override is not None
            assert _Path(config_path).name == "staged_fit_extension.yaml"
            out_root.mkdir(parents=True, exist_ok=True)
            payload = _mk_report(int(seed_override), [2.0, 20.0, 30.0])
            payload["numerics"] = {"source": "pybamm_default"}
            (out_root / "report.json").write_text(
                _json.dumps(payload), encoding="utf-8"
            )
            return payload, out_root

        @staticmethod
        def aggregate_multiseed_reports(reports, *, min_seeds=None):
            return ext.aggregate_multiseed_reports(reports, min_seeds=min_seeds)

    monkeypatch.setattr(ms, "_load_ext", lambda: _StubExt)
    wrapper_path = ms.REPO / "configs" / "p2" / "staged_fit_extension_multiseed.yaml"
    wrapper_cfg = ms.load_config(wrapper_path)
    seeds, min_seeds = ms.resolve_run_plan(wrapper_cfg)

    out_root = tmp_path / "sensitivity"
    rc = ms.main(
        ["--config", "configs/p2/staged_fit_extension_multiseed.yaml",
         "--out", str(out_root)]
    )
    assert rc == 0
    run_dir = out_root / str(wrapper_cfg["run_id"])
    assert run_dir.is_dir()

    # no per-seed temp YAML config anywhere under the output tree
    stray = [p for p in run_dir.rglob("*") if p.suffix == ".yaml"]
    assert stray == []

    # aggregate report: committed config provenance + common intersection
    agg = _json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    assert agg["config_sha256"] == ms.sha256_file(wrapper_path)
    assert agg["base_config_sha256"] == ms.sha256_file(
        ms.REPO / str(wrapper_cfg["base_config"])
    )
    assert agg["min_seeds"] == min_seeds == 5
    assert agg["n_common_within_10pct"] == 1
    assert agg["scope_flags"] == ext.SCOPE_FLAGS
    assert "Common intersection" in (run_dir / "summary.md").read_text(encoding="utf-8")

    # full manifest: both config hashes, every output file, pybamm, scope flags
    manifest = _json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["pybamm_version"] == "0.0-stub"
    assert manifest["python_version"]
    assert manifest["min_seeds"] == 5
    assert manifest["seeds"] == seeds
    assert manifest["inputs"]["wrapper_config"]["sha256"] == ms.sha256_file(
        wrapper_path
    )
    assert manifest["inputs"]["base_config"]["sha256"] == ms.sha256_file(
        ms.REPO / str(wrapper_cfg["base_config"])
    )
    assert manifest["scope_flags"] == ext.SCOPE_FLAGS
    outputs = manifest["outputs"]
    assert "report.json" in outputs and "summary.md" in outputs
    assert f"seeds/seed{seeds[0]}/report.json" in outputs
    assert outputs["report.json"] == _hashlib.sha256(
        (run_dir / "report.json").read_bytes()
    ).hexdigest()
    # every file present (except the manifest itself) is hashed
    on_disk = {
        str(p.relative_to(run_dir))
        for p in run_dir.rglob("*")
        if p.is_file() and p != run_dir / "manifest.json"
    }
    assert set(outputs) == on_disk


# ---------------------------------------------------------------------------
# P1c-T1 follow-up: wrapper numerics_override plumbing. Deterministic; no
# PyBaMM solve anywhere (the only PyBaMM touch is DFN().default_var_pts,
# already exercised by the validation tests above).
# ---------------------------------------------------------------------------
def _converged_numerics() -> dict:
    ext = _load_bench("staged_fit_extension")
    return ext.validate_numerics(
        {
            "var_pts": {"x_n": 80, "x_s": 80, "x_p": 80, "r_n": 80, "r_p": 480},
            "rtol": 1.0e-5,
            "atol": 1.0e-7,
        }
    )


def test_numerics_override_validates_good_and_bad_keys() -> None:
    ext = _load_bench("staged_fit_extension")
    good = _converged_numerics()

    base = {"seed": 1, "run_id": "r"}
    out = ext.apply_numerics_override(base, good)
    assert out["numerics"] == good
    assert out["seed"] == 1
    # input config untouched (in-memory only); no config file is written
    assert "numerics" not in base
    # None: behaviour unchanged (no numerics injected)
    assert "numerics" not in ext.apply_numerics_override(base, None)
    # invalid keys are rejected loudly, never silently ignored
    with pytest.raises(ValueError, match="unknown keys"):
        ext.apply_numerics_override({}, {"name": "mesh_60"})
    with pytest.raises(ValueError, match="not in the installed DFN"):
        ext.apply_numerics_override({}, {"var_pts": {"x_typo": 20}})
    with pytest.raises(ValueError, match="positive integer"):
        ext.apply_numerics_override({}, {"var_pts": {"x_n": 0}})
    with pytest.raises(ValueError, match="positive finite"):
        ext.apply_numerics_override({}, {"rtol": 0.0})
    with pytest.raises(ValueError, match="mapping"):
        ext.apply_numerics_override({}, ["not", "a", "mapping"])


def test_run_rejects_bad_numerics_override_before_any_solve(tmp_path) -> None:
    import inspect as _inspect
    from pathlib import Path as _P

    ext = _load_bench("staged_fit_extension")
    sig = _inspect.signature(ext.run)
    assert "numerics_override" in sig.parameters
    assert sig.parameters["numerics_override"].default is None

    committed = (
        _P(__file__).resolve().parents[2] / "configs" / "p2" / "staged_fit_extension.yaml"
    )
    out_dir = tmp_path / "out"
    # invalid override raises at validation, before any solve or file write
    with pytest.raises(ValueError, match="unknown keys"):
        ext.run(committed, out_dir, numerics_override={"name": "mesh_60"})
    assert not out_dir.exists()


def test_multiseed_wrapper_passes_validated_numerics_to_ext_run(
    tmp_path, monkeypatch
) -> None:
    """Wrapper main() with a stubbed engine: stage-specific base config numerics.

    The converged wrapper declares no uniform ``numerics`` block, so the
    wrapper passes ``numerics_override=None`` and the stage-specific numerics
    live in the committed base config's ``numerics_by_stage`` — verified by
    loading exactly the config path the stub receives (no PyBaMM solve).
    """
    import json as _json
    from pathlib import Path as _Path

    ms = _load_bench("staged_fit_extension_multiseed")
    ext = _load_bench("staged_fit_extension")
    captured: list[dict] = []

    class _StubExt:
        SCOPE_FLAGS = dict(ext.SCOPE_FLAGS)
        validate_numerics = staticmethod(ext.validate_numerics)

        @staticmethod
        def installed_pybamm_version() -> str:
            return "0.0-stub"

        @staticmethod
        def run(config_path, out_root, seed_override=None, numerics_override=None):
            # No wrapper numerics: the override stays None and the committed
            # stage-specific base config is passed straight through, in memory.
            assert seed_override is not None
            assert numerics_override is None
            assert _Path(config_path).name == "staged_fit_extension_converged.yaml"
            # the base config carries the per-stage numerics: mesh_60 for
            # B/C/E/F/G, r_p=320 only for Stage D (validated, not assumed)
            base_cfg = ext.load_config(_Path(config_path))
            assert set(base_cfg["numerics_by_stage"]) == set(ext.STAGE_KEYS)
            for key, block in base_cfg["numerics_by_stage"].items():
                assert block == ext.validate_numerics(block)
                assert block["var_pts"]["r_p"] == (
                    320 if key == "stage_d_kinetics" else 60
                )
            captured.append({"seed": seed_override, "numerics": numerics_override})
            out_root.mkdir(parents=True, exist_ok=True)
            payload = _mk_report(int(seed_override), [2.0, 20.0, 30.0])
            # no wrapper numerics -> stage-less record (PyBaMM defaults)
            payload["numerics"] = ext.effective_numerics(base_cfg)
            (out_root / "report.json").write_text(
                _json.dumps(payload), encoding="utf-8"
            )
            return payload, out_root

        @staticmethod
        def aggregate_multiseed_reports(reports, *, min_seeds=None):
            return ext.aggregate_multiseed_reports(reports, min_seeds=min_seeds)

    monkeypatch.setattr(ms, "_load_ext", lambda: _StubExt)
    wrapper_rel = "configs/p2/staged_fit_extension_multiseed_converged.yaml"
    wrapper_path = ms.REPO / wrapper_rel
    wrapper_cfg = ms.load_config(wrapper_path)
    seeds, min_seeds = ms.resolve_run_plan(wrapper_cfg)
    assert min_seeds == 5 and len(seeds) == 5

    out_root = tmp_path / "sensitivity"
    rc = ms.main(["--config", wrapper_rel, "--out", str(out_root)])
    assert rc == 0

    # every seed ran with no uniform wrapper numerics; no solve was performed
    assert len(captured) == 5
    assert [rec["seed"] for rec in captured] == seeds
    for rec in captured:
        assert rec["numerics"] is None

    run_dir = out_root / str(wrapper_cfg["run_id"])
    # aggregate report records no wrapper numerics (stage-specific base config)
    agg = _json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    assert agg["wrapper_numerics"] is None
    assert agg["base_config"] == str(wrapper_cfg["base_config"])
    assert agg["base_config_sha256"] == ms.sha256_file(
        ms.REPO / str(wrapper_cfg["base_config"])
    )
    # manifest inputs record it too, alongside both committed config hashes
    manifest = _json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["inputs"]["wrapper_numerics"] is None
    assert manifest["inputs"]["wrapper_config"]["sha256"] == ms.sha256_file(
        wrapper_path
    )
    assert manifest["inputs"]["base_config"]["sha256"] == ms.sha256_file(
        ms.REPO / str(wrapper_cfg["base_config"])
    )
    # no per-seed config file anywhere under the output tree
    stray = [p for p in run_dir.rglob("*") if p.suffix == ".yaml"]
    assert stray == []


def test_wrapper_configs_load_validate_and_resolve_run_plan() -> None:
    from pathlib import Path as _P

    ms = _load_bench("staged_fit_extension_multiseed")
    ext = _load_bench("staged_fit_extension")
    cfg_dir = _P(__file__).resolve().parents[2] / "configs" / "p2"
    # each wrapper pins its own committed base config: only the converged
    # wrapper points at the stage-specific derived config
    expected_base = {
        "staged_fit_extension_multiseed.yaml": "configs/p2/staged_fit_extension.yaml",
        "staged_fit_extension_multiseed_mesh60.yaml": (
            "configs/p2/staged_fit_extension.yaml"
        ),
        "staged_fit_extension_multiseed_converged.yaml": (
            "configs/p2/staged_fit_extension_converged.yaml"
        ),
    }
    names = list(expected_base)
    for name in names:
        cfg = ms.load_config(cfg_dir / name)
        seeds, min_seeds = ms.resolve_run_plan(cfg)
        assert len(seeds) == min_seeds == 5
        assert cfg["base_config"] == expected_base[name]
        numerics = cfg.get("numerics")
        if numerics is not None:
            # unknown keys (e.g. the former `name:` key) would raise loudly
            validated = ext.validate_numerics(numerics)
            assert validated == numerics

    # mesh60 wrapper: only allowed numerics keys remain
    mesh60 = ms.load_config(cfg_dir / "staged_fit_extension_multiseed_mesh60.yaml")
    assert set(mesh60["numerics"]) <= {"var_pts", "rtol", "atol"}
    assert mesh60["numerics"]["var_pts"] == {
        "x_n": 60, "x_s": 60, "x_p": 60, "r_n": 60, "r_p": 60,
    }

    # converged wrapper: no uniform numerics block — the stage-specific
    # numerics live in the base config it points at (post-OOM revision)
    conv = ms.load_config(cfg_dir / "staged_fit_extension_multiseed_converged.yaml")
    assert conv["run_id"] == "staged_fit_extension_multiseed_converged"
    assert conv["min_seeds"] == 5
    assert conv.get("numerics") is None
    assert conv["classification_thresholds"] == {
        "within_10pct": 10.0,
        "within_25pct": 25.0,
        "require_common_all_seeds": True,
    }

    # the base config's numerics_by_stage validates: mesh_60 for B/C/E/F/G,
    # r_p=320 only for Stage D (and no top-level numerics block at all)
    base_cfg = ext.load_config(ms.REPO / str(conv["base_config"]))
    assert "numerics" not in base_cfg
    assert set(base_cfg["numerics_by_stage"]) == set(ext.STAGE_KEYS)
    for key, block in base_cfg["numerics_by_stage"].items():
        assert block == ext.validate_numerics(block)
        assert block["var_pts"]["r_p"] == (320 if key == "stage_d_kinetics" else 60)
    assert ext.stage_numerics(base_cfg, "stage_d_kinetics") == ext.validate_numerics(
        _RP320
    )
    assert ext.stage_numerics(
        base_cfg, "stage_b_thermodynamics"
    ) == ext.validate_numerics(_MESH60)
    assert ext.stage_numerics(base_cfg, None) is None


# ---------------------------------------------------------------------------
# P1c-T2: --resume checkpointing for the multiseed wrapper. Deterministic;
# the engine is stubbed exactly like the tests above (no PyBaMM solve).
# ---------------------------------------------------------------------------
def _write_valid_seed_report(
    run_dir, seed, *, base_sha256: str, numerics_eff: dict, runtime_s: float = 1.0
) -> dict:
    """Write a per-seed report exactly as ``--resume`` expects to find one."""
    import json as _json

    payload = _mk_report(int(seed), [2.0, 20.0, 30.0])
    payload["config_sha256"] = base_sha256
    payload["numerics"] = numerics_eff
    payload["runtime_s"] = runtime_s
    seed_dir = run_dir / "seeds" / f"seed{seed}"
    seed_dir.mkdir(parents=True, exist_ok=True)
    (seed_dir / "report.json").write_text(
        _json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8"
    )
    return payload


def _make_resume_stub(ext, solved_seeds: list, *, base_sha256: str):
    """Stubbed engine: records solved seeds and writes a valid report."""
    import json as _json

    class _StubExt:
        SCOPE_FLAGS = dict(ext.SCOPE_FLAGS)
        validate_numerics = staticmethod(ext.validate_numerics)
        effective_numerics = staticmethod(ext.effective_numerics)

        @staticmethod
        def installed_pybamm_version() -> str:
            return "0.0-stub"

        @staticmethod
        def run(config_path, out_root, seed_override=None, numerics_override=None):
            seed = int(seed_override)
            solved_seeds.append(seed)
            out_root.mkdir(parents=True, exist_ok=True)
            payload = _mk_report(seed, [2.0, 20.0, 30.0])
            payload["config_sha256"] = base_sha256
            payload["numerics"] = ext.effective_numerics(
                {"numerics": numerics_override} if numerics_override else {}
            )
            payload["runtime_s"] = 0.25
            (out_root / "report.json").write_text(
                _json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8"
            )
            return payload, out_root

        @staticmethod
        def aggregate_multiseed_reports(reports, *, min_seeds=None):
            return ext.aggregate_multiseed_reports(reports, min_seeds=min_seeds)

    return _StubExt


def test_multiseed_resume_reuses_valid_reports_and_solves_only_missing(
    tmp_path, monkeypatch, capsys
) -> None:
    """--resume: completed seed reports are reused byte-for-byte, not re-solved."""
    import json as _json

    ms = _load_bench("staged_fit_extension_multiseed")
    ext = _load_bench("staged_fit_extension")
    wrapper_rel = "configs/p2/staged_fit_extension_multiseed_converged.yaml"
    wrapper_cfg = ms.load_config(ms.REPO / wrapper_rel)
    seeds, min_seeds = ms.resolve_run_plan(wrapper_cfg)
    assert min_seeds == 5
    base_path = ms.REPO / str(wrapper_cfg["base_config"])
    base_sha = ms.sha256_file(base_path)
    # the converged wrapper declares no `numerics`: with no wrapper numerics
    # `_classify_seed_report` pins reports by seed + base-config sha only, and
    # the stub records the same stage-less record (PyBaMM defaults) as the
    # stage-less `effective_numerics({})` of this base config
    numerics_eff = ext.effective_numerics({})

    out_root = tmp_path / "sensitivity"
    run_dir = out_root / str(wrapper_cfg["run_id"])
    # simulate a run killed after 3 of the 5 seeds completed
    completed = list(seeds[:3])
    for seed in completed:
        _write_valid_seed_report(
            run_dir, seed, base_sha256=base_sha, numerics_eff=numerics_eff
        )
    before = {
        seed: (run_dir / "seeds" / f"seed{seed}" / "report.json").read_bytes()
        for seed in completed
    }

    solved: list[int] = []
    monkeypatch.setattr(
        ms, "_load_ext", lambda: _make_resume_stub(ext, solved, base_sha256=base_sha)
    )

    rc = ms.main(["--config", wrapper_rel, "--out", str(out_root), "--resume"])
    assert rc == 0
    # only the two missing seeds were solved; completed reports were reused
    assert solved == seeds[3:]
    for seed in completed:
        path = run_dir / "seeds" / f"seed{seed}" / "report.json"
        assert path.read_bytes() == before[seed]  # never recomputed or rewritten

    captured = capsys.readouterr()
    assert f"[1/5] seed={seeds[0]} reusing" in captured.out
    assert f"[4/5] seed={seeds[3]} solving" in captured.out
    assert f"done seed={seeds[3]} runtime=" in captured.out

    # aggregate rebuilt from all 5 reports, with resume metadata only added
    agg = _json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    assert agg["n_seeds"] == 5
    assert agg["resumed_seeds"] == completed
    assert agg["solved_seeds"] == seeds[3:]
    assert [row["seed"] for row in agg["per_seed"]] == seeds
    # reused seeds keep their recorded runtime (no re-solve, no re-timing)
    assert agg["per_seed"][0]["runtime_s"] == 1.0
    # no wrapper numerics: stage-specific numerics come from the base config
    assert agg["wrapper_numerics"] is None
    assert agg["base_config_sha256"] == base_sha

    # top-level per-seed copies are completed for reused seeds too
    top_copy = run_dir / f"report_seed{completed[0]}.json"
    assert top_copy.is_file()
    assert top_copy.read_bytes() == before[completed[0]]

    # manifest: hashes of everything on disk plus resume metadata
    manifest = _json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["resumed_seeds"] == completed
    assert manifest["solved_seeds"] == seeds[3:]
    rel = f"seeds/seed{completed[0]}/report.json"
    assert manifest["outputs"][rel] == ms.sha256_file(
        run_dir / "seeds" / f"seed{completed[0]}" / "report.json"
    )


def test_multiseed_resume_rejects_mismatched_provenance_loudly(
    tmp_path, monkeypatch
) -> None:
    """--resume never aggregates reports from a different seed/config/numerics.

    Case (ii) documents the new contract: with no wrapper ``numerics`` block
    the effective numerics are pinned by the base-config sha, so only a seed
    or base-config mismatch (or a numerics mismatch on a wrapper that does
    declare ``numerics``) is rejected loudly.
    """
    import json as _json

    ms = _load_bench("staged_fit_extension_multiseed")
    ext = _load_bench("staged_fit_extension")
    wrapper_rel = "configs/p2/staged_fit_extension_multiseed_converged.yaml"
    wrapper_cfg = ms.load_config(ms.REPO / wrapper_rel)
    seeds, _ = ms.resolve_run_plan(wrapper_cfg)
    base_sha = ms.sha256_file(ms.REPO / str(wrapper_cfg["base_config"]))
    # the converged wrapper declares no `numerics`, so `_classify_seed_report`
    # pins reports by seed + base-config sha only (stage numerics are fixed by
    # the base config); this is the stage-less record such a run records
    numerics_eff = ext.effective_numerics({})

    solved: list[int] = []
    monkeypatch.setattr(
        ms, "_load_ext", lambda: _make_resume_stub(ext, solved, base_sha256=base_sha)
    )

    # (i) report produced with a different base config sha256
    out_a = tmp_path / "out_a"
    run_a = out_a / str(wrapper_cfg["run_id"])
    _write_valid_seed_report(
        run_a, seeds[0], base_sha256="0" * 64, numerics_eff=numerics_eff
    )
    with pytest.raises(ValueError, match="base config sha256"):
        ms.main(["--config", wrapper_rel, "--out", str(out_a), "--resume"])
    assert solved == []  # rejected before any solve started
    # the report itself is left on disk
    assert (run_a / "seeds" / f"seed{seeds[0]}" / "report.json").is_file()

    # (ii) a report with the CORRECT base sha is reused even when its recorded
    # numerics differ: without a wrapper `numerics` block the effective
    # numerics are pinned by the base-config sha, never compared per report
    out_b = tmp_path / "out_b"
    run_b = out_b / str(wrapper_cfg["run_id"])
    _write_valid_seed_report(
        run_b,
        seeds[0],
        base_sha256=base_sha,
        numerics_eff=ext.effective_numerics({"numerics": _MESH60}),
    )
    before_b = (run_b / "seeds" / f"seed{seeds[0]}" / "report.json").read_bytes()
    rc = ms.main(["--config", wrapper_rel, "--out", str(out_b), "--resume"])
    assert rc == 0
    assert solved == seeds[1:]  # only the missing seeds were solved
    # the reused report was kept byte-for-byte, never rewritten
    assert (
        run_b / "seeds" / f"seed{seeds[0]}" / "report.json"
    ).read_bytes() == before_b
    solved.clear()

    # (iii) report declaring a different seed than its directory
    out_c = tmp_path / "out_c"
    run_c = out_c / str(wrapper_cfg["run_id"])
    payload = _mk_report(seeds[1], [2.0, 20.0, 30.0])
    payload["config_sha256"] = base_sha
    payload["numerics"] = numerics_eff
    seed_dir = run_c / "seeds" / f"seed{seeds[0]}"
    seed_dir.mkdir(parents=True, exist_ok=True)
    (seed_dir / "report.json").write_text(_json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="declared seed"):
        ms.main(["--config", wrapper_rel, "--out", str(out_c), "--resume"])
    assert solved == []
    assert (seed_dir / "report.json").is_file()  # never deleted

    # (iv) a wrapper that DOES declare `numerics` still rejects reports whose
    # effective numerics differ (the mesh60 wrapper pins a uniform override)
    mesh_rel = "configs/p2/staged_fit_extension_multiseed_mesh60.yaml"
    mesh_cfg = ms.load_config(ms.REPO / mesh_rel)
    mesh_seeds, _ = ms.resolve_run_plan(mesh_cfg)
    mesh_base_sha = ms.sha256_file(ms.REPO / str(mesh_cfg["base_config"]))
    out_d = tmp_path / "out_d"
    run_d = out_d / str(mesh_cfg["run_id"])
    _write_valid_seed_report(
        run_d,
        mesh_seeds[0],
        base_sha256=mesh_base_sha,
        numerics_eff=ext.effective_numerics({}),  # PyBaMM defaults, not mesh_60
    )
    monkeypatch.setattr(
        ms,
        "_load_ext",
        lambda: _make_resume_stub(ext, solved, base_sha256=mesh_base_sha),
    )
    with pytest.raises(ValueError, match=r"numerics .* != expected"):
        ms.main(["--config", mesh_rel, "--out", str(out_d), "--resume"])
    assert solved == []  # rejected before any solve started
    # no aggregate was written: nothing was silently aggregated
    assert not (run_d / "report.json").exists()


def test_multiseed_resume_below_min_seeds_fails_cleanly_without_deleting(
    tmp_path, monkeypatch, capsys
) -> None:
    """--resume with < min_seeds usable reports exits non-zero, keeps everything."""
    ms = _load_bench("staged_fit_extension_multiseed")
    ext = _load_bench("staged_fit_extension")
    wrapper_rel = "configs/p2/staged_fit_extension_multiseed.yaml"
    wrapper_cfg = ms.load_config(ms.REPO / wrapper_rel)
    seeds, min_seeds = ms.resolve_run_plan(wrapper_cfg)
    assert min_seeds == 5
    base_sha = ms.sha256_file(ms.REPO / str(wrapper_cfg["base_config"]))

    out_root = tmp_path / "sensitivity"
    run_dir = out_root / str(wrapper_cfg["run_id"])
    # 3 valid reports + 2 truncated mid-write by SIGKILL: below min_seeds
    for seed in seeds[:3]:
        _write_valid_seed_report(
            run_dir, seed, base_sha256=base_sha, numerics_eff=ext.effective_numerics({})
        )
    for seed in seeds[3:]:
        seed_dir = run_dir / "seeds" / f"seed{seed}"
        seed_dir.mkdir(parents=True, exist_ok=True)
        (seed_dir / "report.json").write_text(
            '{"config": {"seed": ', encoding="utf-8"
        )

    solved: list[int] = []
    monkeypatch.setattr(
        ms, "_load_ext", lambda: _make_resume_stub(ext, solved, base_sha256=base_sha)
    )

    rc = ms.main(["--config", wrapper_rel, "--out", str(out_root), "--resume"])
    assert rc == 3  # non-zero, but not a crash
    assert solved == []  # unusable reports are never re-solved over

    # nothing was deleted: all five report files are still on disk
    for seed in seeds:
        assert (run_dir / "seeds" / f"seed{seed}" / "report.json").is_file()
    # and no aggregate was written
    assert not (run_dir / "report.json").exists()

    captured = capsys.readouterr()
    assert f"seed={seeds[0]} reusing" in captured.out
    assert f"seed={seeds[3]} skipped" in captured.out
    assert "min_seeds=5" in captured.err
    assert "2 seed(s) remain" in captured.err
    assert "not-reusable existing reports" in captured.err
    assert "nothing was deleted" in captured.err


def test_multiseed_default_run_without_resume_is_unchanged(
    tmp_path, monkeypatch
) -> None:
    """Without --resume: every seed is solved and existing output still fails fast."""
    import json as _json

    ms = _load_bench("staged_fit_extension_multiseed")
    ext = _load_bench("staged_fit_extension")
    wrapper_rel = "configs/p2/staged_fit_extension_multiseed.yaml"
    wrapper_cfg = ms.load_config(ms.REPO / wrapper_rel)
    seeds, _ = ms.resolve_run_plan(wrapper_cfg)
    base_sha = ms.sha256_file(ms.REPO / str(wrapper_cfg["base_config"]))

    solved: list[int] = []
    monkeypatch.setattr(
        ms, "_load_ext", lambda: _make_resume_stub(ext, solved, base_sha256=base_sha)
    )

    out_root = tmp_path / "sensitivity"
    rc = ms.main(["--config", wrapper_rel, "--out", str(out_root)])
    assert rc == 0
    assert solved == seeds  # all seeds solved; nothing reused

    run_dir = out_root / str(wrapper_cfg["run_id"])
    agg = _json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    assert agg["resumed_seeds"] == []  # additive metadata only
    assert agg["solved_seeds"] == seeds
    manifest = _json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["resumed_seeds"] == []
    assert manifest["solved_seeds"] == seeds

    # output already exists without --force/--resume: unchanged fail-fast
    # (rc 2) — the valid reports on disk are NOT silently reused
    rc2 = ms.main(["--config", wrapper_rel, "--out", str(out_root)])
    assert rc2 == 2
    assert solved == seeds  # no extra solve, no reuse side effects


# ---------------------------------------------------------------------------
# P1c-T2: stage-specific numerics (numerics_by_stage) after the uniform
# r_p=320 OOM/SIGKILL in Stage B. Deterministic; no PyBaMM solve anywhere
# (the only PyBaMM touch is DFN().default_var_pts inside validate_numerics).
# ``_MESH60``/``_RP320`` are shared read-only: validate_numerics never mutates
# its input, so no deepcopy import is needed at module level.
# ---------------------------------------------------------------------------
_MESH60 = {
    "var_pts": {"x_n": 60, "x_s": 60, "x_p": 60, "r_n": 60, "r_p": 60},
    "rtol": 1.0e-4,
    "atol": 1.0e-6,
}
_RP320 = {
    "var_pts": {"x_n": 80, "x_s": 80, "x_p": 80, "r_n": 80, "r_p": 320},
    "rtol": 1.0e-5,
    "atol": 1.0e-7,
}


def _base_raw() -> dict:
    """The committed base config parsed to a plain dict (mutated in memory)."""
    import yaml as _yaml
    from pathlib import Path as _P

    committed = (
        _P(__file__).resolve().parents[2] / "configs" / "p2" / "staged_fit_extension.yaml"
    )
    raw = _yaml.safe_load(committed.read_text(encoding="utf-8"))
    assert isinstance(raw, dict)
    return raw


def _write_cfg(tmp_path, raw: dict, name: str = "cfg.yaml"):
    import yaml as _yaml

    path = tmp_path / name
    path.write_text(_yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return path


def test_numerics_by_stage_loads_and_resolves_per_stage(tmp_path) -> None:
    ext = _load_bench("staged_fit_extension")
    raw = _base_raw()
    raw["numerics_by_stage"] = {
        "stage_b_thermodynamics": _MESH60,
        "stage_c_particle_transport": _MESH60,
        "stage_d_kinetics": _RP320,
        "stage_e_electrolyte_transport": _MESH60,
        "stage_f_microstructure": _MESH60,
        "stage_g_held_out": _MESH60,
    }
    cfg = ext.load_config(_write_cfg(tmp_path, raw))
    assert set(cfg["numerics_by_stage"]) == set(ext.STAGE_KEYS)

    mesh60 = ext.validate_numerics(_MESH60)
    rp320 = ext.validate_numerics(_RP320)
    # stage_numerics: the declared per-stage block for each declared key
    assert ext.stage_numerics(cfg, "stage_d_kinetics") == rp320
    assert ext.stage_numerics(cfg, "stage_b_thermodynamics") == mesh60
    assert ext.stage_numerics(cfg, "stage_c_particle_transport") == mesh60
    assert ext.stage_numerics(cfg, "stage_e_electrolyte_transport") == mesh60
    assert ext.stage_numerics(cfg, "stage_f_microstructure") == mesh60
    assert ext.stage_numerics(cfg, "stage_g_held_out") == mesh60
    # no top-level numerics in the base config -> None without a stage block
    assert ext.stage_numerics(cfg, None) is None
    assert ext.stage_numerics(cfg, "not_a_declared_stage") is None

    # numerics_kwargs / eis_numerics_kwargs select the per-stage block
    assert ext.numerics_kwargs(cfg, stage_key="stage_d_kinetics") == {
        "var_pts": dict(_RP320["var_pts"]),
        "rtol": 1.0e-5,
        "atol": 1.0e-7,
    }
    assert ext.numerics_kwargs(cfg, stage_key="stage_b_thermodynamics") == {
        "var_pts": dict(_MESH60["var_pts"]),
        "rtol": 1.0e-4,
        "atol": 1.0e-6,
    }
    # EIS stays mesh-only for every stage (solver tolerances never passed)
    assert ext.eis_numerics_kwargs(cfg, stage_key="stage_d_kinetics") == {
        "var_pts": dict(_RP320["var_pts"])
    }
    assert ext.eis_numerics_kwargs(cfg, stage_key="stage_b_thermodynamics") == {
        "var_pts": dict(_MESH60["var_pts"])
    }
    assert "rtol" not in ext.eis_numerics_kwargs(cfg, stage_key="stage_d_kinetics")

    # effective_numerics records the per-stage values plus the stage_key
    eff_d = ext.effective_numerics(cfg, stage_key="stage_d_kinetics")
    assert eff_d["stage_key"] == "stage_d_kinetics"
    assert eff_d["source"] == "config_numerics"
    assert eff_d["var_pts"] == dict(_RP320["var_pts"])
    assert eff_d["rtol"] == pytest.approx(1.0e-5)
    assert eff_d["atol"] == pytest.approx(1.0e-7)
    assert eff_d["eis_var_pts"] == dict(_RP320["var_pts"])
    eff_b = ext.effective_numerics(cfg, stage_key="stage_b_thermodynamics")
    assert eff_b["stage_key"] == "stage_b_thermodynamics"
    assert eff_b["var_pts"]["r_p"] == 60
    # without a stage_key the record keeps the original shape (no stage_key)
    assert "stage_key" not in ext.effective_numerics(cfg)

    # a stage absent from numerics_by_stage falls back to the top-level block
    raw2 = _base_raw()
    raw2["numerics"] = _MESH60
    raw2["numerics_by_stage"] = {"stage_d_kinetics": _RP320}
    cfg2 = ext.load_config(_write_cfg(tmp_path, raw2, name="partial.yaml"))
    assert ext.stage_numerics(cfg2, "stage_b_thermodynamics") == mesh60
    assert ext.stage_numerics(cfg2, "stage_d_kinetics") == rp320
    assert ext.stage_numerics(cfg2, None) == mesh60
    assert ext.numerics_kwargs(cfg2, stage_key="stage_b_thermodynamics") == (
        ext.numerics_kwargs(cfg2)
    )


def test_numerics_by_stage_rejects_unknown_stage_and_invalid_blocks(tmp_path) -> None:
    ext = _load_bench("staged_fit_extension")

    raw = _base_raw()
    raw["numerics_by_stage"] = {"stage_z_thermodynamics": _MESH60}
    with pytest.raises(ValueError, match="unknown stage keys"):
        ext.load_config(_write_cfg(tmp_path, raw, name="unknown_stage.yaml"))

    raw = _base_raw()
    raw["numerics_by_stage"] = {"stage_d_kinetics": {"var_ptz": {"x_n": 40}}}
    with pytest.raises(ValueError, match="unknown keys"):
        ext.load_config(_write_cfg(tmp_path, raw, name="typo_key.yaml"))

    raw = _base_raw()
    raw["numerics_by_stage"] = {"stage_d_kinetics": {"var_pts": {"x_typo": 40}}}
    with pytest.raises(ValueError, match="not in the installed DFN"):
        ext.load_config(_write_cfg(tmp_path, raw, name="typo_mesh.yaml"))

    raw = _base_raw()
    raw["numerics_by_stage"] = {"stage_d_kinetics": {"var_pts": {"x_n": 0}}}
    with pytest.raises(ValueError, match="positive integer"):
        ext.load_config(_write_cfg(tmp_path, raw, name="bad_pts.yaml"))

    raw = _base_raw()
    raw["numerics_by_stage"] = {"stage_d_kinetics": {"rtol": -1.0}}
    with pytest.raises(ValueError, match="positive finite"):
        ext.load_config(_write_cfg(tmp_path, raw, name="bad_rtol.yaml"))

    raw = _base_raw()
    raw["numerics_by_stage"] = "mesh_60"
    with pytest.raises(ValueError, match="numerics_by_stage must be a mapping"):
        ext.load_config(_write_cfg(tmp_path, raw, name="not_mapping.yaml"))

    # absent key still loads (base config has no numerics blocks at all)
    assert "numerics_by_stage" not in ext.load_config(_write_cfg(tmp_path, _base_raw()))


def test_absent_numerics_by_stage_preserves_global_numerics_behaviour(
    tmp_path,
) -> None:
    ext = _load_bench("staged_fit_extension")
    raw = _base_raw()
    raw["numerics"] = _MESH60
    cfg = ext.load_config(_write_cfg(tmp_path, raw))
    assert "numerics_by_stage" not in cfg

    global_rec = {
        "source": "config_numerics",
        "var_pts": dict(_MESH60["var_pts"]),
        "rtol": 1.0e-4,
        "atol": 1.0e-6,
        "eis_var_pts": dict(_MESH60["var_pts"]),
    }
    # byte-identical to the pre-numerics_by_stage record: no stage_key field
    assert ext.effective_numerics(cfg) == global_rec
    assert "stage_key" not in ext.effective_numerics(cfg)
    # every stage resolves to the global block; only stage_key is added
    for key in ext.STAGE_KEYS:
        assert ext.stage_numerics(cfg, key) == cfg["numerics"]
        assert ext.effective_numerics(cfg, stage_key=key) == {
            **global_rec,
            "stage_key": key,
        }
        assert ext.numerics_kwargs(cfg, stage_key=key) == ext.numerics_kwargs(cfg)
        assert ext.numerics_kwargs(cfg, stage_key=key) == {
            "var_pts": dict(_MESH60["var_pts"]),
            "rtol": 1.0e-4,
            "atol": 1.0e-6,
        }
        assert ext.eis_numerics_kwargs(cfg, stage_key=key) == (
            ext.eis_numerics_kwargs(cfg)
        )
    assert ext.eis_numerics_record(cfg) == ext.eis_numerics_record(
        cfg, stage_key="stage_b_thermodynamics"
    )

    # no numerics anywhere: PyBaMM defaults, with or without a stage_key
    default_rec = {
        "source": "pybamm_default",
        "var_pts": None,
        "rtol": None,
        "atol": None,
        "eis_var_pts": None,
    }
    assert ext.stage_numerics({}, "stage_b_thermodynamics") is None
    assert ext.effective_numerics({}) == default_rec
    assert ext.effective_numerics({}, stage_key="stage_b_thermodynamics") == {
        **default_rec,
        "stage_key": "stage_b_thermodynamics",
    }
    assert ext.numerics_kwargs({}, stage_key="stage_d_kinetics") == {}


def test_apply_numerics_override_by_stage_patches_in_memory() -> None:
    ext = _load_bench("staged_fit_extension")
    mesh60 = ext.validate_numerics(_MESH60)
    rp320 = ext.validate_numerics(_RP320)

    base = {"seed": 1, "run_id": "r"}
    out = ext.apply_numerics_override(
        base, {"by_stage": {"stage_d_kinetics": _RP320}}
    )
    assert out["numerics_by_stage"] == {"stage_d_kinetics": rp320}
    assert "numerics" not in out  # no global block injected
    # input untouched: patched in memory only, no config file written
    assert "numerics_by_stage" not in base
    assert base["seed"] == 1

    # plain single-block override stays backward compatible
    plain = ext.apply_numerics_override(base, _MESH60)
    assert plain["numerics"] == mesh60
    assert "numerics_by_stage" not in plain
    # by_stage may carry an optional top-level numerics block too
    both = ext.apply_numerics_override(
        {},
        {
            "by_stage": {"stage_d_kinetics": _RP320},
            "numerics": _MESH60,
        },
    )
    assert both["numerics_by_stage"] == {"stage_d_kinetics": rp320}
    assert both["numerics"] == mesh60

    # invalid input is rejected loudly
    with pytest.raises(ValueError, match="unknown stage keys"):
        ext.apply_numerics_override(
            {}, {"by_stage": {"stage_z": _MESH60}}
        )
    with pytest.raises(ValueError, match="unknown keys"):
        ext.apply_numerics_override(
            {},
            {
                "by_stage": {"stage_d_kinetics": _RP320},
                "name": "mesh_60",
            },
        )
    with pytest.raises(ValueError, match="unknown keys"):
        ext.apply_numerics_override(
            {}, {"by_stage": {"stage_b_thermodynamics": {"var_ptz": {"x_n": 40}}}}
        )
    with pytest.raises(ValueError, match="numerics_by_stage must be a mapping"):
        ext.apply_numerics_override({}, {"by_stage": "mesh_60"})
    with pytest.raises(ValueError, match="mapping"):
        ext.apply_numerics_override({}, ["not", "a", "mapping"])


def test_derived_converged_config_loads_with_exact_per_stage_numerics() -> None:
    from pathlib import Path as _P

    ext = _load_bench("staged_fit_extension")
    cfg_dir = _P(__file__).resolve().parents[2] / "configs" / "p2"
    base_path = cfg_dir / "staged_fit_extension.yaml"
    conv_path = cfg_dir / "staged_fit_extension_converged.yaml"
    assert conv_path.is_file()

    # header declares the pre-declared SYNTHETIC scope (rules 7/8/10)
    text = conv_path.read_text(encoding="utf-8")
    assert "PRE-DECLARED" in text
    assert "SYNTHETIC" in text
    assert "rule 7" in text and "rule 8" in text and "rule 10" in text
    # the base config's own comment header is preserved verbatim
    base_lines = base_path.read_text(encoding="utf-8").splitlines()
    assert base_lines[0] in text

    base = ext.load_config(base_path)
    conv = ext.load_config(conv_path)

    # the only added key is numerics_by_stage
    assert set(conv) == set(base) | {"numerics_by_stage"}
    # every other field (truth, protocols, stages, seed, noise, thresholds)
    # is identical to the base config
    for key in base:
        if key == "run_id":
            continue
        assert conv[key] == base[key], f"field {key!r} differs from base config"
    # distinct run_id so a converged run cannot overwrite committed base-run
    # artifacts under results/sensitivity/staged_fit_extension_eis/
    assert conv["run_id"] == "staged_fit_extension_converged"
    assert conv["run_id"] != base["run_id"]
    # neither config declares a top-level numerics block
    assert "numerics" not in base
    assert "numerics" not in conv

    # exact pre-declared per-stage numerics for all six declared stages
    expected = {
        key: ext.validate_numerics(
            _RP320 if key == "stage_d_kinetics" else _MESH60
        )
        for key in ext.STAGE_KEYS
    }
    assert conv["numerics_by_stage"] == expected
    assert conv["numerics_by_stage"]["stage_d_kinetics"]["var_pts"] == {
        "x_n": 80, "x_s": 80, "x_p": 80, "r_n": 80, "r_p": 320,
    }
    assert conv["numerics_by_stage"]["stage_d_kinetics"]["rtol"] == pytest.approx(
        1.0e-5
    )
    assert conv["numerics_by_stage"]["stage_d_kinetics"]["atol"] == pytest.approx(
        1.0e-7
    )
    for key in ext.STAGE_KEYS:
        if key == "stage_d_kinetics":
            continue
        assert conv["numerics_by_stage"][key]["var_pts"] == {
            "x_n": 60, "x_s": 60, "x_p": 60, "r_n": 60, "r_p": 60,
        }
        assert conv["numerics_by_stage"][key]["rtol"] == pytest.approx(1.0e-4)
        assert conv["numerics_by_stage"][key]["atol"] == pytest.approx(1.0e-6)

    # resolution on the loaded derived config (no solve)
    assert ext.stage_numerics(conv, "stage_e_electrolyte_transport") == (
        ext.validate_numerics(_MESH60)
    )
    assert ext.numerics_kwargs(conv, stage_key="stage_b_thermodynamics")[
        "var_pts"
    ]["r_p"] == 60
    eff_d = ext.effective_numerics(conv, stage_key="stage_d_kinetics")
    assert eff_d["stage_key"] == "stage_d_kinetics"
    assert eff_d["var_pts"]["r_p"] == 320
    # base config resolves every stage to PyBaMM defaults
    assert ext.effective_numerics(base, stage_key="stage_d_kinetics") == {
        "source": "pybamm_default",
        "var_pts": None,
        "rtol": None,
        "atol": None,
        "eis_var_pts": None,
        "stage_key": "stage_d_kinetics",
    }


def test_pulse_rest_configs_derive_with_only_stage_e_changed() -> None:
    """New pulse-rest configs change only identity/Stage-E conditions vs converged."""
    import copy

    from pathlib import Path as _P

    ext = _load_bench("staged_fit_extension")
    ms = _load_bench("staged_fit_extension_multiseed")
    cfg_dir = _P(__file__).resolve().parents[2] / "configs" / "p2"
    base_conv = ext.load_config(cfg_dir / "staged_fit_extension_converged.yaml")
    base_new = ext.load_config(cfg_dir / "staged_fit_extension_pulse_rest.yaml")
    assert base_new["run_id"] == "staged_fit_extension_pulse_rest"
    assert base_new["run_id"] != base_conv["run_id"]

    expected = copy.deepcopy(base_conv)
    expected["run_id"] = base_new["run_id"]
    expected["stage_e_electrolyte_transport"]["conditions"] = [
        {
            "name": "low_soc_1C_pulse_rest",
            "steps": [
                "Discharge at 2C for 900 s",
                "Rest for 60 s",
                "Discharge at 1C for 60 s",
                "Rest for 300 s",
                "Discharge at 1C for 60 s",
                "Rest for 300 s",
            ],
            "t_query": [0.0, 1680.0, 61],
        }
    ]
    assert base_new == expected
    # Stage-E bounds/starts/parameters and all numerics are unchanged
    assert base_new["stage_e_electrolyte_transport"]["bounds_scale"] == (
        base_conv["stage_e_electrolyte_transport"]["bounds_scale"]
    )
    assert base_new["stage_e_electrolyte_transport"]["multi_start"] == (
        base_conv["stage_e_electrolyte_transport"]["multi_start"]
    )
    assert base_new["numerics_by_stage"] == base_conv["numerics_by_stage"]

    # protocol matches the screen's low_soc_pulse_rest design verbatim
    screen = ms.load_config(cfg_dir / "weak_param_protocol_screen.yaml")
    design = next(d for d in screen["designs"] if d["name"] == "low_soc_pulse_rest")
    assert base_new["stage_e_electrolyte_transport"]["conditions"] == (
        design["conditions"]
    )

    wrapper_conv = ms.load_config(
        cfg_dir / "staged_fit_extension_multiseed_converged.yaml"
    )
    wrapper_new = ms.load_config(
        cfg_dir / "staged_fit_extension_multiseed_pulse_rest.yaml"
    )
    assert wrapper_new["run_id"] == "staged_fit_extension_multiseed_pulse_rest"
    assert wrapper_new["base_config"] == (
        "configs/p2/staged_fit_extension_pulse_rest.yaml"
    )
    assert wrapper_new["seeds"] == wrapper_conv["seeds"]
    assert wrapper_new["min_seeds"] == wrapper_conv["min_seeds"] == 5
    assert wrapper_new["classification_thresholds"] == (
        wrapper_conv["classification_thresholds"]
    )
    assert wrapper_new.get("numerics") is None
    assert wrapper_new["predeclared_comparison"]["baseline_run_id"] == (
        "staged_fit_extension_multiseed_converged"
    )
    assert wrapper_new["predeclared_comparison"]["primary_metrics"] == [
        "n_common_within_10pct",
        "n_common_within_25pct",
    ]
    seeds, min_seeds = ms.resolve_run_plan(wrapper_new)
    assert len(seeds) == min_seeds == 5
