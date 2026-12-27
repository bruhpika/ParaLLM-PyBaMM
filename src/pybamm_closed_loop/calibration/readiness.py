"""Calibration-readiness report builder (reporting-only, synthetic-aware).

Joins assembly CALIBRATE decisions, observability, and staged synthetic recovery
into a per-parameter readiness record. Pure/reporting only: no PyBaMM, no I/O,
no registry/dossier/gate writes, no invented data gaps (gaps are passed in).
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence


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
