"""Edge-case unit tests for `assembly/gate.py` (rule 10, fail-closed gate).

Covers ISO timestamp strictness, placeholder/blank approvers on approved
entries, malformed gate payloads and the shared gate/dossier verifier.
All inputs are synthetic; no PyBaMM, no IO, no randomness. `assembly/gate.py`
itself is not modified.
"""

from __future__ import annotations

import pytest

from pybamm_closed_loop.assembly.gate import (
    PLACEHOLDER_APPROVER,
    ApprovalGate,
    GateValidationError,
    _valid_iso_datetime,
    binding_sha256,
    validate_approver_and_timestamp,
    validate_gate_records,
    verify_gate_bindings,
)


def _approval(**overrides: object) -> dict:
    """A minimal payload entry that passes every structural check."""
    item: dict = {
        "parameter": "param_a",
        "decision": "USE",
        "approved": True,
        "approver": "synthetic-reviewer",
        "rubric_version": "rubric-v2",
        "binding_sha256": "a" * 64,
        "timestamp": "2026-12-01T12:00:00Z",
        "note": "",
    }
    item.update(overrides)
    return item


def _dossier(**overrides: object) -> dict:
    """A minimal dossier whose binding hash is computed, never hard-coded."""
    dossier: dict = {
        "parameter": "param_a",
        "decision": "USE",
        "rubric_version": "rubric-v2",
        "selected": {"value": 298.15, "unit": "K"},
        "evidence": {"source_id": "synthetic", "locator": "test"},
    }
    dossier.update(overrides)
    return dossier


def _approved_gate(binding: str) -> ApprovalGate:
    gate = ApprovalGate()
    gate.approve("param_a", "USE", "synthetic-reviewer", "rubric-v2", binding)
    return gate


# (1) ISO date-time strictness -----------------------------------------------


def test_date_only_timestamp_is_rejected():
    """A bare date is not proof of a review moment; date-only must fail."""
    assert not _valid_iso_datetime("2026-12-01")


def test_full_iso_timestamp_with_zone_is_accepted():
    assert _valid_iso_datetime("2026-12-01T12:00:00Z")


def test_date_only_timestamp_on_approved_record_raises():
    """The helper's strictness must hold through the public validation path."""
    payload = {"approvals": [_approval(timestamp="2026-12-01")]}
    with pytest.raises(GateValidationError, match="timestamp"):
        validate_gate_records(payload)


# (2) placeholder / blank approver when approved=True ------------------------


def test_placeholder_approver_is_rejected_directly():
    reason = validate_approver_and_timestamp(
        PLACEHOLDER_APPROVER, "2026-12-01T12:00:00Z", "label"
    )
    assert reason is not None
    assert PLACEHOLDER_APPROVER in reason


def test_blank_approver_is_rejected_directly():
    reason = validate_approver_and_timestamp("", "2026-12-01T12:00:00Z", "label")
    assert reason is not None
    assert "empty" in reason


def test_placeholder_approver_with_approved_true_raises():
    """Flipping only `approved` on a pending entry must not become an approval."""
    payload = {"approvals": [_approval(approver=PLACEHOLDER_APPROVER)]}
    with pytest.raises(GateValidationError, match="placeholder"):
        validate_gate_records(payload)


def test_blank_approver_with_approved_true_raises():
    payload = {"approvals": [_approval(approver="")]}
    with pytest.raises(GateValidationError, match="approver"):
        validate_gate_records(payload)


# (3) malformed gate payloads -------------------------------------------------


def test_non_dict_payload_is_rejected():
    with pytest.raises(GateValidationError, match="JSON object"):
        validate_gate_records(["not", "a", "dict"])


def test_non_list_approvals_is_rejected():
    with pytest.raises(GateValidationError, match="approvals"):
        validate_gate_records({"approvals": {"parameter": "param_a"}})


def test_missing_binding_sha256_is_rejected():
    """Legacy records without a binding are never silently upgraded."""
    item = _approval()
    del item["binding_sha256"]
    with pytest.raises(GateValidationError, match="binding_sha256"):
        validate_gate_records({"approvals": [item]})


def test_short_binding_sha256_is_rejected():
    payload = {"approvals": [_approval(binding_sha256="abc")]}
    with pytest.raises(GateValidationError, match="binding_sha256"):
        validate_gate_records(payload)


def test_reject_decision_cannot_be_approved():
    payload = {"approvals": [_approval(decision="REJECT", approved=True)]}
    with pytest.raises(GateValidationError, match="REJECT"):
        validate_gate_records(payload)


def test_duplicate_parameter_ids_are_rejected():
    payload = {"approvals": [_approval(), _approval()]}
    with pytest.raises(GateValidationError, match="duplicate approval record"):
        validate_gate_records(payload)


def test_valid_payload_builds_one_record():
    """Baseline: the edge cases above must not reject a well-formed payload."""
    records = validate_gate_records({"approvals": [_approval()]})
    assert [r.parameter for r in records] == ["param_a"]
    assert records[0].approved is True
    assert records[0].binding_sha256 == "a" * 64


# (4) verify_gate_bindings reasons --------------------------------------------


def test_missing_gate_record_is_blocked_with_reason():
    result = verify_gate_bindings(ApprovalGate(), {"param_a": _dossier()})
    assert result.approved == set()
    assert result.reasons["param_a"] == "no gate record for this parameter"


def test_unapproved_gate_record_is_blocked_with_reason():
    gate = ApprovalGate()
    gate.reject("param_a", "USE", "synthetic-reviewer", "rubric-v2", "a" * 64)
    result = verify_gate_bindings(gate, {"param_a": _dossier()})
    assert result.approved == set()
    assert result.reasons["param_a"] == "gate record is not approved"


def test_tampered_binding_sha256_is_blocked_with_reason():
    dossier = _dossier()
    # Baseline: an approval bound to this exact dossier verifies.
    good = _approved_gate(binding_sha256(dossier))
    assert verify_gate_bindings(good, {"param_a": dossier}).approved == {"param_a"}

    tampered = _approved_gate("0" * 64)
    result = verify_gate_bindings(tampered, {"param_a": dossier})
    assert result.approved == set()
    assert "binding mismatch" in result.reasons["param_a"]
