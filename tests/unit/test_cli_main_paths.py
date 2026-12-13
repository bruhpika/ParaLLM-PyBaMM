"""Unit tests: ``cli.main`` exception-to-exit-code paths (cli.py).

The Typer runner tests cover the happy paths; these pin how ``main`` maps
SystemExit / Exit / Abort / KeyboardInterrupt / CliError / unexpected
exceptions to process exit codes and to the JSON failure envelope.
"""

from __future__ import annotations

import json

import click
import pytest

from pybamm_closed_loop import cli as cli_module
from pybamm_closed_loop.cli_app.errors import CliError


def _raising(exc: BaseException):
    def fake(*args, **kwargs):
        raise exc

    return fake


def _patch(monkeypatch, exc: BaseException) -> None:
    monkeypatch.setattr(cli_module, "app", _raising(exc))


def test_system_exit_code_propagated(monkeypatch):
    _patch(monkeypatch, SystemExit(3))
    assert cli_module.main(["doctor"]) == 3


def test_system_exit_none_code_is_zero(monkeypatch):
    _patch(monkeypatch, SystemExit())
    assert cli_module.main(["doctor"]) == 0


def test_click_exit_code_propagated(monkeypatch):
    _patch(monkeypatch, click.exceptions.Exit(5))
    assert cli_module.main(["doctor"]) == 5


def test_typer_exit_code_propagated(monkeypatch):
    typer_exceptions = pytest.importorskip("typer.exceptions")
    _patch(monkeypatch, typer_exceptions.Exit(6))
    assert cli_module.main(["doctor"]) == 6


def test_abort_returns_130(monkeypatch, capsys):
    _patch(monkeypatch, click.exceptions.Abort())
    assert cli_module.main(["doctor"]) == 130
    assert "interrupted" in capsys.readouterr().err


def test_keyboard_interrupt_returns_130(monkeypatch, capsys):
    _patch(monkeypatch, KeyboardInterrupt())
    assert cli_module.main(["doctor"]) == 130
    assert "interrupted" in capsys.readouterr().err


def test_cli_error_json_envelope(monkeypatch, capsys):
    _patch(monkeypatch, CliError("bad input", code="E100", action="fix it"))
    rc = cli_module.main(["--json", "validate", "x.json"])
    assert rc == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "failed"
    assert payload["command"] == "validate"
    assert payload["diagnostics"][0]["code"] == "E100"
    assert payload["diagnostics"][0]["what"] == "bad input"


def test_cli_error_human_panel(monkeypatch, capsys):
    _patch(monkeypatch, CliError("bad input", code="E100"))
    rc = cli_module.main(["validate", "x.json"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "bad input" in err


def test_unexpected_exception_json_envelope(monkeypatch, capsys):
    _patch(monkeypatch, RuntimeError("boom"))
    rc = cli_module.main(["--json", "validate"])
    assert rc == 2
    payload = json.loads(capsys.readouterr().out)
    diag = payload["diagnostics"][0]
    assert diag["code"] == "E199"
    assert "RuntimeError" in diag["why"]


def test_unexpected_exception_debug_traceback(monkeypatch, capsys):
    _patch(monkeypatch, RuntimeError("boom"))
    rc = cli_module.main(["--debug", "validate"])
    assert rc == 2
    captured = capsys.readouterr()
    assert "RuntimeError" in captured.err
    assert "boom" in captured.err


def test_command_name_skips_option_values():
    assert cli_module._command_name(["--config", "c.toml", "--json", "doctor"]) == "doctor"
    assert cli_module._command_name(["--width", "80", "status"]) == "status"
    assert cli_module._command_name(["--json"]) == "parallm"
