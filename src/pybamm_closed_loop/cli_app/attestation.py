"""Artifact attestation: trust-level establishment from verifiable evidence.

Structurally extracted from ``cli_app/artifact.py`` (no logic changes).  This
module owns the ``Attestation`` decision record, the normalised input data
model (``ArtifactData``/``ArtifactEntry``) and the verification chain that
establishes an artifact's trust level from a manifest, gate and registry
hash plus a re-verification of the approved gate bindings.  It depends only
on assembly/registry primitives and the ``errors``/``inputs`` helpers, never
on ``artifact.py`` itself; ``artifact.py`` re-exports these symbols so all
existing imports keep working unchanged.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..assembly.gate import ApprovalGate, verify_gate_bindings
from ..registry.model import sha256_text
from .errors import ExportError, InputError
from .inputs import load_json, sha256

SCHEMA_V2 = 2

NOT_RECORDED = "NOT_RECORDED"

ATTESTED = "ATTESTED"
ATTESTED_EMPTY = "ATTESTED_EMPTY"
UNVERIFIED = "UNVERIFIED"
UNKNOWN_ATTESTATION = "UNKNOWN"


@dataclass
class Attestation:
    """Artifact-level trust decision and the evidence supporting it."""

    level: str
    basis: str
    gate: dict[str, Any] = field(default_factory=dict)
    registry: dict[str, Any] = field(default_factory=dict)
    failures: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    manifest_path: str | None = None
    artifact_sha256: str | None = None
    downgraded_from: str | None = None
    reported_claims: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "basis": self.basis,
            "gate": self.gate,
            "registry": self.registry,
            "failures": list(self.failures),
            "notes": list(self.notes),
            "manifest_path": self.manifest_path,
            "artifact_sha256": self.artifact_sha256,
            "downgraded_from": self.downgraded_from,
            "reported_claims": self.reported_claims,
        }

    def require_verified(self) -> None:
        """Fail closed when attestation data is contradictory or corrupted."""
        if self.level == UNKNOWN_ATTESTATION:
            raise ExportError(
                "Export attestation failed; nothing was written.",
                why="; ".join(self.failures) or "contradictory attestation data",
                action=(
                    "Re-run `parallm assemble` to regenerate a consistent manifest and export, "
                    "or pass a direct JSON file to export it as UNVERIFIED."
                ),
            )


@dataclass
class ArtifactEntry:
    """One normalised parameter entry from any supported input shape."""

    data: dict[str, Any]
    problem: str | None = None

    @property
    def value(self) -> Any:
        return self.data.get("value")

    @property
    def unit(self) -> Any:
        return self.data.get("unit", NOT_RECORDED)


@dataclass
class ArtifactData:
    """Normalised input with its declared schema version and source kind."""

    schema_version: int
    entries: dict[str, ArtifactEntry]
    source_kind: str
    raw: Any
    attestation_claim: dict[str, Any] | None = None
    migrated_from: int | None = None


def _resolve_path(value: str | Path | None, base: Path) -> Path | None:
    """Resolve a recorded path; refuse relative traversal segments.

    Absolute paths recorded by `parallm assemble` are preserved. Symlinks are
    followed by ``Path.resolve()``; hashes verify content, not file identity.
    """
    if not value:
        return None
    path = Path(value).expanduser()
    if not path.is_absolute() and ".." in path.parts:
        return None
    if path.is_absolute():
        return path.resolve()
    return (base / path).resolve()


def _parse_gate_file(path: Path):
    """Parse a gate file, mapping domain errors to a stable CLI error code."""
    from ..assembly import ApprovalGate, GateValidationError

    try:
        return ApprovalGate.from_dict(load_json(path, description="approval gate"))
    except GateValidationError as exc:
        raise InputError(
            "Approval gate is invalid.",
            why=str(exc),
            action="Provide exactly one well-formed approval record per parameter.",
        ) from exc


def _gate_approval(
    manifest_gate: dict[str, Any], base: Path
) -> tuple[ApprovalGate, Path | None, str | None]:
    """Load and hash-check the gate, returning the parsed gate for verification.

    The returned gate is *not* trust by itself; every record must still be
    checked against the assembled decision with ``verify_gate_bindings``.
    """
    path = _resolve_path(manifest_gate.get("path"), base)
    if path is None or not path.is_file():
        raise ExportError(
            "Assembly gate file is missing; attestation cannot be verified.",
            why=f"Expected: {path}",
            action="Restore the gate file recorded in the manifest or re-run `parallm assemble`.",
        )
    recorded_hash = manifest_gate.get("sha256")
    actual_hash = sha256(path)
    if recorded_hash and recorded_hash != actual_hash:
        raise ExportError(
            "Assembly gate file was modified after assembly.",
            why=f"manifest={recorded_hash}, actual={actual_hash} ({path})",
            action="Re-run `parallm assemble` with the current gate; nothing was written.",
        )
    gate = _parse_gate_file(path)
    if not isinstance(gate, ApprovalGate):  # defensive: parser contract
        raise ExportError("Assembly gate file could not be parsed.", action="Provide a valid gate.")
    return gate, path, actual_hash


def _dossiers_from_assembly(src: Path) -> dict[str, dict[str, Any]]:
    """Read the assembly report's dossiers keyed by parameter, if available."""
    report_file = src / "report.json"
    if not report_file.is_file():
        return {}
    try:
        report = load_json(report_file, description="assembly report")
    except (InputError, OSError, ValueError):
        return {}
    if not isinstance(report, dict) or not isinstance(report.get("parameters"), list):
        return {}
    return {
        str(d["parameter"]): d for d in report["parameters"]
        if isinstance(d, dict) and d.get("parameter")
    }


def _verify_exported_bindings(
    *,
    gate: ApprovalGate,
    dossiers: dict[str, dict[str, Any]],
    exported: dict[str, Any],
    rubric_version: str | None,
) -> tuple[set[str], list[str]]:
    """Re-verify bindings and exported values; return (approved, block reasons).

    Dossiers are the authoritative decision records produced by assembly; a
    registry record on its own is never a decision.  Pass only the dossiers
    that have gate records: ungated parameters are simply not exported.  The
    caller separately checks that the assembly report exists and is readable.
    """
    result = verify_gate_bindings(
        gate, dossiers, exported_values=exported,
        expected_rubric_version=rubric_version,
    )
    return result.approved, [f"{name}: {reason}" for name, reason in result.reasons.items()]


def _verify_manifest(
    manifest: dict[str, Any],
    src: Path,
    export_file: Path,
    data: ArtifactData,
    explicit_registry: Path | None,
) -> Attestation:
    failures: list[str] = []
    notes: list[str] = []
    gate_info: dict[str, Any] = {}
    registry_info: dict[str, Any] = {}

    recorded_artifact_hash = (manifest.get("outputs_sha256") or {}).get("pybamm_export.json")
    artifact_hash = sha256(export_file)
    if recorded_artifact_hash and recorded_artifact_hash != artifact_hash:
        failures.append("export artifact SHA-256 does not match the assembly manifest")
    elif not recorded_artifact_hash:
        notes.append("manifest has no export artifact hash (pre-v2); attestation downgraded")

    base = src if src.is_dir() else src.parent
    approved: set[str] = set()
    manifest_gate = manifest.get("gate") or {}
    gate_path: Path | None = None
    gate_hash: str | None = None
    if manifest_gate.get("path"):
        try:
            gate, gate_path, gate_hash = _gate_approval(manifest_gate, base)
        except ExportError as exc:
            failures.append(str(exc.what))
            failures.extend(str(exc.why or ""))
        else:
            dossiers = _dossiers_from_assembly(src)
            rubric_version = manifest.get("rubric_version")
            try:
                raw_export = json.loads(export_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                raw_export = {}
            exported = raw_export if isinstance(raw_export, dict) else {}
            if not dossiers:
                failures.append(
                    "assembly report is missing or unreadable; decisions cannot be verified"
                )
            # Only parameters with a gate record can be approved; dossiers
            # without one are simply not exported and are not failures.
            gated = {
                name: d for name, d in dossiers.items()
                if name in {r.parameter for r in gate.records}
            }
            approved, reasons = _verify_exported_bindings(
                gate=gate, dossiers=gated,
                exported=exported, rubric_version=rubric_version,
            )
            if manifest_gate.get("n_approved") != len(gate.approved_parameters()):
                failures.append("manifest n_approved disagrees with the gate record")
            if reasons:
                failures.extend(f"binding verification failed: {reason}" for reason in reasons)
            missing = [name for name in data.entries if name not in approved]
            if missing:
                failures.append(f"export contains parameters without verified gate approval: {missing}")
            gate_info = {
                "path": str(gate_path) if gate_path else None,
                "sha256": gate_hash,
                "n_approved": len(gate.approved_parameters()),
                "n_verified": len(approved),
                "n_approved_in_manifest": manifest_gate.get("n_approved"),
            }
    elif data.entries:
        notes.append("manifest records no gate; attestation downgraded to UNVERIFIED")

    manifest_resolution = manifest.get("resolutions") or {}
    resolution_path = _resolve_path(manifest_resolution.get("path"), base)
    if resolution_path is not None:
        if not resolution_path.is_file():
            failures.append("human resolution file recorded in the manifest is missing")
        elif manifest_resolution.get("sha256") and (
            sha256(resolution_path) != manifest_resolution["sha256"]
        ):
            failures.append("human resolution file was modified after assembly")

    manifest_registry = manifest.get("registry") or {}
    registry_path = _resolve_path(manifest_registry.get("path"), base)
    if registry_path is None or not registry_path.is_file():
        notes.append("registry recorded in the manifest is missing; attestation downgraded")
    else:
        actual = sha256(registry_path)
        recorded = manifest_registry.get("sha256")
        if recorded and recorded != actual:
            failures.append("registry SHA-256 does not match the assembly manifest")
        if explicit_registry is not None and explicit_registry.resolve() != registry_path:
            failures.append("--registry disagrees with the registry recorded in the manifest")
        registry_info = {"path": str(registry_path), "sha256": actual}

    def _with(**kwargs):
        kwargs.setdefault("manifest_path", str(src / "manifest.json"))
        kwargs.setdefault("artifact_sha256", artifact_hash)
        return Attestation(**kwargs)

    if failures:
        return _with(level=UNKNOWN_ATTESTATION, basis="manifest+gate+registry",
                     gate=gate_info, registry=registry_info, failures=failures, notes=notes)
    if notes:
        return _with(level=UNVERIFIED, basis="manifest+gate+registry",
                     gate=gate_info, registry=registry_info, notes=notes,
                     downgraded_from=ATTESTED)
    level = ATTESTED_EMPTY if not data.entries else ATTESTED
    return _with(level=level, basis="manifest+gate+registry",
                 gate=gate_info, registry=registry_info)


def derived_content_digest(payload: dict[str, Any]) -> str:
    """Stable digest of the derived v2 artifact, excluding the digest itself.

    Volatile presentation fields and verification notes are excluded so a
    round-trip is stable; scientific values, metadata, export status and the
    verification evidence are included. This is an integrity check, not a
    cryptographic signature or proof of origin.
    """
    block = payload.get("artifact") if isinstance(payload.get("artifact"), dict) else {}
    attestation = block.get("attestation") if isinstance(block.get("attestation"), dict) else {}
    stable_attestation = {
        key: value for key, value in attestation.items()
        if key not in ("derived_content_sha256", "notes")
    }
    projection = {
        "schema_version": payload.get("schema_version"),
        "parameters": payload.get("parameters"),
        "export": payload.get("export"),
        "approved_only": payload.get("approved_only"),
        "approval_basis": payload.get("approval_basis"),
        "policy": block.get("policy"),
        "attestation": stable_attestation,
    }
    return sha256_text(json.dumps(projection, sort_keys=True, default=str))


def _reverify_claim(
    claim: dict[str, Any], export_file: Path, raw_payload: dict[str, Any]
) -> Attestation:
    """Re-verify a v2 attestation against its original chain and content."""
    claimed_level = str(claim.get("level", UNVERIFIED))
    gate = dict(claim.get("gate") or {})
    registry = dict(claim.get("registry") or {})
    downgraded = Attestation(
        UNVERIFIED, "unverifiable-reexport", gate, registry,
        downgraded_from=claimed_level,
        reported_claims={"attestation": claim},
    )

    recorded_digest = claim.get("derived_content_sha256")
    if not isinstance(recorded_digest, str) or not recorded_digest:
        downgraded.notes.append("v2 artifact has no derived content digest")
        return downgraded
    if recorded_digest != derived_content_digest(raw_payload):
        downgraded.notes.append("v2 artifact content does not match its recorded digest")
        return downgraded

    manifest_path = _resolve_path(claim.get("manifest_path"), export_file.parent)
    if manifest_path is None or not manifest_path.is_file():
        downgraded.notes.append("manifest for the claimed attestation is not available locally")
        return downgraded
    try:
        manifest = load_json(manifest_path, description="attested manifest")
        original_artifact = manifest_path.parent / "pybamm_export.json"
        current_values = raw_payload.get("parameters") or {}
        entries = {
            str(name): ArtifactEntry(value if isinstance(value, dict) else {"value": value})
            for name, value in current_values.items()
        } if isinstance(current_values, dict) else {}
        verified = _verify_manifest(
            manifest, manifest_path.parent, original_artifact,
            ArtifactData(SCHEMA_V2, entries, "parallm_export", raw_payload), None,
        )
    except (ExportError, InputError, OSError, ValueError) as exc:
        downgraded.notes.append(f"original chain could not be verified: {type(exc).__name__}: {exc}")
        return downgraded
    if verified.level not in (ATTESTED, ATTESTED_EMPTY) or verified.failures:
        downgraded.notes.append(
            "original chain verification failed: " + "; ".join(verified.failures or [verified.level])
        )
        return downgraded

    # The derived artifact must still describe the same approved values.
    try:
        original_values = json.loads(original_artifact.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        downgraded.notes.append("original assembly artifact is unreadable")
        return downgraded
    current = raw_payload.get("parameters") or {}
    if not isinstance(original_values, dict) or not isinstance(current, dict):
        downgraded.notes.append("artifact value mappings are not objects")
        return downgraded

    def _numeric(value: Any) -> bool:
        if isinstance(value, dict):
            value = value.get("value")
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    for name, value in original_values.items():
        if name not in current or not _numeric(current[name]) or not _numeric(value):
            downgraded.notes.append(f"derived artifact no longer matches original parameter {name!r}")
            return downgraded
        derived_value = current[name]["value"] if isinstance(current[name], dict) else current[name]
        if float(derived_value) != float(value):
            downgraded.notes.append(f"derived artifact value changed for parameter {name!r}")
            return downgraded
    if set(current) != set(original_values):
        downgraded.notes.append("derived artifact parameters differ from the original artifact")
        return downgraded

    # Only preserve an attested claim; never upgrade an unverified one.
    if claimed_level not in (ATTESTED, ATTESTED_EMPTY):
        downgraded.notes.append("embedded claim was not attested; no trust upgrade performed")
        return downgraded

    verified.notes = ["attestation re-verified on re-export"]
    return verified


def establish_attestation(
    *,
    src: Path,
    export_file: Path,
    data: ArtifactData,
    claim: dict[str, Any] | None,
    explicit_registry: Path | None,
) -> Attestation:
    """Establish the artifact trust level from verifiable evidence only."""
    if claim is not None:
        result = _reverify_claim(
            claim, export_file, data.raw if isinstance(data.raw, dict) else {}
        )
        if isinstance(data.raw, dict):
            for key in ("approved_only", "attestation", "approval", "trust"):
                if key in data.raw:
                    result.reported_claims[key] = data.raw[key]
        return result

    if src.is_dir():
        manifest_file = src / "manifest.json"
        if manifest_file.is_file():
            manifest = load_json(manifest_file, description="assembly manifest")
            if not isinstance(manifest, dict):
                return Attestation(UNKNOWN_ATTESTATION, "manifest", failures=["manifest is not an object"])
            return _verify_manifest(manifest, src, export_file, data, explicit_registry)
        return Attestation(UNVERIFIED, "none", notes=["no manifest in the source directory"])

    if isinstance(data.raw, list):
        # A raw registry carries values but no assembled decisions, rubric
        # version or binding inputs.  There is nothing deterministically
        # verifiable against a gate, so a direct registry export is refused
        # rather than attested on the strength of a gate file alone.
        raise ExportError(
            "A raw registry cannot be exported: it has no assembled decisions to verify.",
            why=(
                f"Source {src} is a registry list. A gate only records a human's "
                "claim; without assembly dossiers the decision, rubric version "
                "and binding hash cannot be recomputed and checked."
            ),
            action=(
                "Run `parallm assemble --target ... --registry ... --gate ...` and "
                "pass the assembly folder with `--from`. Its manifest binds each "
                "approval to a specific decision and value, which export re-verifies."
            ),
        )

    claims: dict[str, Any] = {}
    if isinstance(data.raw, dict):
        for key in ("approved_only", "attestation", "approval", "trust"):
            if key in data.raw:
                claims[key] = data.raw[key]
    return Attestation(UNVERIFIED, "none", notes=["direct JSON input; approval cannot be established"],
                       reported_claims=claims)
