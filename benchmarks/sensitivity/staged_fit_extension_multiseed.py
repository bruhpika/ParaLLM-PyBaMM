#!/usr/bin/env python3
"""Multiseed stability wrapper for staged_fit_extension (synthetic, rule 7/8)."""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, sys, time
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))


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
    ap.add_argument("--config", default="configs/p2/staged_fit_extension_multiseed.yaml")
    ap.add_argument("--out", default="results/sensitivity")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    cfg = load_config(REPO / args.config)
    ext = _load_ext()
    run_id = str(cfg.get("run_id", "staged_fit_extension_multiseed"))
    out_root = (REPO / args.out / run_id).resolve()
    if out_root.exists() and not args.force:
        print(f"Refusing to overwrite {out_root} (use --force).")
        return 2
    out_root.mkdir(parents=True, exist_ok=True)

    base = load_config(REPO / cfg["base_config"])
    seeds = [int(s) for s in cfg["seeds"]]
    reports = []
    per_seed = []
    t0 = time.perf_counter()
    for i, seed in enumerate(seeds, 1):
        scfg = dict(base)
        scfg["seed"] = seed
        scfg["run_id"] = f"{base.get('run_id','staged_fit_extension_eis')}_seed{seed}"
        tmp_cfg = out_root / f"config_seed{seed}.yaml"
        import yaml
        tmp_cfg.write_text(yaml.safe_dump(scfg, sort_keys=False), encoding="utf-8")
        seed_out = out_root / "seeds"
        seed_out.mkdir(exist_ok=True)
        print(f"[{i}/{len(seeds)}] seed={seed} ...")
        t1 = time.perf_counter()
        payload, report_path = ext.run(tmp_cfg, seed_out)
        dt = time.perf_counter() - t1
        reports.append(payload)
        per_seed.append({"seed": seed, "runtime_s": dt, "report_path": _rel(report_path), "summary": payload.get("recovery_counts")})
        (out_root / f"report_seed{seed}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"  done seed={seed} runtime={dt:.1f}s")

    agg = ext.aggregate_multiseed_reports(reports)
    agg["config_path"] = _rel((REPO / args.config).resolve())
    agg["config_sha256"] = sha256_file((REPO / args.config).resolve())
    agg["base_config"] = str(cfg["base_config"])
    agg["per_seed"] = per_seed
    agg["runtime_s"] = time.perf_counter() - t0

    (out_root / "report.json").write_text(json.dumps(agg, indent=2) + "\n", encoding="utf-8")
    lines = ["# Staged extension multiseed stability (synthetic)", "", f"**Label:** {agg['label']}", "", f"Seeds: {seeds}", "", "## Summary", ""]
    for k,v in agg["summary"].items():
        lines.append(f"- {k}: {v}")
    lines += ["", "## Per-parameter (mean ± std rel_error_pct)", "", "| name | mean % | std % | max % |", "|---|---:|---:|---:|"]
    for r in agg["parameters"]:
        lines.append(f"| {r['name']} | {r['rel_error_pct_mean']:.2f} | {r['rel_error_pct_std']:.2f} | {r['rel_error_pct_max']:.2f} |")
    lines += ["", "## Notes", "", "- Synthetic only (rules 7/8). No registry/dossier/gate writes."]
    (out_root / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_root / "manifest.json").write_text(json.dumps({"run_id": run_id, "files":["report.json","summary.md","manifest.json"], "runtime_s": agg["runtime_s"]}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out_root / 'report.json'} ({agg['runtime_s']:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
