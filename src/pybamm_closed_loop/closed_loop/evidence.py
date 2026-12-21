"""Targeted evidence collection for the closed loop.

This module never writes to the registry. It produces auditable evidence
requests/results that a human can review before any parameter change.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping

from ..literature.extraction import OfflineDeterministicExtractor, run_extraction
from ..literature.index import BM25Index, build_index
from ..literature.ingest import DocumentStore
from ..literature.retrieval import RetrievalFacets, build_rag_context
from ..registry.store import RegistryStore
from ..validation.checks import review_candidate
from .models import Diagnosis, EvidenceRequest, EvidenceResult, utc_now


def _request_id(parameter: str, query: str, k: int) -> str:
    raw = json.dumps({"parameter": parameter, "query": query, "k": k}, sort_keys=True)
    return "er-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def build_evidence_request(
    diagnosis: Diagnosis,
    record: Mapping[str, Any],
    *,
    k: int = 6,
) -> EvidenceRequest:
    names = [diagnosis.parameter]
    for name in record.get("pybamm_names") or []:
        name = str(name).split(" [")[0].strip()
        if name and name not in names:
            names.append(name)
    unit = record.get("normalized_value_unit") or record.get("value_unit")
    facets = RetrievalFacets(
        parameter_names=names,
        parameter_units={diagnosis.parameter: str(unit)} if unit else {},
    )
    query = facets.query_text()
    return EvidenceRequest(
        request_id=_request_id(diagnosis.parameter, query, k),
        parameter=diagnosis.parameter,
        parameter_names=names,
        parameter_unit=str(unit) if unit else None,
        query=query,
        k=k,
        reason="; ".join(diagnosis.reasons)[:500],
        created=utc_now(),
    )


def collect_evidence(
    request: EvidenceRequest,
    *,
    store: DocumentStore,
    index: BM25Index | None = None,
    registry_store: RegistryStore,
    doc_texts: Mapping[str, str] | None = None,
    extractor: Any | None = None,
) -> EvidenceResult:
    idx = index or build_index(store)
    facets = RetrievalFacets(
        parameter_names=list(request.parameter_names),
        parameter_units={request.parameter: request.parameter_unit} if request.parameter_unit else {},
    )
    context = build_rag_context(facets, idx, k=request.k)
    batch = run_extraction(extractor or OfflineDeterministicExtractor(), context)
    docs = doc_texts or {
        d.document_id: "\n".join(s.text for s in store.segments(d.document_id))
        for d in store.documents()
    }

    candidates: list[dict[str, Any]] = []
    best_state: str | None = None
    rank = {"ACCEPTED": 3, "NEEDS_REVIEW": 2, "REJECTED": 1}
    for cand in batch.candidates:
        review = review_candidate(cand.payload, registry_store, dict(docs), schema_ok=cand.schema_ok, schema_reason=cand.schema_reason)
        item = {
            "payload": cand.payload,
            "schema_ok": cand.schema_ok,
            "schema_reason": cand.schema_reason,
            "segment_ids": list(cand.segment_ids),
            "proposed_by": cand.proposed_by,
            "review": {
                "state": review.state,
                "reasons": list(review.reasons),
                "checks": [
                    {"name": c.name, "level": c.level, "detail": c.detail}
                    for c in review.checks
                ],
            },
        }
        candidates.append(item)
        if best_state is None or rank.get(review.state, 0) > rank.get(best_state, 0):
            best_state = review.state

    return EvidenceResult(
        request=request,
        retrieved_segment_ids=[s.segment_id for s in context.segments],
        retrieved_from=list(context.retrieved_from),
        n_candidates=len(candidates),
        candidates=candidates,
        best_review_state=best_state,
        abstained=bool(batch.abstained),
        abstain_reason=batch.abstain_reason,
    )
