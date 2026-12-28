"""Trust verification and schema handling for ParaLLM JSON export artifacts.

This module owns the artifact-level trust decision and the v1/v2 artifact
schema.  Approval is never inferred from a file's name, shape, values or
user-supplied claims: it is established from an ``ApprovalGate`` record and
verified against the *decision it claims to approve* by one shared verifier
(``assembly.gate.verify_gate_bindings``).  That verifier checks parameter,
decision, rubric version, recomputed binding hash and exported value.

A raw registry has no assembled decisions, so it cannot be verified and is
refused.  For assembly folders, file hashes are checked first and then the
bindings and exported values are re-verified from the registry and dossiers.
This protects against stale or mistaken gate/registry/export files (e.g. a
gate left over from an earlier run, or a value edited after approval).  It
cannot protect against an actor who can rewrite *every* file, including the
assembly manifest and gate; that would require a cryptographic signature over
the whole chain, which this prototype does not implement.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

# Re-exported from .attestation for backwards compatibility: these symbols
# moved out of this module in a structural refactor and are still imported
# from here elsewhere in the package (and by tests).
from .attestation import (
    ATTESTED,
    ATTESTED_EMPTY,
    NOT_RECORDED,
    SCHEMA_V2,
    UNKNOWN_ATTESTATION,  # noqa: F401 - re-export
    UNVERIFIED,  # noqa: F401 - re-export
    Attestation,
    ArtifactData,
    ArtifactEntry,
    derived_content_digest,
    establish_attestation,  # noqa: F401 - re-export
    _dossiers_from_assembly,  # noqa: F401 - re-export
    _gate_approval,  # noqa: F401 - re-export
    _parse_gate_file,  # noqa: F401 - re-export
    _resolve_path,  # noqa: F401 - re-export
    _reverify_claim,  # noqa: F401 - re-export
    _verify_exported_bindings,  # noqa: F401 - re-export
    _verify_manifest,  # noqa: F401 - re-export
)
from .errors import InputError

SCHEMA_V1 = 1
SUPPORTED_SCHEMA_VERSIONS = (SCHEMA_V1, SCHEMA_V2)

NOT_PERFORMED = "NOT_PERFORMED"
NOT_APPLICABLE = "NOT_APPLICABLE"
UNKNOWN = "UNKNOWN"

STATUS_COMPLETE = "COMPLETE"
STATUS_PARTIAL = "PARTIAL"
STATUS_INTENTIONALLY_EMPTY = "INTENTIONALLY_EMPTY"
STATUS_EMPTY_AFTER_FILTERING = "EMPTY_AFTER_FILTERING"
STATUS_EMPTY_UNVERIFIED = "EMPTY_UNVERIFIED"

VALIDATION_ACCEPTED = "ACCEPTED"
VALIDATION_NEEDS_REVIEW = "NEEDS_REVIEW"
VALIDATION_REJECTED = "REJECTED"

RECOGNISED_VALIDATION_STATES = frozenset({
    VALIDATION_ACCEPTED, VALIDATION_NEEDS_REVIEW, VALIDATION_REJECTED,
    NOT_RECORDED, NOT_PERFORMED, NOT_APPLICABLE, UNKNOWN,
})


def normalise_validation_state(value: Any) -> str:
    """Canonicalise a validation state from any metadata source.

    Null and absent values are NOT_RECORDED. Only explicitly recognised states
    survive; every other string, type or unsupported value becomes UNKNOWN so
    that it cannot be mistaken for an accepted state by export policy.
    """
    if value is None:
        return NOT_RECORDED
    if isinstance(value, str) and value in RECOGNISED_VALIDATION_STATES:
        return value
    return UNKNOWN

APPROVED = "APPROVED"
GATE_REJECTED = "REJECTED"
NOT_APPROVED = "NOT_RECORDED"

STORED_METADATA_KEYS = (
    "origin", "original", "canonical", "source", "evidence", "validation",
    "calibration", "conditions", "notes", "review_required", "approval",
)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _load_json_strict(path: Path) -> Any:
    """Load JSON, rejecting duplicate object keys instead of last-wins."""
    def _no_duplicates(pairs):
        seen: dict[str, Any] = {}
        for key, value in pairs:
            if key in seen:
                raise InputError(
                    f"Duplicate JSON key {key!r} in {path}.",
                    action="Provide a JSON object with unique keys.",
                )
            seen[key] = value
        return seen

    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicates)
    except InputError:
        raise
    except (OSError, ValueError) as exc:
        raise InputError(f"Could not parse {path}: {exc}", action="Provide valid JSON.") from exc


def _check_numeric(value: Any, name: str = "parameter") -> None:
    if isinstance(value, bool):
        raise InputError(
            f"Boolean value for {name!r} is not a numeric parameter value.",
            action="Use a finite number.",
        )
    if isinstance(value, float) and not math.isfinite(value):
        raise InputError(
            f"Non-finite value for {name!r} is not a valid parameter value.",
            action="Use a finite number; NaN and Infinity are rejected.",
        )


def _normalise_entry(value: Any) -> ArtifactEntry:
    if isinstance(value, bool) or (
        isinstance(value, float) and not math.isfinite(value)
    ):
        _check_numeric(value)
    if isinstance(value, dict) and "value" in value:
        _check_numeric(value["value"], str(value.get("parameter_name", "parameter")))
    if _is_number(value):
        return ArtifactEntry(
            {"value": value, "unit": NOT_RECORDED, "pybamm_names": []}
        )
    if isinstance(value, dict) and _is_number(value.get("value")):
        data = dict(value)
        data.setdefault("unit", NOT_RECORDED)
        data.setdefault("pybamm_names", [])
        stored = {key: data[key] for key in STORED_METADATA_KEYS if key in data}
        if stored:
            data["_stored_metadata"] = stored
        return ArtifactEntry(data)
    return ArtifactEntry({"raw": value, "unit": NOT_RECORDED, "pybamm_names": []},
                         problem="NON_NUMERIC")


def _check_version(raw: dict[str, Any]) -> int:
    version = raw.get("schema_version", SCHEMA_V1)
    if isinstance(version, bool) or not isinstance(version, int):
        raise InputError(
            f"Unsupported export schema version: {version!r}.",
            why="schema_version must be an integer.",
            action="Use 1 or 2.",
        )
    if version not in SUPPORTED_SCHEMA_VERSIONS:
        raise InputError(
            f"Unsupported export schema version: {version!r}.",
            why=f"This build supports schema versions {SUPPORTED_SCHEMA_VERSIONS}.",
            action="Export with a supported ParaLLM version or pass a v1/v2 artifact.",
        )
    return int(version)


def read_artifact(path: Path) -> ArtifactData:
    """Read a v1 flat dict, a v1/v2 ParaLLM artifact, or a registry list."""
    raw = _load_json_strict(path)
    if isinstance(raw, list):
        entries: dict[str, ArtifactEntry] = {}
        for record in raw:
            if not isinstance(record, dict):
                continue
            canonical = record.get("canonical_id")
            if not canonical:
                continue
            data = {
                "value": record.get("value"),
                "unit": record.get("value_unit", NOT_RECORDED),
                "pybamm_names": list(record.get("pybamm_names") or []),
                "origin": record.get("status", NOT_RECORDED),
                "validation": {
                    "state": normalise_validation_state(record.get("validation_state")),
                    "results": NOT_PERFORMED,
                    "basis": "registry.validation_state",
                },
                "conditions": record.get("conditions", NOT_RECORDED),
                "_registry_record": record,
            }
            entry = ArtifactEntry(data)
            _check_numeric(entry.value, str(canonical))
            if not _is_number(entry.value):
                entry.problem = "NON_NUMERIC"
            key = str(canonical)
            if key in entries:
                raise InputError(
                    f"Duplicate canonical parameter id {key!r} in registry list.",
                    action="Provide each canonical id exactly once.",
                )
            entries[key] = entry
        return ArtifactData(SCHEMA_V1, entries, "registry", raw)

    if not isinstance(raw, dict):
        raise InputError(
            "Export input must be an object or a list.",
            why=f"Found {type(raw).__name__} in {path}.",
            action="Pass a registry list, a v1 value mapping, or a ParaLLM export artifact.",
        )

    version = _check_version(raw)
    artifact_block = raw.get("artifact") if isinstance(raw.get("artifact"), dict) else {}
    embedded = artifact_block.get("attestation")
    claim = embedded if isinstance(embedded, dict) else None
    migrated = artifact_block.get("migrated_from")
    if migrated is None and version == SCHEMA_V1 and "parameters" in raw:
        migrated = SCHEMA_V1
    if "parameters" in raw and isinstance(raw["parameters"], dict):
        params = raw["parameters"]
    else:
        params = raw
    entries = {str(name): _normalise_entry(value) for name, value in params.items()}
    source_kind = "parallm_export" if ("parameters" in raw and version == SCHEMA_V2) else "direct_json"
    return ArtifactData(version, entries, source_kind, raw, claim, migrated)


def _sentinel(value: Any, kind: str = NOT_RECORDED) -> Any:
    return kind if value is None else value


def calibration_state(record: dict[str, Any] | None, fit: dict[str, Any] | None = None) -> str:
    """Shared calibration vocabulary (kept in sync with the CLI commands)."""
    if fit is not None:
        return "SYNTHETIC FIT RECORDED"
    if record and record.get("status") == "CALIBRATED":
        return "LITERATURE FIT REPORTED"
    return "NOT CALIBRATED"


def build_metadata(
    name: str,
    entry: ArtifactEntry,
    *,
    registry_by_id: dict[str, dict[str, Any]],
    dossier_by_id: dict[str, dict[str, Any]],
    trace_by_id: dict[str, str],
    gate_records: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Assemble available scientific metadata without inventing any field."""
    record = dict(entry.data.get("_registry_record") or registry_by_id.get(name) or {})
    dossier = dict(dossier_by_id.get(name) or {})
    evidence = record.get("evidence") or {}
    source = evidence.get("source") or {}
    d_evidence = dossier.get("evidence") or {}
    approval_record = gate_records.get(name) or {}

    # An assembled dossier describes the SELECTED candidate. The registry's
    # operative record may be a different value (a conflict); it must never
    # supply values or provenance for an approved export.
    selected = dossier.get("selected") or {}
    literature = dossier.get("literature_value") or {}
    unit = entry.unit
    if unit == NOT_RECORDED and selected.get("unit") is not None:
        unit = selected["unit"]
    if unit == NOT_RECORDED and record.get("value_unit") is not None:
        unit = record["value_unit"]
    if dossier:
        canonical_value = selected.get("canonical_value", NOT_RECORDED)
        canonical_unit = selected.get("canonical_unit", NOT_RECORDED)
        original_value = literature.get("as_printed", selected.get("value", NOT_RECORDED))
        original_unit = literature.get("as_printed_unit", selected.get("unit", NOT_RECORDED))
        origin_status = literature.get("status", record.get("status", NOT_RECORDED))
    else:
        canonical_value = record.get("normalized_value", NOT_RECORDED)
        canonical_unit = record.get("normalized_value_unit", NOT_RECORDED)
        if record:
            original_value = record.get("value", NOT_RECORDED)
            original_unit = record.get("value_unit", NOT_RECORDED)
            origin_status = record.get("status", NOT_RECORDED)
        else:
            # Direct input: its own value/unit are the only available original.
            original_value = entry.value
            original_unit = entry.unit
            origin_status = NOT_RECORDED

    verification_state = d_evidence.get("quote_verified")
    if verification_state is True:
        quote_verification = "verified"
    elif verification_state is False:
        quote_verification = "failed"
    elif d_evidence.get("quote_present"):
        quote_verification = NOT_PERFORMED
    else:
        quote_verification = NOT_APPLICABLE

    trace_level = trace_by_id.get(name)
    if not trace_level and dossier:
        from ..assembly.dossier import check_traceability

        trace_level = check_traceability(dossier)[0]

    validation_state = normalise_validation_state(record.get("validation_state"))

    if approval_record:
        approval_info = {
            "status": APPROVED if approval_record.get("approved") else GATE_REJECTED,
            "decision": _sentinel(approval_record.get("decision")),
            "approver": _sentinel(approval_record.get("approver")),
            "timestamp": _sentinel(approval_record.get("timestamp")),
            "rubric_version": _sentinel(approval_record.get("rubric_version")),
            "note": _sentinel(approval_record.get("note"), ""),
        }
    else:
        approval_info = {
            "status": NOT_APPROVED,
            "decision": NOT_RECORDED,
            "approver": NOT_RECORDED,
            "timestamp": NOT_RECORDED,
            "rubric_version": NOT_RECORDED,
            "note": "",
        }

    conditions = record.get("conditions") or dossier.get("conditions") or NOT_RECORDED
    return {
        "origin": _sentinel(origin_status, NOT_RECORDED),
        "original": {"value": _sentinel(original_value, NOT_RECORDED),
                     "unit": _sentinel(original_unit, NOT_RECORDED)},
        "canonical": {"value": _sentinel(canonical_value), "unit": _sentinel(canonical_unit)},
        "unit": _sentinel(unit),
        "source": {
            "document_id": _sentinel(source.get("document_id") or d_evidence.get("document")
                                      or d_evidence.get("source_id")),
            "doi_or_url": _sentinel(source.get("doi_or_url")),
            "locator": _sentinel(source.get("locator") or d_evidence.get("locator")),
            "page": _sentinel(source.get("page") or d_evidence.get("page"), NOT_APPLICABLE),
            "quote": _sentinel(source.get("quote") or d_evidence.get("quote"), NOT_APPLICABLE),
            "char_start": _sentinel(source.get("char_start"), NOT_APPLICABLE),
            "char_end": _sentinel(source.get("char_end"), NOT_APPLICABLE),
        },
        "evidence": {
            "traceability": _sentinel(trace_level, NOT_PERFORMED),
            "quote_present": bool(d_evidence.get("quote_present") or source.get("quote")),
            "quote_verification": quote_verification,
            "review_required": dossier.get("review_required", NOT_RECORDED),
        },
        "validation": {
            "state": validation_state,
            "results": NOT_PERFORMED,
            "basis": "registry.validation_state" if "validation_state" in record else NOT_RECORDED,
        },
        "approval": approval_info,
        "calibration": {
            "status": calibration_state(record or None),
            "basis": "origin metadata; no recorded fit report" if record else NOT_RECORDED,
        },
        "conditions": conditions,
        "notes": list(record.get("notes") or []),
    }


def _unit_of_exported_value(item: dict[str, Any]) -> Any:
    """Return the unit of the exported value, not the unit of its source."""
    canonical_unit = item.get("canonical_unit")
    if isinstance(canonical_unit, str) and canonical_unit and canonical_unit != NOT_RECORDED:
        return canonical_unit
    canonical = item["metadata"].get("canonical") or {}
    recorded = canonical.get("unit") if isinstance(canonical, dict) else None
    if isinstance(recorded, str) and recorded and recorded != NOT_RECORDED:
        return recorded
    return item["unit"]


def write_artifact_payload(
    *,
    version: int,
    source_label: str,
    source_path: str,
    source_kind: str,
    source_sha256: str,
    attestation: Attestation,
    status: str,
    entries: dict[str, dict[str, Any]],
    skipped: list[dict[str, Any]],
    warnings: list[str],
    limitations: list[str],
    migrated_from: int | None,
    rubric_version: str | None,
    validation_policy: str,
    tool_version: str,
    generated: str,
    python_version: str,
) -> str:
    """Render a v1 (legacy) or v2 (metadata-rich) export artifact."""
    n_requested = len(entries) + len(skipped)
    n_exported = len(entries)
    approved_only = bool(
        entries
        and attestation.level in (ATTESTED, ATTESTED_EMPTY)
        and all(item["metadata"]["approval"]["status"] == APPROVED for item in entries.values())
    )
    if version == SCHEMA_V1:
        payload = {
            "schema_version": SCHEMA_V1,
            "source": source_label,
            "approved_only": approved_only,
            "parameter_set": None,
            "complete": bool(entries) and not limitations,
            "n_requested": n_requested,
            "parameters": {
                name: {
                    "value": item["value"],
                    "unit": _unit_of_exported_value(item),
                    "pybamm_names": item["pybamm_names"],
                }
                for name, item in entries.items()
            },
            "limitations": list(limitations),
        }
        return json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n"

    payload = {
        "schema_version": SCHEMA_V2,
        "artifact": {
            "kind": "parallm.parameter_export",
            "generated": generated,
            "generator": {"name": "parallm-pybamm", "version": tool_version, "python": python_version},
            "migrated_from": migrated_from,
            "source": {"path": source_path, "kind": source_kind, "content_sha256": source_sha256},
            "attestation": attestation.to_dict(),
            "reported_claims": attestation.reported_claims,
            "policy": {
                "approval_source": "gate",
                "validation_policy": validation_policy,
                "missing_metadata": "preserve_sentinel",
            },
            "rubric_version": rubric_version,
        },
        "export": {
            "status": status,
            "n_requested": n_requested,
            "n_exported": n_exported,
            "n_skipped": len(skipped),
            "n_rejected_validation": sum(
                1 for item in skipped if item.get("reason") == "VALIDATION_REJECTED"
            ),
            "skipped": skipped,
            "warnings": warnings,
            "limitations": limitations,
        },
        "approved_only": approved_only,
        "approval_basis": (
            attestation.basis if approved_only else
            ("not_applicable" if not entries else "unverified")
        ),
        "parameter_set": None,
        "parameters": {
            name: {
                "value": item["value"],
                "unit": _unit_of_exported_value(item),
                "pybamm_names": item["pybamm_names"],
                **{
                    key: value for key, value in item["metadata"].items()
                    if key not in ("unit",)
                },
            }
            for name, item in entries.items()
        },
    }
    payload["artifact"]["attestation"]["derived_content_sha256"] = derived_content_digest(payload)
    return json.dumps(payload, indent=2, sort_keys=True, default=str, allow_nan=False) + "\n"
