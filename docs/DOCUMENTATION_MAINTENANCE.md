# Documentation and Artifact Maintenance

This checklist keeps current documentation and historical scientific artifacts
from drifting into misleading statements.

## Canonical facts

Maintain these facts in the nearest current-status page, then propagate only the
summary:

- Release/version metadata: `pyproject.toml`, `CITATION.cff`, `CHANGELOG.md`,
  and the README status block.
- Current rubric: `src/pybamm_closed_loop/cli_app/commands/assemble.py` and
  `src/pybamm_closed_loop/cli_app/config.py`.
- V2.5 and V2.6 milestone status: `docs/issues/V2.5_exit_criterion_not_met.md`,
  `docs/ROADMAP_V0.2.md`, and `docs/V2_EXECUTION_PLAN.md`.
- Scientific limitations: `docs/SCIENTIFIC_LIMITATIONS.md`.
- Artifact provenance and regeneration: `results/README.md`.
- Test counts: `README.md`, `docs/QUICKSTART.md`, `docs/ARCHITECTURE.md`, and
  the relevant changelog entry.

## Artifact labeling

Label each result or number as one of:

- **Current**: generated from the current config and code path.
- **Historical**: a dated run retained for chronology.
- **Superseded**: replaced by a corrected run or rubric.
- **Synthetic**: model-generated data or observables only.
- **Closed unmet**: a milestone explicitly closed despite failing its gate.
- **Private aggregate**: reproducible aggregate from a non-public fixture.

Do not relabel an old result as current because a later code change occurred.
If correcting an artifact, retain the original under an explicit superseded
record or preserve the history in changelog/provenance documentation.

## Rebuild and cross-check

Before publishing documentation changes:

1. Run `mkdocs build --strict`.
2. Confirm new Markdown pages are listed in `mkdocs.yml`.
3. Re-run the scoped software suite and report environment/scope explicitly.
4. Verify test counts only against the exact command and date.
5. Cross-check result directories with their source config and script.
6. Confirm no scientific value or PyBaMM name/API was hand-edited.
7. Confirm raw documents, experimental data, source PDFs, and private fixtures
   remain immutable and unchanged.
