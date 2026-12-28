#!/usr/bin/env python3
"""Multiseed stability wrapper for staged_fit_extension (synthetic, rule 7/8).

    .venv/bin/python benchmarks/sensitivity/staged_fit_extension_multiseed.py \
        --config configs/p2/staged_fit_extension_multiseed.yaml \
        --out results/sensitivity

Provenance rules enforced by construction (P1c-T1):

* Both the wrapper config and ``base_config`` must be committed files inside
  the repository under ``configs/``; anything outside the repo or under a
  temp directory fails fast (the old per-seed temp YAML configs are gone).
* Seeds are applied in memory via
  ``staged_fit_extension.run(..., seed_override=...)`` — no per-seed config
  file is ever written.
* ``min_seeds`` comes from the wrapper config (default 5) and must be >= 5;
  runs with fewer seeds are rejected before any solve starts.
* An optional wrapper ``numerics`` block (allowed keys only: ``var_pts``,
  ``rtol``, ``atol``) is validated via ``staged_fit_extension.validate_numerics``
  before any solve starts and applied in memory via
  ``ext.run(..., numerics_override=...)``; the effective block is recorded in
  the aggregate report and the manifest inputs. Absent block = base-config
  numerics, exactly as before.
* The manifest records sha256 of the wrapper config, the base config and
  every output file, plus ``pybamm_version`` and the SYNTHETIC scope flags.

CLI: ``--config`` (committed wrapper config), ``--out``, ``--force`` are
unchanged; no new required flag was added.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import tempfile
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))

MIN_SEEDS_FLOOR = 5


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


def _resolve_in_repo(path: str | Path) -> Path:
    p = Path(path)
    if not p.is_absolute():
        p = REPO / p
    return p.resolve()


def _require_committed_config(path: str | Path, role: str) -> Path:
    """Resolve ``path`` and require a committed in-repo config under ``configs/``.

    Fails fast (loudly) when the config is missing, lives outside the
    repository, sits under a temp directory, or is not under ``configs/``.
    """
    resolved = _resolve_in_repo(path)
    if not resolved.is_file():
        raise FileNotFoundError(f"{role} config does not exist: {resolved}")
    repo = REPO.resolve()
    try:
        rel = resolved.relative_to(repo)
    except ValueError as exc:
        raise ValueError(
            f"{role} config must live inside the repository {repo}, got {resolved} "
            "(temp/external configs are not reproducible)"
        ) from exc
    temp_root = Path(tempfile.gettempdir()).resolve()
    if temp_root in resolved.parents and temp_root not in repo.parents:
        raise ValueError(f"{role} config must not be under a temp dir: {rel}")
    if not str(rel).startswith("configs/"):
        raise ValueError(
            f"{role} config must be a committed file under configs/, got {rel}"
        )
    if {"tmp", "temp", ".tmp", ".temp"}.intersection(rel.parts):
        raise ValueError(f"{role} config must not be under a temp dir: {rel}")
    return resolved


def load_config(path: Path) -> dict[str, Any]:
    import yaml

    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("config must map")
    return payload


def resolve_run_plan(cfg: Mapping[str, Any]) -> tuple[list[int], int]:
    """Validate the wrapper config and return ``(seeds, min_seeds)``.

    ``min_seeds`` comes from the config (default 5) and must be >= 5; the seed
    list must be non-empty, duplicate-free and at least ``min_seeds`` long.
    Fails fast before any solve starts.
    """
    min_seeds = int(cfg.get("min_seeds", MIN_SEEDS_FLOOR))
    if min_seeds < MIN_SEEDS_FLOOR:
        raise ValueError(
            f"min_seeds must be >= {MIN_SEEDS_FLOOR} (got {min_seeds}); "
            "small seed counts overstate confidence (rule 7)"
        )
    seeds = [int(s) for s in cfg.get("seeds") or []]
    if not seeds:
        raise ValueError("wrapper config must define a non-empty seeds list")
    if len(set(seeds)) != len(seeds):
        raise ValueError(f"wrapper config has duplicate seeds: {seeds}")
    if len(seeds) < min_seeds:
        raise ValueError(
            f"wrapper config has {len(seeds)} seeds but min_seeds={min_seeds}"
        )
    return seeds, min_seeds


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--config",
        default="configs/p2/staged_fit_extension_multiseed.yaml",
        help="committed wrapper config inside the repo (configs/...)",
    )
    ap.add_argument("--out", default="results/sensitivity")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    # Fail fast on non-committed configs before any solve starts.
    wrapper_path = _require_committed_config(args.config, "wrapper")
    ext = _load_ext()
    cfg = load_config(wrapper_path)

    base_config = cfg.get("base_config")
    if not base_config:
        raise ValueError("wrapper config must define base_config (configs/...)")
    base_path = _require_committed_config(base_config, "base")

    # Optional wrapper numerics: validated loudly (unknown/invalid keys raise)
    # before any solve starts, then applied in memory via numerics_override.
    # Absent block = base-config numerics, exactly as before.
    numerics_override = cfg.get("numerics")
    if numerics_override is not None:
        numerics_override = ext.validate_numerics(numerics_override)

    seeds, min_seeds = resolve_run_plan(cfg)

    run_id = str(cfg.get("run_id", "staged_fit_extension_multiseed"))
    out_root = (REPO / args.out / run_id).resolve()
    if out_root.exists() and not args.force:
        print(f"Refusing to overwrite {out_root} (use --force).")
        return 2
    out_root.mkdir(parents=True, exist_ok=True)

    reports = []
    per_seed = []
    t0 = time.perf_counter()
    for i, seed in enumerate(seeds, 1):
        # Seed applied in memory; no per-seed config file is written.
        seed_out = out_root / "seeds" / f"seed{seed}"
        print(f"[{i}/{len(seeds)}] seed={seed} ...")
        t1 = time.perf_counter()
        run_kwargs: dict[str, Any] = {}
        if numerics_override is not None:
            run_kwargs["numerics_override"] = numerics_override
        payload, report_path = ext.run(
            base_path, seed_out, seed_override=seed, **run_kwargs
        )
        dt = time.perf_counter() - t1
        reports.append(payload)
        per_seed.append({
            "seed": seed,
            "runtime_s": dt,
            "report_path": _rel(report_path),
            "summary": payload.get("recovery_counts"),
            "numerics": payload.get("numerics"),
        })
        (out_root / f"report_seed{seed}.json").write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8"
        )
        print(f"  done seed={seed} runtime={dt:.1f}s")

    agg = ext.aggregate_multiseed_reports(reports, min_seeds=min_seeds)
    agg["config_path"] = _rel(wrapper_path)
    agg["config_sha256"] = sha256_file(wrapper_path)
    agg["base_config"] = str(cfg["base_config"])
    agg["base_config_path"] = _rel(base_path)
    agg["base_config_sha256"] = sha256_file(base_path)
    agg["wrapper_numerics"] = numerics_override  # effective wrapper numerics (None = base config)
    agg["min_seeds"] = min_seeds
    agg["per_seed"] = per_seed
    agg["runtime_s"] = time.perf_counter() - t0

    report_path = out_root / "report.json"
    report_path.write_text(json.dumps(agg, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Staged extension multiseed stability (synthetic)",
        "",
        f"**Label:** {agg['label']}",
        "",
        f"Seeds: {seeds} (min_seeds={min_seeds})",
        "",
        "## Summary",
        "",
    ]
    for k, v in agg["summary"].items():
        lines.append(f"- {k}: {v}")
    stats10 = agg["per_seed_within_10pct_stats"]
    stats25 = agg["per_seed_within_25pct_stats"]
    lines += [
        "",
        "## Common intersection (within threshold in EVERY seed)",
        "",
        f"- n_common_within_10pct: {agg['n_common_within_10pct']} "
        f"-> {', '.join(agg['common_within_10pct_names']) or 'none'}",
        f"- n_common_within_25pct: {agg['n_common_within_25pct']} "
        f"-> {', '.join(agg['common_within_25pct_names']) or 'none'}",
        f"- per-seed within-10% counts: {agg['per_seed_within_10pct_counts']} "
        f"(mean {stats10['mean']:.2f}, std {stats10['std']:.2f}, "
        f"max {stats10['max']:.0f})",
        f"- per-seed within-25% counts: {agg['per_seed_within_25pct_counts']} "
        f"(mean {stats25['mean']:.2f}, std {stats25['std']:.2f}, "
        f"max {stats25['max']:.0f})",
        "",
        "## Per-parameter (mean ± std rel_error_pct)",
        "",
        "| name | mean % | std % | max % | seeds within 10% | seeds within 25% |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in agg["parameters"]:
        lines.append(
            f"| {r['name']} | {r['rel_error_pct_mean']:.2f} | "
            f"{r['rel_error_pct_std']:.2f} | {r['rel_error_pct_max']:.2f} | "
            f"{r['n_within_10pct']} | {r['n_within_25pct']} |"
        )
    lines += [
        "",
        "## Notes",
        "",
        "- Synthetic only (rules 7/8). No registry/dossier/gate writes.",
        "- Common-intersection counts are parameters recovered within the "
        "threshold in every seed; a parameter within threshold in only some "
        "seeds is seed-sensitive, not recovered (rule 7).",
    ]
    (out_root / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Full manifest: sha256 of both configs and every output file, plus the
    # installed PyBaMM version and the SYNTHETIC scope flags.
    manifest_path = out_root / "manifest.json"
    outputs: dict[str, str] = {}
    for f in sorted(out_root.rglob("*")):
        if f.is_file() and f != manifest_path:
            outputs[str(f.relative_to(out_root))] = sha256_file(f)
    manifest = {
        "schema_version": 2,
        "run_id": run_id,
        "status": "synthetic_staged_fit_multiseed_method_check_only",
        "pybamm_version": ext.installed_pybamm_version(),
        "min_seeds": min_seeds,
        "seeds": seeds,
        "inputs": {
            "wrapper_config": {
                "path": _rel(wrapper_path),
                "sha256": sha256_file(wrapper_path),
            },
            "base_config": {"path": _rel(base_path), "sha256": sha256_file(base_path)},
            "wrapper_numerics": numerics_override,
        },
        "outputs": outputs,
        "scope_flags": dict(ext.SCOPE_FLAGS),
        "runtime_s": agg["runtime_s"],
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote {report_path} ({agg['runtime_s']:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
