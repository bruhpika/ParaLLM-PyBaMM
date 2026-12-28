"""Staged synthetic scale-factor fitting helpers (CALIBRATE coverage).

Pure-logic and orchestration helpers for the staged synthetic recovery of the
14 LG M50 ``decision=CALIBRATE`` parameters. Fits dimensionless positive
multiplicative scale factors on top of the installed parameter set baseline:

* scalar parameters are overridden with ``scale * nominal``;
* function-valued parameters (OCP, exchange-current density, electrolyte
  transport) have their output multiplied by the scale in memory through
  :func:`pybamm_engine.sensitivity_runs.build_scaled_parameter_values`.

Every fit is bounded, multi-start and reports the full start set, the Jacobian
singular values / condition number and the pairwise parameter correlation so a
weakly pinned parameter is visible (scientific rule 7). Synthetic recovery is a
method check, never experimental validation (rule 8); no parameter value is
persisted and no registry/dossier decision is changed (rule 10).
"""

from __future__ import annotations

import zlib
from typing import Any, Callable, Mapping, Sequence

import numpy as np

REQUIRED_STAGE_KEYS = (
    "parameters",
    "conditions",
    "bounds_scale",
    "multi_start",
)


def noise_seed(base_seed: int, label: str) -> int:
    """Deterministic per-condition noise seed derived from a base seed."""
    return int(base_seed) + zlib.crc32(label.encode("utf-8")) % (2**31)


def parse_t_query(spec: Sequence[float]) -> np.ndarray:
    """Parse ``[start, stop, n]`` into a strictly increasing 1-D grid."""
    if len(spec) != 3:
        raise ValueError(f"t_query must be [start, stop, n], got {list(spec)!r}")
    start, stop, n = (float(spec[0]), float(spec[1]), spec[2])
    if int(n) != n or int(n) < 2:
        raise ValueError("t_query point count must be an integer >= 2")
    grid = np.linspace(start, stop, int(n))
    if stop <= start:
        raise ValueError("t_query stop must exceed start")
    return grid


def validate_stage_definition(stage: Mapping[str, Any]) -> None:
    """Raise ``ValueError`` when a stage definition is incomplete."""
    for key in REQUIRED_STAGE_KEYS:
        if key not in stage:
            raise ValueError(f"stage missing required key {key!r}")
    names = list(stage["parameters"])
    if not names or len(set(names)) != len(names):
        raise ValueError("stage parameters must be non-empty with unique names")
    if not stage["conditions"]:
        raise ValueError("stage conditions must be non-empty")
    for cond in stage["conditions"]:
        if "name" not in cond or "steps" not in cond or "t_query" not in cond:
            raise ValueError("each condition needs name, steps and t_query")
    starts = stage["multi_start"]
    if not starts:
        raise ValueError("stage multi_start must be non-empty")
    for row in starts:
        if len(row) != len(names):
            raise ValueError(
                f"multi_start row {list(row)!r} has wrong length for {len(names)} parameters"
            )


def resolve_bounds_scale(
    bounds_scale: Any, names: Sequence[str]
) -> tuple[np.ndarray, np.ndarray]:
    """Resolve per-stage bounds: either global ``[lo, hi]`` or per-name mapping."""
    if isinstance(bounds_scale, Mapping):
        missing = [n for n in names if n not in bounds_scale]
        if missing:
            raise ValueError(f"bounds_scale missing parameters: {missing}")
        pairs = [bounds_scale[n] for n in names]
    else:
        pairs = [bounds_scale] * len(names)
    lo = np.asarray([float(p[0]) for p in pairs], dtype=float)
    hi = np.asarray([float(p[1]) for p in pairs], dtype=float)
    if lo.shape != (len(names),) or hi.shape != (len(names),):
        raise ValueError("bounds must provide one [lo, hi] pair per parameter")
    if np.any(~np.isfinite(lo)) or np.any(~np.isfinite(hi)):
        raise ValueError("bounds must be finite")
    if np.any(lo <= 0.0) or np.any(hi <= lo):
        raise ValueError("scale bounds must satisfy 0 < lo < hi")
    return lo, hi


def _infer_kinds(names: Sequence[str], inventory: Mapping[str, Any]) -> dict[str, str]:
    kinds: dict[str, str] = {}
    for name in names:
        spec = inventory.get(name)
        if spec is None:
            raise KeyError(f"{name!r} is not in the installed parameter inventory")
        if spec.kind not in ("scalar", "function"):
            raise ValueError(f"{name!r} has unsupported kind {spec.kind!r}")
        kinds[name] = str(spec.kind)
    return kinds


def build_scale_overrides(
    scale_factors: Mapping[str, float],
    *,
    inventory: Mapping[str, Any],
    baseline_scalars: Mapping[str, float],
) -> tuple[dict[str, float], dict[str, float]]:
    """Convert multiplicative scale factors into engine override dictionaries.

    Returns ``(scalar_overrides, function_scale_factors)`` where scalar
    overrides are absolute values (``scale * nominal``) and function scales are
    multiplicative output factors. Unknown names or non-positive scales raise.
    """
    scalar_overrides: dict[str, float] = {}
    function_scale_factors: dict[str, float] = {}
    kinds = _infer_kinds(list(scale_factors), inventory)
    for name, raw_scale in scale_factors.items():
        scale = float(raw_scale)
        if not np.isfinite(scale) or scale <= 0.0:
            raise ValueError(f"{name}: scale factor must be positive and finite, got {raw_scale!r}")
        if kinds[name] == "scalar":
            if name not in baseline_scalars:
                raise KeyError(f"{name!r}: no installed scalar baseline available")
            scalar_overrides[name] = scale * float(baseline_scalars[name])
        else:
            if scale != 1.0:
                function_scale_factors[name] = scale
    return scalar_overrides, function_scale_factors


def rest_relaxation_features(
    result: Any, voltage: Any = None
) -> np.ndarray:
    """Thermo-insensitive per-rest voltage features ``V(t) - V(t_rest_start)``.

    Duplicated from the M3 staged-fit benchmark as a reusable helper so the
    extension and its tests share one definition of the observable.
    """
    v = np.asarray(result.voltage_V if voltage is None else voltage, dtype=float)
    phase = np.asarray(list(result.phase))
    idx = np.asarray(result.titration_index)
    feats: list[np.ndarray] = []
    for k in sorted({int(i) for i in idx if int(i) >= 0}):
        seg = v[(idx == k) & (phase == "rest")]
        if seg.size >= 3:
            feats.append(seg - seg[0])
    if not feats:
        raise ValueError("GITT trace has no rest segment with >= 3 samples")
    return np.concatenate(feats)


def jacobian_diagnostics(jac: Any, names: Sequence[str]) -> dict[str, Any]:
    """Report singular values, rank, condition number and parameter correlation."""
    j = np.asarray(jac, dtype=float)
    if j.ndim != 2 or j.shape[1] != len(names):
        raise ValueError(f"jacobian shape {j.shape} does not match {len(names)} parameters")
    if j.shape[0] == 0:
        raise ValueError("jacobian has no residual rows")
    sv = np.linalg.svd(j, compute_uv=False)
    rank = int(np.linalg.matrix_rank(j))
    cond = float(sv[0] / sv[-1]) if sv.size and sv[-1] > 0.0 else None
    covariance = np.linalg.pinv(j.T @ j, rcond=1e-12)
    diag = np.diag(covariance)
    corr = np.zeros((len(names), len(names)), dtype=float)
    for i in range(len(names)):
        for k in range(len(names)):
            denom = np.sqrt(diag[i] * diag[k])
            corr[i, k] = float(covariance[i, k] / denom) if denom > 0 else 0.0
    off_diag = np.abs(corr[~np.eye(len(names), dtype=bool)]) if len(names) > 1 else np.array([])
    return {
        "jacobian_shape": [int(j.shape[0]), int(j.shape[1])],
        "singular_values": [float(v) for v in sv],
        "rank": rank,
        "condition_number": cond,
        "parameter_correlation_matrix": [[float(x) for x in row] for row in corr],
        "max_abs_offdiag_correlation": float(off_diag.max()) if off_diag.size else 0.0,
    }


def fit_scale_block(
    residual: Callable[[np.ndarray], np.ndarray],
    *,
    names: Sequence[str],
    bounds_lo: Sequence[float],
    bounds_hi: Sequence[float],
    start_rows: Sequence[Sequence[float]],
    max_nfev: int = 100,
) -> dict[str, Any]:
    """Bounded multi-start least-squares fit of dimensionless scale factors.

    ``residual`` maps a scale vector to the residual vector (already weighted
    by the declared noise sigma). The lowest least-squares cost across starts
    is reported together with every start estimate and diagnostics.
    """
    from scipy.optimize import least_squares

    name_list = list(names)
    lo = np.asarray(bounds_lo, dtype=float)
    hi = np.asarray(bounds_hi, dtype=float)
    if lo.shape != (len(name_list),) or hi.shape != (len(name_list),):
        raise ValueError("bounds_lo/bounds_hi must have one entry per name")
    rows = [np.asarray(row, dtype=float) for row in start_rows]
    if not rows:
        raise ValueError("at least one start row is required")
    for row in rows:
        if row.shape != (len(name_list),):
            raise ValueError("start row length does not match parameter count")
        if np.any(row < lo) or np.any(row > hi):
            raise ValueError(f"start {row.tolist()} outside bounds")

    runs = []
    diagnostics = []
    for row in rows:
        result = least_squares(
            residual,
            row,
            bounds=(lo, hi),
            method="trf",
            max_nfev=int(max_nfev),
        )
        cost = float(np.sum(np.asarray(result.fun, dtype=float) ** 2))
        runs.append(result)
        diagnostics.append(
            {
                "start_scales": [float(x) for x in row],
                "estimate_scales": [float(x) for x in result.x],
                "chi_square": cost,
                "nfev": int(result.nfev),
                "success": bool(result.success),
                "status": int(result.status),
                "message": str(result.message),
            }
        )
    best_index = int(np.argmin([d["chi_square"] for d in diagnostics]))
    best = runs[best_index]
    estimates = [float(x) for x in best.x]
    all_estimates = [d["estimate_scales"] for d in diagnostics]
    spread: dict[str, float | None] = {}
    for i, name in enumerate(name_list):
        vals = [row[i] for row in all_estimates]
        lo_est = min(vals)
        spread[name] = float(max(vals) / lo_est) if lo_est > 0 else None
    return {
        "parameters": name_list,
        "start_rows": [[float(x) for x in row] for row in rows],
        "max_nfev": int(max_nfev),
        "best_start_index": best_index,
        "best": diagnostics[best_index],
        "best_run": best,
        "estimate_scales": dict(zip(name_list, estimates, strict=True)),
        "estimate_vector": estimates,
        "all_start_estimates": all_estimates,
        "multi_start_spread_ratio": spread,
        "runs": diagnostics,
        "jacobian": jacobian_diagnostics(best.jac, name_list),
    }


def recovery_summary(
    names: Sequence[str],
    estimates: Mapping[str, float],
    truth_scales: Mapping[str, float],
) -> dict[str, Any]:
    """Per-parameter truth / estimate / relative error in percent."""
    out: dict[str, Any] = {}
    for name in names:
        estimate = float(estimates[name])
        truth = float(truth_scales[name])
        out[name] = {
            "truth_scale": truth,
            "estimate_scale": estimate,
            "rel_error_pct": (
                float(abs(estimate - truth) / abs(truth) * 100.0)
                if truth != 0.0
                else None
            ),
        }
    return out


def scale_overrides_for_stage(
    estimates_scales: Mapping[str, float],
    *,
    inventory: Mapping[str, Any],
    baseline_scalars: Mapping[str, float],
) -> dict[str, Any]:
    """Serialisable helper recording scalar absolute and function scale overrides."""
    scalar, function = build_scale_overrides(
        estimates_scales,
        inventory=inventory,
        baseline_scalars=baseline_scalars,
    )
    return {
        "scale_factors": {k: float(v) for k, v in estimates_scales.items()},
        "scalar_overrides": {k: float(v) for k, v in scalar.items()},
        "function_scale_factors": {k: float(v) for k, v in function.items()},
    }

def profile_scale_block(
    residual: Callable[[np.ndarray], np.ndarray],
    *,
    names: Sequence[str],
    bounds_lo: Sequence[float],
    bounds_hi: Sequence[float],
    start_rows: Sequence[Sequence[float]],
    fix_index: int,
    grid: Sequence[float],
    max_nfev: int = 100,
) -> dict[str, Any]:
    """1D cost profile for one scale factor (profile likelihood style).

    Fixes ``names[fix_index]`` at each grid value and re-optimises the remaining
    scale factors with the same bounded multi-start least-squares setup used by
    :func:`fit_scale_block`. This is a deterministic, local (re-optimised)
    profile: it can miss multimodality and must be interpreted alongside
    correlation/conditioning (scientific rule 7), not as proof of identifiability.

    Returns the global (unfixed) best fit, per-grid chi-square/delta-chi2, and
    a simple 95% (delta_chi2 <= 3.84, 1 dof) interval estimate within the grid.
    Grid convergence quality is reported via ``n_converged_points`` (grid
    points with a finite chi-square) and ``n_grid_points``. When no grid point
    reaches the threshold the class is ``unresolved_grid_misses_ci`` (the cost
    varies but the coarse grid missed the CI — not flatness) or
    ``unresolved_no_converged_points`` (every grid fit failed);
    ``unbounded_or_flat`` means every converged grid point sits inside the 95%
    region (genuinely flat/unbounded on the grid).
    """
    name_list = list(names)
    lo = np.asarray(bounds_lo, dtype=float)
    hi = np.asarray(bounds_hi, dtype=float)
    grid_arr = np.asarray(list(grid), dtype=float)
    if len(name_list) < 2:
        raise ValueError("profile requires at least 2 parameters")
    if not (0 <= int(fix_index) < len(name_list)):
        raise ValueError(f"fix_index {fix_index} out of range for {len(name_list)} params")
    if grid_arr.ndim != 1 or grid_arr.size < 2:
        raise ValueError("grid must contain at least 2 values")
    if np.any(~np.isfinite(grid_arr)):
        raise ValueError("grid values must be finite")

    global_fit = fit_scale_block(
        residual,
        names=name_list,
        bounds_lo=lo,
        bounds_hi=hi,
        start_rows=start_rows,
        max_nfev=max_nfev,
    )
    global_chi2 = float(global_fit["best"]["chi_square"])

    free_idx = [i for i in range(len(name_list)) if i != int(fix_index)]
    free_names = [name_list[i] for i in free_idx]
    free_lo = lo[free_idx]
    free_hi = hi[free_idx]
    free_starts = []
    for row in start_rows:
        r = np.asarray(row, dtype=float)
        free_starts.append([float(r[i]) for i in free_idx])
    # warm start from global best (projected)
    gbest = np.asarray(global_fit["estimate_vector"], dtype=float)
    free_starts.insert(0, [float(gbest[i]) for i in free_idx])

    profile_rows = []
    for fixed_value in grid_arr:
        fv = float(fixed_value)

        def fixed_residual(x_free: np.ndarray, _fv: float = fv) -> np.ndarray:
            x_full = np.empty(len(name_list), dtype=float)
            x_full[free_idx] = np.asarray(x_free, dtype=float)
            x_full[int(fix_index)] = _fv
            return np.asarray(residual(x_full), dtype=float).reshape(-1)

        try:
            fit = fit_scale_block(
                fixed_residual,
                names=free_names,
                bounds_lo=free_lo,
                bounds_hi=free_hi,
                start_rows=free_starts,
                max_nfev=max_nfev,
            )
            chi2 = float(fit["best"]["chi_square"])
            best_free = dict(zip(free_names, fit["estimate_vector"], strict=True))
            success = bool(fit["best"]["success"])
        except Exception as exc:  # noqa: BLE001 - profile point may fail; record it
            chi2 = float("nan")
            best_free = {}
            success = False
            fit = {"best": {"message": str(exc)}}
        delta = float(chi2 - global_chi2) if np.isfinite(chi2) else float("nan")
        profile_rows.append(
            {
                "fixed_value": fv,
                "chi_square": chi2,
                "delta_chi2": delta,
                "success": success,
                "best_free_scales": best_free,
                "message": str(fit["best"].get("message", "")),
            }
        )

    threshold = 3.84  # 95% for 1 dof
    within = [r["fixed_value"] for r in profile_rows if np.isfinite(r["delta_chi2"]) and r["delta_chi2"] <= threshold]
    interval = [float(min(within)), float(max(within))] if within else None
    finite_deltas = [r["delta_chi2"] for r in profile_rows if np.isfinite(r["delta_chi2"])]
    max_delta = float(max(finite_deltas)) if finite_deltas else float("nan")
    n_grid_points = len(profile_rows)
    n_converged_points = len(finite_deltas)
    if not finite_deltas:
        # every grid fit failed: no finite delta to judge at all
        ident_class = "unresolved_no_converged_points"
    elif not within:
        # finite deltas exist but none reaches the threshold, so the cost is
        # varying (max_delta_chi2 > threshold) and the coarse grid simply
        # missed the 95% region: an unresolved grid diagnostic, not flatness
        ident_class = "unresolved_grid_misses_ci"
    elif max_delta <= threshold:
        # every converged grid point lies inside the 95% region:
        # genuinely flat / unbounded within the grid
        ident_class = "unbounded_or_flat"
    elif interval is not None and interval[0] <= float(grid_arr.min()) and interval[1] >= float(grid_arr.max()):
        ident_class = "flat_over_grid"
    elif interval is not None and (interval[0] <= float(grid_arr.min()) or interval[1] >= float(grid_arr.max())):
        ident_class = "one_sided"
    else:
        ident_class = "bounded"

    return {
        "parameter": name_list[int(fix_index)],
        "fix_index": int(fix_index),
        "grid": [float(x) for x in grid_arr],
        "threshold_delta_chi2_95pct_1dof": threshold,
        "global_best_chi_square": global_chi2,
        "global_best_scales": dict(global_fit["estimate_scales"]),
        "profile": profile_rows,
        "ci95_interval_within_grid": interval,
        "max_delta_chi2": max_delta,
        "n_grid_points": n_grid_points,
        "n_converged_points": n_converged_points,
        "identifiability_class": ident_class,
        "note": "Local 1D re-optimised cost profile (not proof of identifiability; rule 7).",
    }

