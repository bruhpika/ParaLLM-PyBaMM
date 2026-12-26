"""Unit tests for the `parallm modes` workflow catalog and command."""

from __future__ import annotations

import json

from pybamm_closed_loop.cli import main
from pybamm_closed_loop.cli_app.modes import (
    MODES,
    MODES_BY_ID,
    WorkflowMode,
    select_mode_interactively,
    validate_catalog,
)


def test_catalog_is_valid_and_has_unique_ids():
    validate_catalog()
    assert len(MODES) == len(MODES_BY_ID)
    assert len(MODES) >= 10
    for mode in MODES:
        assert isinstance(mode, WorkflowMode)
        assert mode.env in ("core", "ecosystem")
        assert all(step.strip() for step in mode.steps)
        assert mode.need.startswith("I need")


def test_catalog_covers_the_lg_m50_workflows():
    ids = set(MODES_BY_ID)
    assert {
        "setup",
        "screen",
        "staged-fit",
        "staged-fit-extension",
        "convergence",
        "tec-feasibility",
        "assemble",
        "resolve",
        "export",
    }.issubset(ids)


def test_modes_list_json_envelope(capsys):
    assert main(["--json", "modes", "--list"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "completed"
    assert payload["data"]["mode"] is None
    modes = {m["id"]: m for m in payload["data"]["modes"]}
    assert "assemble" in modes
    assert modes["assemble"]["steps"]
    assert modes["export"]["notes"]


def test_modes_specific_mode_json_and_human(capsys):
    assert main(["--json", "modes", "--mode", "staged-fit-extension"]) == 0
    payload = json.loads(capsys.readouterr().out)
    mode = payload["data"]["mode"]
    assert mode["id"] == "staged-fit-extension"
    assert mode["env"] == "core"
    assert any("staged_fit_extension.py" in step for step in mode["steps"])
    assert any("SYNTHETIC" in note for note in mode["notes"])

    capsys.readouterr()
    assert main(["modes", "--mode", "assemble"]) == 0
    out = capsys.readouterr().out
    assert "MODE: ASSEMBLE" in out
    assert "parallm assemble" in out
    assert "SCIENTIFIC NOTES" in out


def test_modes_non_tty_defaults_to_catalog(capsys):
    # Without --mode/--list and without a TTY the command must not prompt.
    assert main(["modes"]) == 0
    out = capsys.readouterr().out
    assert "WORKFLOW MODES" in out
    assert "staged-fit-extension" in out


def test_modes_unknown_id_is_a_structured_usage_error(capsys):
    assert main(["--json", "modes", "--mode", "nope"]) == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "failed"
    assert payload["diagnostics"][0]["code"] == "E201"


def test_modes_help_lists_command(capsys):
    assert main(["--help"]) == 0
    assert "modes" in capsys.readouterr().out


def test_select_mode_interactively_rejects_bad_input(monkeypatch):
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    monkeypatch.setattr("sys.stdin.isatty", lambda: False, raising=False)
    # Empty input -> None (caller falls back to the catalog).
    assert select_mode_interactively() is None
