#!/usr/bin/env python3
"""1D cost profiles for weakly-pinned CALIBRATE params (synthetic, rule 7/8).

Re-optimises the remaining stage parameters while fixing one target at a grid
value (profile likelihood style). Uses the same residuals/noise/bounds as the
staged extension (EIS+3C). SYNTHETIC method diagnostic only — not
identifiability proof (rule 7) and not experimental validation (rule 8). No
registry/dossier/gate writes.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="configs/p2/profile_weak_params.yaml")
    ap.add_argument("--out", default="results/sensitivity")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    cfg = load_config(REPO / args.config)
    ext = _load_ext()
    run_id = str(cfg.get("run_id", "profiles_weak_params"))
    out_root = (REPO / args.out / run_id).resolve()
    if out_root.exists() and not args.force:
        print(f"Refusing to overwrite {out_root} (use --force).")
        return 2
    out_root.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    # load extension config (source of truth for stages/truth/bounds)
    ext_cfg = load_config(REPO / cfg["extension_config"])
    ctx = ext.load_assembly_context(ext_cfg)
    truth = {str(k): float(v) for k, v in ext_cfg["truth_scale_factors"].items()}
    sigma = float(ext_cfg["noise_sigma_V"])
    n_grid = int(cfg.get("n_grid", 21))
    max_nfev = int(cfg.get("max_nfev", 60))

    profiles = []

    b_names = list(ext_cfg["stage_b_thermodynamics"]["parameters"])
    c_pos = str(ext_cfg["stage_c_particle_transport"]["positive_parameter"])
    d_names = list(ext_cfg["stage_d_kinetics"]["parameters"])
    e_names_all = list(ext_cfg["stage_e_electrolyte_transport"]["parameters"])
    prior_bcd = {**{n: truth[n] for n in b_names}, c_pos: truth[c_pos], **{n: truth[n] for n in d_names}}

    def build_trace_stage(stage_key: str, prior_scales: dict[str, float], prefix: str):
        stage = dict(ext_cfg[stage_key])
        names = list(stage["parameters"])
        lo_b, hi_b = ext.resolve_bounds_scale(stage["bounds_scale"], names)
        starts = stage["multi_start"][:1]
        stage_truth = {n: truth[n] for n in names}
        data = ext._make_condition_data(ctx, ext_cfg, {**prior_scales, **stage_truth}, list(stage["conditions"]), prefix=prefix)
        def residual(vec: np.ndarray) -> np.ndarray:
            scales = {**prior_scales, **dict(zip(names, vec, strict=True))}
            chunks = []
            for item in data:
                pred = ext.run_trace(ctx, ext_cfg, scales, item["steps"], item["t_query"])
                chunks.append((pred - item["voltage_V"]) / sigma)
            return np.concatenate(chunks)
        return names, lo_b, hi_b, starts, residual, prior_scales

    # Stage E
    e_names, e_lo, e_hi, e_starts, e_residual, e_prior = build_trace_stage("stage_e_electrolyte_transport", prior_bcd, "profile_stage_e")
    # Stage F (prior includes E at truth)
    f_prior = {**prior_bcd, **{n: truth[n] for n in e_names_all}}
    f_names, f_lo, f_hi, f_starts, f_residual, f_prior_used = build_trace_stage("stage_f_microstructure", f_prior, "profile_stage_f")

    stage_map = {
        "stage_e_electrolyte_transport": (e_names, e_lo, e_hi, e_starts, e_residual, e_prior),
        "stage_f_microstructure": (f_names, f_lo, f_hi, f_starts, f_residual, f_prior_used),
    }

    for target in cfg.get("stage_e_targets", []):
        # find which stage contains target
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
        prof = profile_scale_block(residual, names=names, bounds_lo=lo_b, bounds_hi=hi_b, start_rows=starts, fix_index=idx, grid=grid, max_nfev=max_nfev)
        prof["stage"] = sk
        prof["runtime_s"] = time.perf_counter() - t1
        prof["prior_scales_held_fixed"] = {k: float(v) for k, v in prior_scales.items()}
        prof["note"] = "Local 1D re-optimised cost profile (not proof of identifiability; rule 7). Earlier stages held at declared truth to isolate stage shape."
        profiles.append(prof)
        print(f"profiled {target}: {prof['identifiability_class']} interval={prof['ci95_interval_within_grid']} ({prof['runtime_s']:.1f}s)")

    # --- Stage C D_neg negative control (GITT) ---
    stage_c = dict(ext_cfg["stage_c_particle_transport"])
    neg_name = str(stage_c["negative_control_parameter"])
    pos_name = str(stage_c["positive_parameter"])
    gitt = dict(stage_c["gitt"])
    scale_bounds = [float(v) for v in stage_c["scale_bounds"]]
    starts = stage_c["multi_start"][:1]
    # truth data as extension: B truth + D_pos truth, D_neg nominal
    c_truth = {**{n: truth[n] for n in b_names}, pos_name: truth[pos_name], neg_name: 1.0}
    truth_result = ext.run_gitt(ctx, ext_cfg, c_truth, gitt)
    seed = ext.noise_seed(int(ext_cfg["seed"]), "stage_c:gitt_truth_voltage")
    rng = np.random.default_rng(seed)
    clean_v = np.asarray(truth_result.voltage_V, dtype=float)
    noisy_v = clean_v + rng.normal(0.0, sigma, size=clean_v.shape)
    data_features = ext.rest_relaxation_features(truth_result, voltage=noisy_v)

    # D_neg profile (negative control) - fit D_neg alone against data generated with D_neg nominal
    def dneg_residual(vec: np.ndarray) -> np.ndarray:
        scales = {**{n: truth[n] for n in b_names}, pos_name: truth[pos_name], neg_name: float(vec[0])}
        pred = ext.rest_relaxation_features(ext.run_gitt(ctx, ext_cfg, scales, gitt))
        return (pred - data_features) / sigma

    grid = np.linspace(scale_bounds[0], scale_bounds[1], n_grid)
    t1 = time.perf_counter()
    prof = profile_scale_block(
        dneg_residual,
        names=[neg_name, pos_name],  # need 2 params; profile D_neg while re-fitting D_pos
        bounds_lo=np.array([scale_bounds[0], scale_bounds[0]]),
        bounds_hi=np.array([scale_bounds[1], scale_bounds[1]]),
        start_rows=[[s[0], s2[0]] for s, s2 in zip(starts, starts, strict=False)],
        fix_index=0,
        grid=grid,
        max_nfev=int(stage_c.get("max_nfev", 100)),
    )
    prof["stage"] = "stage_c_particle_transport_negative_control"
    prof["runtime_s"] = time.perf_counter() - t1
    prof["note"] = (
        "Negative-control profile: D_neg is held/fixed at grid values while D_pos is re-fit "
        "on the same GITT features. D_neg was nominal in data generation (should be weakly constrained). "
        "Not identifiability proof (rule 7)."
    )
    profiles.append(prof)
    print(f"profiled {neg_name} (neg control): {prof['identifiability_class']} interval={prof['ci95_interval_within_grid']} ({prof['runtime_s']:.1f}s)")

    # also D_pos profile for reference
    def dpos_residual(vec: np.ndarray) -> np.ndarray:
        scales = {**{n: truth[n] for n in b_names}, neg_name: 1.0, pos_name: float(vec[0])}
        pred = ext.rest_relaxation_features(ext.run_gitt(ctx, ext_cfg, scales, gitt))
        return (pred - data_features) / sigma

    t1 = time.perf_counter()
    prof = profile_scale_block(
        dpos_residual,
        names=[pos_name, neg_name],
        bounds_lo=np.array([scale_bounds[0], scale_bounds[0]]),
        bounds_hi=np.array([scale_bounds[1], scale_bounds[1]]),
        start_rows=[[s[0], s2[0]] for s, s2 in zip(starts, starts, strict=False)],
        fix_index=0,
        grid=grid,
        max_nfev=int(stage_c.get("max_nfev", 100)),
    )
    prof["stage"] = "stage_c_particle_transport_positive"
    prof["runtime_s"] = time.perf_counter() - t1
    prof["note"] = "D_pos profile with D_neg re-fit (nominal D_neg in truth). Rule 7/8."
    profiles.append(prof)
    print(f"profiled {pos_name}: {prof['identifiability_class']} interval={prof['ci95_interval_within_grid']} ({prof['runtime_s']:.1f}s)")

    payload = {
        "schema": "pybamm_closed_loop.sensitivity_profiles.v1",
        "run_id": run_id,
        "label": "SYNTHETIC — 1D re-optimised cost profiles (rule 7/8; not identifiability/validation proof)",
        "config_path": _rel((REPO / args.config).resolve()),
        "config_sha256": sha256_file((REPO / args.config).resolve()),
        "extension_config": str(cfg["extension_config"]),
        "n_grid": n_grid,
        "max_nfev": max_nfev,
        "profiles": profiles,
        "runtime_s": time.perf_counter() - t0,
    }

    report = out_root / "report.json"
    report.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = ["# 1D cost profiles (synthetic)", "", f"**Label:** {payload['label']}", "", "| param | stage | class | 95% interval (grid) | max Δchi2 | runtime_s |", "|---|---|---|---:|---:|---:|"]
    for pr in profiles:
        iv = pr["ci95_interval_within_grid"]
        ivs = f"[{iv[0]:.4f}, {iv[1]:.4f}]" if iv else "none"
        lines.append(f"| {pr['parameter']} | {pr['stage']} | {pr['identifiability_class']} | {ivs} | {pr['max_delta_chi2']:.3f} | {pr['runtime_s']:.1f} |")
    lines += ["", "## Notes", "", "- Δchi2 threshold 3.84 (95%, 1 dof). Local re-optimised profiles; multimodality not excluded.", "- Synthetic method diagnostic only (rules 7/8). No registry/dossier/gate writes."]
    (out_root / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_root / "manifest.json").write_text(json.dumps({"run_id": run_id, "files": ["report.json","summary.md","manifest.json"], "runtime_s": payload["runtime_s"]}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {report} ({payload['runtime_s']:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
