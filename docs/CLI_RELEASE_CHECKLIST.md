# CLI release checklist

No release, push, tag or public asset update is performed without explicit
owner approval. This checklist is the evidence required before requesting one.

**Verification pass: 2026-12-31** (Linux, CPython 3.14.10 `.venv`, commit
`550439f`). Earlier 2026-12-13 counts (commit `733f6e3`) are retained as
historical notes. Every checked item is backed by a command run or a named
test; unchecked items are genuinely outstanding.

## Code and architecture

- [x] `parallm --help`, `--version`, `doctor`, `init`, `status` run with no
      network access and no LLM credentials. (Verified 2026-12-13 in a scratch
      workspace with `PYCL_LLM_*` unset; `init --non-interactive` and
      `status` complete; `doctor` reports `failed: 0`.)
- [x] Command handlers contain no extraction, validation or calibration logic;
      all scientific work delegates to `pybamm_closed_loop` core packages.
      (Verified by inspection: `cli_app/commands/*` only render and delegate;
      boundaries recorded in `docs/ARCHITECTURE.md`.)
- [x] `main(argv)` and `load_target` remain import-compatible with existing
      callers (including `scripts/` and benchmark harnesses).
      (`pybamm_closed_loop.cli:main` and `cli_app.inputs.load_target` import
      and are callable; `eval.benchmark_p5` harness entry points import.)
- [x] `ruff check src tests` passes. (Clean, 2026-12-13.)
- [x] No secrets, tokens, generated caches or user data are staged. (Secret
      pattern scan over tracked files finds only
      `os.environ.get("PYCL_LLM_API_KEY")` in source; raw documents and
      private fixtures stay gitignored.)

## Testing

- [x] `.venv/bin/python -m pytest -q` passes (unit + integration +
      characterization). **1106 passed, 9 skipped, 1 xfailed** (1116 items),
      CPython 3.14.10, 2026-12-31 at `550439f`. (Historical 2026-12-13 pass at
      `733f6e3`: 858 passed, 8 skipped, 1 xfailed.)
- [x] `.venv/bin/python -m pytest -q -m "not benchmark and not characterization"`
      passes; pre-existing failures are reported separately.
      (**1103 passed, 9 skipped, 3 deselected, 1 xfailed**; no pre-existing
      failures. The 3 deselected items are the local numeric-baseline gates in
      `tests/characterization/`.)
- [x] New CLI tests cover help/version, init, status, doctor, projects,
      extraction, validation, evidence, explain, export, calibrate report,
      quiet/JSON modes, narrow widths and missing data.
      (`tests/unit/test_cli*.py`, `test_json_export_trust.py`,
      `test_export_*_regression.py`, `test_promote_*_cli.py`,
      `tests/integration/test_cli_pipeline.py`, `test_assembly_report.py`.)
- [x] `python -m pybamm_closed_loop --help` works without installation.
      (Verified via `PYTHONPATH=src`.)
- [x] Regression: `parallm assemble` still writes `report.json`, `report.md`,
      `pybamm_export.json` and `manifest.json`, with an empty export when no
      approval gate is supplied.
      (`tests/integration/test_assembly_report.py`,
      `test_export_chain_to_pybamm.py`; 27 export/promote tests green.)

## Scientific honesty

- [x] No command presents an extracted value as validated or calibrated.
      (Rendered labels asserted in `tests/unit/test_cli_science.py`;
      candidates are labelled candidates end-to-end.)
- [x] No command exposes real-data fitting; synthetic fits are labelled
      SYNTHETIC and carry the "not experimental validation" note.
      (`test_cli_science.py`, `test_honest_docs.py`; no real-data fit command
      exists in the CLI surface, `docs/CLI_CAPABILITY_MATRIX.md`.)
- [x] `NOT CHECKED` is never rendered as a pass.
      (`test_cli_typer_runner.py::test_runner_validate_json_marks_unavailable_checks`,
      re-verified 2026-12-13; the test is now hermetic via
      `tests/conftest.py` and no longer depends on the developer's
      `~/.config/parallm/config.toml`.)
- [x] Export contains only human-approved values; overwrite requires
      `--overwrite`. (`test_json_export_trust.py`,
      `test_export_bypass_regression.py`, `test_export_trust_hardening.py`.)
- [x] Evidence/provenance output uses only fields present in the underlying
      record. (Quote/locator verification is deterministic and re-checked at
      promote time; `test_promote_quote_regression.py`,
      `test_promote_exact_value_cli.py`.)

## Documentation

- [x] README quickstart includes the CLI and the install command.
- [x] `docs/CLI.md`, `docs/CLI_CAPABILITY_MATRIX.md` and
      `docs/CLI_DESIGN_SYSTEM.md` are in the MkDocs nav.
- [x] Configuration reference, exit codes, JSON envelope and troubleshooting
      are documented. (`docs/CLI.md`; `mkdocs build --strict` clean.)
- [x] `CHANGELOG.md` records the CLI addition. ("Production CLI frontend",
      2026-11-23, now under `0.2.0b1`; later CLI work under `[Unreleased]`.)
- [x] Version strings agree in `pyproject.toml` and
      `src/pybamm_closed_loop/__init__.py` (`0.2.0b1`), and match
      `CITATION.cff` (`test_honest_docs.py::test_citation_version_matches_pyproject`).

## Packaging

- [x] `typer`, `rich`, `questionary` and the conditional `tomli` are declared
      in `pyproject.toml`. (`requirements/ecosystem-py312.lock` is consistent
      with the declared bounds, incl. the deliberate `pybop==26.10` pin;
      regenerating local environments remains the owner's step.)
- [x] `[project.scripts] parallm = pybamm_closed_loop.cli:main` is unchanged.
- [x] Build/install verified in a clean environment on the CI matrix and
      locally on CPython 3.14. (CI `build + wheel smoke test` builds
      sdist+wheel and smoke-tests the installed wheel on py3.12; local
      clean-venv wheel install on CPython 3.14 ran `parallm --help` /
      `--version`. `pyproject.toml` declares core 3.10–3.14 (pinned
      `pybamm==26.8.0.0` requires `>=3.10,<3.15`) and ecosystem 3.10–3.12;
      CI runs the core matrix on 3.10–3.14 and keeps the ecosystem job on
      3.12. Python 3.15 remains blocked until an owner-approved PyBaMM/PyBOP
      upgrade (`docs/V4_RELEASE_PLAN.md`).)
- [x] Hermetic TEC feasibility plumbing test runs in CI without the local
      Warwick archive. (`tests/unit/test_tec_feasibility_synthetic.py` parses
      `tests/fixtures/tec_feasibility/SYNTHETIC_placeholder_discharge.csv`, a
      clearly labelled SYNTHETIC placeholder with no experimental data or
      parameter values, and exercises archive-manifest and metric plumbing.)
      **Accepted CI coverage limits:** tests requiring gitignored local data
      still skip when that data is absent — the real-archive TEC parser/script
      smoke tests in `test_tec_feasibility.py` and
      `tests/integration/test_tec_feasibility_pybamm.py`; article-setup tests
      in `test_evidence_v2.py` that need the local Chen2020 PDF text; and
      private-v4 fixture tests in `test_retrieval_protocol.py`,
      `test_prepare_live_retrieval.py` and `test_assembly_cases.py`. These
      require real archive/literature/private content, so they are not
      fabricated for CI; their non-archive logic is covered separately where
      possible.
- [ ] Cross-platform smoke test (Linux, macOS, Windows terminal) recorded,
      including redirected output and `NO_COLOR`. **OUTSTANDING** — only Linux
      is available in this environment; the owner must run this before a
      non-beta release.

## Release actions requiring explicit owner approval (not done)

- [ ] PyPI upload for `parallm-pybamm` (credentials; version decision
      `0.2.0b2` vs `0.2.0`).
- [ ] Git tag / GitHub release for the current state (existing tags:
      `v0.1.0-beta.1`, `v0.2.0-beta.1`).
- [ ] Zenodo deposit / DOI refresh (`CITATION.cff` release date updated to the
      `0.2.0b1` release date during the 2026-12-13 pass).
