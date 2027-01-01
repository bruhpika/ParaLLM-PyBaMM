from __future__ import annotations

import json
from pathlib import Path

from pybamm_closed_loop.closed_loop import (
    IterationLog,
    build_synthetic_recalibration_request,
    diagnose_dossiers,
    execute_recalibration,
    request_binding_sha256,
    run_closed_loop,
)
from pybamm_closed_loop.closed_loop.models import ApprovalDecision
from pybamm_closed_loop.closed_loop.recalibration import approve_request
from pybamm_closed_loop.literature.ingest import DocumentStore
from pybamm_closed_loop.registry.store import RegistryStore


def _record(cid: str, name: str, value: float, unit: str) -> dict:
    return {
        "canonical_id": cid,
        "pybamm_names": [name],
        "pybop_mapping": None,
        "definition": f"{cid} definition",
        "value": value,
        "value_unit": unit,
        "normalized_value": value,
        "normalized_value_unit": unit,
        "status": "LITERATURE_DERIVED",
        "source_id": "doc1",
        "source_location": "sec 1",
        "evidence": {
            "value": value,
            "unit": unit,
            "kind": "LITERATURE_DERIVED",
            "source": {
                "document_id": "doc1",
                "locator": "sec 1",
                "quote": f"{name} is {value} {unit}.",
                "page": 1,
            },
            "conditions": {},
            "method": "reported",
            "review_state": "NEEDS_REVIEW",
        },
        "conditions": {},
        "method": "reported",
        "reported_uncertainty": None,
        "validation_state": "NEEDS_REVIEW",
        "compatibility": {},
        "conflicts": [],
        "notes": [],
    }


def _dossier(cid: str, decision: str, *, action=None, status="not_assessed", conflict=False) -> dict:
    return {
        "parameter": cid,
        "decision": decision,
        "conflict": conflict,
        "conflict_class": "cross_source" if conflict else None,
        "review_required": decision == "REVIEW",
        "rubric_version": "rubric-v6",
        "selected": {"value": 1.0, "unit": "m", "canonical_value": 1.0, "canonical_unit": "m"},
        "literature_value": {"as_printed": 1.0, "as_printed_unit": "m", "status": "LITERATURE_DERIVED"},
        "evidence": {"quote": "q", "quote_present": True, "quote_verified": True, "document": "doc1", "source_id": "doc1", "locator": "s", "page": 1},
        "conditions": {"warnings": []},
        "alternatives": [],
        "rejected": [],
        "applicability": {},
        "identifiability": {"status": status, "action": action, "protocols": [], "metrics": {}, "rules_fired": [], "sources": [], "note": ""},
        "recommendation": {"decision": decision, "next_step": "n", "rationale": ["r"]},
        "approval": {"status": "pending"},
    }


def _make_store(tmp_path: Path) -> tuple[DocumentStore, RegistryStore, list[dict]]:
    docs = DocumentStore(tmp_path / "docs")
    docs.ingest_text("doc1", "The nominal cell capacity is 5.0 A.h. The separator thickness is 12.0 um. The negative electrode thickness is 85.2 um.", title="Doc 1")
    reg = RegistryStore(tmp_path / "reg")
    records = [
        _record("nominal_cell_capacity", "Nominal cell capacity [A.h]", 5.0, "A.h"),
        _record("separator_thickness", "Separator thickness [m]", 1.2e-05, "m"),
        _record("neg_electrode_thickness", "Negative electrode thickness [m]", 8.52e-05, "m"),
        _record("pos_electrode_thickness", "Positive electrode thickness [m]", 7.56e-05, "m"),
        _record("initial_electrolyte_concentration", "Initial concentration in electrolyte [mol.m-3]", 1000.0, "mol.m-3"),
    ]
    (tmp_path / "reg" / "registry.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    reg = RegistryStore(tmp_path / "reg")
    return docs, reg, records


def test_iteration_log_verify_and_tamper_detection(tmp_path: Path):
    log = IterationLog(tmp_path / "log.jsonl")
    log.append({"type": "iteration", "parameter": "p1"})
    log.append({"type": "iteration", "parameter": "p2"})
    assert log.verify()["ok"] is True
    events = log.replay()
    assert [e["parameter"] for e in events] == ["p1", "p2"]

    # Tamper with the second line.
    lines = (tmp_path / "log.jsonl").read_text().splitlines()
    rec = json.loads(lines[1])
    rec["event"]["parameter"] = "tampered"
    lines[1] = json.dumps(rec)
    (tmp_path / "log.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    v = log.verify()
    assert v["ok"] is False
    assert "event_hash mismatch" in v["error"]


def test_diagnosis_selects_actionable_parameters():
    dossiers = [
        _dossier("a", "REVIEW"),
        _dossier("b", "USE"),
        _dossier("c", "CALIBRATE", action="CALIBRATE", status="OBSERVABLE"),
        _dossier("d", "FIX", action="FIX", status="UNOBSERVABLE"),
    ]
    diags = diagnose_dossiers(dossiers)
    assert [d.parameter for d in diags] == ["a", "c", "d"]
    assert diags[0].action == "evidence_then_review"
    assert diags[1].action == "evidence_and_recalibration_review"


def test_run_closed_loop_over_five_parameters_collects_evidence(tmp_path: Path):
    docs, reg, records = _make_store(tmp_path)
    dossiers = [
        _dossier("nominal_cell_capacity", "REVIEW"),
        _dossier("separator_thickness", "USE"),
        _dossier("neg_electrode_thickness", "USE"),
        _dossier("pos_electrode_thickness", "USE"),
        _dossier("initial_electrolyte_concentration", "REVIEW"),
    ]
    result = run_closed_loop(
        dossiers=dossiers,
        registry_records=records,
        registry_store=reg,
        document_store=docs,
        parameters=[
            "nominal_cell_capacity",
            "separator_thickness",
            "neg_electrode_thickness",
            "pos_electrode_thickness",
            "initial_electrolyte_concentration",
        ],
        max_iterations=5,
        k=4,
        log_path=tmp_path / "log.jsonl",
        allow_synthetic_recalibration=False,
        execute_recalibration_requests=False,
        synthetic_approvals=False,
    )
    summary = result["summary"]
    assert summary["n_iterations"] == 5
    assert len(result["iterations"]) == 5
    assert summary["n_evidence_candidates"] >= 1
    assert summary["n_recalibrations_executed"] == 0
    # Log is verifiable/replayable.
    log = IterationLog(tmp_path / "log.jsonl")
    v = log.verify()
    assert v["ok"] is True
    assert v["count"] == 6  # 5 iterations + summary
    events = log.replay()
    assert events[-1]["type"] == "summary"


def test_recalibration_requires_approval():
    req = build_synthetic_recalibration_request(
        parameters=["neg_electrode_active_material_volume_fraction"],
        pybamm_names=["Negative electrode active material volume fraction"],
        bounds={"Negative electrode active material volume fraction": [0.55, 0.9]},
        initial_values={"Negative electrode active material volume fraction": 0.75},
        true_values={"Negative electrode active material volume fraction": 0.75},
        reason="SYNTHETIC test",
        maxiter=1,
    )
    result = execute_recalibration(req)
    assert result.executed is False
    assert "approval" in (result.error or "").lower()

    # Wrong binding is refused.
    bad = ApprovalDecision(
        approved=True,
        approver="SYNTHETIC_DEMO_APPROVER",
        timestamp="2026-12-21T00:00:00+00:00",
        note="SYNTHETIC DEMO ONLY",
        binding_sha256="0" * 64,
        synthetic=True,
    )
    try:
        approve_request(req, bad)
        raise AssertionError("expected mismatch")
    except ValueError as e:
        assert "binding mismatch" in str(e)

    # Correct approval binds and marks approved (execution may be unavailable in core env).
    good = ApprovalDecision(
        approved=True,
        approver="SYNTHETIC_DEMO_APPROVER",
        timestamp="2026-12-21T00:00:00+00:00",
        note="SYNTHETIC DEMO ONLY",
        binding_sha256=request_binding_sha256(req),
        synthetic=True,
    )
    approved = approve_request(req, good)
    assert approved.status == "approved"
    result2 = execute_recalibration(approved)
    # In core env pybop may be missing; that's an explicit blocked result, not silent success.
    if not result2.executed:
        assert "unavailable" in (result2.error or "").lower() or "approval" in (result2.error or "").lower()
    else:
        assert result2.report is not None
        assert result2.report["synthetic"] is True
