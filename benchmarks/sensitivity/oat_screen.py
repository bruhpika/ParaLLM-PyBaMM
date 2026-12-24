#!/usr/bin/env python
"""±5% one-at-a-time (OAT) parameter sensitivity screen (M2).

    .venv/bin/python benchmarks/sensitivity/oat_screen.py \
        --config configs/p2/sensitivity_oat.yaml --out results/sensitivity

Question: which Chen2020 parameters move the DFN terminal voltage by more than
the numerical noise floor at the configured use conditions?

Screening only — no parameter estimation and no persistent parameter change.
Findings feed docs/SENSITIVITY_STUDY.md. A duplicate-baseline (zero-perturbation)
control measures the solver noise floor so small sensitivities are not mistaken
for signal.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from pybamm_closed_loop.calibration.sensitivity import (  # noqa: E402
    build_inventory,
    correlation_matrix,
    elasticity_index,
    max_abs_index,
    mean_abs_index,
    numerical_noise,
    qr_redundancy,
    rank_parameters,
)
from pybamm_closed_loop.pybamm_engine.engine import (  # noqa: E402
    installed_pybamm_version,
    verify_parameter_names,
)
from pybamm_closed_loop.pybamm_engine.sensitivity_runs import (  # noqa: E402
    run_voltage_trace,
)

_SCIENTIFIC_NOTE = (
    "Screening only: a parameter sensitivity is not a parameter estimate, "
    "not an identifiability proof (scientific rule 7) and not experimental "
    "validation (rule 8). Function-valued parameters are perturbed by "
    "scaling their output in memory; reported values are never overwritten."
)


def load_config(path: Path) -> dict:
    raw = yaml.safe_load(path.read_text())
    if not isinstance(raw, dict):
        raise ValueError(f"config {path} is not a mapping")
    for key in ("run_id", "model_name", "parameter_set", "rel_perturbation",
                "conditions", "study_parameters"):
        if key not in raw:
            raise ValueError(f"config {path} missing required key {key!r}")
    return raw


def resolve_study_parameters(cfg: dict) -> list:
    """Validate the pinned study list against the installed set + inventory."""
    inventory = {spec.pybamm_name: spec for spec in build_inventory(cfg["parameter_set"])}
    resolved = []
    for entry in cfg["study_parameters"]:
        name = entry["name"]
        if name not in inventory:
            raise KeyError(f"study parameter {name!r} not in installed "
                           f"{cfg['parameter_set']} parameter set")
        spec = inventory[name]
        kind = entry.get("kind", spec.kind)
        if kind != spec.kind:
            raise ValueError(
                f"study parameter {name!r}: config says kind={kind!r} but the "
                f"installed set reports {spec.kind!r}"
            )
        resolved.append(spec)
    return resolved


def _run_trace(cfg: dict, steps: list[str], t_query: np.ndarray,
               spec, factor: float) -> np.ndarray:
    """One perturbed baseline run for ``spec`` at multiplicative ``factor``."""
    if spec.kind == "scalar":
        overrides = {spec.pybamm_name: factor * float(spec.baseline_value)}
        return run_voltage_trace(
            cfg["parameter_set"], cfg["model_name"], steps, t_query,
            scalar_overrides=overrides,
        )
    if spec.kind == "function":
        return run_voltage_trace(
            cfg["parameter_set"], cfg["model_name"], steps, t_query,
            function_scale_factors={spec.pybamm_name: factor},
        )
    raise ValueError(f"cannot perturb kind={spec.kind!r} ({spec.pybamm_name})")


def screen_condition(cfg: dict, condition: dict, study: list, rel: float) -> dict:
    """Run the baseline + ±rel screen for one condition; returns its block."""
    steps = list(condition["steps"])
    t_query = np.linspace(*condition["t_query"])

    t0 = time.perf_counter()
    y0 = run_voltage_trace(cfg["parameter_set"], cfg["model_name"], steps, t_query)
    if cfg.get("noise_control", True):
        y0_dup = run_voltage_trace(cfg["parameter_set"], cfg["model_name"], steps, t_query)
        noise = numerical_noise(y0, y0_dup)
    else:
        noise = None
    y_scale = float(np.std(y0)) or 1.0

    sensitivities: dict[str, np.ndarray | None] = {}
    errors: dict[str, str] = {}
    mean_abs: dict[str, float | None] = {}
    max_abs: dict[str, float | None] = {}
    for spec in study:
        name = spec.pybamm_name
        try:
            yp = _run_trace(cfg, steps, t_query, spec, 1.0 + rel)
            ym = _run_trace(cfg, steps, t_query, spec, 1.0 - rel)
            s = elasticity_index(yp, ym, y_scale, rel)
        except Exception as exc:  # a bad perturbation must not kill the screen
            errors[name] = f"{type(exc).__name__}: {exc}"
            sensitivities[name] = None
            mean_abs[name] = None
            max_abs[name] = None
            continue
        sensitivities[name] = s
        mean_abs[name] = mean_abs_index(s)
        max_abs[name] = max_abs_index(s)

    return {
        "name": condition["name"],
        "steps": steps,
        "t_query_s": t_query.tolist(),
        "voltage_range_V": [float(y0.min()), float(y0.max())],
        "y_scale": y_scale,
        "noise_control": noise,
        "mean_abs_elasticity": mean_abs,
        "max_abs_elasticity": max_abs,
        "sensitivities": {n: (v.tolist() if v is not None else None)
                          for n, v in sensitivities.items()},
        "errors": errors,
        "runtime_s": time.perf_counter() - t0,
        "_traces": {n: v for n, v in sensitivities.items()},  # not serialised
    }


def build_combined(per_condition: dict, names: list[str], threshold: float | None) -> dict:
    """Ranking + correlation + pivoted QR over the concatenated sensitivity matrix."""
    conditions = list(per_condition)
    # Keep only parameters with a finite sensitivity in every condition.
    complete = [
        n for n in names
        if all(per_condition[c]["_traces"].get(n) is not None for c in conditions)
    ]
    partial = [n for n in names if n not in complete]
    if not complete:
        return {"error": "no parameter has a sensitivity in every condition",
                "excluded_partial": partial}

    jac = np.column_stack(
        [np.concatenate([per_condition[c]["_traces"][n] for c in conditions])
         for n in complete]
    )
    mean_abs = {n: float(np.abs(jac[:, i]).mean()) for i, n in enumerate(complete)}
    ranked = rank_parameters(complete, mean_abs)
    corr = correlation_matrix(jac)
    qr = qr_redundancy(jac, complete)

    # per-condition ranking for stability comparison
    per_condition_rank: dict[str, dict[str, int]] = {}
    for c in conditions:
        order = rank_parameters(
            complete, {n: per_condition[c]["mean_abs_elasticity"].get(n) for n in complete}
        )
        per_condition_rank[c] = {n: i + 1 for i, n in enumerate(order)}

    sensitive = None
    if threshold is not None:
        sensitive = [n for n in ranked if mean_abs[n] > threshold]

    return {
        "conditions": conditions,
        "parameters_complete": complete,
        "excluded_partial": partial,
        "ranked_parameters": ranked,
        "combined_mean_abs_elasticity": mean_abs,
        "correlation_names": complete,
        "correlation_matrix": corr.tolist(),
        "qr_redundancy": qr,
        "per_condition_rank": per_condition_rank,
        "noise_threshold": threshold,
        "sensitive_above_noise_floor": sensitive,
    }


def write_figures(out_dir: Path, report: dict, top_n: int = 40) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as exc:  # figures must never break the benchmark
        print(f"figure generation skipped: {exc}")
        return

    combined = report.get("combined") or {}
    ranked = combined.get("ranked_parameters") or []
    mean_abs = combined.get("combined_mean_abs_elasticity") or {}
    if not ranked:
        return

    # 1) ranked bar chart (top N)
    top = ranked[:top_n]
    fig, ax = plt.subplots(figsize=(9, max(5.0, 0.3 * len(top))))
    vals = [mean_abs[n] for n in top]
    ax.barh(range(len(top))[::-1], vals)
    ax.set_yticks(range(len(top))[::-1],
                  [n.split(" [")[0] for n in top], fontsize=7)
    ax.set_xlabel("mean |elasticity| (combined)")
    ax.set_title(f"sensitivity ranking (top {len(top)} of {len(ranked)})")
    ax.grid(alpha=0.3, axis="x")
    fig.tight_layout()
    fig.savefig(out_dir / "sensitivity_ranking.png", dpi=150)
    plt.close(fig)

    # 2) parameter x condition heatmap
    per_condition = report.get("per_condition") or {}
    conditions = list(per_condition)
    if conditions:
        matrix = np.array([
            [per_condition[c]["mean_abs_elasticity"].get(n) for n in top]
            for c in conditions
        ], dtype=float)
        matrix = np.ma.masked_invalid(matrix)
        fig, ax = plt.subplots(figsize=(9, max(4.0, 0.25 * len(top))))
        im = ax.imshow(matrix, aspect="auto", cmap="viridis")
        ax.set_yticks(range(len(conditions)), conditions)
        ax.set_xticks(range(len(top)), [n.split(" [")[0] for n in top],
                      rotation=45, ha="right", fontsize=7)
        ax.set_title("mean |elasticity| by condition")
        fig.colorbar(im, ax=ax, fraction=0.046, label="mean |S|")
        fig.tight_layout()
        fig.savefig(out_dir / "sensitivity_heatmap.png", dpi=150)
        plt.close(fig)

    # 3) correlation matrix of the combined sensitivity
    corr = np.asarray(combined.get("correlation_matrix") or [], dtype=float)
    names = combined.get("correlation_names") or []
    if corr.size and len(names):
        n_show = min(len(names), top_n)
        fig, ax = plt.subplots(figsize=(8, 7))
        im = ax.imshow(corr[:n_show, :n_show], vmin=-1, vmax=1, cmap="coolwarm")
        labels = [n.split(" [")[0] for n in names[:n_show]]
        ax.set_xticks(range(n_show), labels, rotation=45, ha="right", fontsize=7)
        ax.set_yticks(range(n_show), labels, fontsize=7)
        ax.set_title("sensitivity correlation (combined)")
        fig.colorbar(im, ax=ax, fraction=0.046)
        fig.tight_layout()
        fig.savefig(out_dir / "sensitivity_correlation.png", dpi=150)
        plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--force", action="store_true",
                        help="re-run even if a report.json already exists")
    args = parser.parse_args()

    cfg = load_config(Path(args.config))
    rel = float(cfg["rel_perturbation"])
    if not np.isfinite(rel) or rel <= 0.0:
        raise ValueError(f"rel_perturbation must be finite and > 0, got {rel!r}")

    out_dir = Path(args.out) / cfg["run_id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "report.json"
    if report_path.exists() and not args.force:
        print(f"report already exists at {report_path}; use --force to re-run")
        return 0

    study = resolve_study_parameters(cfg)
    names = [spec.pybamm_name for spec in study]
    verify = verify_parameter_names(names, cfg["parameter_set"])
    if not verify["all_present"]:
        raise ValueError(f"missing parameter names: {verify['missing']}")

    print(f"run_id        : {cfg['run_id']}")
    print(f"parameter_set : {cfg['parameter_set']}  pybamm {installed_pybamm_version()}")
    print(f"study params  : {len(study)} "
          f"({sum(1 for s in study if s.kind == 'scalar')} scalars, "
          f"{sum(1 for s in study if s.kind == 'function')} functions)")
    print(f"conditions    : {[c['name'] for c in cfg['conditions']]}")
    print(f"rel           : {rel}")

    t0 = time.perf_counter()
    per_condition: dict[str, dict] = {}
    for condition in cfg["conditions"]:
        print(f"\n--- condition {condition['name']} ---")
        block = screen_condition(cfg, condition, study, rel)
        per_condition[condition["name"]] = block
        top = sorted(
            ((n, v) for n, v in block["mean_abs_elasticity"].items() if v is not None),
            key=lambda kv: -kv[1],
        )[:8]
        print("  mean |S| (top 8):",
              {n.split(" [")[0]: round(v, 3) for n, v in top})
        if block["errors"]:
            print(f"  errors: {len(block['errors'])}")
        print(f"  runtime {block['runtime_s']:.1f} s")

    # Noise threshold from the strictest (largest) per-condition noise floor.
    floors = [b["noise_control"]["max_rel"] for b in per_condition.values()
              if b.get("noise_control")]
    threshold = 3.0 * max(floors) if floors else None

    combined = build_combined(per_condition, names, threshold)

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
        "screening_threshold_note": (
            "a parameter is 'sensitive above noise floor' only when its combined "
            "mean |elasticity| exceeds 3x the largest duplicate-run noise floor"
        ),
        "per_condition": {
            k: {kk: vv for kk, vv in v.items() if kk != "_traces"}
            for k, v in per_condition.items()
        },
        "combined": combined,
        "runtime_s": time.perf_counter() - t0,
    }

    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_figures(out_dir, report)

    ranked = combined.get("ranked_parameters") or []
    print(f"\ncombined ranking (top 20 of {len(ranked)}):")
    for i, name in enumerate(ranked[:20], 1):
        print(f"  {i:2d}. {name}  "
              f"{combined['combined_mean_abs_elasticity'][name]:.4f}")
    if combined.get("excluded_partial"):
        print(f"excluded from combined (no sensitivity in all conditions): "
              f"{combined['excluded_partial']}")
    print(f"\nwrote {report_path} (runtime {report['runtime_s']:.0f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
