"""Closed-loop refinement command (V2.6).

Runs a bounded, auditable diagnose -> evidence -> (approved) recalibration loop.
No registry values are written. Recalibration execution requires explicit
approval; synthetic demo approvals are labelled SYNTHETIC and off by default.
"""

from __future__ import annotations

import json
from pathlib import Path

import typer

from ..context import State
from ..errors import InputError
from ..inputs import load_json, sha256, tool_version
from ..render import kv, notice, section, table
def _state(ctx: typer.Context) -> State:
    state = ctx.obj
    if not isinstance(state, State):
        raise InputError("CLI state was not initialised.", action="Report this as a CLI bug.")
    return state



def _load_dossiers(path: Path) -> list[dict]:
    if path.is_dir():
        path = path / "report.json"
    payload = load_json(path, description="assembly report")
    if isinstance(payload, dict) and isinstance(payload.get("parameters"), list):
        return list(payload["parameters"])
    if isinstance(payload, list):
        return list(payload)
    raise InputError(
        "Assembly report must contain a 'parameters' list.",
        why=f"Found {type(payload).__name__} in {path}",
        action="Pass an assembly report.json or its output directory.",
    )


def loop_command(
    ctx: typer.Context,
    assembly: Path = typer.Option(..., "--assembly", help="Assembly report.json or output directory."),
    registry: Path = typer.Option(Path("data/registry/registry.json"), "--registry", help="Registry JSON (read-only)."),
    documents: Path = typer.Option(Path("data/literature_store"), "--documents", help="Local literature document store."),
    out: Path = typer.Option(..., "--out", help="Output directory for loop report and log."),
    parameter: list[str] = typer.Option([], "--parameter", help="Canonical parameter id to include (repeatable). Default: actionable dossiers."),
    max_iterations: int = typer.Option(5, "--max-iterations", min=1, help="Maximum iterations."),
    k: int = typer.Option(6, "--k", min=1, help="Retrieval top-k per evidence request."),
    execute_synthetic_recalibration: bool = typer.Option(
        False,
        "--execute-synthetic-recalibration",
        help="Execute SYNTHETIC recalibration requests when approved. Requires --synthetic-approve or an approvals file (not implemented).",
    ),
    synthetic_approve: bool = typer.Option(
        False,
        "--synthetic-approve",
        help="Label approvals as SYNTHETIC DEMO ONLY (not real scientific approval). Off by default.",
    ),
) -> int:
    """Run a bounded closed-loop refinement pass (auditable, no registry writes)."""
    state: State = _state(ctx)
    out_dir = out.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    dossiers = _load_dossiers(assembly.expanduser().resolve())
    reg_path = registry.expanduser().resolve()
    records = load_json(reg_path, description="registry")
    if not isinstance(records, list):
        raise InputError("Registry must be a JSON list.", why=str(reg_path))

    docs_path = documents.expanduser().resolve()
    if not docs_path.exists():
        raise InputError(
            "Document store not found.",
            why=f"Expected: {docs_path}",
            action="Pass --documents pointing to data/literature_store.",
        )

    if execute_synthetic_recalibration and not synthetic_approve:
        raise InputError(
            "Synthetic recalibration execution requires explicit synthetic approval labelling.",
            why="--execute-synthetic-recalibration was set without --synthetic-approve.",
            action="Re-run with --synthetic-approve (SYNTHETIC DEMO ONLY) or omit execution.",
        )

    from ...closed_loop import run_closed_loop
    from ...literature.ingest import DocumentStore
    from ...registry.store import RegistryStore

    store = DocumentStore(docs_path)
    reg_store = RegistryStore(reg_path.parent)
    # Ensure we loaded same records by path; RegistryStore reads registry.json in root.
    if reg_store.registry_path.resolve() != reg_path:
        # Fall back to a temp-less read-only store rooted at file's dir only when names match.
        reg_store = RegistryStore(reg_path.parent)
    log_path = out_dir / "iteration_log.jsonl"
    result = run_closed_loop(
        dossiers=dossiers,
        registry_records=records,
        registry_store=reg_store,
        document_store=store,
        parameters=list(parameter) or None,
        max_iterations=max_iterations,
        k=k,
        log_path=log_path,
        allow_synthetic_recalibration=bool(execute_synthetic_recalibration or synthetic_approve),
        execute_recalibration_requests=bool(execute_synthetic_recalibration),
        synthetic_approvals=bool(synthetic_approve),
        synthetic_fit_maxiter=40,
    )

    report_path = out_dir / "loop_report.json"
    report_path.write_text(json.dumps(result, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    manifest = {
        "command": "parallm loop",
        "tool": {"parallm_pybamm": tool_version()},
        "inputs": {
            "assembly": str(assembly),
            "registry": str(reg_path),
            "registry_sha256": sha256(reg_path),
            "documents": str(docs_path),
            "parameters": list(parameter),
            "max_iterations": max_iterations,
            "k": k,
            "execute_synthetic_recalibration": execute_synthetic_recalibration,
            "synthetic_approve": synthetic_approve,
        },
        "outputs": ["loop_report.json", "iteration_log.jsonl", "manifest.json"],
        "summary": result["summary"],
        "note": (
            "SYNTHETIC DEMO ONLY where synthetic approvals/recalibration were used. "
            "No registry values were written. Real scientific approval requires a "
            "named human approver and recorded timestamp."
        ),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    if not state.quiet and not state.json_mode:
        section(state.console, "CLOSED LOOP (V2.6)")
        s = result["summary"]
        kv(state.console, (
            ("Iterations", s["n_iterations"]),
            ("Parameters", ", ".join(s["parameters"]) or "(none)"),
            ("Evidence candidates", s["n_evidence_candidates"]),
            ("Recalibrations executed", s["n_recalibrations_executed"]),
            ("Stop reason", s["stop_reason"]),
            ("Log", str(log_path)),
        ))
        table(state.console, ("PARAM", "DECISION", "BEST REVIEW", "RECAL"), [
            (
                it["parameter"],
                it["decision"],
                str(it["evidence_result"].get("best_review_state")),
                (it.get("recalibration") or {}).get("request", {}).get("status", "-"),
            )
            for it in result["iterations"]
        ])
        if synthetic_approve:
            notice(state.console, "SYNTHETIC approvals were used for demo only; not real scientific approval.", "warn")
        notice(state.console, "No registry values were written.", "warn")

    state.emit({"summary": result["summary"], "output": str(out_dir)}, status="completed")
    return 0
