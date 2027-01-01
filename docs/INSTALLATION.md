# Installation

## Supported Python versions

| scope | Python | verified env | notes |
|---|---|---|---|
| Core (PyBaMM baseline, registry, offline/deterministic extraction) | **3.10–3.14** | CPython 3.14.8 (`.venv`) | `pyproject.toml`: `>=3.10,<3.15` (pinned `pybamm==26.8.0.0` requires `<3.15`) |
| Full ecosystem (PyBOP, PyProBE-Data, SALib, pypdf, polars) | **3.10–3.12** (practical) | **CPython 3.12.16** (`.venv-ecosystem312`) | `PyProBE-Data` requires `python_version < 3.13`; pypdf/polars capped below unverified majors, PyBOP pinned to 26.10 (26.12 changed `Dataset` internals) |

## Pinned / verified versions (ecosystem env, CPython 3.12.16)

pybamm **26.8.0.0** · pybop **26.10** · pyprobe **2.6.1** · numpy 2.5.4 ·
scipy 1.18.1 · pandas 3.1.1 · pydantic 2.12.5 · pypdf 6.21.4 · polars 1.44.2.
The PyBaMM engine refuses to run on a version mismatch.

## Quick install (from GitHub, not on PyPI yet)

Package name `parallm-pybamm` (import: `pybamm_closed_loop`):

```bash
# core (Python 3.10–3.14)
pip install "git+https://github.com/bruhpika/ParaLLM-PyBaMM.git"

# + ecosystem extras (use Python 3.10–3.12; PyProBE-Data < 3.13)
pip install "parallm-pybamm[ecosystem] @ git+https://github.com/bruhpika/ParaLLM-PyBaMM.git"

# from a local clone
pip install -e ".[dev]"            # core
pip install -e ".[dev,ecosystem]"  # full (Python 3.12)
```

## Reproducible pinned install (lockfiles, recommended for benchmarks)

Lockfiles live in `requirements/`:
- `requirements/core.lock` — verified freeze of the **core** venv (CPython 3.14.8). Not a cross-platform resolve spec.
- `requirements/ecosystem-py312.lock` — verified freeze of the **ecosystem** venv (CPython 3.12.16, PyBOP/PyProBE). **Do not build on 3.14+.**

```bash
# core
python3 -m venv .venv
.venv/bin/pip install -r requirements/core.lock
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -c "import pybamm; print(pybamm.__version__)"   # 26.8.0.0

# full ecosystem (recommended for P2–P5)
python3.12 -m venv .venv-ecosystem312
.venv-ecosystem312/bin/pip install -r requirements/ecosystem-py312.lock
.venv-ecosystem312/bin/pip install -e ".[dev,ecosystem]"
.venv-ecosystem312/bin/python -c "import pybamm,pybop,pyprobe; print(pybamm.__version__, pybop.__version__, pyprobe.__version__)"
```

The `ecosystem` extra installs only direct imports (`pybop`, `pints`/`SALib`,
`pypdf`, `polars`, `PyProBE-Data`); `cma`/`scikit-learn`/`fastexcel` arrive
transitively. Bounds exclude `pypdf 7.x` and `polars 2.x` (unverified).

## Clean-environment verification (release check)

```bash
tmp=$(mktemp -d) && python3.12 -m venv "$tmp/venv" \
  && "$tmp/venv/bin/pip" install -r requirements/ecosystem-py312.lock \
  && "$tmp/venv/bin/pip" install -e ".[dev,ecosystem]" \
  && "$tmp/venv/bin/python" -m pytest -q
```

## Configuration & secrets

Run configs live in `configs/` (YAML, version-pinned). The optional LLM client
reads credentials from the environment and **never** writes them to artifacts:

```bash
export PYCL_LLM_API_KEY=...     # required for LLM arms; never commit
export PYCL_LLM_BASE_URL=...    # OpenAI-compatible endpoint
export PYCL_LLM_MODEL=...      # e.g. a chat-completions model id
```

Offline/deterministic paths (`--provider offline`, the `offline` condition) need
no API key.

## Known environment notes

- IDAKLU/SUNDIALS comes via PyBaMM wheels; use the pinned version.
- The gitignored LG M50 sample data under `data/external/` is not required for
  the core/benchmark test paths; external-data-dependent tests may be
  skipped/absent in a fresh checkout.
- The copyrighted Chen2020 supplement PDF is not redistributed (see
  `docs/DATA_PROVENANCE.md`); P4/P5 supplement-derived benchmark fixtures and
  results are in-repo, but re-ingesting the raw supplement requires obtaining
  it separately.

## Dependency licences (audit, 2026-12-13)

Metadata audit (`License-Expression` / `License` / trove classifiers) of both
environments: core `.venv` (77 packages) and `.venv-ecosystem312` (120
packages). **Verdict: no GPL/AGPL anywhere; distributing this project under
MIT imposes no source-disclosure obligation.** 67/77 core and 106/120
ecosystem packages are permissive (MIT/BSD/Apache/ISC/PSF). The exceptions,
all compatible with unmodified library use:

| Package | Licence (metadata) | Role / obligation |
|---|---|---|
| `pybamm` 26.8.0.0 | BSD | Core dependency; notice retention only |
| `casadi` 3.7.2 | LGPL-3.0-or-later | Transitive solver library via `pybammsolvers`; used unmodified as a library — no obligation on this project's source |
| `certifi`, `pathspec` | MPL-2.0 | File-level weak copyleft; no files modified |
| `matplotlib` | PSF | Permissive-equivalent |
| `pybop` 26.10, `PyProBE-Data` 2.6.1, `pints` 0.6.1, `SALib`, `polars` | BSD-3 / BSD / MIT | Ecosystem extras; permissive |

Remaining "UNKNOWN" rows in the raw metadata are classifier gaps, not
unlicensed code — spot-checked labels are MIT/Apache/BSD (e.g. `tzdata`
Apache-2.0, `pints` BSD-3). Re-run the audit after any dependency change;
the pinned lockfiles (`requirements/core.lock`,
`requirements/ecosystem-py312.lock`) are the audited sets.