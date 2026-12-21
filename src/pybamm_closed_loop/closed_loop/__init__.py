"""Closed-loop refinement (V2.6).

Deterministic, auditable loop over dossier diagnoses:
- diagnose discrepant/uncertain parameters
- issue targeted evidence requests
- retrieve/extract/validate evidence
- require explicit human approval before recalibration
- execute controlled recalibration via calibration adapter
- append hash-chained iteration logs

The LLM never writes scientific parameters directly.
"""

from .diagnosis import diagnose_dossiers
from .evidence import build_evidence_request, collect_evidence
from .log import IterationLog
from .loop import run_closed_loop
from .models import (
    ApprovalDecision,
    Diagnosis,
    EvidenceRequest,
    EvidenceResult,
    IterationRecord,
    RecalibrationRequest,
    RecalibrationResult,
)
from .recalibration import (
    approve_request,
    build_synthetic_recalibration_request,
    execute_recalibration,
    request_binding_sha256,
)

__all__ = [
    "ApprovalDecision",
    "Diagnosis",
    "EvidenceRequest",
    "EvidenceResult",
    "IterationLog",
    "IterationRecord",
    "RecalibrationRequest",
    "RecalibrationResult",
    "approve_request",
    "build_evidence_request",
    "build_synthetic_recalibration_request",
    "collect_evidence",
    "diagnose_dossiers",
    "execute_recalibration",
    "request_binding_sha256",
    "run_closed_loop",
]
