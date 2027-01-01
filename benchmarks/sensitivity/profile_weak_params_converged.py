#!/usr/bin/env python3
"""Converged 1D cost profiles for weak CALIBRATE params (SYNTHETIC, rules 7/8).

Fixes the coarse/non-converged diagnostic caveats of
``benchmarks/sensitivity/profile_weak_params.py`` (docs/SENSITIVITY_STUDY.md
§12.1):

* finer grid and larger ``max_nfev`` (declared in the config before running);
* converged P1c stage-specific numerics from the extension config (passed via
  ``stage_key`` to every extension run — ``run_trace`` / ``run_gitt``);
* genuine companion re-optimisation for the Stage-C D_neg/D_pos profiles: the
  companion diffusivity is taken from the free slot of the residual vector and
  re-fitted at every grid point by ``profile_scale_block``, rather than being
  held fixed;
* the 95 % chi-square threshold (1 dof = 3.841) is declared in config and is
  never relaxed.

SYNTHETIC method diagnostic only — not identifiability proof (rule 7) and not
experimental validation (rule 8); no registry/dossier/gate writes (rule 10).
No parameter value is persisted.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))

from pybamm_closed_loop.calibration.staged import (  # noqa: E402
    profile_scale_block,
)

SCOPE_FLAGS: dict[str, Any] = {
    "synthetic_only": True,
    "experimental_validation_claimed": False,
    "identifiability_proven": False,
    "registry_values_written": False,
    "dossier_decisions_changed": False,
}


def _load_ext():
    path = REPO / "benchmarks" / "sensitivity" / "staged_fit_extension.py"
    spec = importlib.util.spec_from_file_location("staged_fit_extension", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO.resolve()))
    except ValueError:
        return str(path)


def load_config(path: Path) -> dict[str, Any]:
    import yaml

    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("config must map")
    return payload


def _classify_profile(prof: dict[str, Any], threshold: float) -> dict[str, Any]:
    """Recompute interval/class with the pre-declared threshold.

    Uses the exact same finite-delta classification as
    ``profile_scale_block`` but with the config-declared threshold (3.841,
    95 %, 1 dof) so no threshold can be silently relaxed.
    """
    rows = prof["profile"]
    grid = [float(x) for x in prof["grid"]]
    finite_deltas = [
        float(r["delta_chi2"])
        for r in rows
        if np.isfinite(r["delta_chi2"])
    ]
    within = [
        float(r["fixed_value"])
        for r in rows
        if np.isfinite(r["delta_chi2"]) and float(r["delta_chi2"]) <= threshold
    ]
    interval = [float(min(within)), float(max(within))] if within else None
    max_delta = float(max(finite_deltas)) if finite_deltas else float("nan")
    if not finite_deltas:
        ident_class = "unresolved_no_converged_points"
    elif not within:
        ident_class = "unresolved_grid_misses_ci"
    elif max_delta <= threshold:
        ident_class = "unbounded_or_flat"
    elif interval is not None and interval[0] <= min(grid) and interval[1] >= max(grid):
        ident_class = "flat_over_grid"
    elif interval is not None and (interval[0] <= min(grid) or interval[1] >= max(grid)):
        ident_class = "one_sided"
    else:
        ident_class = "bounded"
    original_threshold = prof.get("threshold_delta_chi2_95pct_1dof")
    prof["library_threshold_delta_chi2_95pct_1dof"] = original_threshold
    prof["threshold_delta_chi2_95pct_1dof"] = float(threshold)
    prof["ci95_interval_within_grid"] = interval
    prof["max_delta_chi2"] = max_delta
    prof["identifiability_class"] = ident_class
    prof["n_converged_points"] = len(finite_deltas)
    prof["n_success_points"] = int(sum(bool(r.get("success")) for r in rows))
    return prof


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="configs/p2/profile_weak_params_converged.yaml")
    ap.add_argument("--out", default="results/sensitivity")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    cfg_path = (REPO / args.config).resolve()
    cfg = load_config(cfg_path)
    threshold = float(cfg.get("threshold_delta_chi2_95pct_1dof", 3.841))
    if threshold > 3.841 + 1e-9:
        raise ValueError(
            f"threshold {threshold} relaxes the pre-declared 95% 1-dof threshold 3.841"
        )
    ext_rel = str(cfg["extension_config"])
    ext_path = (REPO / ext_rel).resolve()
    ext = _load_ext()
    run_id = str(cfg.get("run_id", "profiles_weak_params_converged"))
    out_root = (REPO / args.out / run_id).resolve()
    if out_root.exists() and not args.force:
        print(f"Refusing to overwrite {out_root} (use --force).")
        return 2
    out_root.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    # load extension config (source of truth for stages/truth/bounds/numerics)
    ext_cfg = load_config(ext_path)
    ctx = ext.load_assembly_context(ext_cfg)
    truth = {str(k): float(v) for k, v in ext_cfg["truth_scale_factors"].items()}
    sigma = float(ext_cfg["noise_sigma_V"])
    n_grid = int(cfg.get("n_grid", 7))
    max_nfev = int(cfg.get("max_nfev", 40))
    stage_c_n_grid = int(cfg.get("stage_c_n_grid", n_grid))
    stage_c_max_nfev = int(cfg.get("stage_c_max_nfev", max_nfev))

    profiles = []

    b_names = list(ext_cfg["stage_b_thermodynamics"]["parameters"])
    c_pos = str(ext_cfg["stage_c_particle_transport"]["positive_parameter"])
    d_names = list(ext_cfg["stage_d_kinetics"]["parameters"])
    e_names_all = list(ext_cfg["stage_e_electrolyte_transport"]["parameters"])
    prior_bcd = {
        **{n: truth[n] for n in b_names},
        c_pos: truth[c_pos],
        **{n: truth[n] for n in d_names},
    }

    def build_trace_stage(stage_key: str, prior_scales: dict[str, float], prefix: str):
        stage = dict(ext_cfg[stage_key])
        names = list(stage["parameters"])
        lo_b, hi_b = ext.resolve_bounds_scale(stage["bounds_scale"], names)
        starts = stage["multi_start"][:1]
        stage_truth = {n: truth[n] for n in names}
        data = ext._make_condition_data(
            ctx,
            ext_cfg,
            {**prior_scales, **stage_truth},
            list(stage["conditions"]),
            prefix=prefix,
            stage_key=stage_key,
        )

        def residual(vec: np.ndarray) -> np.ndarray:
            scales = {**prior_scales, **dict(zip(names, vec, strict=True))}
            chunks = []
            for item in data:
                pred = ext.run_trace(
                    ctx,
                    ext_cfg,
                    scales,
                    item["steps"],
                    item["t_query"],
                    stage_key=stage_key,
                )
                chunks.append((pred - item["voltage_V"]) / sigma)
            return np.concatenate(chunks)

        return names, lo_b, hi_b, starts, residual, prior_scales

    # Stage E
    e_names, e_lo, e_hi, e_starts, e_residual, e_prior = build_trace_stage(
        "stage_e_electrolyte_transport", prior_bcd, "profile_stage_e"
    )
    # Stage F (prior includes E at truth)
    f_prior = {**prior_bcd, **{n: truth[n] for n in e_names_all}}
    f_names, f_lo, f_hi, f_starts, f_residual, f_prior_used = build_trace_stage(
        "stage_f_microstructure", f_prior, "profile_stage_f"
    )

    stage_map = {
        "stage_e_electrolyte_transport": (
            e_names,
            e_lo,
            e_hi,
            e_starts,
            e_residual,
            e_prior,
        ),
        "stage_f_microstructure": (
            f_names,
            f_lo,
            f_hi,
            f_starts,
            f_residual,
            f_prior_used,
        ),
    }

    for target in cfg.get("stage_e_targets", []):
        found = None
        for sk, (names, lo_b, hi_b, starts, residual, prior_scales) in stage_map.items():
            if target in names:
                found = (sk, names, lo_b, hi_b, starts, residual, prior_scales)
                break
        if found is None:
            print(f"SKIP unknown target {target}")
            continue
        sk, names, lo_b, hi_b, starts, residual, prior_scales = found
        idx = names.index(target)
        grid = np.linspace(float(lo_b[idx]), float(hi_b[idx]), n_grid)
        t1 = time.perf_counter()
        prof = profile_scale_block(
            residual,
            names=names,
            bounds_lo=lo_b,
            bounds_hi=hi_b,
            start_rows=starts,
            fix_index=idx,
            grid=grid,
            max_nfev=max_nfev,
        )
        prof = _classify_profile(prof, threshold)
        prof["stage"] = sk
        prof["numeric_stage_key"] = sk
        prof["runtime_s"] = time.perf_counter() - t1
        prof["max_nfev_used"] = max_nfev
        prof["prior_scales_held_fixed"] = {k: float(v) for k, v in prior_scales.items()}
        prof["note"] = (
            "Local 1D re-optimised cost profile with converged stage-specific "
            "numerics and all remaining stage parameters (companion scales) "
            "re-fitted at every grid point. Not proof of identifiability (rule 7)."
        )
        profiles.append(prof)
        print(
            f"profiled {target}: {prof['identifiability_class']} "
            f"interval={prof['ci95_interval_within_grid']} "
            f"success={prof['n_success_points']}/{prof['n_grid_points']} "
            f"({prof['runtime_s']:.1f}s)"
        )

    # --- Stage C D_neg / D_pos profiles (GITT), genuine companion re-opt ---
    stage_c = dict(ext_cfg["stage_c_particle_transport"])
    neg_name = str(stage_c["negative_control_parameter"])
    pos_name = str(stage_c["positive_parameter"])
    gitt = dict(stage_c["gitt"])
    scale_bounds = [float(v) for v in stage_c["scale_bounds"]]
    starts = stage_c["multi_start"][:1]
    stage_c_key = "stage_c_particle_transport"
    # truth data as extension: B truth + D_pos truth, D_neg nominal
    c_truth = {**{n: truth[n] for n in b_names}, pos_name: truth[pos_name], neg_name: 1.0}
    truth_result = ext.run_gitt(ctx, ext_cfg, c_truth, gitt, stage_key=stage_c_key)
    seed = ext.noise_seed(int(ext_cfg["seed"]), "stage_c:gitt_truth_voltage")
    rng = np.random.default_rng(seed)
    clean_v = np.asarray(truth_result.voltage_V, dtype=float)
    noisy_v = clean_v + rng.normal(0.0, sigma, size=clean_v.shape)
    data_features = ext.rest_relaxation_features(truth_result, voltage=noisy_v)

    def _gitt_features(scales: dict[str, float]) -> np.ndarray:
        result = ext.run_gitt(
            ctx, ext_cfg, scales, gitt, stage_key=stage_c_key
        )
        return ext.rest_relaxation_features(result)

    stage_c_targets = set(cfg.get("stage_c_targets", ["negative_control", "positive"]))

    if "negative_control" in stage_c_targets:
        # names order [D_neg, D_pos]; fix_index=0 -> vec[0]=D_neg fixed,
        # vec[1]=D_pos genuinely re-optimised inside profile_scale_block.
        def dneg_residual(vec: np.ndarray) -> np.ndarray:
            scales = {
                **{n: truth[n] for n in b_names},
                pos_name: float(vec[1]),
                neg_name: float(vec[0]),
            }
            return (_gitt_features(scales) - data_features) / sigma

        grid = np.linspace(scale_bounds[0], scale_bounds[1], stage_c_n_grid)
        t1 = time.perf_counter()
        prof = profile_scale_block(
            dneg_residual,
            names=[neg_name, pos_name],
            bounds_lo=np.array([scale_bounds[0], scale_bounds[0]]),
            bounds_hi=np.array([scale_bounds[1], scale_bounds[1]]),
            start_rows=[[s[0], s[0]] for s in starts],
            fix_index=0,
            grid=grid,
            max_nfev=stage_c_max_nfev,
        )
        prof = _classify_profile(prof, threshold)
        prof["stage"] = "stage_c_particle_transport_negative_control"
        prof["numeric_stage_key"] = stage_c_key
        prof["runtime_s"] = time.perf_counter() - t1
        prof["max_nfev_used"] = stage_c_max_nfev
        prof["companion_reoptimised"] = pos_name
        prof["note"] = (
            "Negative-control profile: D_neg held at grid values while D_pos "
            "is genuinely re-fitted at every grid point on the same GITT "
            "features. Converged stage-C numerics. Not identifiability proof (rule 7)."
        )
        profiles.append(prof)
        print(
            f"profiled {neg_name} (neg control): {prof['identifiability_class']} "
            f"interval={prof['ci95_interval_within_grid']} "
            f"success={prof['n_success_points']}/{prof['n_grid_points']} "
            f"({prof['runtime_s']:.1f}s)"
        )

    if "positive" in stage_c_targets:
        # names order [D_pos, D_neg]; fix_index=0 -> vec[0]=D_pos fixed,
        # vec[1]=D_neg genuinely re-optimised inside profile_scale_block.
        def dpos_residual(vec: np.ndarray) -> np.ndarray:
            scales = {
                **{n: truth[n] for n in b_names},
                neg_name: float(vec[1]),
                pos_name: float(vec[0]),
            }
            return (_gitt_features(scales) - data_features) / sigma

        grid = np.linspace(scale_bounds[0], scale_bounds[1], stage_c_n_grid)
        t1 = time.perf_counter()
        prof = profile_scale_block(
            dpos_residual,
            names=[pos_name, neg_name],
            bounds_lo=np.array([scale_bounds[0], scale_bounds[0]]),
            bounds_hi=np.array([scale_bounds[1], scale_bounds[1]]),
            start_rows=[[s[0], s[0]] for s in starts],
            fix_index=0,
            grid=grid,
            max_nfev=stage_c_max_nfev,
        )
        prof = _classify_profile(prof, threshold)
        prof["stage"] = "stage_c_particle_transport_positive"
        prof["numeric_stage_key"] = stage_c_key
        prof["runtime_s"] = time.perf_counter() - t1
        prof["max_nfev_used"] = stage_c_max_nfev
        prof["companion_reoptimised"] = neg_name
        prof["note"] = (
            "D_pos profile: D_pos held at grid values while D_neg is genuinely "
            "re-fitted at every grid point on the same GITT features. "
            "Converged stage-C numerics. Rule 7/8."
        )
        profiles.append(prof)
        print(
            f"profiled {pos_name}: {prof['identifiability_class']} "
            f"interval={prof['ci95_interval_within_grid']} "
            f"success={prof['n_success_points']}/{prof['n_grid_points']} "
            f"({prof['runtime_s']:.1f}s)"
        )

    pybamm_version = str(ext.installed_pybamm_version())

    payload = {
        "schema": "pybamm_closed_loop.sensitivity_profiles.v1",
        "run_id": run_id,
        "label": "SYNTHETIC — converged 1D re-optimised cost profiles (rule 7/8; not identifiability/validation proof)",
        "config_path": _rel(cfg_path),
        "config_sha256": sha256_file(cfg_path),
        "extension_config": ext_rel,
        "extension_config_sha256": sha256_file(ext_path),
        "n_grid": n_grid,
        "max_nfev": max_nfev,
        "stage_c_n_grid": stage_c_n_grid,
        "stage_c_max_nfev": stage_c_max_nfev,
        "threshold_delta_chi2_95pct_1dof": threshold,
        "numerics_by_stage": ext_cfg.get("numerics_by_stage"),
        "stage_c_companion_reoptimisation": True,
        "scope_flags": SCOPE_FLAGS,
        "pybamm_version": pybamm_version,
        "python_version": platform.python_version(),
        "profiles": profiles,
        "runtime_s": time.perf_counter() - t0,
    }

    report_path = out_root / "report.json"
    report_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Converged 1D cost profiles (synthetic)",
        "",
        f"**Label:** {payload['label']}",
        "",
        f"Threshold Δχ² = {threshold} (95%, 1 dof; not relaxed). "
        f"n_grid={n_grid}; max_nfev={max_nfev} "
        f"(Stage C: n_grid={stage_c_n_grid}, max_nfev={stage_c_max_nfev}). "
        f"Config `{payload['config_path']}` (sha256 `{payload['config_sha256'][:8]}…`); "
        f"extension `{payload['extension_config']}` "
        f"(sha256 `{payload['extension_config_sha256'][:8]}…`).",
        "",
        "| param | stage | class | 95% interval (grid) | max Δchi2 | success / grid | converged / grid | runtime_s |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for pr in profiles:
        iv = pr["ci95_interval_within_grid"]
        ivs = f"[{iv[0]:.4f}, {iv[1]:.4f}]" if iv else "none"
        lines.append(
            f"| {pr['parameter']} | {pr['stage']} | {pr['identifiability_class']} | "
            f"{ivs} | {pr['max_delta_chi2']:.3f} | "
            f"{pr['n_success_points']}/{pr['n_grid_points']} | "
            f"{pr['n_converged_points']}/{pr['n_grid_points']} | "
            f"{pr['runtime_s']:.1f} |"
        )
    lines += [
        "",
        "## Notes",
        "",
        "- Δchi2 threshold 3.841 (95%, 1 dof); local re-optimised profiles; multimodality not excluded.",
        "- Stage-C companion diffusivity is genuinely re-optimised at every grid point.",
        "- Converged stage-specific numerics from the P1c gate (mesh_60 non-Stage-D; Stage-D if used).",
        "- Synthetic method diagnostic only (rules 7/8). No registry/dossier/gate writes.",
        f"- Total runtime: {payload['runtime_s']:.1f} s.",
    ]
    (out_root / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    outputs = {
        "report.json": sha256_file(report_path),
        "summary.md": sha256_file(out_root / "summary.md"),
        "manifest.json": "written last; not self-hashed",
    }
    manifest = {
        "schema_version": 1,
        "run_id": run_id,
        "status": "synthetic_converged_profile_method_check_only",
        "label": "SYNTHETIC — converged 1D re-optimised cost profiles (rule 7/8)",
        "inputs": {
            "config": {"path": _rel(cfg_path), "sha256": payload["config_sha256"]},
            "extension_config": {
                "path": ext_rel,
                "sha256": payload["extension_config_sha256"],
            },
            "driver": {
                "path": _rel(Path(__file__).resolve()),
                "sha256": sha256_file(Path(__file__).resolve()),
            },
        },
        "outputs": outputs,
        "scope_flags": SCOPE_FLAGS,
        "pybamm_version": pybamm_version,
        "python_version": platform.python_version(),
        "runtime_s": payload["runtime_s"],
    }
    manifest_path = out_root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {report_path} ({payload['runtime_s']:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
