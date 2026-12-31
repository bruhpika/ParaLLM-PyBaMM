"""Calibration-readiness report builder (reporting-only, synthetic-aware).

Joins assembly CALIBRATE decisions, observability, and staged synthetic recovery
into a per-parameter readiness record. Pure/reporting only: no PyBaMM, no I/O,
no registry/dossier/gate writes, no invented data gaps (gaps are passed in).
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from pybamm_closed_loop.registry.seed import SPEC

SCOPE_FLAGS: dict[str, bool] = {
    "synthetic_only": True,
    "experimental_validation_claimed": False,
    "identifiability_proven": False,
    "registry_values_written": False,
    "dossier_decisions_changed": False,
}


def name_to_canonical_id() -> dict[str, str]:
    """Invert ``registry.seed.SPEC`` (PyBaMM name -> canonical parameter id).

    Read-only deterministic helper; only entries with a PyBaMM name participate.
    """
    out: dict[str, str] = {}
    for canonical_id, spec in SPEC.items():
        pybamm_name = spec.get("pybamm")
        if pybamm_name:
            out[str(pybamm_name)] = str(canonical_id)
    return out


def _index_by_name(rows: Sequence[Mapping[str, Any]], key: str = "name") -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        name = str(row.get(key, ""))
        if name:
            out[name] = dict(row)
    return out


def build_readiness_report(
    calibrate_params: Sequence[Mapping[str, Any]],
    *,
    observability_rows: Sequence[Mapping[str, Any]] = (),
    staged_recovery_rows: Sequence[Mapping[str, Any]] = (),
    data_gaps: Mapping[str, str] | None = None,
    source_label: str = "synthetic_staged_extension_eis",
) -> dict[str, Any]:
    """Build a per-parameter calibration-readiness report.

    Parameters
    ----------
    calibrate_params:
        Rows with at least ``name`` (and optionally ``status``/``decision``).
    observability_rows:
        Rows with ``name`` and observability fields (e.g. ``bucket``/``score``).
    staged_recovery_rows:
        Rows with ``name`` and recovery fields (e.g. ``rel_error_pct``, ``stage``).
    data_gaps:
        Optional explicit name -> data-gap note. Notes are not invented; only
        provided notes are emitted.
    """
    obs = _index_by_name(observability_rows)
    rec = _index_by_name(staged_recovery_rows)
    gaps = {str(k): str(v) for k, v in (data_gaps or {}).items()}

    records = []
    for row in calibrate_params:
        name = str(row["name"])
        o = obs.get(name, {})
        r = rec.get(name, {})
        err = r.get("rel_error_pct")
        try:
            err_f = float(err) if err is not None else None
        except (TypeError, ValueError):
            err_f = None
        if err_f is None:
            readiness = "not_evaluated"
        elif err_f <= 10.0:
            readiness = "synthetic_recovered_le_10pct"
        elif err_f <= 25.0:
            readiness = "synthetic_recovered_le_25pct"
        else:
            readiness = "synthetic_weak_gt_25pct"
        records.append(
            {
                "name": name,
                "status": row.get("status") or row.get("decision"),
                "observability": o.get("bucket") or o.get("observability") or o.get("score"),
                "stage": r.get("stage"),
                "rel_error_pct": err_f,
                "readiness": readiness,
                "data_gap_note": gaps.get(name),
                "evidence_source": source_label,
            }
        )

    n_le10 = sum(1 for r in records if r["rel_error_pct"] is not None and r["rel_error_pct"] <= 10.0)
    n_le25 = sum(1 for r in records if r["rel_error_pct"] is not None and r["rel_error_pct"] <= 25.0)
    summary = {
        "n_params": len(records),
        "n_synthetic_recovered_le_10pct": n_le10,
        "n_synthetic_recovered_le_25pct": n_le25,
        "n_synthetic_weak_gt_25pct": sum(1 for r in records if r["readiness"] == "synthetic_weak_gt_25pct"),
        "n_not_evaluated": sum(1 for r in records if r["readiness"] == "not_evaluated"),
        "n_with_data_gap_note": sum(1 for r in records if r["data_gap_note"]),
    }
    return {
        "schema": "pybamm_closed_loop.calibration_readiness.v1",
        "label": "SYNTHETIC-AWARE reporting only (not identifiability/validation proof; rule 7/8)",
        "source_label": source_label,
        "summary": summary,
        "parameters": records,
    }


def _canonical_to_name() -> dict[str, str]:
    out: dict[str, str] = {}
    for name, canonical_id in name_to_canonical_id().items():
        out[canonical_id] = name
    return out


def _common_intersection_count(
    multiseed_report: Mapping[str, Any],
    *,
    names: Sequence[str],
    count_key: str,
    names_key: str,
    row_key: str,
    recovery_rows: Sequence[Mapping[str, Any]],
    n_seeds: int,
) -> int:
    """Return the conservative common-intersection count for the joined names."""
    joined = set(names)
    common_names = multiseed_report.get(names_key)
    if isinstance(common_names, (list, tuple)):
        return len({str(n) for n in common_names} & joined)
    if multiseed_report.get(count_key) is not None:
        return int(multiseed_report[count_key])
    if n_seeds <= 0:
        return 0
    rows = _index_by_name(recovery_rows)
    return sum(1 for name in names if int(rows.get(name, {}).get(row_key) or 0) == n_seeds)


def build_multiseed_readiness_report(
    assembly_report: Mapping[str, Any],
    multiseed_report: Mapping[str, Any],
    *,
    data_gap_note: str | None,
    source_label: str = "staged_fit_extension_multiseed_converged + assembly_lgm50 (synthetic)",
) -> dict[str, Any]:
    """Join assembly observability with a multiseed synthetic recovery report.

    Reporting-only and pure: the CALIBRATE parameter names are mapped to
    canonical ids via the read-only ``registry.seed.SPEC`` inversion, assembly
    identifiability status/action/protocols are joined per canonical id, and
    mean-based multiseed errors feed the per-parameter readiness classification.
    ``data_gap_note`` is passed through verbatim (no gaps are invented).
    """
    canonical_to_name = _canonical_to_name()
    name_to_canonical = name_to_canonical_id()

    assembly_params = list(assembly_report.get("parameters") or [])
    calibrate_rows = [row for row in assembly_params if row.get("decision") == "CALIBRATE"]
    calibrate_ids = sorted(str(row.get("parameter") or "") for row in calibrate_rows)
    missing_ids = [cid for cid in calibrate_ids if cid not in canonical_to_name]
    if missing_ids:
        raise KeyError(f"CALIBRATE canonical ids missing from registry SPEC: {missing_ids}")

    assembly_by_id = {
        str(row.get("parameter")): row for row in calibrate_rows if row.get("parameter")
    }
    names = sorted(canonical_to_name[cid] for cid in calibrate_ids)

    calibrate_params = []
    observability_rows = []
    for name in names:
        canonical_id = name_to_canonical[name]
        asm_row = assembly_by_id[canonical_id]
        idn = asm_row.get("identifiability") or {}
        protocols = idn.get("protocols")
        calibrate_params.append(
            {
                "name": name,
                "status": asm_row.get("status") or asm_row.get("decision"),
                "decision": asm_row.get("decision"),
            }
        )
        observability_rows.append(
            {
                "name": name,
                "bucket": idn.get("status"),
                "canonical_id": canonical_id,
                "observability_action": idn.get("action"),
                "protocols": list(protocols) if protocols is not None else [],
            }
        )

    multiseed_params = list(multiseed_report.get("parameters") or [])
    multiseed_by_name = _index_by_name(multiseed_params)
    n_seeds_raw = multiseed_report.get("n_seeds")
    if n_seeds_raw is None:
        row_counts = [int(r.get("n") or 0) for r in multiseed_params]
        n_seeds = max(row_counts) if row_counts else 0
    else:
        n_seeds = int(n_seeds_raw)

    recovery_rows = []
    for name in names:
        row = multiseed_by_name.get(name, {})
        recovery_rows.append(
            {
                "name": name,
                "stage": row.get("stage"),
                "rel_error_pct": row.get("rel_error_pct_mean"),
            }
        )

    data_gaps = {name: data_gap_note for name in names} if data_gap_note is not None else None
    report = build_readiness_report(
        calibrate_params,
        observability_rows=observability_rows,
        staged_recovery_rows=recovery_rows,
        data_gaps=data_gaps,
        source_label=source_label,
    )

    obs_by_name = _index_by_name(observability_rows)
    common10 = set(multiseed_report.get("common_within_10pct_names") or [])
    common25 = set(multiseed_report.get("common_within_25pct_names") or [])
    records = []
    for base_record in report["parameters"]:
        name = base_record["name"]
        asm_obs = obs_by_name.get(name, {})
        ms_row = multiseed_by_name.get(name, {})
        row_n_seeds = int(ms_row.get("n") or n_seeds)
        record = dict(base_record)
        record.update(
            {
                "canonical_id": asm_obs.get("canonical_id"),
                "observability_action": asm_obs.get("observability_action"),
                "protocols": asm_obs.get("protocols", []),
                "rel_error_pct_std": ms_row.get("rel_error_pct_std"),
                "n_seeds": row_n_seeds,
                "n_within_10pct": ms_row.get("n_within_10pct"),
                "n_within_25pct": ms_row.get("n_within_25pct"),
                "common_within_10pct": name in common10,
                "common_within_25pct": name in common25,
            }
        )
        records.append(record)

    summary = dict(report["summary"])
    summary.update(
        {
            "n_mean_within_10pct": report["summary"]["n_synthetic_recovered_le_10pct"],
            "n_mean_within_25pct": report["summary"]["n_synthetic_recovered_le_25pct"],
            "n_common_within_10pct": _common_intersection_count(
                multiseed_report,
                names=names,
                count_key="n_common_within_10pct",
                names_key="common_within_10pct_names",
                row_key="n_within_10pct",
                recovery_rows=multiseed_params,
                n_seeds=n_seeds,
            ),
            "n_common_within_25pct": _common_intersection_count(
                multiseed_report,
                names=names,
                count_key="n_common_within_25pct",
                names_key="common_within_25pct_names",
                row_key="n_within_25pct",
                recovery_rows=multiseed_params,
                n_seeds=n_seeds,
            ),
            "n_observability_joined": sum(
                1 for r in records if r["observability"] not in (None, "")
            ),
            "n_seeds": n_seeds,
        }
    )
    ms_summary = multiseed_report.get("summary") or {}
    for key in (
        "held_out_staged_mean_rmse_V_mean",
        "held_out_staged_mean_rmse_V_std",
        "stage_d_max_abs_corr_mean",
        "stage_d_condition_number_mean",
    ):
        if key in ms_summary:
            summary[key] = ms_summary[key]

    report["summary"] = summary
    report["scope_flags"] = dict(SCOPE_FLAGS)
    report["parameters"] = records
    return report
