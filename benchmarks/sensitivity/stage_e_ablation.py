#!/usr/bin/env python3
"""Stage-E protocol ablation (synthetic): CC vs pulse-rest vs combined.

Fits the 4 electrolyte-transport CALIBRATE params under alternative protocols
with the same bounds/starts/noise and earlier stages held at declared truth.
Synthetic method diagnostic only (rules 7/8); no registry/dossier writes.
"""
from __future__ import annotations

import argparse, hashlib, importlib.util, json, sys, time
from pathlib import Path
from typing import Any
import numpy as np

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))
from pybamm_closed_loop.calibration.staged import fit_scale_block, recovery_summary  # noqa: E402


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
    ap.add_argument("--config", default="configs/p2/stage_e_ablation.yaml")
    ap.add_argument("--out", default="results/sensitivity")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    cfg = load_config(REPO / args.config)
    ext = _load_ext()
    run_id = str(cfg.get("run_id", "stage_e_ablation"))
    out_root = (REPO / args.out / run_id).resolve()
    if out_root.exists() and not args.force:
        print(f"Refusing to overwrite {out_root} (use --force).")
        return 2
    out_root.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    ext_cfg = load_config(REPO / cfg["extension_config"])
    ctx = ext.load_assembly_context(ext_cfg)
    truth = {str(k): float(v) for k, v in ext_cfg["truth_scale_factors"].items()}
    sigma = float(cfg.get("noise_sigma_V", ext_cfg["noise_sigma_V"]))
    max_nfev = int(cfg.get("max_nfev", 60))

    stage_e = dict(ext_cfg["stage_e_electrolyte_transport"])
    names = list(stage_e["parameters"])
    lo, hi = ext.resolve_bounds_scale(stage_e["bounds_scale"], names)
    starts = stage_e["multi_start"]
    stage_truth = {n: truth[n] for n in names}

    # hold B-D at truth to isolate Stage E
    b_names = list(ext_cfg["stage_b_thermodynamics"]["parameters"])
    c_pos = str(ext_cfg["stage_c_particle_transport"]["positive_parameter"])
    d_names = list(ext_cfg["stage_d_kinetics"]["parameters"])
    prior_scales = {**{n: truth[n] for n in b_names}, c_pos: truth[c_pos], **{n: truth[n] for n in d_names}}

    rows = []
    for design in cfg["designs"]:
        dname = str(design["name"])
        conditions = list(design["conditions"])
        t1 = time.perf_counter()
        data = ext._make_condition_data(ctx, {**ext_cfg, "noise_sigma_V": sigma}, {**prior_scales, **stage_truth}, conditions, prefix=f"stage_e_ablation:{dname}")

        def residual(vec: np.ndarray, data=data) -> np.ndarray:
            scales = {**prior_scales, **dict(zip(names, vec, strict=True))}
            chunks = []
            for item in data:
                pred = ext.run_trace(ctx, {**ext_cfg, "noise_sigma_V": sigma}, scales, item["steps"], item["t_query"])
                chunks.append((pred - item["voltage_V"]) / sigma)
            return np.concatenate(chunks)

        fit = fit_scale_block(residual, names=names, bounds_lo=lo, bounds_hi=hi, start_rows=starts, max_nfev=max_nfev)
        rec = recovery_summary(names, fit["estimate_scales"], stage_truth)
        # correlation summary
        corr = fit.get("jacobian", {}).get("parameter_correlation_matrix")
        max_corr = None
        if corr:
            m = np.asarray(corr, dtype=float)
            off = np.abs(m[~np.eye(m.shape[0], dtype=bool)])
            max_corr = float(off.max()) if off.size else 0.0
        cond = fit.get("jacobian", {}).get("condition_number")
        row = {
            "design": dname,
            "description": design.get("description"),
            "n_conditions": len(conditions),
            "conditions": [c["name"] for c in conditions],
            "estimate_scales": dict(fit["estimate_scales"]),
            "recovery": rec,
            "max_abs_correlation": max_corr,
            "condition_number": float(cond) if cond is not None else None,
            "runtime_s": time.perf_counter() - t1,
            "fit": ext._public_fit(fit),
        }
        rows.append(row)
        errs = [rec[n]["rel_error_pct"] for n in names]
        print(f"{dname}: max_err={max(errs):.2f}% mean_err={float(np.mean(errs)):.2f}% max|corr|={max_corr:.3f} cond={cond}")

    payload = {
        "schema": "pybamm_closed_loop.stage_e_ablation.v1",
        "run_id": run_id,
        "label": "SYNTHETIC — Stage E protocol ablation (rule 7/8; not identifiability/validation proof)",
        "config_path": _rel((REPO / args.config).resolve()),
        "config_sha256": sha256_file((REPO / args.config).resolve()),
        "extension_config": str(cfg["extension_config"]),
        "parameters": names,
        "prior_scales_held_fixed": {k: float(v) for k, v in prior_scales.items()},
        "designs": rows,
        "runtime_s": time.perf_counter() - t0,
    }
    (out_root / "report.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = ["# Stage-E protocol ablation (synthetic)", "", f"**Label:** {payload['label']}", "", "| design | max err % | mean err % | max|corr| | cond | runtime_s |", "|---|---:|---:|---:|---:|---:|"]
    for r in rows:
        errs = [r["recovery"][n]["rel_error_pct"] for n in names]
        lines.append(f"| {r['design']} | {max(errs):.2f} | {float(np.mean(errs)):.2f} | {r['max_abs_correlation']:.3f} | {r['condition_number']:.2f} | {r['runtime_s']:.1f} |")
    lines += ["", "## Per-parameter error %", "", "| param | " + " | ".join(r['design'] for r in rows) + " |", "|---|" + "|".join("---:" for _ in rows) + "|"]
    for n in names:
        lines.append("| " + n + " | " + " | ".join(f"{rows[i]['recovery'][n]['rel_error_pct']:.2f}" for i in range(len(rows))) + " |")
    lines += ["", "## Notes", "", "- Earlier stages (B-D) held at declared truth to isolate Stage E. Synthetic only (rules 7/8).", "- No auto-apply to extension config; recommendation requires human review."]
    (out_root / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_root / "manifest.json").write_text(json.dumps({"run_id": run_id, "files":["report.json","summary.md","manifest.json"], "runtime_s": payload["runtime_s"]}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out_root / 'report.json'} ({payload['runtime_s']:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
