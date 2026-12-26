"""`parallm modes`: ask the researcher what they need and show the exact commands."""

from __future__ import annotations

import sys

import typer
from rich.text import Text

from ..context import State
from ..errors import InputError
from ..modes import MODES, MODES_BY_ID, WorkflowMode, select_mode_interactively, validate_catalog
from ..render import footer, kv, notice, section, table

MODES_HELP = """Browse the research workflows and get the exact commands to run.

Interactive by default: it asks what you need and prints the matching
workflow's commands and scientific caveats. Non-interactive sessions safely
print the whole catalog instead. `--list` prints the catalog, `--mode ID`
selects one directly. The command only prints guidance; it never executes
anything and never changes scientific state.
"""


def _state(ctx: typer.Context) -> State:
    state = ctx.obj
    if not isinstance(state, State):
        raise InputError("CLI state was not initialised.", action="Report this as a CLI bug.")
    return state


def _env_label(mode: WorkflowMode) -> str:
    if mode.env == "ecosystem":
        return ".venv-ecosystem312 (PyBOP ecosystem)"
    return ".venv (core)"


def _render_catalog(state: State) -> None:
    section(state.console, "WORKFLOW MODES")
    table(
        state.console,
        ("ID", "WHAT YOU NEED", "ENV"),
        [
            (mode.id, mode.need, _env_label(mode))
            for mode in MODES
        ],
    )
    notice(state.console, "Run `parallm modes --mode ID` for the exact commands and caveats.")


def _render_mode(state: State, mode: WorkflowMode) -> None:
    section(state.console, f"MODE: {mode.id}")
    kv(
        state.console,
        (
            ("Title", mode.title),
            ("You need", mode.need),
            ("Environment", _env_label(mode)),
        ),
    )
    section(state.console, "COMMANDS")
    for step in mode.steps:
        state.console.print(Text(f"  {step}", style="app.accent"))
    if mode.notes:
        section(state.console, "SCIENTIFIC NOTES")
        for note in mode.notes:
            notice(state.console, note, "warn")
    footer(state.console, f"parallm modes --mode {mode.id}")


def modes_command(
    ctx: typer.Context,
    mode: str | None = typer.Option(
        None,
        "--mode",
        help="Show one workflow mode by id (see --list).",
    ),
    list_modes: bool = typer.Option(
        False,
        "--list",
        help="List every workflow mode instead of asking interactively.",
    ),
) -> int:
    """Ask what you need and print the exact commands with their caveats."""
    state = _state(ctx)
    validate_catalog()

    if mode is not None:
        chosen = MODES_BY_ID.get(mode)
        if chosen is None:
            raise InputError(
                f"Unknown workflow mode {mode!r}.",
                why=f"Known modes: {', '.join(m.id for m in MODES)}",
                action="Run `parallm modes --list` and pick an id.",
            )
    elif list_modes or state.json_mode or not sys.stdin.isatty():
        # Safe default: never block a script or piped invocation on a prompt.
        chosen = None
    else:
        selected = select_mode_interactively()
        if selected is None:
            notice(state.err, "No mode selected.", "warn")
            state.emit({"mode": None, "modes": [m.to_dict() for m in MODES]})
            return 130
        chosen = MODES_BY_ID[selected]

    if not state.quiet and not state.json_mode:
        if chosen is None:
            _render_catalog(state)
        else:
            _render_mode(state, chosen)
    if chosen is None:
        state.emit({"mode": None, "modes": [m.to_dict() for m in MODES]})
    else:
        state.emit({"mode": chosen.to_dict()})
    return 0
