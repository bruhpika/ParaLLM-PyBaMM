# V4 release plan — sequential beta release `0.2.0b2`

Status: **planning-only proposal** (2027-01-01). No release, tag, push,
publish, version bump, or CI change has been performed. Every action that
changes published state requires explicit owner approval (AGENTS.md; `D-1` in
`docs/DECISION_RECORD_2026-12-13.md`).

## 1. Executive summary

- **Recommended exact PEP 440 version:** **`0.2.0b2`**
  (Git tag convention matching existing tags: **`v0.2.0-beta.2`**).
- **Upgrade path:** `0.1.0b1` (`v0.1.0-beta.1`) → `0.2.0b1`
  (`v0.2.0-beta.1`, the previous released version, 2026-11-27) → **`0.2.0b2`**
  (`v0.2.0-beta.2`). `0.2.0b2` is the next PEP 440 pre-release after
  `0.2.0b1`; it is the version already selected in `D-1` of
  `docs/DECISION_RECORD_2026-12-13.md` and explicitly left owner-blocked
  (PyPI credentials + upload/tag/Zenodo as one action).
- **“V4” mapping:** this repository has **no internal V4 milestone**. Its
  milestones are `V2.x` (v0.2 Parameter Assembly roadmap) and the
  proposal-level `v0.3` four-phase plan in `docs/V0.3_UNSTALL_PLAN.md`; the
  strings “v4” / “V4” in the tree refer to the **private v4 extraction
  benchmark** (V2.5) and the **v4a applicability mini-benchmark** (V2.7).
  Consequently a “v4 release” must **not** be versioned `0.4.0`, `4.0`, or
  `0.3.0`: it is the next sequential beta (`0.2.0b2`) that packages the
  post-`0.2.0b1` committed work, including the opt-in engineering features
  from the V0.3 Phase 1–3 proposals that actually landed. The 4-phase v0.3
  proposal remains an unapproved proposal; only committed code is in scope.
- **Release theme:** *opt-in evidence/retrieval/validation ergonomics and
  synthetic-only numerical diagnostics, with no change to scientific defaults,
  approvals, registry, dossiers, gates, or frozen results.*
- **One release blocker found during planning:** `pybamm==26.8.0.0` declares
  `Requires-Python <3.15,>=3.10`, while `pyproject.toml` declares
  `requires-python = ">=3.10,<3.16"` and CI now includes Python 3.15. The
  pinned dependency cannot resolve on Python 3.15. Until the owner chooses
  between capping support at 3.14 or approving a verified PyBaMM/PyBOP
  upgrade, `0.2.0b2` should advertise **Python 3.10–3.14** support only.

## 2. Repository state and release baseline

Verified locally on 2027-01-01 at `71d85b6` (clean working tree):

- `pyproject.toml`: `name = "parallm-pybamm"`, `version = "0.2.0b1"`,
  `requires-python = ">=3.10,<3.16"`.
- `src/pybamm_closed_loop/__init__.py`: `__version__ = "0.2.0b1"`.
- `CITATION.cff`: `version: "0.2.0b1"`, `date-released: "2026-11-27"`.
- Existing git tags: `v0.1.0-beta.1`, `v0.2.0-beta.1`.
- `CHANGELOG.md`: a large `[Unreleased]` section follows `0.2.0b1`
  (2026-11-27), covering V2.5 closure, CLI work, the V2.6 bounded SYNTHETIC
  demo, the 14-parameter staged synthetic extension, the owner-approved LG M50
  export, the P1c-T1/T1b/T1c/T2 convergence work, P6 calibration readiness,
  P1b converged profiles, and the P2 weak-parameter protocol screen.
- Local environment used for checks: CPython 3.14.10, PyBaMM 26.8.0.0,
  ruff 0.17.5, mkdocs 1.6.1 (`.venv`).

### External facts verified 2027-01-01

| Fact | Result | Source / date |
|---|---|---|
| `parallm-pybamm` on PyPI | **Not published** — `https://pypi.org/pypi/parallm-pybamm/json` returns HTTP 404 `{"message": "Not Found"}`. (An unrelated project named `parallm` exists; it is not this package.) | PyPI JSON API, fetched 2027-01-01. Unverified: whether an owner account/credentials exist. |
| GitHub releases/tags `bruhpika/ParaLLM-PyBaMM` | Two releases, both prereleases: `v0.2.0-beta.1` (published 2026-11-27T13:00:14Z, tag commit `6ddc7b2521e633e53a9b9f9fe5eee490465156b0`, assets `parallm_pybamm-0.2.0b1-py3-none-any.whl` and `.tar.gz`); `v0.1.0-beta.1` (published 2026-11-26T04:05:57Z, tag commit `bec653d61a93641068de83aa9b88baf7e58f6354`, assets `parallm_pybamm-0.1.0b1-py3-none-any.whl` and `.tar.gz`). | GitHub API `releases` and `tags`, fetched 2027-01-01: `https://github.com/bruhpika/ParaLLM-PyBaMM/releases`, `https://api.github.com/repos/bruhpika/ParaLLM-PyBaMM/releases`. |
| Latest PyBaMM release | **26.12.1.0**, uploaded 2026-12-18T21:46:02, `Requires-Python <3.16,>=3.11`; release notes date 2026-12-18. Includes breaking changes at 26.12 (e.g. `Simulation.set_parameters()` → `build`, `PyBaMM`/`pybammsolvers` monorepo releases). | `https://pypi.org/pypi/pybamm/json`; `https://pybamm.org/changelog`; fetched 2027-01-01. |
| Pinned PyBaMM 26.8.0.0 | Uploaded 2026-08-18T13:31:25; **`Requires-Python <3.15,>=3.10`**; classifiers 3.10–3.14. Four monthly feature releases behind the current line (26.9, 26.10, 26.11, 26.12). | `https://pypi.org/pypi/pybamm/26.8.0.0/json`, fetched 2027-01-01. |
| PyBaMM Python support table | 26.3–26.10.0.0: Python 3.10–3.14; 26.10.1.0–26.10.1.1: 3.10–3.15; 26.11 onward: 3.11–3.15. | `https://pybamm.org/upgrade`, fetched 2027-01-01. |
| Python 3.15 schedule/status | 3.15.0 final scheduled 2026-10-09; 3.15.3 bugfix scheduled 2026-12-08 (PEP 790). | `https://peps.python.org/pep-0790/`; `https://www.python.org/downloads/release/python-3153`. |
| `mkdocs build --strict` compatibility | Configuration sets `validation.nav.omitted_files: info`, `absolute_links: info`, `unrecognized_links: info`. Adding this page without a nav entry is therefore not a strict-mode warning; the strict build was still run against the new page (see §8). | `mkdocs.yml`; local run recorded in §8. |

## 3. Version decision and terminology mapping

### Recommended version

**`0.2.0b2`**, tag **`v0.2.0-beta.2`** (or `v0.2.0b2`; the repository’s tag
history uses the dashed beta form, and `.github/workflows/release.yml` compares
tags through `packaging.version.Version(tag) == Version(version)`, which
normalizes both forms to `0.2.0b2`).

Rationale:

1. **Sequential PEP 440 bump:** the published/previously released version is
   `0.2.0b1`; the immediate next pre-release in the same series is `0.2.0b2`.
   `0.2.0` final would misrepresent an unfinished v0.2 scope (V2.5 is formally
   closed **unmet**, V2.6 is hard-gated), violating scientific honesty.
2. **Matches the existing decision record:** `docs/DECISION_RECORD_2026-12-13.md`
   `D-1` already chose `0.2.0b2` and kept `Development Status :: 4 - Beta`.
3. **Avoids new major/minor semantics:** no committed milestone warrants
   `0.3.0` (the V0.3 document is explicitly an unapproved proposal), and “V4”
   is not a version in the packaging history.

### Mapping to internal terminology

| Term | Meaning in this repo | Relationship to `0.2.0b2` |
|---|---|---|
| `V2.x` (v0.2 roadmap) | Milestones V2.1–V2.7 in `docs/ROADMAP_V0.2.md` / `docs/V2_EXECUTION_PLAN.md` | Ships as part of the `0.2.0b1` baseline plus accumulated `[Unreleased]` fixes; V2.5 remains closed unmet, V2.6 stays a bounded experimental synthetic demo only. |
| `v0.3` | Unapproved four-phase research proposal in `docs/V0.3_UNSTALL_PLAN.md` | Only the committed, opt-in, zero-new-dependency slices (Unicode normalizer, table-aware chunking, optional RRF weights) are included. The proposal itself is **not** enacted. |
| “v4” / `V4` | Private v4 extraction benchmark (V2.5) and `docs/V4A_MINI_BENCHMARK.md` (V2.7) | Neither is a release version. Do not name the package version `4.x`; “v4 release plan” is this document’s working label only. |
| `P0–P8` (PRD phases) | Historical project phases; P5/P7 data work remain blocked | No P5/P7 deliverable enters this release. |

### Note on the owner-blocked `0.2.0b2` decision

`D-1` records: “next PyPI release is `0.2.0b2`”; “version strings stay
`0.2.0b1` until the release commit so the repository never advertises an
unpublished version”; and “**BLOCKED (owner action):** PyPI credentials + the
upload/tag/Zenodo step as one release action.” This plan keeps that gate: no
version string is changed here, and bumping `pyproject.toml`,
`src/pybamm_closed_loop/__init__.py`, `CITATION.cff`, and `CHANGELOG.md` waits
for owner approval at release time.

## 4. New feature set (committed code only)

Each feature is labelled **stable** (default path, covered by regression
tests), **beta** (usable CLI, still labelled research beta), **opt-in**
(off by default, explicit flag/extra), or **experimental** (bounded demo or
local-dev diagnostic only).

### 4.1 Opt-in Unicode scientific-notation normalization — *opt-in / beta*

- Commit `c10c2ab`; `src/pybamm_closed_loop/validation/unicode_numeric.py`
  (`normalize_numeric_text`, `parse_numeric_value`), exposed as
  `parallm validate --normalize-unicode-numbers`.
- Recovers typographic forms such as `3.42·10−6` / `1.0×10⁻⁴` → strict ASCII
  scientific notation while leaving raw payload / `raw_value_text` /
  candidate hash untouched.
- **Compatibility:** default validation behavior is bit-identical and the
  frozen `validation/checks.py` is unchanged (owner decision on changing the
  default is still open; see `docs/V0.3_UNSTALL_PLAN.md` §5 question 2).
- **Caveats (rules 6/10):** never fabricates digits or exponents; non-matching
  strings are returned unchanged; normalization is opt-in audit support, not
  automatic acceptance of a value into the registry.
- Tests: `tests/unit/test_unicode_numeric.py`.

### 4.2 Opt-in table-aware chunking and weighted hybrid RRF — *opt-in / experimental*

- Commit `7a15b7d`; `src/pybamm_closed_loop/literature/chunking.py`
  (deterministic, zero-new-dependency chunker with verbatim character offsets,
  caption/header context prefixes and budget audits) and optional RRF weights
  in `src/pybamm_closed_loop/literature/dense.py`.
- **Default path unchanged:** the ingestion path in `literature/ingest.py`, the
  default retrieval behavior, and dense/hybrid dependency extras are untouched
  (`retrieval-dense` remains optional, not CI-installed).
- **Honest local-dev negative result:** `results/v03/chunking_rrf_v3_dev_LOCAL_DEV.md`
  reports on the 18-item v3/dev split only: flat BM25 recall@8 **0.500** vs
  chunked hybrid **0.389** (best chunked variant; no test-split evaluation, no
  locked config, no committed benchmark result changed). The feature ships as
  an opt-in experimental capability with the negative result disclosed, not as
  a claimed retrieval improvement.
- **Caveats (rules 7/8):** no LLM calls, no extraction score, no identifiability
  or validation claim.
- Tests: `tests/unit/test_chunking_rrf.py`.

### 4.3 Converged 1D cost profiles with companion re-optimisation — *experimental (synthetic diagnostic only)*

- Commit `b7e2ced`; benchmark
  `benchmarks/sensitivity/profile_weak_params_converged.py`, config
  `configs/p2/profile_weak_params_converged.yaml`, artifacts under
  `results/sensitivity/profiles_weak_params_converged/` (historical coarse
  profiles retained unchanged).
- Adds genuine Stage-C companion diffusivity re-optimisation, P1c converged
  `mesh_60` numerics, finer grid and higher `max_nfev`: **36/36** grid points
  converged (vs 8/20 before). Reported intervals: cation transference
  bounded [1.0, 1.25], separator Bruggeman one-sided [0.5, 1.75], `D_neg`
  one-sided [1.09, 10.0] (upper bound grid-limited, **not** a flatness proof),
  `D_pos` bounded [1.09, 2.08].
- **Caveats (rules 7/8/10):** synthetic-only method diagnostic; manifest
  carries `synthetic_only: true`, `experimental_validation_claimed: false`,
  `identifiability_proven: false`, `registry_values_written: false`,
  `dossier_decisions_changed: false`. No registry/dossier/gate changes and no
  parameter values written.
- Tests: `tests/unit/test_staged_extension.py` (`profile_scale_block`
  classifier tests); artifact hashes verified against `manifest.json`.

### 4.4 Weak-parameter FIM protocol screen — *experimental (synthetic protocol-design signal only)*

- Commit `71d85b6`; benchmark
  `benchmarks/sensitivity/weak_param_protocol_screen.py`, config
  `configs/p2/weak_param_protocol_screen.yaml`, artifacts under
  `results/sensitivity/weak_param_protocol_screen/`.
- Pre-declared local-FIM screen (central differences at declared truth, 2 mV
  noise, seed 20261226) of four candidate protocols on the four weak /
  seed-sensitive parameters: `low_soc_pulse_rest` 12.20 % max marginal
  relative SE < `combined` 15.66 % < `cc_baseline` 18.70 % <
  `long_relaxation_pulse_rest` 48.46 %; all designs retain high correlations
  (0.88–0.98).
- **Caveats (rules 7/8/10):** comparative protocol-design signal only; not an
  identifiability proof, not experimental validation, and **no config change
  applied**. Scope flags mirror §4.3.
- Tests: `tests/unit/test_weak_param_protocol_screen.py`.

### 4.5 CI matrix, stricter ruff, hermetic TEC fixture — *engineering (stable)*

- Commit `e6e4a8c`: CI core test matrix extended to Python 3.10–3.15;
  ruff selects `E9/F/B/SIM` (with narrow `B008` ignore for Typer defaults) and
  132 behavior-preserving fixes; clearly labelled **SYNTHETIC** TEC
  feasibility fixture at `tests/fixtures/tec_feasibility/SYNTHETIC_placeholder_discharge.csv`
  with deterministic plumbing tests (`tests/unit/test_tec_feasibility_synthetic.py`),
  plus documented accepted CI coverage limits for gitignored/private data.
- No scientific logic, threshold, or test semantics changed.
- **Blocker/caveat:** the Python 3.15 matrix entry cannot install
  `pybamm==26.8.0.0` from PyPI metadata (`Requires-Python <3.15,>=3.10`); see
  §6 and §9. Do not claim 3.15 support in release notes until resolved.

### 4.6 Existing CLI commands included in the release surface — *beta (and one experimental)*

| Command | State | Summary and scientific caveat |
|---|---|---|
| `parallm modes [--list] [--mode ID]` | beta / guidance-only | Interactive/non-interactive workflow catalog printing exact commands + caveats; never executes anything or changes scientific state. |
| `parallm promote VALIDATED --review REVIEW --out NEW_REGISTRY ...` | beta | Re-runs deterministic validation, verifies verbatim quote/value/unit, requires a human review hash, writes a **new** registry file (never overwrites), preserves conflicts. Rule 10 gate retained. |
| `parallm resolve --assembly DIR --parameter ID --decision USE\|FIX ... --out NEW_FILE` | beta | Writes a human-authored resolution record for a `REVIEW` dossier decision into a new file, never overwrites; only REVIEW can be resolved. |
| `parallm simulate --config YAML --out DIR` | beta | Pinned PyBaMM baseline through `pybamm_engine/` only (AGENTS.md containment). |
| `parallm loop ...` | **experimental** | Bounded V2.6 closed-loop demo (`closed_loop/`), auditable logs, no registry writes; recalibration is SYNTHETIC/demo-only behind explicit `--execute-synthetic-recalibration --synthetic-approve`; V2.6 remains hard-gated on closed-unmet V2.5, and this is not scientific validation. |

### 4.7 Additional committed `[Unreleased]` work also in `0.2.0b2` (non-headline)

For completeness, the release would also contain the already-committed
`[Unreleased]` work documented in `CHANGELOG.md`: P6 calibration-readiness
observability rebuild (reporting-only synthetic join), P1c-T1c/T1b/T1
convergence gates and P1c-T2 five-seed converged synthetic staged fit
(common-intersection 4/14 within 10 %, 8/14 within 25 %; weak/seed-sensitive
parameters disclosed), P1b tests/artifacts, the owner-approved LG M50 export
baseline, and TEC forward-feasibility pilot (simulation-only, zero fitting,
no validation claim). All retain their existing synthetic/no-validation scope
and no registry/dossier/gate changes.

## 5. Explicit exclusions (not in this release)

| Excluded item | Reason / governing record |
|---|---|
| Real-data fitting / calibration | No CLI capability exists; `docs/REAL_DATA_FITTING_FEASIBILITY.md` recommends against it; rules 8/9; D4/TEC work is feasibility-only. Starting real-data fitting needs a new approved protocol and pre-declared split. |
| Docling / table-extraction model integration | Not installed, not committed; requires owner approval per `docs/V0.3_UNSTALL_PLAN.md` §5 Q1. |
| Cross-encoder reranker and model-weight download | Not installed, not committed; `retrieval-dense` extra remains optional and not CI-installed; requires explicit owner approval (V0.3 §5 Q1). |
| P5 `D_neg` decision changes / P7 experimental dataset claims | P5 decision C remains conditional with four prerequisites pending (licensed GITT dataset, synthetic joint recovery on that data, closed profile, pre-declared split); P7 licensed experimental dataset remains blocked. No P5/P7 data-dependent claims are made. |
| Reopening V2.5 | `D-3` in `docs/DECISION_RECORD_2026-12-13.md`: stay closed; exit criterion unmet at frozen v27 0.398 / 0.067 vs ≥0.5 / 0.000. |
| Enabling V2.6 as a default/validated loop | V2.6 stays hard-gated (D9); only the bounded SYNTHETIC demo exists under the recorded 2026-12-21 override. |
| Changing `validation/checks.py` default or scientific thresholds | Frozen; opt-in flag only. No threshold relaxation. |
| Changing frozen configs, results, registry, dossiers, gates, or approved export | Immutable/rule 10; no data migration or scientific parameter changes. |
| PyBaMM upgrade to 26.11+/26.12, BPX export, `MolicelP45B_AboutEnergy2026` benchmark | Not committed; v0.3 proposal only; upgrade requires PyBOP `26.10` compatibility re-verification and re-pinning of ecosystem lock. |
| Final `0.2.0`, `0.3.0`, or any `4.x` version | Would misrepresent completeness or invent a version not in the packaging lineage. |

## 6. Sequential upgrade and migration notes (`0.2.0b1` → `0.2.0b2`)

- **Drop-in software upgrade:** no CLI command removed or renamed; the script
  entry point `parallm = pybamm_closed_loop.cli:main`, import-compatible
  `cli:main` / `cli_app.inputs.load_target`, and existing `parallm --json`
  envelopes remain compatible (per `docs/CLI_RELEASE_CHECKLIST.md`).
- **Defaults frozen:** default extraction/validation behavior unchanged;
  default ingestion/retrieval unchanged; dense/weighted RRF and Unicode
  normalization are opt-in; no new required runtime dependency beyond what
  `0.2.0b1` declared (`pyproject.toml` dependency set unchanged in this plan).
- **Scientific state unchanged:** no parameter value, registry record, dossier
  decision, gate approval, or frozen benchmark result changes. New configs
  are additive (`configs/p2/profile_weak_params_converged.yaml`,
  `configs/p2/weak_param_protocol_screen.yaml`); historical configs/artifacts
  remain untouched.
- **No data migration:** existing workspaces, registries and
  `data/literature_store/` are valid as-is; never overwrite raw documents or
  experimental data. New synthetic fixture is under `tests/fixtures/`.
- **Environment requirements:** pinned stack remains `pybamm==26.8.0.0`,
  `pybop>=26.10,<=26.10` (ecosystem extra, Python 3.12 lock verified),
  `numpy>=2,<3`, `scipy>=1.13`, `pandas>=2`, `pydantic>=2.7`, `PyYAML>=6`,
  `matplotlib>=3.8`, `typer>=0.12,<1`, `rich>=13,<15`,
  `questionary>=2,<3`, conditional `tomli` for <3.11; dev extras
  `pytest>=8`, `pytest-cov>=5`, `ruff>=0.17`.
- **Python support for this release:** declare/test **3.10–3.14** with the
  pinned PyBaMM 26.8.0.0 (verified `Requires-Python <3.15,>=3.10`). Python
  3.15 in CI conflicts with the pin; see §9 decision 2. `pyproject.toml`
  classifiers currently list only 3.10–3.12 (stale relative to CI 3.10–3.15);
  any metadata alignment is release-prep work requiring owner approval, not
  part of this planning-only change.

## 7. Dependency and Python support plan

### 7.1 Pinned-install introspection requirements (AGENTS.md rule 3)

Before any release-notes or docs statement about PyBaMM names/options/APIs,
verify against the **installed** version in the release environment — do not
assume from docs or newer releases:

```bash
.venv/bin/python - <<'PY'
import sys, pybamm, importlib.metadata as md
print("python", sys.version)
print("pybamm", pybamm.__version__)
print("pybamm requires-python", md.metadata("pybamm").get("Requires-Python"))
print("pybop", md.version("pybop") if True else "")
print("parallm-pybamm", md.version("parallm-pybamm"))
PY
```

Confirm in particular: `pybamm==26.8.0.0` is installed; `Chen2020`,
`ORegan2022`, `EISSimulation.solve` (no `rtol`/`atol`), and solver options used
by scripts still introspect as documented; any new PyBaMM API mention in
release notes matches the pinned install. (Known from committed docs:
`26.8.0.0` is what the synthetic convergence/profile/FIM artifacts were run
against; those results are not portable to a different PyBaMM version without
re-running benchmarks.)

### 7.2 Version support decision inputs

- **Keep `pybamm==26.8.0.0`** for `0.2.0b2` to preserve reproducibility of all
  committed synthetic results and the PyBOP 26.10 ecosystem lock.
- **Python 3.10–3.14** for the core install with this pin. Python 3.15 is
  present in `.github/workflows/ci.yml` but **cannot install the pinned
  PyBaMM** per its PyPI `Requires-Python`. This is a release blocker for a
  “3.10–3.15 supported” claim.
- **Future upgrade path (not this release):** PyBaMM 26.12.1.0 (2026-12-18)
  requires Python ≥3.11,<3.16 and has breaking API changes at 26.12; 26.11
  also drops Python 3.10. Any upgrade needs a fresh isolated
  ecosystem lockfile and re-verification of PyBOP 26.10 compatibility
  (remember 26.12 changed `pybop.Dataset` internals per `pyproject.toml`)
  plus re-running relevant synthetic integration tests. Marked **not
  approved / not verified** here.
- **Packaging facts:** `parallm-pybamm` has never been published to PyPI
  (HTTP 404, 2027-01-01); existing distributions are GitHub release assets
  built by `release.yml` (prerelease=true, builds sdist+wheel on Python 3.12,
  checks tag↔`pyproject.toml` version equality via `packaging.version`).
- **Optional extras unchanged:** `retrieval-dense` (`sentence-transformers`)
  and `ecosystem` (`pybop==26.10`, `pints`, `SALib`, `pypdf`, `polars`,
  `PyProBE-Data`) stay optional and out of the core wheel install.

## 8. Pre-release verification checklist (exact commands)

Run from repository root with the core `.venv` (CPython 3.14.10, PyBaMM
26.8.0.0 as of planning). Record environment, commit SHA, date, and test
counts in `docs/CLI_RELEASE_CHECKLIST.md` at release prep.

```bash
# 1. Lint (CI scope)
.venv/bin/ruff check src/ benchmarks/ tests/

# 2. Scoped tests for the newly landed features and CLI release surface
.venv/bin/python -m pytest -q \
  tests/unit/test_unicode_numeric.py \
  tests/unit/test_chunking_rrf.py \
  tests/unit/test_weak_param_protocol_screen.py \
  tests/unit/test_staged_extension.py \
  tests/unit/test_tec_feasibility_synthetic.py \
  tests/unit/test_cli_modes.py \
  tests/unit/test_closed_loop.py \
  tests/unit/test_promote_safety.py \
  tests/unit/test_promote_quote_regression.py \
  tests/unit/test_promote_exact_value_cli.py \
  tests/unit/test_json_export_trust.py

# 3. Core software suite (CI-equivalent; excludes benchmark + characterization)
.venv/bin/python -m pytest -q -m "not benchmark and not characterization"

# 4. Full local suite (includes characterization gates + benchmarks default-addopts exclusion)
.venv/bin/python -m pytest -q

# 5. Strict docs build (page not in nav yet is allowed: omitted_files: info)
.venv/bin/mkdocs build --strict

# 6. CLI smoke (installed/source, no network or LLM credentials)
PYTHONPATH=src .venv/bin/python -m pybamm_closed_loop --help
.venv/bin/parallm --version
.venv/bin/parallm doctor
.venv/bin/parallm modes --list

# 7. Version/metadata consistency (must all read the same version after the release bump)
grep -n '^version' pyproject.toml
grep -n '__version__' src/pybamm_closed_loop/__init__.py
grep -n '^version:' CITATION.cff
.venv/bin/python -m pytest -q tests/unit/test_honest_docs.py

# 8. Manifest/hash verification for the two new synthetic artifacts
.venv/bin/python - <<'PY'
import hashlib, json, pathlib
for d in ("results/sensitivity/profiles_weak_params_converged",
          "results/sensitivity/weak_param_protocol_screen"):
    p = pathlib.Path(d)
    m = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
    for name, spec in m["inputs"].items():
        got = hashlib.sha256(pathlib.Path(spec["path"]).read_bytes()).hexdigest()
        assert got == spec["sha256"], (d, name, got)
    for name, expected in m["outputs"].items():
        if name == "manifest.json":
            continue
        got = hashlib.sha256((p / name).read_bytes()).hexdigest()
        assert got == expected, (d, name, got)
    assert m["scope_flags"] == {
        "synthetic_only": True,
        "experimental_validation_claimed": False,
        "identifiability_proven": False,
        "registry_values_written": False,
        "dossier_decisions_changed": False,
    }, (d, m["scope_flags"])
    print("manifest OK:", d)
PY

# 9. Wheel/sdist smoke test in a clean venv (outside repo state; dist/ is gitignored)
.venv/bin/python -m build
WHEEL=$(ls dist/parallm_pybamm-0.2.0b2-*.whl)
CHECK=/tmp/openparallm-wheeltest
rm -rf "$CHECK" && .venv/bin/python -m venv "$CHECK"
"$CHECK/bin/pip" install --no-index --find-links dist "$(basename "$WHEEL")" 2>/dev/null || \
  "$CHECK/bin/pip" install "$WHEEL"
"$CHECK/bin/parallm" --help
"$CHECK/bin/python" -c "import pybamm_closed_loop; print(pybamm_closed_loop.__version__)"
```

Notes:

- Items 1, 5, and 2/3 scope were chosen to match `.github/workflows/ci.yml`
  (`ruff check src/ benchmarks/ tests/`, `pytest -m "not benchmark and not
  characterization"`, `mkdocs build --strict`).
- The `.github/workflows/verify` nightly job uses the same ruff/pytest scope.
- Do not run live LLM evaluations or benchmarks as part of release verification;
  benchmarks (`pytest -m benchmark`) and characterization gates are explicit
  local opt-ins per AGENTS.md.
- `docs/CLI_RELEASE_CHECKLIST.md` currently records 1106 passed / 9 skipped /
  1 xfailed at `550439f` (CPython 3.14.10, 2026-12-31); re-measure after the
  five landed commits rather than copying old counts.

### Planning-time validation performed for this document

- `mkdocs build --strict -d /tmp/opencode/v4-plan-site` was run against the
  new page on 2027-01-01: **PASS** (see execution log/report; the page has no
  broken relative links, and because `mkdocs.yml` sets
  `validation.nav.omitted_files: info`, the page being absent from `nav` is
  informational, not a strict error). `mkdocs.yml` was **not** modified.

## 9. Owner decisions required before release

All are owner actions per `docs/CLI_RELEASE_CHECKLIST.md` and
`docs/DECISION_RECORD_2026-12-13.md`; none has been enacted here.

1. **Approve `0.2.0b2` and the tag `v0.2.0-beta.2`** (D-1), and authorize the
   release-prep bump commit of `pyproject.toml`, `__version__`,
   `CITATION.cff` (`version`, `date-released`), `CHANGELOG.md` (move
   `[Unreleased]` under a dated `0.2.0b2` heading), and `CLI_RELEASE_CHECKLIST.md`
   verification evidence.
2. **Resolve the Python 3.15 / PyBaMM pin conflict:** either (a) cap release
   support and CI at Python 3.10–3.14 and remove/defer the 3.15 CI entry, or
   (b) approve a verified PyBaMM upgrade (≥26.10.1.0 for 3.15; 26.11+ drops
   3.10) with PyBOP/ecosystem lock re-verification and benchmark re-runs.
   Until decided, do not claim 3.15 support.
3. **PyPI credentials and first upload** of `parallm-pybamm==0.2.0b2` (no
   package currently exists on PyPI; D-1 blocked owner action).
4. **Git tag + GitHub release** `v0.2.0-beta.2` (prerelease) using
   `release.yml`; verify attached wheel/sdist and tag↔version check.
5. **Zenodo deposit / DOI and `CITATION.cff` release date; docs deployment**
   via manual `workflow_dispatch` of `.github/workflows/docs.yml`.
6. **Cross-platform smoke test** (Linux already available; macOS and Windows
   terminals outstanding, including redirected output and `NO_COLOR`).
7. **Confirm scope exclusions stay excluded:** no docling/reranker download or
   optional dependency activation (`docs/V0.3_UNSTALL_PLAN.md` §5 Q1),
   `validation/checks.py` default remains frozen (Q2), TEC remains
   simulation-only feasibility with no fitting/validation claim (Q3), V2.5
   stays closed (`D-3`), V2.6 stays experimental/hard-gated, and no P5/P7
   data-dependent claims are made.
8. **Confirm no scientific parameter/dossier/gate/registry value changes** are
   included in the release; `docs/DECISION_RECORD_2026-12-13.md` `D-5`
   (`neg_particle_diffusivity` stays `FIX`/`UNOBSERVABLE` in the committed
   report) and `D-6` (no rejected-value export override) remain in force.

## 10. Release execution steps (only after approval)

1. Owner approves decisions in §9; release-prep commit updates version strings
   and changelog on `main` (never advertise an unpublished version earlier
   than the release commit).
2. Re-run §8 checklist from a clean checkout on the release commit; record
   environment, commit SHA, test counts, and `mkdocs build --strict` result.
3. Tag `v0.2.0-beta.2` and push tag (owner action), publish GitHub prerelease;
   `release.yml` builds sdist/wheel, runs the tag↔version check, and attaches
   assets.
4. Upload `dist/*` to PyPI with owner credentials (`twine upload` or trusted
   publishing configured by owner); verify `pip install parallm-pybamm==0.2.0b2`
   in a fresh environment.
5. Deploy docs via `workflow_dispatch` of `docs.yml` (Pages builds `main`).
6. Update `CITATION.cff` `date-released` if needed, create Zenodo deposit/DOI
   record per project practice (owner action; no DOI verified in this plan).
7. Record cross-platform smoke results and close outstanding checklist items;
   never mutate frozen results, data, registry, dossier, or gate artifacts.

## 11. Exact `mkdocs.yml` nav addition (reported only; not applied)

Insert under the `Roadmap:` section, after the CLI release checklist entry:

```yaml
      - V4 release plan: V4_RELEASE_PLAN.md
```

Full surrounding context:

```yaml
  - Roadmap:
      - Roadmap v0.2: ROADMAP_V0.2.md
      - V2 execution plan: V2_EXECUTION_PLAN.md
      - V2 private v4 benchmark: V2_PRIVATE_V4_BENCHMARK.md
      - V0.3 unstall plan (research proposal): V0.3_UNSTALL_PLAN.md
      - CLI release checklist: CLI_RELEASE_CHECKLIST.md
      - V4 release plan: V4_RELEASE_PLAN.md
```

`mkdocs.yml` was **not** edited by this planning task. The page is reachable
by direct docs path already; adding the nav line at release prep makes it
discoverable.
