"""Suite-wide hermeticity fixtures.

Tests must never read the developer's real home-directory state. The CLI
resolves its user config from ``Path.home() / ".config" / "parallm" /
config.toml"`` (and the ``PARALLM_CONFIG`` override), so a stray config file on
the developer's machine changes which validation checks are available and flips
test outcomes (observed 2026-12-13: ``test_runner_validate_json_marks_
unavailable_checks`` passed with no user config and failed once ``parallm init``
had created one). Every test therefore runs with an isolated home directory and
no config override.
"""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Give each test a private home directory and no PARALLM_CONFIG override."""
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    monkeypatch.setattr(Path, "home", staticmethod(lambda: home))
    # DEFAULT_CONFIG_PATH is bound at import time; patch it directly too.
    from pybamm_closed_loop.cli_app import config as cli_config

    monkeypatch.setattr(cli_config, "DEFAULT_CONFIG_PATH", home / ".config" / "parallm" / "config.toml")
    monkeypatch.delenv("PARALLM_CONFIG", raising=False)
