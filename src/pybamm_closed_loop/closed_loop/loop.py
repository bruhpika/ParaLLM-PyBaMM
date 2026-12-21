"""Deterministic closed-loop orchestrator (V2.6).

The loop is a decision-support workflow: it diagnoses dossier issues, requests
targeted evidence, runs deterministic retrieval/extraction/validation, and can
execute controlled recalibration only with an explicit approval record.

It never writes registry values.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from ..literature.index import build_index
from ..literature.ingest import DocumentStore
from ..registry.store import RegistryStore
from .diagnosis import diagnose_dossiers
from .evidence import build_evidence_request, collect_evidence
from .log import IterationLog
from .models import (
    ApprovalDecision,
    IterationRecord,
    RecalibrationResult,
    SYNTHETIC_APPROVER,
    utc_now,
)
from .recalibration import (
    approve_request,
    build_synthetic_recalibration_request,
    execute_recalibration,
    request_binding_sha256,
)


def _load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _doc_texts_for_store(store: DocumentStore) -> dict[str, str]:
    return {
        d.document_id: "\n".join(s.text for s in store.segments(d.document_id))
        for d in store.documents()
    }


def _synthetic_approval(request_binding: str, note: str) -> ApprovalDecision:
    # Explicitly labelled synthetic approval for demo/tests only.
    return ApprovalDecision(
        approved=True,
        approver=SYNTHETIC_APPROVER,
        timestamp=utc_now(),
        note=f"SYNTHETIC DEMO ONLY - NOT REAL SCIENTIFIC APPROVAL. {note}",
        binding_sha256=request_binding,
        synthetic=True,
    )


def run_closed_loop(
    *,
    dossiers: list[Mapping[str, Any]],
    registry_records: list[Mapping[str, Any]],
    registry_store: RegistryStore,
    document_store: DocumentStore,
    parameters: list[str] | None = None,
    max_iterations: int = 5,
    k: int = 6,
    log_path: str | Path | None = None,
    allow_synthetic_recalibration: bool = False,
    execute_recalibration_requests: bool = False,
    synthetic_approvals: bool = False,
    approvals_by_parameter: Mapping[str, Mapping[str, Any]] | None = None,
    synthetic_fit_maxiter: int = 40,
) -> dict[str, Any]:
    """Run a bounded, auditable closed-loop pass over selected parameters."""
    if max_iterations < 1:
        raise ValueError("max_iterations must be >= 1")

    selected = set(parameters) if parameters else None
    # If caller explicitly selected parameters, do not hide USE decisions.
    diagnoses = diagnose_dossiers(
        dossiers,
        parameters=selected,
        include_use=bool(selected),
        limit=max_iterations,
    )

    by_record = {str(r.get("canonical_id")): r for r in registry_records}
    index = build_index(document_store)
    doc_texts = _doc_texts_for_store(document_store)
    log = IterationLog(log_path) if log_path else None

    iterations: list[dict[str, Any]] = []
    seen_states: set[str] = set()
    stop_reason = None

    for i, diagnosis in enumerate(diagnoses, start=1):
        if i > max_iterations:
            stop_reason = "max_iterations reached"
            break
        record = by_record.get(diagnosis.parameter)
        if record is None:
            stop_reason = f"missing registry record for {diagnosis.parameter}"
            break
        request = build_evidence_request(diagnosis, record, k=k)
        evidence = collect_evidence(
            request,
            store=document_store,
            index=index,
            registry_store=registry_store,
            doc_texts=doc_texts,
        )

        recalibration = None
        if allow_synthetic_recalibration and diagnosis.observability_action == "CALIBRATE":
            # Use synthetic recalibration only for a narrow, explicitly-labelled demo path.
            # Bounds/initials come from record fields when available; otherwise conservative defaults.
            name = diagnosis.parameter
            pybamm_names = [str(n) for n in (record.get("pybamm_names") or [])]
            # Conservative defaults for the known volume-fraction demo params.
            defaults = {
                "Negative electrode active material volume fraction": (0.75, [0.55, 0.90]),
                "Positive electrode active material volume fraction": (0.665, [0.45, 0.80]),
            }
            fit_params = []
            bounds = {}
            initial = {}
            truth = {}
            for py_name in pybamm_names:
                base_name = py_name.split(" [")[0]
                if base_name in defaults:
                    tv, b = defaults[base_name]
                    fit_params.append(base_name)
                    bounds[base_name] = b
                    initial[base_name] = float(record.get("value") if isinstance(record.get("value"), (int, float)) else tv)
                    # clamp initial to bounds
                    initial[base_name] = min(max(initial[base_name], b[0]), b[1])
                    truth[base_name] = tv
            if fit_params:
                rr = build_synthetic_recalibration_request(
                    parameters=[name],
                    pybamm_names=fit_params,
                    bounds=bounds,
                    initial_values=initial,
                    true_values=truth,
                    reason=f"SYNTHETIC demo recalibration for {name}: {diagnosis.reasons[0]}",
                    maxiter=synthetic_fit_maxiter,
                )
                approval_payload = (approvals_by_parameter or {}).get(name)
                if approval_payload:
                    approval = ApprovalDecision(**approval_payload)
                    rr = approve_request(rr, approval)
                elif synthetic_approvals:
                    rr = approve_request(rr, _synthetic_approval(request_binding_sha256(rr), note=f"parameter={name}"))
                else:
                    rr.status = "proposed"

                if execute_recalibration_requests:
                    recalibration = execute_recalibration(rr)
                else:
                    recalibration = RecalibrationResult(request=rr, executed=False, error=None)

        state_key = json.dumps({
            "p": diagnosis.parameter,
            "decision": diagnosis.decision,
            "best": evidence.best_review_state,
            "n": evidence.n_candidates,
            "recal": (recalibration.request.status if recalibration else None),
        }, sort_keys=True)
        if state_key in seen_states:
            stop_reason = "repeated_state_no_progress"
        seen_states.add(state_key)

        decision = "evidence_collected"
        if evidence.best_review_state == "ACCEPTED":
            decision = "candidate_accepted_pending_human_registry_approval"
        elif evidence.best_review_state == "NEEDS_REVIEW":
            decision = "candidate_needs_review"
        elif evidence.abstained or evidence.n_candidates == 0:
            decision = "no_evidence_candidate_found"
        if recalibration and recalibration.executed:
            decision = "synthetic_recalibration_executed"
        elif recalibration and recalibration.request.status == "proposed":
            decision = "recalibration_proposed_awaiting_approval"

        rec = IterationRecord(
            iteration=i,
            parameter=diagnosis.parameter,
            diagnosis=diagnosis,
            evidence_request=request,
            evidence_result=evidence,
            recalibration=recalibration,
            decision=decision,
            stopping_reason=stop_reason,
        ).to_dict()
        iterations.append(rec)
        if log is not None:
            log.append({"type": "iteration", "created": utc_now(), **rec})
        if stop_reason == "repeated_state_no_progress":
            break

    if stop_reason is None:
        stop_reason = "completed_selected_parameters" if iterations else "no_actionable_parameters"

    summary = {
        "schema_version": 1,
        "created": utc_now(),
        "n_iterations": len(iterations),
        "parameters": [it["parameter"] for it in iterations],
        "stop_reason": stop_reason,
        "n_evidence_candidates": sum(it["evidence_result"]["n_candidates"] for it in iterations),
        "n_recalibrations_executed": sum(1 for it in iterations if (it.get("recalibration") or {}).get("executed")),
        "synthetic_approvals_used": bool(synthetic_approvals),
        "log_path": str(Path(log_path)) if log_path else None,
    }
    if log is not None:
        log.append({"type": "summary", "created": utc_now(), **summary})
    return {"summary": summary, "iterations": iterations}
