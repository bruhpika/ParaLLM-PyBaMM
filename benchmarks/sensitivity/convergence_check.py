#!/usr/bin/env python
"""Mesh / solver-tolerance convergence check for the DFN screen and GITT fit.

    .venv/bin/python benchmarks/sensitivity/convergence_check.py \
        --config configs/p2/convergence.yaml --out results/sensitivity

Numerical verification only. Compares the default DFN mesh/solver with finer
meshes and tighter tolerances on the screen conditions (0.5C/1C/2C) and the
Stage-C GITT protocol, and checks whether the ±5% screen elasticities of a
declared shortlist are stable relative to a declared reference level.

This is not parameter fitting, not an identifiability proof (rule 7) and not
experimental validation (rule 8). All PyBaMM calls go through pybamm_engine.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from pybamm_closed_loop.calibration.sensitivity import (  # noqa: E402
    build_inventory,
    elasticity_index,
    mean_abs_index,
)
from pybamm_closed_loop.pybamm_engine.engine import (  # noqa: E402
    installed_pybamm_version,
    verify_parameter_names,
)
from pybamm_closed_loop.pybamm_engine.observables import run_gitt_d  # noqa: E402
from pybamm_closed_loop.pybamm_engine.sensitivity_runs import (  # noqa: E402
    build_scaled_parameter_values,
    run_voltage_trace,
)

_SCIENTIFIC_NOTE = (
    "Numerical verification only: convergence of the numerical solution and "
    "of the local ±5% screen elasticities does not prove parameter "
    "identifiability (rule 7) and is not experimental validation (rule 8). "
    "No parameter is fitted or written."
)
_GITT_REL_TIMES = np.array([0.0, 30.0, 60.0, 90.0, 120.0, 150.0])


def load_config(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text())
    if not isinstance(raw, dict):
        raise ValueError(f"config {path} is not a mapping")
    required = (
        "run_id", "model_name", "parameter_set", "rel_perturbation",
        "levels", "reference_level", "thresholds", "conditions",
        "sensitivity_check",
    )
    for key in required:
        if key not in raw:
            raise ValueError(f"config {path} missing required key {key!r}")
    names = [str(level["name"]) for level in raw["levels"]]
    if raw["reference_level"] not in names:
        raise ValueError(
            f"reference_level {raw['reference_level']!r} not in levels {names}"
        )
    if len(set(names)) != len(names):
        raise ValueError("level names must be unique")
    cond_names = [str(c["name"]) for c in raw["conditions"]]
    if raw["sensitivity_check"]["condition"] not in cond_names:
        raise ValueError("sensitivity_check.condition must name a declared condition")
    return raw


def _level_kwargs(level: dict[str, Any]) -> dict[str, Any]:
    return {
        "var_pts": level.get("var_pts"),
        "rtol": level.get("rtol"),
        "atol": level.get("atol"),
    }


def _gitt_run(
    cfg: dict[str, Any], condition: dict[str, Any], level: dict[str, Any]
):
    pv = build_scaled_parameter_values(cfg["parameter_set"])
    return run_gitt_d(
        pv,
        current_A=float(condition["current_A"]),
        pulse_duration_s=float(condition["pulse_duration_s"]),
        rest_duration_s=float(condition["rest_duration_s"]),
        n_pulses=int(condition["n_pulses"]),
        period_s=float(condition["period_s"]),
        model_name=str(cfg["model_name"]),
        initial_soc=condition.get("initial_soc"),
        **_level_kwargs(level),
    )


def _rest_features(result: Any) -> np.ndarray:
    """Rest-relaxation features at fixed elapsed times, per pulse.

    ``V(t) - V(t_rest_start)`` cancels the (thermodynamic) OCP level and keeps
    only diffusion relaxation; evaluated on a fixed relative time grid so
    levels with different adaptive time steps are directly comparable.
    """
    time = np.asarray(result.time_s, dtype=float)
    voltage = np.asarray(result.voltage_V, dtype=float)
    phase = np.asarray(list(result.phase))
    idx = np.asarray(result.titration_index)
    feats: list[float] = []
    for k in sorted({int(i) for i in idx if int(i) >= 0}):
        mask = (idx == k) & (phase == "rest")
        if not np.any(mask):
            continue
        t_rest = time[mask]
        v_rest = voltage[mask]
        rel_t = t_rest - t_rest[0]
        v_rel = v_rest - v_rest[0]
        # Interpolate only within the observed rest window (no extrapolation).
        # SIM300 misreads the all-caps constant as a Yoda condition.
        grid = _GITT_REL_TIMES[_GITT_REL_TIMES <= rel_t[-1] + 1e-9]  # noqa: SIM300
        feats.extend(np.interp(grid, rel_t, v_rel).tolist())
    return np.asarray(feats, dtype=float)


def _trace_metrics(y: np.ndarray, y_ref: np.ndarray) -> dict[str, float]:
    diff_mV = 1e3 * (np.asarray(y, dtype=float) - np.asarray(y_ref, dtype=float))
    return {
        "rmse_mV": float(np.sqrt(np.mean(diff_mV ** 2))),
        "max_abs_mV": float(np.max(np.abs(diff_mV))),
    }


def run_baselines(cfg: dict[str, Any]) -> tuple[dict[str, dict], dict[str, Any]]:
    """Run every condition at every level; return traces and comparisons."""
    results: dict[str, dict[str, Any]] = {}
    reference_name = str(cfg["reference_level"])
    ref_traces: dict[str, Any] = {}
    for condition in cfg["conditions"]:
        cname = str(condition["name"])
        kind = condition.get("kind", "trace")
        results[cname] = {"kind": kind, "levels": {}}
        if kind == "gitt":
            ref_traces[cname] = _gitt_run(cfg, condition, _reference_level(cfg))
        else:
            t_query = np.linspace(*condition["t_query"])
            results[cname]["t_query"] = t_query.tolist()
            ref_traces[cname] = run_voltage_trace(
                cfg["parameter_set"], cfg["model_name"],
                list(condition["steps"]), t_query,
                **_level_kwargs(_reference_level(cfg)),
            )

    for condition in cfg["conditions"]:
        cname = str(condition["name"])
        kind = condition.get("kind", "trace")
        ref = ref_traces[cname]
        for level in cfg["levels"]:
            lname = str(level["name"])
            t0 = time.perf_counter()
            if kind == "gitt":
                res = _gitt_run(cfg, condition, level)
                # Interpolate this level's voltage onto the reference time grid.
                v_interp = np.interp(
                    np.asarray(ref.time_s, dtype=float),
                    np.asarray(res.time_s, dtype=float),
                    np.asarray(res.voltage_V, dtype=float),
                )
                metrics = _trace_metrics(v_interp, np.asarray(ref.voltage_V))
                f_level = _rest_features(res)
                f_ref = _rest_features(ref)
                if f_level.shape != f_ref.shape:
                    raise ValueError(
                        f"{cname}/{lname}: rest feature shape {f_level.shape} "
                        f"!= reference {f_ref.shape}"
                    )
                f_diff_mV = 1e3 * (f_level - f_ref)
                metrics["feature_rmse_mV"] = float(np.sqrt(np.mean(f_diff_mV ** 2)))
                metrics["feature_max_abs_mV"] = float(np.max(np.abs(f_diff_mV)))
                metrics["n_feature_points"] = int(f_level.size)
            else:
                t_query = np.linspace(*condition["t_query"])
                y = run_voltage_trace(
                    cfg["parameter_set"], cfg["model_name"],
                    list(condition["steps"]), t_query,
                    **_level_kwargs(level),
                )
                metrics = _trace_metrics(y, ref)
                results[cname].setdefault("_y_by_level", {})[lname] = y
            metrics["runtime_s"] = time.perf_counter() - t0
            results[cname]["levels"][lname] = metrics
        if kind != "gitt":
            # keep traces out of JSON; store them in a side map on the dict
            results[cname]["_y_by_level"] = results[cname].get("_y_by_level", {})
    _ = reference_name
    return results, ref_traces


def _reference_level(cfg: dict[str, Any]) -> dict[str, Any]:
    for level in cfg["levels"]:
        if str(level["name"]) == str(cfg["reference_level"]):
            return level
    raise ValueError("reference level missing")


def run_sensitivity_check(
    cfg: dict[str, Any], baseline_results: dict[str, dict]
) -> dict[str, Any]:
    """Evaluate ±rel elasticities for the declared shortlist at every level."""
    sc = cfg["sensitivity_check"]
    cname = str(sc["condition"])
    condition = next(c for c in cfg["conditions"] if str(c["name"]) == cname)
    t_query = np.linspace(*condition["t_query"])
    rel = float(cfg["rel_perturbation"])
    inventory = {spec.pybamm_name: spec for spec in build_inventory(cfg["parameter_set"])}
    specs = []
    for entry in sc["parameters"]:
        name = str(entry["name"])
        if name not in inventory:
            raise KeyError(f"parameter {name!r} not in installed set")
        spec = inventory[name]
        if entry.get("kind") not in (None, spec.kind):
            raise ValueError(
                f"{name!r}: config kind {entry.get('kind')!r} != installed {spec.kind!r}"
            )
        specs.append(spec)

    names = [s.pybamm_name for s in specs]
    verify = verify_parameter_names(names, cfg["parameter_set"])
    if not verify["all_present"]:
        raise ValueError(f"missing parameter names: {verify['missing']}")

    y_by_level = baseline_results[cname]["_y_by_level"]
    per_level: dict[str, dict[str, Any]] = {}
    for level in cfg["levels"]:
        lname = str(level["name"])
        kw = _level_kwargs(level)
        y0 = y_by_level[lname]
        y_scale = float(np.std(y0)) or 1.0
        level_vals: dict[str, Any] = {}
        for spec in specs:
            try:
                if spec.kind == "scalar":
                    base = float(spec.baseline_value)
                    yp = run_voltage_trace(
                        cfg["parameter_set"], cfg["model_name"],
                        list(condition["steps"]), t_query,
                        scalar_overrides={spec.pybamm_name: (1.0 + rel) * base},
                        **kw,
                    )
                    ym = run_voltage_trace(
                        cfg["parameter_set"], cfg["model_name"],
                        list(condition["steps"]), t_query,
                        scalar_overrides={spec.pybamm_name: (1.0 - rel) * base},
                        **kw,
                    )
                elif spec.kind == "function":
                    yp = run_voltage_trace(
                        cfg["parameter_set"], cfg["model_name"],
                        list(condition["steps"]), t_query,
                        function_scale_factors={spec.pybamm_name: 1.0 + rel},
                        **kw,
                    )
                    ym = run_voltage_trace(
                        cfg["parameter_set"], cfg["model_name"],
                        list(condition["steps"]), t_query,
                        function_scale_factors={spec.pybamm_name: 1.0 - rel},
                        **kw,
                    )
                else:
                    raise ValueError(f"unsupported kind {spec.kind!r}")
                s = elasticity_index(yp, ym, y_scale, rel)
                level_vals[spec.pybamm_name] = {
                    "mean_abs_elasticity": mean_abs_index(s),
                    "error": None,
                }
            except Exception as exc:  # record failures honestly per parameter
                level_vals[spec.pybamm_name] = {
                    "mean_abs_elasticity": None,
                    "error": f"{type(exc).__name__}: {exc}",
                }
        per_level[lname] = level_vals

    reference_name = str(cfg["reference_level"])
    ref_vals = per_level[reference_name]
    rel_tol = float(cfg["thresholds"]["sensitivity_rel"])
    abs_tol = float(cfg["thresholds"]["sensitivity_abs"])
    comparisons: dict[str, dict[str, Any]] = {}
    for level in cfg["levels"]:
        lname = str(level["name"])
        rows: dict[str, Any] = {}
        for name in names:
            ref = ref_vals[name]["mean_abs_elasticity"]
            val = per_level[lname][name]["mean_abs_elasticity"]
            if ref is None or val is None:
                rows[name] = {
                    "value": val, "reference": ref, "abs_diff": None,
                    "rel_diff": None, "pass": False,
                    "reason": per_level[lname][name].get("error") or "reference error",
                }
                continue
            diff = abs(val - ref)
            allowed = max(abs_tol, rel_tol * abs(ref))
            rows[name] = {
                "value": val,
                "reference": ref,
                "abs_diff": diff,
                "rel_diff": None if ref == 0 else diff / abs(ref),
                "allowed_abs_diff": allowed,
                "pass": bool(diff <= allowed),
            }
        comparisons[lname] = rows
    return {
        "condition": cname,
        "rel_perturbation": rel,
        "parameters": names,
        "per_level": per_level,
        "comparisons": comparisons,
    }


def build_verdicts(
    cfg: dict[str, Any],
    baselines: dict[str, dict],
    sensitivity: dict[str, Any],
) -> dict[str, Any]:
    th = cfg["thresholds"]
    rmse_tol = float(th["voltage_rmse_mV"])
    max_tol = float(th["voltage_max_abs_mV"])
    verdicts: dict[str, Any] = {}
    for level in cfg["levels"]:
        lname = str(level["name"])
        cond_rows: dict[str, Any] = {}
        traces_ok = True
        for cname, block in baselines.items():
            metrics = block["levels"][lname]
            ok = (
                metrics["rmse_mV"] <= rmse_tol
                and metrics["max_abs_mV"] <= max_tol
            )
            if block["kind"] == "gitt" and "feature_rmse_mV" in metrics:
                ok = ok and (
                    metrics["feature_rmse_mV"] <= rmse_tol
                    and metrics["feature_max_abs_mV"] <= max_tol
                )
            cond_rows[cname] = ok
            traces_ok = traces_ok and ok
        sens_rows = sensitivity["comparisons"][lname]
        sens_ok = all(bool(row["pass"]) for row in sens_rows.values())
        verdicts[lname] = {
            "traces_pass": bool(traces_ok),
            "sensitivity_pass": bool(sens_ok),
            "converged": bool(traces_ok and sens_ok),
            "conditions": cond_rows,
        }
    default_name = str(cfg["levels"][0]["name"])
    passing = [name for name, row in verdicts.items() if row["converged"]]
    first_passing = next(
        (str(level["name"]) for level in cfg["levels"]
         if verdicts[str(level["name"])]["converged"]),
        None,
    )
    return {
        "thresholds": th,
        "reference_level": cfg["reference_level"],
        "per_level": verdicts,
        "default_level": default_name,
        "default_converged": bool(verdicts[default_name]["converged"]),
        "converged_levels": passing,
        "first_converged_level": first_passing,
    }


def render_summary(report: dict[str, Any]) -> str:
    cfg = report["config"]
    verdicts = report["verdicts"]
    th = cfg["thresholds"]
    lines = [
        f"# Numerical convergence check — {report['run_id']}",
        "",
        f"- **Reference level:** `{cfg['reference_level']}`",
        f"- **Thresholds:** trace RMSE ≤ {th['voltage_rmse_mV']} mV, "
        f"max |ΔV| ≤ {th['voltage_max_abs_mV']} mV; elasticity "
        f"|ΔS| ≤ max({th['sensitivity_abs']}, {th['sensitivity_rel']}·|S_ref|)",
        f"- **Default level converged:** **{verdicts['default_converged']}**",
        f"- **First converged level:** `{verdicts['first_converged_level']}`",
        "",
        "## Baseline trace differences vs reference (mV)",
        "",
        "| condition | level | RMSE | max abs | pass |",
        "|---|---|---:|---:|---|",
    ]
    for cname, block in report["baselines"].items():
        for level in cfg["levels"]:
            lname = str(level["name"])
            m = block["levels"][lname]
            ok = verdicts["per_level"][lname]["conditions"][cname]
            lines.append(
                f"| {cname} | `{lname}` | {m['rmse_mV']:.4f} | "
                f"{m['max_abs_mV']:.4f} | {'yes' if ok else 'no'} |"
            )
    lines += [
        "",
        "## ±5% elasticity stability on condition "
        f"`{report['sensitivity']['condition']}`",
        "",
        "| parameter | reference \\|S\\| | " + " | ".join(
            f"`{level['name']}` |" for level in cfg["levels"]
        ),
        "|---|---:|" + "---:|" * len(cfg["levels"]),
    ]
    sens = report["sensitivity"]["comparisons"]
    for name in report["sensitivity"]["parameters"]:
        ref = sens[cfg["reference_level"]][name]["reference"]
        cells = []
        for level in cfg["levels"]:
            row = sens[str(level["name"])][name]
            val = row["value"]
            mark = "ok" if row["pass"] else "FAIL"
            cells.append(f"{val:.4f} ({mark})" if val is not None else "error")
        lines.append(
            f"| `{name}` | {ref:.4f} | " + " | ".join(cells) + " |"
        )
    lines += [
        "",
        f"_{report['scientific_note']}_",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    cfg = load_config(Path(args.config))
    out_dir = Path(args.out) / cfg["run_id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "report.json"
    if report_path.exists() and not args.force:
        print(f"report already exists at {report_path}; use --force to re-run")
        return 0

    rel = float(cfg["rel_perturbation"])
    if not np.isfinite(rel) or rel <= 0.0:
        raise ValueError(f"rel_perturbation must be > 0 and finite, got {rel!r}")

    t0 = time.perf_counter()
    baselines, _ = run_baselines(cfg)
    sensitivity = run_sensitivity_check(cfg, baselines)

    # Strip in-memory traces before JSON serialisation.
    clean_baselines = {}
    y_store: dict[str, dict[str, Any]] = {}
    for cname, block in baselines.items():
        y_store[cname] = {
            k: np.asarray(v).tolist() for k, v in block.get("_y_by_level", {}).items()
        }
        clean_baselines[cname] = {
            "kind": block["kind"],
            **({"t_query": block["t_query"]} if "t_query" in block else {}),
            "levels": block["levels"],
        }
    verdicts = build_verdicts(cfg, clean_baselines, sensitivity)

    report = {
        "run_id": cfg["run_id"],
        "description": cfg.get("description", ""),
        "config": cfg,
        "environment": {
            "python": platform.python_version(),
            "packages": {
                p: getattr(__import__(p), "__version__", "?")
                for p in ("pybamm", "numpy", "scipy")
            },
            "pybamm_version": installed_pybamm_version(),
        },
        "scientific_note": _SCIENTIFIC_NOTE,
        "baselines": clean_baselines,
        "sensitivity": sensitivity,
        "verdicts": verdicts,
        "runtime_s": time.perf_counter() - t0,
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    (out_dir / "traces.json").write_text(json.dumps(y_store, indent=2), encoding="utf-8")
    (out_dir / "summary.md").write_text(render_summary(report), encoding="utf-8")

    print(f"default converged: {verdicts['default_converged']}")
    print(f"first converged level: {verdicts['first_converged_level']}")
    print(f"wrote {report_path} (runtime {report['runtime_s']:.1f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
