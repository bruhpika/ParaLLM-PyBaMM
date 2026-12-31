#!/usr/bin/env python
"""Build the P6 calibration-readiness observability + multiseed join (reporting only).

    .venv/bin/python scripts/sensitivity/build_calibration_readiness.py \
        --assembly results/sensitivity/assembly_lgm50/report.json \
        --multiseed results/sensitivity/staged_fit_extension_multiseed_converged/report.json \
        --out-prefix results/sensitivity/calibration_readiness_converged

Joins the 14 assembly ``CALIBRATE`` parameter observability rows
(``identifiability.status`` / ``action`` / ``protocols``) with the committed
five-seed stage-specific converged synthetic recovery report, mapping the
readiness names to canonical ids via the read-only ``registry.seed.SPEC``
inversion. The explicit ``data_gap_note`` is read verbatim from the historical
``results/sensitivity/calibration_readiness.json`` (never invented). The
historical single-seed artifact is left untouched.

Writes ``<out-prefix>.json``, ``<out-prefix>.md`` and
``<out-prefix>.manifest.json`` (input/output sha256s, source label, scope
flags, generation metadata; no secrets, no environment dump). No PyBaMM calls,
no registry/dossier/gate writes, no parameter values (scientific rules 7/8/10).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from pybamm_closed_loop import __version__ as package_version  # noqa: E402
from pybamm_closed_loop.calibration.readiness import (  # noqa: E402
    build_multiseed_readiness_report,
)

DEFAULT_ASSEMBLY = "results/sensitivity/assembly_lgm50/report.json"
DEFAULT_MULTISEED = "results/sensitivity/staged_fit_extension_multiseed_converged/report.json"
DEFAULT_DATA_GAP_SOURCE = "results/sensitivity/calibration_readiness.json"
DEFAULT_OUT_PREFIX = "results/sensitivity/calibration_readiness_converged"
SOURCE_LABEL = (
    "staged_fit_extension_multiseed_converged (5-seed synthetic) + "
    "assembly_lgm50 observability"
)
STATUS = "synthetic_calibration_readiness_reporting_only"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_path(value: str | Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = REPO_ROOT / path
    return path.resolve()


def display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path.resolve())


def load_data_gap_note(path: Path) -> str:
    """Return the single verbatim data-gap note from the historical readiness JSON."""
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = list(data.get("parameters") or [])
    notes = [
        row.get("data_gap_note")
        for row in rows
        if isinstance(row.get("data_gap_note"), str) and row["data_gap_note"].strip()
    ]
    unique = sorted(set(notes))
    if len(rows) == 0 or len(notes) != len(rows) or len(unique) != 1:
        raise SystemExit(
            "expected exactly one verbatim non-empty data_gap_note shared by every "
            f"parameter in {display_path(path)}; found {len(unique)} distinct notes "
            f"across {len(notes)}/{len(rows)} rows (refusing to invent a gap)"
        )
    return unique[0]


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Calibration readiness — observability + multiseed join (CALIBRATE params)",
        "",
        f"**Label:** {report['label']}",
        "",
        f"Source: `{report['source_label']}`",
        "",
        "Reporting-only synthetic join: no registry/dossier/gate writes, no parameter",
        "values, no identifiability or experimental-validation claim (rules 7/8/10).",
        "",
        "## Summary",
        "",
        f"- n_params: {summary['n_params']}",
        f"- n_seeds: {summary['n_seeds']}",
        f"- n_observability_joined: {summary['n_observability_joined']}",
        (
            "- n_synthetic_recovered_le_10pct (mean-based): "
            f"{summary['n_synthetic_recovered_le_10pct']}"
        ),
        (
            "- n_synthetic_recovered_le_25pct (mean-based): "
            f"{summary['n_synthetic_recovered_le_25pct']}"
        ),
        f"- n_common_within_10pct (every seed): {summary['n_common_within_10pct']}",
        f"- n_common_within_25pct (every seed): {summary['n_common_within_25pct']}",
        f"- n_synthetic_weak_gt_25pct: {summary['n_synthetic_weak_gt_25pct']}",
        f"- n_not_evaluated: {summary['n_not_evaluated']}",
        f"- n_with_data_gap_note: {summary['n_with_data_gap_note']}",
        "",
    ]
    if "held_out_staged_mean_rmse_V_mean" in summary:
        lines.extend(
            [
                "Multiseed context:",
                "",
                (
                    "- held-out staged mean RMSE (V): "
                    f"{summary['held_out_staged_mean_rmse_V_mean']:.6g} ± "
                    f"{summary.get('held_out_staged_mean_rmse_V_std', 0.0):.6g}"
                ),
                f"- Stage-D max |corr| mean: {summary.get('stage_d_max_abs_corr_mean')}",
                (
                    "- Stage-D condition number mean: "
                    f"{summary.get('stage_d_condition_number_mean')}"
                ),
                "",
            ]
        )
    lines.extend(
        [
            "## Parameters",
            "",
            "| name | canonical_id | observability | rel_error_pct (mean ± std) | "
            "seeds within 10% | seeds within 25% | readiness | data gap |",
            "|---|---|---|---:|---:|---:|---|---|",
        ]
    )
    for row in report["parameters"]:
        mean = row.get("rel_error_pct")
        std = row.get("rel_error_pct_std")
        if mean is None:
            err_text = "—"
        elif std is None:
            err_text = f"{mean:.2f}"
        else:
            err_text = f"{mean:.2f} ± {std:.2f}"
        n_seeds = row.get("n_seeds")
        n10 = row.get("n_within_10pct")
        n25 = row.get("n_within_25pct")
        w10 = f"{n10}/{n_seeds}" if n10 is not None and n_seeds else "—"
        w25 = f"{n25}/{n_seeds}" if n25 is not None and n_seeds else "—"
        gap = row.get("data_gap_note")
        gap_text = "—" if gap is None else str(gap).replace("|", "\\|").replace("\n", " ")
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["name"]),
                    str(row.get("canonical_id") or "—"),
                    str(row.get("observability") or "—"),
                    err_text,
                    w10,
                    w25,
                    str(row.get("readiness") or "—"),
                    gap_text,
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- Mean-based readiness counts use `rel_error_pct_mean`; the conservative "
            "common-intersection counts require every seed within the threshold and are "
            "reported separately.",
            "- Observability is joined from `results/sensitivity/assembly_lgm50/report.json` "
            "(`identifiability.status` as `observability`, plus `action` and `protocols`) via "
            "the read-only `registry.seed.SPEC` name inversion.",
            "- Data-gap notes are passed through verbatim from the historical "
            "`results/sensitivity/calibration_readiness.json`; no gaps were invented.",
            "- The historical single-seed `results/sensitivity/calibration_readiness.{json,md}` "
            "is retained untouched.",
            "- Reporting only; synthetic recovery != identifiability/validation (rules 7/8); "
            "no registry/dossier/gate writes.",
            "",
        ]
    )
    return "\n".join(lines)


def build_manifest(
    *,
    report: dict[str, Any],
    assembly_path: Path,
    multiseed_path: Path,
    data_gap_path: Path,
    out_prefix: Path,
    json_path: Path,
    md_path: Path,
    manifest_path: Path,
    driver_path: Path,
) -> dict[str, Any]:
    output_prefix_rel = display_path(out_prefix)
    return {
        "schema_version": 1,
        "run_id": out_prefix.name,
        "status": STATUS,
        "label": report["label"],
        "source_label": report["source_label"],
        "scope_flags": report["scope_flags"],
        "inputs": {
            "assembly_report": {
                "path": display_path(assembly_path),
                "sha256": sha256_file(assembly_path),
            },
            "multiseed_report": {
                "path": display_path(multiseed_path),
                "sha256": sha256_file(multiseed_path),
            },
            "data_gap_source": {
                "path": display_path(data_gap_path),
                "sha256": sha256_file(data_gap_path),
            },
        },
        "output_prefix": output_prefix_rel,
        "files": [json_path.name, md_path.name, manifest_path.name],
        "outputs": {
            json_path.name: sha256_file(json_path),
            md_path.name: sha256_file(md_path),
            manifest_path.name: "written last; not self-hashed",
        },
        "generation": {
            "driver_path": display_path(driver_path),
            "driver_sha256": sha256_file(driver_path),
            "package_version": package_version,
            "python_version": platform.python_version(),
            "report_schema": report["schema"],
            "deterministic": True,
            "pybamm_invoked": False,
        },
        "scientific_note": (
            "Reporting-only synthetic join of assembly observability and five-seed "
            "converged synthetic recovery. Not an identifiability proof (rule 7) and "
            "not experimental validation (rule 8); no parameter value or dossier/gate "
            "decision is written or changed (rule 10)."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assembly", default=DEFAULT_ASSEMBLY)
    parser.add_argument("--multiseed", default=DEFAULT_MULTISEED)
    parser.add_argument("--out-prefix", default=DEFAULT_OUT_PREFIX)
    parser.add_argument("--data-gap-source", default=DEFAULT_DATA_GAP_SOURCE)
    args = parser.parse_args(argv)

    assembly_path = resolve_path(args.assembly)
    multiseed_path = resolve_path(args.multiseed)
    data_gap_path = resolve_path(args.data_gap_source)
    out_prefix = resolve_path(args.out_prefix)

    assembly_report = json.loads(assembly_path.read_text(encoding="utf-8"))
    multiseed_report = json.loads(multiseed_path.read_text(encoding="utf-8"))
    data_gap_note = load_data_gap_note(data_gap_path)

    report = build_multiseed_readiness_report(
        assembly_report,
        multiseed_report,
        data_gap_note=data_gap_note,
        source_label=SOURCE_LABEL,
    )
    report["sources"] = {
        "assembly_report": display_path(assembly_path),
        "multiseed_report": display_path(multiseed_path),
        "data_gap_source": display_path(data_gap_path),
        "driver": display_path(Path(__file__)),
    }

    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    json_path = out_prefix.with_name(out_prefix.name + ".json")
    md_path = out_prefix.with_name(out_prefix.name + ".md")
    manifest_path = out_prefix.with_name(out_prefix.name + ".manifest.json")

    json_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    md_path.write_text(render_markdown(report), encoding="utf-8")
    manifest = build_manifest(
        report=report,
        assembly_path=assembly_path,
        multiseed_path=multiseed_path,
        data_gap_path=data_gap_path,
        out_prefix=out_prefix,
        json_path=json_path,
        md_path=md_path,
        manifest_path=manifest_path,
        driver_path=Path(__file__),
    )
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"wrote {display_path(json_path)}")
    print(f"wrote {display_path(md_path)}")
    print(f"wrote {display_path(manifest_path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
