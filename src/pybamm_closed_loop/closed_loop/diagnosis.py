"""Deterministic discrepancy diagnosis from assembled dossiers.

This is a decision-support step. It surfaces why a parameter needs targeted
evidence or controlled recalibration; it does not change parameter values.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping

from .models import Diagnosis

# Decisions that may need closed-loop attention.
DEFAULT_ACTIONABLE = {"REVIEW", "CALIBRATE", "MEASURE", "FIX", "REJECT"}


def diagnose_dossiers(
    dossiers: Iterable[Mapping[str, Any]],
    *,
    parameters: set[str] | None = None,
    actionable_decisions: set[str] | None = None,
    include_use: bool = False,
    limit: int | None = None,
) -> list[Diagnosis]:
    actionable = set(actionable_decisions or DEFAULT_ACTIONABLE)
    if include_use:
        actionable.add("USE")
    out: list[Diagnosis] = []
    for dossier in dossiers:
        name = str(dossier.get("parameter") or "")
        if not name:
            continue
        if parameters is not None and name not in parameters:
            continue
        decision = str(dossier.get("decision") or "")
        if decision not in actionable:
            continue
        ident = dossier.get("identifiability") or {}
        evidence = dossier.get("evidence") or {}
        reasons: list[str] = []
        reasons.append(f"assembly decision is {decision}")
        if dossier.get("conflict"):
            reasons.append(f"conflict class: {dossier.get('conflict_class') or 'unknown'}")
        if dossier.get("review_required"):
            reasons.append("human review required by assembly")
        if decision == "REVIEW":
            rationale = ((dossier.get("recommendation") or {}).get("rationale") or [])
            if rationale:
                reasons.append(str(rationale[0]))
        quote = evidence.get("quote")
        verified = evidence.get("quote_verified")
        if not quote:
            reasons.append("no verbatim quote recorded")
        elif verified is False:
            reasons.append("quote verification failed")
        elif verified is None:
            reasons.append("quote not re-verified against archive")
        id_status = ident.get("status")
        id_action = ident.get("action")
        if id_status and id_status != "not_assessed":
            reasons.append(f"identifiability: {id_status}" + (f" -> {id_action}" if id_action else ""))
        elif decision in {"CALIBRATE", "MEASURE"}:
            reasons.append("identifiability not assessed")
        out.append(
            Diagnosis(
                parameter=name,
                decision=decision,
                action="evidence_then_review" if decision in {"REVIEW", "REJECT"} else "evidence_and_recalibration_review",
                reasons=reasons,
                source_id=evidence.get("source_id") or evidence.get("document"),
                source_locator=evidence.get("locator"),
                identifiability_status=id_status,
                observability_action=id_action,
                conflict=bool(dossier.get("conflict")),
                review_required=bool(dossier.get("review_required")),
            )
        )
        if limit is not None and len(out) >= limit:
            break
    return out
