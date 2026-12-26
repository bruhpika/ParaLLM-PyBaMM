#!/usr/bin/env python
"""EIS-kinetics identifiability comparison for the j0 scale pair (SYNTHETIC).

    .venv/bin/python benchmarks/sensitivity/kinetics_eis.py \
        --config configs/p2/kinetics_eis.yaml --out results/sensitivity

The staged 14-parameter extension (results/sensitivity/staged_fit_extension/)
showed that a single short 3C discharge leaves the positive/negative
exchange-current-density scale pair nearly collinear (Jacobian correlation
-0.998; recovery errors 28%/25% under staged priors). This benchmark asks a
narrow method question with a controlled, prior-free synthetic experiment:

  can the EIS observable (pybamm.EISSimulation via pybamm_engine, verified
  surface-form DFN) separate the two j0 scales better than the 3C trace?

Three data designs are fitted on the same declared truth (pos j0 x1.20,
neg j0 x0.85, everything else nominal) with the same noise model, bounds and
multi-start set:

  trace_3c        voltage trace only (replicates the Stage-D data design)
  eis             impedance spectrum only
  eis_plus_trace  both

Separation is judged by the Jacobian parameter correlation and condition
number (identifiability metrics independent of the noise realization), plus
per-parameter recovery error and multi-start spread. SYNTHETIC only: no
experimental claim (rule 8), no identifiability proof beyond this design
(rule 7), no parameter is persisted and no registry/dossier decision changes
(rule 10).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from pybamm_closed_loop import __version__ as package_version  # noqa: E402
from pybamm_closed_loop.calibration.kinetics import (  # noqa: E402
    KINETICS_PAIR,
    VALID_ARMS,
    arm_uses_eis,
    arm_uses_trace,
    eis_residual_vector,
    parse_freq_grid,
    validate_kinetics_config,
)
from pybamm_closed_loop.calibration.staged import (  # noqa: E402
    build_scale_overrides,
    fit_scale_block,
    noise_seed,
    parse_t_query,
    recovery_summary,
    resolve_bounds_scale,
    scale_overrides_for_stage,
)
from pybamm_closed_loop.calibration.sensitivity import build_inventory  # noqa: E402
from pybamm_closed_loop.pybamm_engine import installed_pybamm_version, installed_scalar_values  # noqa: E402
from pybamm_closed_loop.pybamm_engine.observables import compute_eis  # noqa: E402
from pybamm_closed_loop.pybamm_engine.sensitivity_runs import (  # noqa: E402
    build_scaled_parameter_values,
    run_voltage_trace,
)

LABEL_SYNTHETIC = (
    "SYNTHETIC — model-generated data with declared noise and seed; not "
    "experimental validation (scientific rules 7 and 8)"
)
SCIENTIFIC_NOTE = (
    "Prior-free synthetic method comparison for the j0 scale pair. The "
    "correlation/condition metrics are design properties, not noise "
    "realizations; recovery errors are single-realization. NOT experimental "
    "validation (rule 8) and NOT a general identifiability proof (rule 7). "
    "No registry value or dossier decision is written (rule 10)."
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_config(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"config {path} is not a mapping")
    validate_kinetics_config(raw)
    return raw


def load_stage_d_reference(path: Path) -> dict[str, Any] | None:
    """Pull the committed Stage-D correlation/errors for honest context."""
    if not path.is_file():
        return None
    report = json.loads(path.read_text(encoding="utf-8"))
    stage = report.get("stages", {}).get("stage_d_kinetics")
    if not isinstance(stage, dict):
        return None
    jac = stage.get("fit", {}).get("jacobian", {})
    recovery = stage.get("recovery", {})
    return {
        "report_path": str(path),
        "report_sha256": sha256_file(path),
        "max_abs_offdiag_correlation": jac.get("max_abs_offdiag_correlation"),
        "recovery": recovery,
        "note": (
            "Stage D of the staged extension fits the same pair under staged "
            "priors (thermo/diffusivity estimates) with data generated from "
            "the full 14-parameter truth; this benchmark is prior-free with "
            "only the j0 pair offset, so errors are not directly comparable — "
            "the correlation is."
        ),
    }


def make_arm_data(
    cfg: Mapping[str, Any],
    inv: Mapping[str, Any],
    baseline: Mapping[str, float],
    *,
    arm: str,
    truth: Mapping[str, float],
    freqs: np.ndarray,
    t_query: np.ndarray,
    steps: list[str],
) -> dict[str, Any]:
    """Generate the arm's synthetic dataset once from the declared truth."""
    sigma_z = float(cfg["noise_sigma_Z_Ohm"])
    sigma_v = float(cfg["noise_sigma_V"])
    data: dict[str, Any] = {"arm": arm, "uses_trace": arm_uses_trace(arm), "uses_eis": arm_uses_eis(arm)}

    if arm_uses_eis(arm):
        scalar, function = build_scale_overrides(
            truth, inventory=inv, baseline_scalars=baseline
        )
        pv = build_scaled_parameter_values(
            cfg["parameter_set"], scalar_overrides=scalar, function_scale_factors=function
        )
        clean = compute_eis(
            cfg["model_name"], pv, freqs, initial_soc=cfg["eis"].get("initial_soc")
        )
        seed = noise_seed(int(cfg["seed"]), f"{arm}:eis")
        rng = np.random.default_rng(seed)
        noisy = eis_residual_vector(clean) + rng.normal(0.0, sigma_z, size=2 * freqs.size)
        data["eis"] = {
            "frequencies_Hz": freqs,
            "clean_z": eis_residual_vector(clean),
            "noisy_z": noisy,
            "noise_sigma_Z_Ohm": sigma_z,
            "noise_seed": seed,
            "initial_soc": cfg["eis"].get("initial_soc"),
        }
    if arm_uses_trace(arm):
        clean_v = run_trace(cfg, inv, baseline, truth, steps, t_query)
        seed = noise_seed(int(cfg["seed"]), f"{arm}:trace")
        rng = np.random.default_rng(seed)
        noisy_v = clean_v + rng.normal(0.0, sigma_v, size=t_query.size)
        data["trace"] = {
            "steps": steps,
            "t_query": t_query,
            "clean_voltage_V": clean_v,
            "voltage_V": noisy_v,
            "noise_sigma_V": sigma_v,
            "noise_seed": seed,
        }
    return data


def run_trace(
    cfg: Mapping[str, Any],
    inv: Mapping[str, Any],
    baseline: Mapping[str, float],
    scales: Mapping[str, float],
    steps: list[str],
    t_query: np.ndarray,
) -> np.ndarray:
    scalar, function = build_scale_overrides(
        scales, inventory=inv, baseline_scalars=baseline
    )
    return run_voltage_trace(
        cfg["parameter_set"], cfg["model_name"], steps, t_query,
        scalar_overrides=scalar, function_scale_factors=function,
    )


def run_eis(
    cfg: Mapping[str, Any],
    inv: Mapping[str, Any],
    baseline: Mapping[str, float],
    scales: Mapping[str, float],
    freqs: np.ndarray,
) -> np.ndarray:
    scalar, function = build_scale_overrides(
        scales, inventory=inv, baseline_scalars=baseline
    )
    pv = build_scaled_parameter_values(
        cfg["parameter_set"], scalar_overrides=scalar, function_scale_factors=function
    )
    return eis_residual_vector(
        compute_eis(cfg["model_name"], pv, freqs, initial_soc=cfg["eis"].get("initial_soc"))
    )


def fit_arm(
    cfg: Mapping[str, Any],
    inv: Mapping[str, Any],
    baseline: Mapping[str, float],
    *,
    arm: str,
    truth: Mapping[str, float],
    data: Mapping[str, Any],
    freqs: np.ndarray,
) -> dict[str, Any]:
    names = list(KINETICS_PAIR)
    sigma_z = float(cfg["noise_sigma_Z_Ohm"])
    sigma_v = float(cfg["noise_sigma_V"])

    def residual(vec: np.ndarray) -> np.ndarray:
        scales = dict(zip(names, map(float, vec), strict=True))
        chunks: list[np.ndarray] = []
        if arm_uses_eis(arm):
            chunks.append((run_eis(cfg, inv, baseline, scales, freqs) - data["eis"]["noisy_z"]) / sigma_z)
        if arm_uses_trace(arm):
            chunks.append(
                (run_trace(cfg, inv, baseline, scales, data["trace"]["steps"], data["trace"]["t_query"])
                 - data["trace"]["voltage_V"]) / sigma_v
            )
        return np.concatenate(chunks)

    lo, hi = resolve_bounds_scale(cfg["bounds_scale"], names)
    t0 = time.perf_counter()
    fit = fit_scale_block(
        residual,
        names=names,
        bounds_lo=lo,
        bounds_hi=hi,
        start_rows=cfg["multi_start"],
        max_nfev=int(cfg["max_nfev"]),
    )
    fit_public = {k: v for k, v in fit.items() if k != "best_run"}
    estimates = dict(fit["estimate_scales"])
    return {
        "arm": arm,
        "fit": fit_public,
        "estimate_scales": estimates,
        "recovery": recovery_summary(names, estimates, truth),
        "max_abs_correlation": fit["jacobian"]["max_abs_offdiag_correlation"],
        "condition_number": fit["jacobian"]["condition_number"],
        "applied_overrides": scale_overrides_for_stage(
            estimates, inventory=inv, baseline_scalars=baseline
        ),
        "runtime_s": time.perf_counter() - t0,
    }


def render_summary(payload: Mapping[str, Any]) -> str:
    arms = payload["arms"]
    lines = [
        "# EIS-kinetics identifiability comparison (SYNTHETIC)",
        "",
        f"**Label:** {payload['label']}",
        "",
        f"Question: can the EIS observable separate the positive/negative j0 "
        f"scale pair better than a single short 3C discharge? Prior-free "
        f"synthetic design; declared truth pos x{payload['truth_scale_factors'][KINETICS_PAIR[0]]:.2f} / "
        f"neg x{payload['truth_scale_factors'][KINETICS_PAIR[1]]:.2f}.",
        "",
        "| arm | pos j0 err | neg j0 err | max \\|corr\\| | cond | spread (pos/neg) |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for arm in VALID_ARMS:
        a = arms[arm]
        rec = a["recovery"]
        pos_r = rec[KINETICS_PAIR[0]]
        neg_r = rec[KINETICS_PAIR[1]]
        spread = a["fit"]["multi_start_spread_ratio"]
        lines.append(
            f"| {arm} | {pos_r['rel_error_pct']:.2f} % | {neg_r['rel_error_pct']:.2f} % "
            f"| {a['max_abs_correlation']:.3f} | {a['condition_number']:.1f} "
            f"| {spread[KINETICS_PAIR[0]]:.4f} / {spread[KINETICS_PAIR[1]]:.4f} |"
        )
    ref = payload["stage_d_reference"]
    if ref is not None:
        lines += [
            "",
            f"Reference (staged extension Stage D, under staged priors): "
            f"max |corr| **{ref['max_abs_offdiag_correlation']:.3f}**; the "
            "Stage-D errors are not directly comparable (priors + full-truth "
            "data), the collinearity is the same structural problem.",
        ]
    v = payload["verdicts"]
    lines += [
        "",
        "## Verdicts",
        "",
        f"- EIS reduces the j0 pair correlation vs the 3C trace alone: "
        f"**{v['eis_reduces_correlation']}** "
        f"(|corr| {abs(arms['trace_3c']['max_abs_correlation']):.3f} -> "
        f"{abs(arms['eis']['max_abs_correlation']):.3f}).",
        f"- Combining EIS with the 3C trace reduces it further: "
        f"**{v['eis_plus_trace_reduces_further']}** "
        f"(|corr| {abs(arms['eis_plus_trace']['max_abs_correlation']):.3f}).",
        f"- Every arm recovers both scales within "
        f"{v['max_recovery_error_pct']:.1f} % in this noise realization "
        "(prior-free; the Stage-D 28 %/25 % errors were prior bias moving "
        "along the collinear direction).",
        "",
        "## Interpretation and limits",
        "",
        "- The correlation and condition numbers are **design properties** of "
        "the data design, not noise realizations; the recovery errors are "
        "single-realization and would vary with the seed.",
        "- EIS is a small-signal observable at one operating point "
        f"(initial_soc={payload['config']['eis'].get('initial_soc')}); other SOC "
        "points may separate differently.",
        "- The impedance noise model is a simple Gaussian on Z (no "
        "Kramers-Kronig or instrument model); the voltage noise is the same "
        "2 mV convention as the staged studies.",
        f"- {payload['scientific_note']}",
        "",
    ]
    return "\n".join(lines)


def run(config_path: Path, out_root: Path) -> tuple[dict[str, Any], Path]:
    cfg = load_config(config_path)
    truth = {name: float(scale) for name, scale in cfg["truth_scale_factors"].items()}
    specs = build_inventory(cfg["parameter_set"])
    inv = {s.pybamm_name: s for s in specs}
    baseline = installed_scalar_values(cfg["parameter_set"])
    freqs = parse_freq_grid(cfg["eis"]["frequencies_Hz"])
    t_query = parse_t_query(cfg["trace"]["t_query"])
    steps = list(cfg["trace"]["steps"])

    t0 = time.perf_counter()
    arms: dict[str, Any] = {}
    for arm in cfg.get("arms", list(VALID_ARMS)):
        data = make_arm_data(
            cfg, inv, baseline, arm=arm, truth=truth, freqs=freqs, t_query=t_query, steps=steps
        )
        arms[arm] = fit_arm(cfg, inv, baseline, arm=arm, truth=truth, data=data, freqs=freqs)
        arms[arm]["data"] = {
            "uses_trace": data["uses_trace"],
            "uses_eis": data["uses_eis"],
            "n_points": (2 * freqs.size if data["uses_eis"] else 0)
            + (t_query.size if data["uses_trace"] else 0),
            "noise_seeds": {
                "eis": data.get("eis", {}).get("noise_seed"),
                "trace": data.get("trace", {}).get("noise_seed"),
            },
        }

    trace_corr = abs(arms["trace_3c"]["max_abs_correlation"])
    eis_corr = abs(arms["eis"]["max_abs_correlation"])
    combined_corr = abs(arms["eis_plus_trace"]["max_abs_correlation"])
    max_err = max(
        r["rel_error_pct"]
        for arm in arms.values()
        for r in arm["recovery"].values()
    )
    verdicts = {
        "eis_reduces_correlation": bool(eis_corr < trace_corr),
        "eis_plus_trace_reduces_further": bool(combined_corr < eis_corr),
        "max_recovery_error_pct": float(max_err),
    }

    stage_d_path = REPO_ROOT / "results/sensitivity/staged_fit_extension/report.json"
    payload: dict[str, Any] = {
        "run_id": cfg["run_id"],
        "label": LABEL_SYNTHETIC,
        "config": cfg,
        "config_sha256": sha256_file(config_path),
        "environment": {
            "python": platform.python_version(),
            "pybamm_version": installed_pybamm_version(),
            "package_version": package_version,
            "numpy": np.__version__,
        },
        "truth_scale_factors": truth,
        "arms": arms,
        "stage_d_reference": load_stage_d_reference(stage_d_path),
        "verdicts": verdicts,
        "scientific_note": SCIENTIFIC_NOTE,
        "runtime_s": time.perf_counter() - t0,
    }
    out_root.mkdir(parents=True, exist_ok=True)
    report_path = out_root / "report.json"
    summary_path = out_root / "summary.md"
    manifest_path = out_root / "manifest.json"
    report_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    summary_path.write_text(render_summary(payload), encoding="utf-8")
    manifest = {
        "schema_version": 1,
        "run_id": cfg["run_id"],
        "status": "synthetic_method_comparison_only",
        "scientific_note": SCIENTIFIC_NOTE,
        "inputs": {
            "config": {"path": str(config_path), "sha256": sha256_file(config_path)},
        },
        "outputs": {
            "report.json": sha256_file(report_path),
            "summary.md": sha256_file(summary_path),
        },
        "scope_flags": {
            "synthetic_only": True,
            "experimental_validation_claimed": False,
            "identifiability_proven": False,
            "registry_values_written": False,
            "dossier_decisions_changed": False,
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return payload, out_root


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    cfg = load_config(Path(args.config))
    out_dir = Path(args.out) / str(cfg["run_id"])
    if (out_dir / "report.json").exists() and not args.force:
        print(f"report already exists at {out_dir / 'report.json'}; use --force to re-run")
        return 0
    print(f"run_id : {cfg['run_id']}")
    print(f"pybamm : {installed_pybamm_version()}")
    payload, out_root = run(Path(args.config), out_dir)
    for arm in VALID_ARMS:
        a = payload["arms"][arm]
        rec = a["recovery"]
        print(
            f"{arm:14s} |corr| {a['max_abs_correlation']:+.3f} cond {a['condition_number']:.1f} "
            f"pos err {rec[KINETICS_PAIR[0]]['rel_error_pct']:.2f}% "
            f"neg err {rec[KINETICS_PAIR[1]]['rel_error_pct']:.2f}%"
        )
    print(f"verdicts: {payload['verdicts']}")
    print(f"wrote {out_root / 'report.json'} (runtime {payload['runtime_s']:.0f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
