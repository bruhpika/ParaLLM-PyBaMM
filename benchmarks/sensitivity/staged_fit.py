#!/usr/bin/env python
"""Synthetic staged parametrization (M3) — SYNTHETIC only, never experimental.

    .venv-ecosystem312/bin/python benchmarks/sensitivity/staged_fit.py \
        --config configs/p2/staged_fit.yaml --out results/sensitivity

Implements the professor's staged method on model-generated data:

  Stage A  fix geometry at registry/nominal values (not fitted);
  Stage B  fit thermodynamic scalars at C/20 (kinetics/transport frozen) via
           the repo's PyBOP path (calibration/synthetic + calibration/fitting);
  Stage C  fit transport scale factors from a low-SOC GITT-like protocol with
           thermodynamics held at the Stage-B result, using scale factors +
           scipy (PyBOP's finite-difference gradient is unreliable at
           diffusivity magnitudes ~1e-15; the repo's own diffusivity recovery
           uses the same scale-factor device); the negative particle
           diffusivity is the negative control;
  Stage D  validate the staged set on held-out rates against the all-nominal
           baseline, and check that adding the unobservable negative
           diffusivity changes held-out error by less than the tolerance.

Rules 7/8 apply: recovery is a method check, not identifiability proof and not
experimental validation. Every number here is model-generated.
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

from pybamm_closed_loop.calibration.sensitivity import build_inventory  # noqa: E402
from pybamm_closed_loop.pybamm_engine.engine import (  # noqa: E402
    installed_pybamm_version,
    installed_scalar_values,
)
from pybamm_closed_loop.pybamm_engine.observables import run_gitt_d  # noqa: E402
from pybamm_closed_loop.pybamm_engine.sensitivity_runs import (  # noqa: E402
    build_scaled_parameter_values,
    run_voltage_trace,
)

LABEL_SYNTHETIC = (
    "SYNTHETIC — model-generated data with declared noise and seed; not "
    "experimental validation (scientific rules 7 and 8)"
)
SCIENTIFIC_NOTE = (
    "Staged synthetic recovery validates the workflow under the assumptions of "
    "the generating model. It is NOT experimental validation and does NOT prove "
    "parameter identifiability (scientific rules 7 and 8). Geometry is fixed, "
    "not fitted; no registry record or dossier decision is changed (rule 10)."
)


def load_config(path: Path) -> dict:
    raw = yaml.safe_load(path.read_text())
    if not isinstance(raw, dict):
        raise ValueError(f"config {path} is not a mapping")
    for key in ("run_id", "parameter_set", "model_name", "noise_sigma_V", "seed",
                "truth_scale_factors", "stage_b", "stage_c", "stage_d"):
        if key not in raw:
            raise ValueError(f"config {path} missing required key {key!r}")
    return raw


def absolute_truth(cfg: dict, nominal: dict[str, float]) -> dict[str, float]:
    """Convert declared multiplicative truth offsets to absolute values."""
    return {
        name: float(scale) * float(nominal[name])
        for name, scale in cfg["truth_scale_factors"].items()
    }


# --------------------------------------------------------------------------
# Stage A — geometry fixed (report only)
# --------------------------------------------------------------------------
def stage_a_fixed_geometry(parameter_set: str) -> list[dict[str, Any]]:
    """Geometry parameters held at their nominal/registry values (not fitted)."""
    out = []
    for spec in build_inventory(parameter_set):
        if spec.category != "geometry":
            continue
        out.append({
            "pybamm_name": spec.pybamm_name,
            "value": spec.baseline_value,
            "status": spec.status,
            "canonical_id": spec.canonical_id,
            "decision": "FIX",
            "note": "geometry fixed from the installed/registry value, not fitted",
        })
    return out


# --------------------------------------------------------------------------
# Stage B — thermodynamic recovery at C/20 (PyBOP path)
# --------------------------------------------------------------------------
def run_stage_b(cfg: dict, nominal: dict[str, float], truth: dict[str, float]) -> dict:
    from pybamm_closed_loop.calibration.fitting import (
        FitParameter,
        FitSpec,
        build_problem,
        run_fit_with_result,
    )
    from pybamm_closed_loop.calibration.synthetic import (
        SyntheticCondition,
        SyntheticSpec,
        generate_datasets,
    )

    sb = cfg["stage_b"]
    lo_scale, hi_scale = (float(v) for v in sb["bounds_scale"])
    fit_names = list(sb["fit_parameters"])

    spec = SyntheticSpec(
        parameter_set=cfg["parameter_set"],
        model_name=cfg["model_name"],
        true_values=truth,
        conditions=[SyntheticCondition(name=sb["name"], steps=list(sb["steps"]))],
        noise_sigma_V=float(cfg["noise_sigma_V"]),
        seed=int(cfg["seed"]),
        description="stage B low-rate thermodynamic recovery (SYNTHETIC)",
    )
    spec.validate()
    datasets = generate_datasets(spec)
    _, dataset, data_meta = datasets[0]

    fit = FitSpec(
        parameter_set=cfg["parameter_set"],
        model_name=cfg["model_name"],
        fit_parameters=[
            FitParameter(
                name=name,
                initial_value=float(nominal[name]),
                bounds=(lo_scale * float(nominal[name]), hi_scale * float(nominal[name])),
            )
            for name in fit_names
        ],
        maxiter=int(sb.get("maxiter", 60)),
        description="stage B thermodynamic fit at C/20 (SYNTHETIC)",
    )
    fit.validate()
    problem, build_info = build_problem([(sb["name"], dataset)], fit)

    # Declared multi-start (scale factors on nominal); a single nominal start
    # stalls in a shallow region, so every declared start is run and the best
    # final cost is reported (all starts are recorded for transparency).
    start_rows = sb.get("multi_start") or [[1.0] * len(fit_names)]
    runs = []
    for row in start_rows:
        x0 = [
            float(scale) * float(nominal[name])
            for scale, name in zip(row, fit_names, strict=True)
        ]
        rep, _ = run_fit_with_result(problem, fit, truth=truth, initial_values=x0)
        runs.append(rep)
    report = min(runs, key=lambda r: r["final_cost"])

    fitted = {p["name"]: float(p["estimate"]) for p in report["parameters"]}
    recovery = report.get("recovery", {})
    return {
        "name": sb["name"],
        "steps": list(sb["steps"]),
        "data_meta": data_meta,
        "build_info": build_info,
        "fit": report,
        "fitted_values": fitted,
        "multi_start_runs": runs,
        "all_start_estimates": [
            {p["name"]: float(p["estimate"]) for p in r["parameters"]} for r in runs
        ],
        "recovery": {
            name: {
                "truth": recovery[name]["truth"],
                "estimate": recovery[name]["estimate"],
                "rel_error_pct": recovery[name]["rel_error_pct"],
            }
            for name in fit_names
            if name in recovery
        },
    }


# --------------------------------------------------------------------------
# Stage C — transport scale-factor recovery from low-SOC GITT (scipy path)
# --------------------------------------------------------------------------
def _gitt_voltage(
    cfg: dict,
    nominal: dict[str, float],
    thermo_values: dict[str, float],
    diff_scales: dict[str, float],
) -> np.ndarray:
    """GITT voltage for the declared protocol at the given thermo + diff scales."""
    overrides: dict[str, float] = dict(thermo_values)
    for name, scale in diff_scales.items():
        overrides[name] = float(scale) * float(nominal[name])
    pv = build_scaled_parameter_values(cfg["parameter_set"], scalar_overrides=overrides)
    g = cfg["stage_c"]["gitt"]
    result = run_gitt_d(
        pv,
        current_A=float(g["current_A"]),
        pulse_duration_s=float(g["pulse_duration_s"]),
        rest_duration_s=float(g["rest_duration_s"]),
        n_pulses=int(g["n_pulses"]),
        period_s=float(g["period_s"]),
        model_name=str(cfg["model_name"]),
        initial_soc=g.get("initial_soc"),
    )
    return np.asarray(result.voltage_V, dtype=float).reshape(-1)


def _fit_scale(
    cfg: dict,
    nominal: dict[str, float],
    thermo_values: dict[str, float],
    param_name: str,
    data: np.ndarray,
    sigma: float,
    truth_scale: float,
) -> dict[str, Any]:
    """Weighted least-squares fit of one multiplicative scale factor (trf)."""
    from scipy.optimize import least_squares

    sc = cfg["stage_c"]
    lo, hi = (float(v) for v in sc["scale_bounds"])

    def residual(scale_vec: np.ndarray) -> np.ndarray:
        pred = _gitt_voltage(cfg, nominal, thermo_values, {param_name: float(scale_vec[0])})
        if pred.shape != data.shape:
            raise ValueError(
                f"GITT prediction shape {pred.shape} != data shape {data.shape}"
            )
        return (pred - data) / float(sigma)

    starts = [np.asarray(row, dtype=float) for row in sc["multi_start"]]
    runs = []
    for x0 in starts:
        res = least_squares(
            residual,
            x0,
            bounds=(lo, hi),
            method="trf",
            max_nfev=int(sc.get("max_nfev", 100)),
        )
        runs.append(res)
    best = min(runs, key=lambda r: float(np.sum(r.fun ** 2)))
    estimate = float(best.x[0])
    return {
        "parameter": param_name,
        "estimate_scale": estimate,
        "truth_scale": float(truth_scale),
        "rel_error_pct": abs(estimate - float(truth_scale)) / abs(float(truth_scale)) * 100.0,
        "chi_square": float(np.sum(best.fun ** 2)),
        "nfev": int(best.nfev),
        "success": bool(best.success),
        "message": str(best.message),
        "start_scales": [float(s[0]) for s in starts],
        "all_start_estimates": [float(r.x[0]) for r in runs],
    }


def run_stage_c(
    cfg: dict,
    nominal: dict[str, float],
    truth: dict[str, float],
    theta_thermo: dict[str, float],
) -> dict[str, Any]:
    """Fit positive + negative particle diffusivity scales from GITT.

    Thermodynamics are held at the Stage-B result (the staged approximation);
    each diffusivity is fitted separately so the positive/negative controls are
    isolated. Data are generated once from the full declared truth.
    """
    sc = cfg["stage_c"]
    sigma = float(cfg["noise_sigma_V"])
    pos_name = str(sc["positive_parameter"])
    neg_name = str(sc["negative_control_parameter"])

    truth_scales = {name: float(v) / float(nominal[name]) for name, v in truth.items()}
    # data-generating truth: full declared truth (thermo at truth, both diffs at truth)
    truth_diffs = {pos_name: truth_scales[pos_name], neg_name: truth_scales[neg_name]}
    truth_signal = _gitt_voltage(cfg, nominal, truth, truth_diffs)
    rng = np.random.default_rng(int(cfg["seed"]))
    data = truth_signal + rng.normal(0.0, sigma, size=truth_signal.shape)

    positive = _fit_scale(
        cfg, nominal, theta_thermo, pos_name, data, sigma, truth_scales[pos_name]
    )
    negative = _fit_scale(
        cfg, nominal, theta_thermo, neg_name, data, sigma, truth_scales[neg_name]
    )
    return {
        "protocol": dict(sc["gitt"]),
        "thermodynamics_fixed_at": dict(theta_thermo),
        "n_samples": int(data.size),
        "truth_scales": {pos_name: truth_scales[pos_name], neg_name: truth_scales[neg_name]},
        "positive_fit": positive,
        "negative_control_fit": negative,
    }


# --------------------------------------------------------------------------
# Stage D — held-out-rate validation + negative-control check
# --------------------------------------------------------------------------
def generate_held_out(cfg: dict, truth: dict[str, float]) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Synthetic held-out discharge data at every declared rate (full truth)."""
    from pybamm_closed_loop.calibration.synthetic import (
        SyntheticCondition,
        SyntheticSpec,
        generate_datasets,
    )

    conditions = [
        SyntheticCondition(name=str(c["name"]), steps=list(c["steps"]))
        for c in cfg["stage_d"]["held_out"]
    ]
    spec = SyntheticSpec(
        parameter_set=cfg["parameter_set"],
        model_name=cfg["model_name"],
        true_values=truth,
        conditions=conditions,
        noise_sigma_V=float(cfg["noise_sigma_V"]),
        seed=int(cfg["seed"]),
        description="stage D held-out validation data (SYNTHETIC)",
    )
    spec.validate()
    out: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for name, dataset, _ in generate_datasets(spec):
        out[name] = (
            np.asarray(dataset["Time [s]"], dtype=float),
            np.asarray(dataset["Voltage [V]"], dtype=float),
        )
    return out


def _voltage_rmse(v_data: np.ndarray, v_pred: np.ndarray) -> float:
    if v_data.shape != v_pred.shape:
        raise ValueError(f"shape mismatch {v_data.shape} vs {v_pred.shape}")
    return float(np.sqrt(np.mean((np.asarray(v_data) - np.asarray(v_pred)) ** 2)))


def run_stage_d(
    cfg: dict,
    truth: dict[str, float],
    theta_thermo: dict[str, float],
    pos_name: str,
    neg_name: str,
    theta_pos_scale: float,
    theta_neg_scale: float,
    nominal: dict[str, float],
) -> dict[str, Any]:
    """Held-out-rate validation of three arms + the unobservable-adds-nothing check.

    Arms (all scalar overrides applied to the nominal Chen2020 set):
      baseline                 — nothing fitted (all nominal);
      staged                   — Stage-B thermodynamics + sensitive D_pos;
      staged_plus_unobservable — staged + the poorly-constrained D_neg.
    """
    held_out = generate_held_out(cfg, truth)

    arms: dict[str, dict[str, float]] = {
        "baseline": {},
        "staged": {**theta_thermo, pos_name: theta_pos_scale * float(nominal[pos_name])},
        "staged_plus_unobservable": {
            **theta_thermo,
            pos_name: theta_pos_scale * float(nominal[pos_name]),
            neg_name: theta_neg_scale * float(nominal[neg_name]),
        },
    }

    per_arm: dict[str, dict[str, Any]] = {}
    for arm_name, overrides in arms.items():
        errors: dict[str, float] = {}
        for cond in cfg["stage_d"]["held_out"]:
            cname = str(cond["name"])
            t_data, v_data = held_out[cname]
            v_pred = run_voltage_trace(
                cfg["parameter_set"], cfg["model_name"], list(cond["steps"]),
                t_data, scalar_overrides=overrides,
            )
            errors[cname] = _voltage_rmse(v_data, v_pred)
        per_arm[arm_name] = {
            "rmse_V": errors,
            "mean_rmse_V": float(np.mean(list(errors.values()))),
            "n_fitted_parameters": len(overrides),
        }

    base_mean = per_arm["baseline"]["mean_rmse_V"]
    staged_mean = per_arm["staged"]["mean_rmse_V"]
    plus_mean = per_arm["staged_plus_unobservable"]["mean_rmse_V"]

    tol = float(cfg["stage_d"].get("tolerance", 0.99))
    noise = float(cfg["noise_sigma_V"])
    sensitive_improves = staged_mean < base_mean * tol
    delta = plus_mean - staged_mean
    # "adds nothing" is judged against the declared measurement noise: a change
    # smaller than the noise floor is not a meaningful held-out improvement.
    unobservable_adds_nothing = abs(delta) <= noise

    return {
        "tolerance": tol,
        "noise_sigma_V": noise,
        "arms": per_arm,
        "verdicts": {
            "sensitive_improves_held_out": sensitive_improves,
            "sensitive_improves_observed": sensitive_improves,
            "unobservable_adds_nothing": unobservable_adds_nothing,
            "unobservable_delta_V": delta,
            "unobservable_delta_rel_pct": (delta / staged_mean * 100.0) if staged_mean else None,
            "unobservable_delta_below_noise": abs(delta) <= noise,
            "prediction_reproduced": bool(sensitive_improves and unobservable_adds_nothing),
        },
        "scientific_note": (
            "Held-out RMSE is measured against synthetic (noisy) held-out data. "
            "The improve / adds-nothing verdicts are method checks against the "
            "declared noise floor, not experimental validation (rule 8)."
        ),
    }


def write_summary(payload: dict, path: Path) -> None:
    b = payload["stage_b"]
    c = payload["stage_c"]
    d = payload["stage_d"]
    lines = [
        "# M3 — synthetic staged parametrization",
        "",
        f"**Label:** {payload['label']}",
        "",
        "## Stage A — geometry fixed",
        "",
        f"- {len(payload['stage_a']['fixed_geometry'])} geometry parameters held "
        "at their installed/registry values (decision `FIX`, not fitted).",
        "",
        "## Stage B — thermodynamics at C/20",
        "",
        f"- fit: {', '.join(b['recovery'])}",
        f"- final cost {b['fit']['final_cost']:.4e}, success {b['fit']['success']}, "
        f"evaluations {b['fit']['n_evaluations']}",
        "",
        "| parameter | truth | estimate | rel err |",
        "|---|---:|---:|---:|",
    ]
    for name, r in b["recovery"].items():
        lines.append(
            f"| {name} | {r['truth']:.4g} | {r['estimate']:.4g} | "
            f"{r['rel_error_pct']:.2f} % |"
        )
    lines += [
        "",
        "## Stage C — transport from low-SOC GITT",
        "",
        f"- thermodynamics held at Stage-B result: {c['thermodynamics_fixed_at']}",
        f"- protocol: {c['protocol']}",
        "",
        "| arm | truth scale | estimate scale | rel err | converged |",
        "|---|---:|---:|---:|---|",
    ]
    for key in ("positive_fit", "negative_control_fit"):
        f = c[key]
        label = "positive (D_pos)" if key == "positive_fit" else "negative control (D_neg)"
        lines.append(
            f"| {label} | {f['truth_scale']:.3f} | {f['estimate_scale']:.3f} | "
            f"{f['rel_error_pct']:.1f} % | {f['success']} |"
        )
    v = d["verdicts"]
    lines += [
        "",
        "## Stage D — held-out validation (0.5C / 1C / 2C)",
        "",
        "| arm | mean RMSE [mV] |",
        "|---|---:|",
    ]
    for arm in ("baseline", "staged", "staged_plus_unobservable"):
        lines.append(
            f"| {arm} | {d['arms'][arm]['mean_rmse_V'] * 1000.0:.3f} |"
        )
    lines += [
        "",
        f"- sensitive params improve held-out: **{v['sensitive_improves_held_out']}**",
        f"- adding unobservable D_neg changes held-out by "
        f"{v['unobservable_delta_V'] * 1000.0:+.4f} mV "
        f"({v['unobservable_delta_rel_pct']:+.3f} %) -> adds nothing: "
        f"**{v['unobservable_adds_nothing']}**",
        f"- prediction reproduced: **{v['prediction_reproduced']}**",
        "",
        "## Limits",
        "",
        f"- {payload['scientific_note']}",
        "- Stage B/C fit synthetic data generated from a deliberately offset "
        "truth; recovery error is measured against that declared truth.",
        "- Stage C uses thermodynamics from Stage B (staged error accumulation), "
        "and each diffusivity is fitted separately so the controls stay isolated.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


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

    nominal = installed_scalar_values(cfg["parameter_set"])
    truth = absolute_truth(cfg, nominal)
    pos_name = str(cfg["stage_c"]["positive_parameter"])
    neg_name = str(cfg["stage_c"]["negative_control_parameter"])

    print(f"run_id      : {cfg['run_id']}")
    print(f"pybamm      : {installed_pybamm_version()}")
    print(f"truth       : {truth}")

    t0 = time.perf_counter()

    stage_a = {"fixed_geometry": stage_a_fixed_geometry(cfg["parameter_set"])}
    print(f"stage A     : {len(stage_a['fixed_geometry'])} geometry params fixed")

    print("stage B     : thermodynamic fit at C/20 ...")
    stage_b = run_stage_b(cfg, nominal, truth)
    for name, r in stage_b["recovery"].items():
        print(f"  {name}: est={r['estimate']:.4g} truth={r['truth']:.4g} "
              f"rel_err={r['rel_error_pct']:.2f}%")

    theta_thermo = stage_b["fitted_values"]
    print("stage C     : GITT transport scale fit ...")
    stage_c = run_stage_c(cfg, nominal, truth, theta_thermo)
    for key in ("positive_fit", "negative_control_fit"):
        f = stage_c[key]
        print(f"  {f['parameter']}: scale est={f['estimate_scale']:.3f} "
              f"truth={f['truth_scale']:.3f} rel_err={f['rel_error_pct']:.1f}% "
              f"success={f['success']}")

    print("stage D     : held-out validation ...")
    stage_d = run_stage_d(
        cfg, truth, theta_thermo, pos_name, neg_name,
        stage_c["positive_fit"]["estimate_scale"],
        stage_c["negative_control_fit"]["estimate_scale"],
        nominal,
    )
    for arm in ("baseline", "staged", "staged_plus_unobservable"):
        print(f"  {arm}: mean RMSE {stage_d['arms'][arm]['mean_rmse_V'] * 1000.0:.3f} mV")
    print(f"  verdicts: {stage_d['verdicts']}")

    payload = {
        "run_id": cfg["run_id"],
        "label": LABEL_SYNTHETIC,
        "config": cfg,
        "environment": {
            "python": platform.python_version(),
            "packages": {
                p: getattr(__import__(p), "__version__", "?")
                for p in ("pybamm", "pybop", "numpy", "scipy")
            },
            "pybamm_version": installed_pybamm_version(),
        },
        "truth_values_absolute": truth,
        "stage_a": stage_a,
        "stage_b": stage_b,
        "stage_c": stage_c,
        "stage_d": stage_d,
        "scientific_note": SCIENTIFIC_NOTE,
        "runtime_s": time.perf_counter() - t0,
    }
    report_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    write_summary(payload, out_dir / "summary.md")
    print(f"\nwrote {report_path} (runtime {payload['runtime_s']:.0f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
