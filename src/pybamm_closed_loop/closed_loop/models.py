"""Typed contracts for the V2.6 closed-loop refinement layer.

All records are JSON-serialisable. The loop never writes scientific parameters
directly (rule 10): evidence and recalibration proposals become actionable only
after deterministic validation and an explicit human approval record.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

SCHEMA_VERSION = 1
SYNTHETIC_APPROVER = "SYNTHETIC_DEMO_APPROVER"
REAL_APPROVAL_REQUIRED = "explicit human approval with recorded approver/timestamp"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _jsonable(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


@dataclass
class Diagnosis:
    parameter: str
    decision: str
    action: str
    reasons: list[str]
    source_id: str | None = None
    source_locator: str | None = None
    identifiability_status: str | None = None
    observability_action: str | None = None
    conflict: bool = False
    review_required: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvidenceRequest:
    request_id: str
    parameter: str
    parameter_names: list[str]
    parameter_unit: str | None
    query: str
    k: int
    reason: str
    created: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvidenceResult:
    request: EvidenceRequest
    retrieved_segment_ids: list[str]
    retrieved_from: list[str]
    n_candidates: int
    candidates: list[dict[str, Any]]
    best_review_state: str | None
    abstained: bool
    abstain_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "request": self.request.to_dict(),
            "retrieved_segment_ids": self.retrieved_segment_ids,
            "retrieved_from": self.retrieved_from,
            "n_candidates": self.n_candidates,
            "candidates": self.candidates,
            "best_review_state": self.best_review_state,
            "abstained": self.abstained,
            "abstain_reason": self.abstain_reason,
        }


@dataclass
class ApprovalDecision:
    approved: bool
    approver: str
    timestamp: str
    note: str = ""
    binding_sha256: str = ""
    synthetic: bool = False

    def validate(self) -> None:
        if not isinstance(self.approver, str) or not self.approver.strip():
            raise ValueError("approval approver is required")
        if not isinstance(self.timestamp, str) or not self.timestamp.strip():
            raise ValueError("approval timestamp is required")
        # Keep fail-closed semantics aligned with assembly gate placeholders.
        if self.approver.strip().upper() == "NOT_RECORDED":
            raise ValueError("approval approver cannot be NOT_RECORDED")
        if self.timestamp.strip().upper() == "NOT_RECORDED":
            raise ValueError("approval timestamp cannot be NOT_RECORDED")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RecalibrationRequest:
    request_id: str
    parameters: list[str]
    pybamm_names: list[str]
    bounds: dict[str, list[float]]
    initial_values: dict[str, float]
    objective: str
    dataset_spec: dict[str, Any]
    reason: str
    created: str = field(default_factory=utc_now)
    status: Literal["proposed", "approved", "rejected", "executed"] = "proposed"
    approval: ApprovalDecision | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["dataset_spec"] = _jsonable(self.dataset_spec)
        return data


@dataclass
class RecalibrationResult:
    request: RecalibrationRequest
    executed: bool
    report: dict[str, Any] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "request": self.request.to_dict(),
            "executed": self.executed,
            "report": _jsonable(self.report),
            "error": self.error,
        }


@dataclass
class IterationRecord:
    iteration: int
    parameter: str
    diagnosis: Diagnosis
    evidence_request: EvidenceRequest
    evidence_result: EvidenceResult
    recalibration: RecalibrationResult | None
    decision: str
    stopping_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "iteration": self.iteration,
            "parameter": self.parameter,
            "diagnosis": self.diagnosis.to_dict(),
            "evidence_request": self.evidence_request.to_dict(),
            "evidence_result": self.evidence_result.to_dict(),
            "recalibration": self.recalibration.to_dict() if self.recalibration else None,
            "decision": self.decision,
            "stopping_reason": self.stopping_reason,
        }
