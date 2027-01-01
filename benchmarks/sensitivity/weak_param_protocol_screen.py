#!/usr/bin/env python3
"""Synthetic protocol-design screening for the weak / seed-sensitive parameters.

Compares candidate experiment protocols (CC baseline, low-SOC pulse-rest,
long-relaxation pulse-rest, combined) for the four weak CALIBRATE parameters
identified in the converged five-seed staged fit (docs/SENSITIVITY_STUDY.md):
cation transference number, separator Bruggeman coefficient (electrolyte),
thermodynamic factor and electrolyte diffusivity.

Method (pre-declared in configs/p2/weak_param_protocol_screen.yaml BEFORE any
run): generate deterministic model-generated noisy voltage traces through the
``pybamm_engine`` wrappers, then evaluate the local Fisher information matrix
(local FIM = J^T J) of the four weak scale factors at the declared truth with
central finite differences, using P1c converged ``mesh_60`` numerics. Report
singular values, marginal relative standard errors and mean |S| per parameter
block, and rank designs by the pre-declared scoring rule.

SYNTHETIC method diagnostic only (scientific rules 7/8/9/10): not an
identifiability proof, not experimental validation, no parameter value written,
no registry/dossier/gate/config change, and no auto-application to any
staged-fit configuration. No PyBaMM API is imported here directly; all PyBaMM
interaction stays inside ``pybamm_engine`` via the extension wrappers.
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
from typing import Any, Mapping, Sequence

import numpy as np

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))

SCOPE_FLAGS: dict[str, Any] = {
    "synthetic_only": True,
    "experimental_validation_claimed": False,
    "identifiability_proven": False,
    "registry_values_written": False,
    "dossier_decisions_changed": False,
}

LABEL = (
    "SYNTHETIC — weak-parameter protocol-design screening (local FIM at truth; "
    "rule 7/8; not identifiability/validation proof; no config change applied)"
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
    required = (
        "run_id",
        "extension_config",
        "parameter_set",
        "model_name",
        "noise_sigma_V",
        "seed",
        "weak_parameters",
        "parameter_blocks",
        "finite_difference",
        "numerics",
        "scoring_rule",
        "designs",
    )
    for key in required:
        if key not in payload:
            raise ValueError(f"config {path} missing required key {key!r}")
    if float(payload["noise_sigma_V"]) <= 0.0:
        raise ValueError("noise_sigma_V must be > 0")
    weak = list(payload["weak_parameters"])
    if len(weak) != 4 or len(set(weak)) != 4:
        raise ValueError("weak_parameters must contain exactly 4 unique names")
    if not str(payload["scoring_rule"].get("primary_metric")):
        raise ValueError("scoring_rule.primary_metric must be pre-declared")
    if not payload["designs"]:
        raise ValueError("designs must be non-empty")
    for design in payload["designs"]:
        for key in ("name", "conditions"):
            if key not in design:
                raise ValueError(f"design missing key {key!r}: {design!r}")
        if not design["conditions"]:
            raise ValueError(f"design {design.get('name')!r} has no conditions")
    return payload


def local_fim_diagnostics(
    jacobian: Any,
    names: Sequence[str],
    truth_scales: Mapping[str, float],
    sigma_v: float,
) -> dict[str, Any]:
    """Local FIM singular values, marginal relative SE and mean |S|.

    ``jacobian`` is the noise-weighted derivative ``(1/sigma) dV/dscale``.
    ``marginal_relative_se_pct`` is ``100 * sqrt(cov_jj) / truth_scale_j`` with
    ``cov = pinv(J^T J, rcond=1e-12)``; ``mean_abs_sensitivity_mV_per_unit_scale``
    is ``mean_i |dV_i/dscale_j|`` in mV per unit scale factor. Local
    linearisation only; never an identifiability proof (rule 7).
    """
    name_list = list(names)
    j = np.asarray(jacobian, dtype=float)
    if j.ndim != 2 or j.shape[1] != len(name_list):
        raise ValueError(
            f"jacobian shape {j.shape} does not match {len(name_list)} parameters"
        )
    if j.shape[0] == 0:
        raise ValueError("jacobian has no residual rows")
    if not np.all(np.isfinite(j)):
        raise ValueError("jacobian contains non-finite values")
    fim = j.T @ j
    sv = np.linalg.svd(j, compute_uv=False)
    rank = int(np.linalg.matrix_rank(j))
    cond = float(sv[0] / sv[-1]) if sv.size and sv[-1] > 0.0 else None
    covariance = np.linalg.pinv(fim, rcond=1e-12)
    diag = np.diag(covariance)
    se = np.sqrt(np.clip(diag, 0.0, None))
    corr = np.zeros((len(name_list), len(name_list)), dtype=float)
    for i in range(len(name_list)):
        for k in range(len(name_list)):
            denom = float(se[i] * se[k])
            corr[i, k] = float(covariance[i, k] / denom) if denom > 0 else 0.0
    off_diag = (
        np.abs(corr[~np.eye(len(name_list), dtype=bool)])
        if len(name_list) > 1
        else np.array([])
    )
    mean_abs_sens = np.mean(np.abs(j), axis=0) * float(sigma_v) * 1000.0
    per_param: dict[str, dict[str, float]] = {}
    for i, name in enumerate(name_list):
        truth = float(truth_scales[name])
        per_param[name] = {
            "truth_scale": truth,
            "marginal_se_scale": float(se[i]),
            "marginal_relative_se_pct": (
                float(100.0 * se[i] / abs(truth)) if truth != 0.0 else float("nan")
            ),
            "mean_abs_sensitivity_mV_per_unit_scale": float(mean_abs_sens[i]),
        }
    return {
        "fim": [[float(x) for x in row] for row in fim],
        "singular_values": [float(x) for x in sv],
        "fim_eigenvalues": [float(x) for x in np.linalg.eigvalsh(fim)],
        "rank": rank,
        "condition_number": cond,
        "covariance": [[float(x) for x in row] for row in covariance],
        "parameter_correlation_matrix": [[float(x) for x in row] for row in corr],
        "max_abs_offdiag_correlation": (
            float(off_diag.max()) if off_diag.size else 0.0
        ),
        "min_singular_value": float(sv[-1]) if sv.size else None,
        "max_marginal_relative_se_pct": float(
            max(p["marginal_relative_se_pct"] for p in per_param.values())
        ),
        "per_parameter": per_param,
    }


def block_summary(
    per_param: Mapping[str, Mapping[str, float]],
    parameter_blocks: Mapping[str, Sequence[str]],
) -> dict[str, dict[str, float]]:
    """Mean |S| and worst marginal relative SE per declared parameter block."""
    out: dict[str, dict[str, float]] = {}
    for block, members in parameter_blocks.items():
        names = [str(n) for n in members]
        mean_s = [float(per_param[n]["mean_abs_sensitivity_mV_per_unit_scale"]) for n in names]
        se = [float(per_param[n]["marginal_relative_se_pct"]) for n in names]
        out[str(block)] = {
            "n_parameters": len(names),
            "mean_abs_sensitivity_mV_per_unit_scale": float(np.mean(mean_s)),
            "max_marginal_relative_se_pct": float(max(se)),
        }
    return out


def rank_designs(
    design_results: Sequence[Mapping[str, Any]],
    scoring_rule: Mapping[str, Any],
) -> dict[str, Any]:
    """Deterministic pre-declared ranking (primary asc, then secondary asc)."""
    primary = str(scoring_rule["primary_metric"])
    secondary = str(scoring_rule.get("secondary_metric", "condition_number"))

    def sort_key(row: Mapping[str, Any]) -> tuple[float, float, str]:
        metrics = row["metrics"]
        p = metrics.get(primary)
        s = metrics.get(secondary)
        p_val = float(p) if p is not None and np.isfinite(p) else float("inf")
        s_val = float(s) if s is not None and np.isfinite(s) else float("inf")
        return (p_val, s_val, str(row["design"]))

    ranked = sorted(design_results, key=sort_key)
    ranking = []
    for idx, row in enumerate(ranked, start=1):
        ranking.append(
            {
                "rank": idx,
                "design": str(row["design"]),
                "primary_metric": primary,
                "primary_value": row["metrics"].get(primary),
                "secondary_metric": secondary,
                "secondary_value": row["metrics"].get(secondary),
            }
        )
    winner = ranking[0]["design"] if ranking else None
    return {
        "primary_metric": primary,
        "primary_direction": scoring_rule.get("primary_direction", "lower_is_better"),
        "secondary_metric": secondary,
        "secondary_direction": scoring_rule.get("secondary_direction", "lower_is_better"),
        "ranking": ranking,
        "winning_design": winner,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="configs/p2/weak_param_protocol_screen.yaml")
    ap.add_argument("--out", default="results/sensitivity")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    cfg_path = (REPO / args.config).resolve()
    cfg = load_config(cfg_path)
    ext = _load_ext()
    ext_path = (REPO / str(cfg["extension_config"])).resolve()
    ext_cfg = ext.load_config(ext_path)
    ctx = ext.load_assembly_context(ext_cfg)

    if str(cfg["parameter_set"]) != str(ext_cfg["parameter_set"]):
        raise ValueError("config parameter_set must match extension config")
    if str(cfg["model_name"]) != str(ext_cfg["model_name"]):
        raise ValueError("config model_name must match extension config")

    weak_names = [str(n) for n in cfg["weak_parameters"]]
    truth = {str(k): float(v) for k, v in ext_cfg["truth_scale_factors"].items()}
    missing_truth = [n for n in weak_names if n not in truth]
    if missing_truth:
        raise KeyError(f"weak parameters missing from declared truth: {missing_truth}")
    unknown = [n for n in weak_names if n not in ctx["inventory"]]
    if unknown:
        raise KeyError(f"weak parameters not in installed inventory: {unknown}")

    parameter_blocks = {
        str(block): [str(n) for n in members]
        for block, members in cfg["parameter_blocks"].items()
    }
    block_members = {n for members in parameter_blocks.values() for n in members}
    if block_members != set(weak_names):
        raise ValueError(
            "parameter_blocks must partition weak_parameters exactly; "
            f"blocks={sorted(block_members)} weak={sorted(weak_names)}"
        )

    numerics = ext.validate_numerics(cfg["numerics"])
    for stage_key in (
        "stage_e_electrolyte_transport",
        "stage_f_microstructure",
    ):
        converged = ext_cfg.get("numerics_by_stage", {}).get(stage_key)
        if converged is not None and converged != numerics:
            raise ValueError(
                f"declared numerics do not match converged {stage_key} numerics; "
                "this screen is pre-declared to use P1c mesh_60"
            )

    sigma = float(cfg["noise_sigma_V"])
    seed = int(cfg["seed"])
    fd_cfg = dict(cfg["finite_difference"])
    if str(fd_cfg.get("method", "central")) != "central":
        raise ValueError("only central finite differences are pre-declared")
    rel_step = float(fd_cfg.get("relative_step", 0.01))
    if not np.isfinite(rel_step) or rel_step <= 0.0:
        raise ValueError("finite_difference.relative_step must be > 0")

    run_id = str(cfg.get("run_id", "weak_param_protocol_screen"))
    out_root = (REPO / args.out / run_id).resolve()
    if out_root.exists() and not args.force:
        print(f"Refusing to overwrite {out_root} (use --force).")
        return 2
    out_root.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    prior_scales = {
        n: float(truth[n])
        for n in ctx["calibrate_pybamm_names"]
        if n not in set(weak_names)
    }
    truth_weak = {n: float(truth[n]) for n in weak_names}
    generation_scales = {**prior_scales, **truth_weak}
    # All protocols run with the pre-declared mesh_60 numerics (top-level block
    # selected by stage_key=None in the extension wrapper).
    ext_run_cfg = {
        **ext_cfg,
        "parameter_set": str(cfg["parameter_set"]),
        "model_name": str(cfg["model_name"]),
        "noise_sigma_V": sigma,
        "seed": seed,
        "numerics": numerics,
    }
    truth_vec = np.asarray([truth_weak[n] for n in weak_names], dtype=float)
    delta_vec = rel_step * truth_vec

    rows: list[dict[str, Any]] = []
    for design in cfg["designs"]:
        dname = str(design["name"])
        conditions = list(design["conditions"])
        t1 = time.perf_counter()
        data = ext._make_condition_data(
            ctx,
            ext_run_cfg,
            generation_scales,
            conditions,
            prefix=f"weak_protocol:{dname}",
        )

        def predicted_trace(
            vec: np.ndarray, _data: list[dict[str, Any]] = data
        ) -> np.ndarray:
            scales = {
                **prior_scales,
                **dict(zip(weak_names, vec, strict=True)),
            }
            chunks = []
            for item in _data:
                pred = ext.run_trace(
                    ctx, ext_run_cfg, scales, item["steps"], item["t_query"]
                )
                chunks.append(np.asarray(pred, dtype=float))
            return np.concatenate(chunks)

        n_rows = int(sum(np.asarray(item["t_query"]).size for item in data))
        jac = np.empty((n_rows, len(weak_names)), dtype=float)
        for i in range(len(weak_names)):
            plus = truth_vec.copy()
            minus = truth_vec.copy()
            plus[i] += delta_vec[i]
            minus[i] -= delta_vec[i]
            pred_plus = predicted_trace(plus)
            pred_minus = predicted_trace(minus)
            jac[:, i] = (pred_plus - pred_minus) / (2.0 * delta_vec[i] * sigma)

        diagnostics = local_fim_diagnostics(jac, weak_names, truth_weak, sigma)
        diagnostics["blocks"] = block_summary(
            diagnostics["per_parameter"], parameter_blocks
        )
        residual_truth = np.concatenate(
            [
                (
                    np.asarray(item["clean_voltage_V"], dtype=float)
                    - np.asarray(item["voltage_V"], dtype=float)
                )
                / sigma
                for item in data
            ]
        )
        row = {
            "design": dname,
            "description": design.get("description"),
            "n_conditions": len(conditions),
            "conditions": [
                {
                    "name": str(item["name"]),
                    "steps": item["steps"],
                    "n_points": int(np.asarray(item["t_query"]).size),
                    "noise_seed": int(item["noise_seed"]),
                    "clean_voltage_range_V": list(
                        item["meta"]["clean_voltage_range_V"]
                    ),
                }
                for item in data
            ],
            "n_residual_points": n_rows,
            "truth_residual_chi2": float(np.sum(residual_truth**2)),
            "truth_residual_reduced_chi2": float(
                np.sum(residual_truth**2) / max(n_rows - len(weak_names), 1)
            ),
            "metrics": {
                "max_marginal_relative_se_pct": diagnostics[
                    "max_marginal_relative_se_pct"
                ],
                "condition_number": diagnostics["condition_number"],
                "min_singular_value": diagnostics["min_singular_value"],
                "rank": diagnostics["rank"],
                "max_abs_offdiag_correlation": diagnostics[
                    "max_abs_offdiag_correlation"
                ],
            },
            "fim_diagnostics": diagnostics,
            "runtime_s": time.perf_counter() - t1,
        }
        rows.append(row)
        print(
            f"{dname}: max_rel_SE={row['metrics']['max_marginal_relative_se_pct']:.2f}% "
            f"cond={row['metrics']['condition_number']} "
            f"min_sv={row['metrics']['min_singular_value']:.4g} "
            f"({row['runtime_s']:.1f}s)"
        )

    scoring_rule = dict(cfg["scoring_rule"])
    verdict = rank_designs(rows, scoring_rule)
    verdict["comparative_signal_only"] = True
    verdict["caveats"] = [
        "Local linearisation at the declared synthetic truth only; no global search.",
        "Model-generated synthetic traces with 2 mV noise; not experimental validation.",
        "A smaller local FIM standard error does not prove parameter identifiability (rule 7).",
        "No staged-fit config, registry value, dossier decision or gate was changed.",
    ]

    pybamm_version = str(ext.installed_pybamm_version())
    python_version = platform.python_version()
    driver_path = Path(__file__).resolve()
    config_sha = sha256_file(cfg_path)
    ext_sha = sha256_file(ext_path)
    driver_sha = sha256_file(driver_path)
    runtime_s = time.perf_counter() - t0

    payload = {
        "schema": "pybamm_closed_loop.weak_param_protocol_screen.v1",
        "run_id": run_id,
        "label": LABEL,
        "scope_flags": SCOPE_FLAGS,
        "config_path": _rel(cfg_path),
        "config_sha256": config_sha,
        "extension_config": _rel(ext_path),
        "extension_config_sha256": ext_sha,
        "driver_sha256": driver_sha,
        "parameter_set": str(cfg["parameter_set"]),
        "model_name": str(cfg["model_name"]),
        "noise_sigma_V": sigma,
        "seed": seed,
        "weak_parameters": weak_names,
        "truth_scales": truth_weak,
        "prior_scales_held_fixed": prior_scales,
        "parameter_blocks": parameter_blocks,
        "finite_difference": {
            "method": "central",
            "relative_step": rel_step,
            "delta_scales": {
                n: float(delta_vec[i]) for i, n in enumerate(weak_names)
            },
        },
        "numerics": numerics,
        "numerics_source": "configs/p2/staged_fit_extension_converged.yaml mesh_60 (validated match)",
        "scoring_rule": scoring_rule,
        "designs": rows,
        "verdict": verdict,
        "pybamm_version": pybamm_version,
        "python_version": python_version,
        "runtime_s": runtime_s,
    }

    report_path = out_root / "report.json"
    report_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Weak-parameter protocol-design screening (synthetic)",
        "",
        f"**Label:** {LABEL}",
        "",
        f"Config `{payload['config_path']}` (sha256 `{config_sha[:8]}…`); "
        f"extension `{payload['extension_config']}` (sha256 `{ext_sha[:8]}…`). "
        f"Noise {sigma * 1000:.1f} mV, seed {seed}, `mesh_60` numerics, "
        f"PyBaMM {pybamm_version}, Python {python_version}.",
        "",
        "## Pre-declared scoring rule",
        "",
        f"- Primary: `{scoring_rule['primary_metric']}` "
        f"({scoring_rule.get('primary_direction', 'lower_is_better')}); "
        f"secondary: `{scoring_rule.get('secondary_metric')}` "
        f"({scoring_rule.get('secondary_direction', 'lower_is_better')}).",
        "- Local FIM = J^T J at declared truth, central difference relative "
        f"step {rel_step:g}, four weak parameters jointly free; all other "
        "CALIBRATE parameters held at truth.",
        "- No scoring metric, threshold or design was tuned after running.",
        "",
        "## Design comparison",
        "",
        "| design | max marginal rel SE % | condition number | min singular value | max |corr| | runtime_s |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        m = row["metrics"]
        cond_txt = (
            f"{m['condition_number']:.2f}"
            if m["condition_number"] is not None
            else "n/a"
        )
        lines.append(
            f"| {row['design']} | {m['max_marginal_relative_se_pct']:.2f} | "
            f"{cond_txt} | {m['min_singular_value']:.4g} | "
            f"{m['max_abs_offdiag_correlation']:.3f} | {row['runtime_s']:.1f} |"
        )
    lines += [
        "",
        "## Marginal relative SE % per parameter",
        "",
        "| parameter | " + " | ".join(str(r["design"]) for r in rows) + " |",
        "|---|" + "|".join("---:" for _ in rows) + "|",
    ]
    for name in weak_names:
        vals = [
            row["fim_diagnostics"]["per_parameter"][name]["marginal_relative_se_pct"]
            for row in rows
        ]
        lines.append(
            "| " + name + " | " + " | ".join(f"{v:.2f}" for v in vals) + " |"
        )
    lines += [
        "",
        "## Mean |S| per parameter block (mV per unit scale)",
        "",
        "| block | " + " | ".join(str(r["design"]) for r in rows) + " |",
        "|---|" + "|".join("---:" for _ in rows) + "|",
    ]
    for block in parameter_blocks:
        vals = [
            row["fim_diagnostics"]["blocks"][block][
                "mean_abs_sensitivity_mV_per_unit_scale"
            ]
            for row in rows
        ]
        lines.append(
            "| " + block + " | " + " | ".join(f"{v:.3f}" for v in vals) + " |"
        )
    lines += [
        "",
        "## Verdict (comparative local protocol-design signal only)",
        "",
        f"- Pre-declared ranking winner: **{verdict['winning_design']}**.",
        "- Ranking: "
        + ", ".join(
            f"{item['rank']}. {item['design']} "
            f"({item['primary_metric']}={item['primary_value']:.2f} %, "
            f"{item['secondary_metric']}="
            + (
                f"{item['secondary_value']:.2f}"
                if item["secondary_value"] is not None
                else "n/a"
            )
            + ")"
            for item in verdict["ranking"]
        )
        + ".",
        "",
        "## Caveats and scope",
        "",
        "- Synthetic model-generated traces with declared 2 mV noise; this is a "
        "local protocol-design signal, **not** experimental validation (rule 8) "
        "and **not** an identifiability proof (rule 7).",
        "- Local linearisation at declared truth only; multimodality and global "
        "nonlinearity are not assessed.",
        "- **No config change was applied**: no staged-fit config, parameter "
        "value, registry record, dossier decision or gate was written or changed "
        "(rule 10).",
        f"- Total runtime: {runtime_s:.1f} s.",
    ]
    summary_path = out_root / "summary.md"
    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    manifest = {
        "schema_version": 1,
        "run_id": run_id,
        "status": "synthetic_protocol_design_screen_only",
        "label": LABEL,
        "inputs": {
            "config": {"path": _rel(cfg_path), "sha256": config_sha},
            "extension_config": {"path": _rel(ext_path), "sha256": ext_sha},
            "driver": {"path": _rel(driver_path), "sha256": driver_sha},
        },
        "outputs": {
            "report.json": sha256_file(report_path),
            "summary.md": sha256_file(summary_path),
            "manifest.json": "written last; not self-hashed",
        },
        "verdict": {
            "winning_design": verdict["winning_design"],
            "primary_metric": verdict["primary_metric"],
            "comparative_signal_only": True,
        },
        "scope_flags": SCOPE_FLAGS,
        "pybamm_version": pybamm_version,
        "python_version": python_version,
        "runtime_s": runtime_s,
    }
    manifest_path = out_root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {report_path} ({runtime_s:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
