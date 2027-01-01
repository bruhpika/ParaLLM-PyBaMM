"""Workflow-mode catalog: ask the researcher what they need.

Pure data and selection logic only. A mode is a documented entry point into
the project's research workflows with the exact commands to run and the
scientific caveats that must travel with it. The catalog never executes
anything and never changes scientific state; it is guidance with provenance.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

VALID_ENVS = ("core", "ecosystem")


@dataclass(frozen=True)
class WorkflowMode:
    """One user-facing workflow entry point.

    ``need`` is phrased from the researcher's point of view ("I need to ..."),
    ``steps`` are the exact shell commands (repo-root relative, pinned to the
    committed configs/artifacts), ``notes`` carry the binding scientific
    caveats, and ``env`` names which virtual environment is required
    (``core`` = ``.venv``, ``ecosystem`` = ``.venv-ecosystem312``).
    """

    id: str
    title: str
    need: str
    steps: tuple[str, ...]
    notes: tuple[str, ...]
    env: str = "core"

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "title": self.title,
            "need": self.need,
            "env": self.env,
            "steps": list(self.steps),
            "notes": list(self.notes),
        }


MODES: tuple[WorkflowMode, ...] = (
    WorkflowMode(
        id="setup",
        title="Set up and check the workspace",
        need="I need to create a workspace and verify my environment.",
        steps=(
            "parallm init --workspace ./battery-research",
            "parallm doctor --deep",
            "parallm status",
        ),
        notes=(
            "init never installs or modifies packages; without a TTY it uses safe defaults.",
            "doctor checks the pinned PyBaMM version (26.8.0.0) and configured paths.",
        ),
    ),
    WorkflowMode(
        id="screen",
        title="Run the +/-5% OAT parameter sensitivity screen",
        need="I need to know which Chen2020 parameters move the DFN voltage.",
        steps=(
            ".venv/bin/python benchmarks/sensitivity/oat_screen.py"
            " --config configs/p2/sensitivity_oat.yaml --out results/sensitivity",
        ),
        notes=(
            "Screening only: no parameter estimation and no persistent parameter change.",
            "Zero-sensitivity parameters are 'not exercised by this model configuration',"
            " not physically insensitive.",
            "Artifacts: results/sensitivity/sensitivity_oat/ (runtime ~145 s).",
        ),
    ),
    WorkflowMode(
        id="staged-fit",
        title="M3 staged synthetic parametrization",
        need="I need the staged thermo/transport synthetic recovery fit (M3).",
        steps=(
            ".venv-ecosystem312/bin/python benchmarks/sensitivity/staged_fit.py"
            " --config configs/p2/staged_fit.yaml --out results/sensitivity",
        ),
        notes=(
            "SYNTHETIC only (model-generated data with declared truth/noise/seed);"
            " needs the ecosystem environment because Stage B uses PyBOP.",
            "Not experimental validation and not an identifiability proof (rules 7-8).",
        ),
        env="ecosystem",
    ),
    WorkflowMode(
        id="staged-fit-extension",
        title="Staged synthetic recovery of all 14 CALIBRATE parameters",
        need="I need the staged fit covering every assembly-CALIBRATE parameter.",
        steps=(
            ".venv/bin/python benchmarks/sensitivity/staged_fit_extension.py"
            " --config configs/p2/staged_fit_extension.yaml --out results/sensitivity",
        ),
        notes=(
            "SYNTHETIC method check: 14/14 covered, 5/14 within 10% of the declared"
            " truth; coverage is not recovery (rule 7).",
            "No registry value or dossier decision is written (rule 10).",
            "Artifacts: results/sensitivity/staged_fit_extension/ (runtime ~6 min).",
        ),
    ),
    WorkflowMode(
        id="convergence",
        title="Check mesh/solver numerical convergence",
        need="I need to verify the DFN mesh and tolerances before trusting voltages.",
        steps=(
            ".venv/bin/python benchmarks/sensitivity/convergence_check.py"
            " --config configs/p2/convergence.yaml --out results/sensitivity",
        ),
        notes=(
            "The PyBaMM default DFN mesh is NOT converged on absolute voltage"
            " (up to ~10 mV max at 2C); mesh_60 is the first full pass.",
            "Numerical verification only: no fitting and no experimental claim.",
        ),
    ),
    WorkflowMode(
        id="tec-feasibility",
        title="TEC LG M50 forward-feasibility pilot",
        need="I need a simulation-only comparison against the TEC dataset.",
        steps=(
            ".venv/bin/python scripts/v03/run_tec_feasibility.py"
            " --config configs/v03/tec_feasibility.yaml --force",
        ),
        notes=(
            "Forward simulation only: zero fitting, zero parameter writes, no"
            " validation claim (feasibility only per decision D-2).",
            "Raw TEC CSVs are immutable and sha256-verified against the dataset registry.",
            "Artifacts: results/v03/tec_feasibility/ (runtime ~5 min).",
        ),
    ),
    WorkflowMode(
        id="assemble",
        title="Assemble dossiers with the gate",
        need="I need per-parameter dossiers and a fail-closed approval gate.",
        steps=(
            "parallm assemble --target configs/v2/target_lgm50.yaml"
            " --registry data/registry/registry.json"
            " --out results/sensitivity/assembly_lgm50"
            " --sensitivity-report results/sensitivity/sensitivity_oat/report.json"
            " --resolution results/sensitivity/assembly_lgm50/resolution.json"
            " --p2-results results/p2",
        ),
        notes=(
            "Every run rewrites gate.pending.json as a fail-closed template;"
            " an unedited pending gate exports nothing and there is no auto-approve.",
            "Add --fix-overrides <id> for directly measurable geometry/operating"
            " conditions (recorded as a fix_override rule; never writes a value).",
            "gate.review.md is read-only guidance; gate.pending.json (copied and"
            " human-edited) is the sole approval input (rule 10).",
        ),
    ),
    WorkflowMode(
        id="resolve",
        title="Record a human resolution of a REVIEW decision",
        need="I need to resolve a REVIEW dossier with my own scientific reason.",
        steps=(
            "parallm resolve --assembly results/sensitivity/assembly_lgm50"
            " --parameter <canonical-id> --decision USE|FIX"
            " --reason '<scientific reason>' --evidence '<locator or quote>'"
            " --reviewer <your-name> --out results/sensitivity/resolution_NEW.json",
        ),
        notes=(
            "Human-authored only: the reason and evidence are yours; nothing is inferred.",
            "Output files never overwrite; pass the new file to assemble --resolution.",
        ),
    ),
    WorkflowMode(
        id="export",
        title="Export human-approved values",
        need="I need a PyBaMM/JSON parameter set from approved decisions only.",
        steps=(
            "parallm export --format json|pybamm"
            " --from results/sensitivity/assembly_lgm50 --output <file>",
        ),
        notes=(
            "Export contains ONLY values with a recorded human approval"
            " (approved=true, approver, reason, timestamp in a gate file).",
            "Currently the LG M50 gate is unapproved, so export is blocked by design"
            " (n_exported=0). The assistant must never approve on your behalf.",
        ),
    ),
    WorkflowMode(
        id="simulate",
        title="Run a pinned PyBaMM baseline simulation",
        need="I need a reproducible baseline DFN run through the engine.",
        steps=(
            "parallm simulate --config <baseline YAML> --out <output dir>",
        ),
        notes=(
            "All PyBaMM interaction goes through pybamm_engine with the pinned version.",
        ),
    ),
    WorkflowMode(
        id="calibrate-synthetic",
        title="Single synthetic recovery fit via PyBOP",
        need="I need one declared synthetic fit for a small parameter set.",
        steps=(
            "parallm calibrate synthetic --config <fit YAML> --out <output dir>",
            "parallm calibrate report --results <output dir>",
        ),
        notes=(
            "SYNTHETIC only; needs the ecosystem environment (PyBOP).",
            "No real-data calibration command exists by design (rules 8-9).",
        ),
        env="ecosystem",
    ),
)

MODES_BY_ID: dict[str, WorkflowMode] = {mode.id: mode for mode in MODES}


def validate_catalog() -> None:
    """Fail fast on catalog mistakes (unique ids, non-empty fields, valid env)."""
    if len(MODES_BY_ID) != len(MODES):
        raise ValueError("workflow mode ids must be unique")
    for mode in MODES:
        if not mode.id or not mode.title or not mode.need:
            raise ValueError(f"mode {mode!r} has an empty id, title or need")
        if not mode.steps or any(not step.strip() for step in mode.steps):
            raise ValueError(f"mode {mode.id!r} must list at least one command")
        if mode.env not in VALID_ENVS:
            raise ValueError(f"mode {mode.id!r} has unknown env {mode.env!r}")


def select_mode_interactively() -> str | None:
    """Ask 'what do you need?' and return the chosen mode id.

    Mirrors init's setup selector: Questionary when available on a TTY, a
    numbered plain-input fallback otherwise, and ``None`` on interrupt. In a
    fully non-interactive session the caller decides the safe default.
    """
    choices = [(f"{mode.title}  [{mode.id}]", mode.id) for mode in MODES]
    if sys.stdin.isatty():
        try:
            import questionary

            answer = questionary.select(
                "What do you need to do?",
                choices=[questionary.Choice(title=title, value=value) for title, value in choices],
            ).ask()
            if answer in MODES_BY_ID:
                return str(answer)
            return None
        except (ImportError, KeyboardInterrupt, EOFError):
            return None
    print("What do you need to do?")
    for index, (title, _mode_id) in enumerate(choices, start=1):
        print(f"  [{index}] {title}")
    try:
        raw = input("Select a mode: ").strip()
    except (EOFError, KeyboardInterrupt):
        return None
    if raw.isdigit() and 1 <= int(raw) <= len(MODES):
        return MODES[int(raw) - 1].id
    if raw in MODES_BY_ID:
        return raw
    return None
