"""Human-readable review sheet for the fail-closed approval gate.

The pending gate JSON is the authoritative approval input; this module only
renders the same entries next to their dossier provenance so a human can
review them without opening two large JSON files. Editing the Markdown sheet
has no effect on approvals — only an explicit ``gate.json`` edit does
(rule 10).
"""

from __future__ import annotations

from typing import Any, Mapping

from .gate import EXPORTABLE_DECISIONS


def _short_source(dossier: Mapping[str, Any]) -> str:
    evidence = dossier.get("evidence") or {}
    source = evidence.get("source_id") or evidence.get("document") or "unknown"
    locator = evidence.get("locator") or ""
    if locator:
        return f"{source} — {locator}"
    return str(source)


def _value_text(selected: Mapping[str, Any]) -> str:
    value = selected.get("value")
    unit = selected.get("unit") or ""
    return f"{value} {unit}".strip()


def render_gate_review(
    report_payload: Mapping[str, Any],
    pending_payload: Mapping[str, Any],
) -> str:
    """Render a review sheet for the pending gate from an assembly report.

    Every pending gate entry appears once, grouped by its decision (USE first,
    then FIX), followed by the parameters that are *not* in the gate because
    their decision is not exportable (CALIBRATE, MEASURE, REVIEW, ...). The
    sheet never marks anything approved.
    """
    dossiers = report_payload.get("parameters") or []
    by_id = {
        str(d.get("parameter")): d
        for d in dossiers
        if isinstance(d, Mapping) and d.get("parameter")
    }
    approvals = list(pending_payload.get("approvals") or [])
    target = pending_payload.get("target") or "unknown target"
    rubric = pending_payload.get("rubric_version") or "unknown rubric"
    generated = pending_payload.get("generated") or "unknown time"

    lines: list[str] = [
        f"# Approval gate review — {target}",
        "",
        f"- **Rubric:** {rubric}",
        f"- **Generated:** {generated}",
        f"- **Pending entries:** {len(approvals)} (all unapproved)",
        "- **Authority:** `gate.pending.json` is the approval input; editing "
        "this Markdown sheet has no effect.",
        "",
        "## How to approve",
        "",
        "1. Copy `gate.pending.json` to a new file (for example `gate.json`).",
        "2. For each decision you accept, set `approved: true`, a real "
        "`approver`, an ISO-8601 `timestamp`, and a short `note` (review "
        "reason). Leave anything you do not accept untouched.",
        "3. Re-run `parallm assemble` with `--gate <your gate.json>` and the "
        "same join/resolution inputs; check `pybamm_export.json` and "
        "`blocked.json`.",
        "",
        "No parameter is exported until a human approves it (rule 10 / D6).",
        "",
    ]

    groups: dict[str, list[Mapping[str, Any]]] = {}
    for record in approvals:
        groups.setdefault(str(record.get("decision")), []).append(record)

    order = ["USE", "FIX"] + sorted(k for k in groups if k not in ("USE", "FIX"))
    for decision in order:
        records = groups.get(decision)
        if not records:
            continue
        lines.append(f"## {decision} — {len(records)} pending")
        lines.append("")
        lines.append(
            "| Parameter | Value | Basis | Source | Binding (sha256) |"
        )
        lines.append("|---|---:|---|---|---|")
        for record in sorted(records, key=lambda r: str(r.get("parameter"))):
            cid = str(record.get("parameter"))
            dossier = by_id.get(cid) or {}
            selected = dossier.get("selected") or {}
            basis = selected.get("method_class") or (
                dossier.get("literature_value") or {}
            ).get("method") or "not stated"
            value = _value_text(selected) or "not stated"
            binding = str(record.get("binding_sha256") or "")
            lines.append(
                f"| `{cid}` | {value} | {basis} | "
                f"{_short_source(dossier)} | `{binding[:16]}…` |"
            )
        lines.append("")

    pending_ids = {str(r.get("parameter")) for r in approvals}
    blocked = [
        d for d in dossiers
        if isinstance(d, Mapping)
        and str(d.get("parameter")) not in pending_ids
        and str(d.get("decision")) not in EXPORTABLE_DECISIONS
    ]
    if blocked:
        lines.append(f"## Not in the gate — {len(blocked)} parameter(s)")
        lines.append("")
        lines.append(
            "These decisions are **not exportable** until resolved/calibrated "
            "and re-assembled (they cannot be approved in `gate.json`):"
        )
        lines.append("")
        lines.append("| Parameter | Decision | Value | Next step |")
        lines.append("|---|---|---:|---|")
        for dossier in sorted(blocked, key=lambda d: str(d.get("parameter"))):
            selected = dossier.get("selected") or {}
            recommendation = dossier.get("recommendation") or {}
            lines.append(
                f"| `{dossier.get('parameter')}` | {dossier.get('decision')} | "
                f"{_value_text(selected) or 'not stated'} | "
                f"{recommendation.get('next_step') or 'not stated'} |"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
