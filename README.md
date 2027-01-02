<div align="center">

# PARALLM

**Provenance-grounded parameter assembly for PyBaMM**

[![CI](https://github.com/bruhpika/ParaLLM-PyBaMM/actions/workflows/ci.yml/badge.svg)](https://github.com/bruhpika/ParaLLM-PyBaMM/actions/workflows/ci.yml)
[![Docs](https://github.com/bruhpika/ParaLLM-PyBaMM/actions/workflows/docs.yml/badge.svg)](https://github.com/bruhpika/ParaLLM-PyBaMM/actions/workflows/docs.yml)
[![PyPI](https://img.shields.io/pypi/v/parallm-pybamm)](https://pypi.org/project/parallm-pybamm/)
[![Python](https://img.shields.io/pypi/pyversions/parallm-pybamm)](https://pypi.org/project/parallm-pybamm/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[Documentation](https://bruhpika.github.io/ParaLLM-PyBaMM/) · [Quickstart](docs/QUICKSTART.md) · [CLI guide](docs/CLI.md) · [Results](docs/BENCHMARK_RESULTS.md)

</div>

PARALLM is a research prototype for building reviewable PyBaMM parameter sets from literature evidence. It turns extracted evidence into per-parameter dossiers with provenance, applicability/conflict decisions, and an explicit human-approval gate before export. LLM components interpret evidence; deterministic code handles validation and export eligibility.

> **Status:** Research prototype (`v0.2.0b1`, pre-release). No independent experimental validation is claimed. Automated assembly is proven end to end only on a synthetic fixture; on real papers the offline extractor remains incomplete and may abstain rather than emit ungrounded values.

<p align="center">
  <img src="docs/assets/parallm-evidence.gif" alt="PARALLM evidence inspection CLI" width="760">
</p>

## What it does

- **Evidence extraction with provenance** — extracts candidate parameter values with units, verbatim quotes, locators, and stated conditions. Deterministic checks do not silently invent or substitute values.
- **Applicability and conflict assembly** — scores candidates against a target cell specification, classifies conflicts, and records which rules fired.
- **Per-parameter dossiers** — produces JSON/Markdown dossiers and an approved-only PyBaMM export. Registry writes require deterministic validation and explicit human approval.
- **Observability-aware actions** — joins recorded sensitivity/FIM/Sobol artifacts to label parameters as `CALIBRATE`, `FIX`, or `MEASURE` where evidence supports it; parameters outside recorded protocols remain `not_assessed`.
- **CLI workflow** — `parallm` provides `init`, `doctor`, `extract`, `validate`, `evidence`, `promote`, `assemble`, `resolve`, `calibrate`, `export`, and `simulate` commands with machine-readable JSON output.

```mermaid
flowchart LR
  A[Literature evidence] --> B[Extract + provenance]
  B --> C[Deterministic validation]
  C --> D[Applicability / conflict assembly]
  D --> E[Per-parameter dossier]
  E --> F{Human approval gate}
  F -->|approved| G[PyBaMM export]
  F -->|not approved| H[No export]
```

## Install

Package name: `parallm-pybamm` (import: `pybamm_closed_loop`). Core supports Python 3.10–3.14; ecosystem extras are verified on Python 3.10–3.12.

```bash
pip install parallm-pybamm
```

Optional ecosystem extras (PyBOP / PyProBE-Data / SALib / pypdf / polars):

```bash
pip install "parallm-pybamm[ecosystem]"
```

For source installs, lockfiles, and environment details, see [Installation](docs/INSTALLATION.md).

## Quickstart

```bash
pip install parallm-pybamm
parallm --version
parallm init --workspace ./battery-research
parallm doctor
```

Assemble dossiers from the included example target/registry (run from a repository checkout):

```bash
git clone https://github.com/bruhpika/ParaLLM-PyBaMM.git
cd ParaLLM-PyBaMM
pip install -e ".[dev]"
parallm assemble \
  --target configs/v2/target_lgm50.yaml \
  --registry data/registry/registry.json \
  --out reports/assembly \
  --documents data/raw_documents \
  --p2-results results/p2
```

Without `--gate`, the approved export is empty by design. Add `--gate` only after recording explicit human approvals. See [Quickstart](docs/QUICKSTART.md) and [CLI guide](docs/CLI.md) for the full workflow.

## Results snapshot

Numbers below are from committed artifacts under `results/`; see [Benchmark results](docs/BENCHMARK_RESULTS.md) for full context.

- **Applicability assembly:** 0.958 decision match on 24 cases reviewed by the project owner (`results/v2/applicability/summary.md`); descriptive, not a multi-reviewer study.
- **Real-retrieval LLM arm (v3, 3 repeats):** value extraction 0.573 ± 0.037, provenance 0.605 ± 0.012, false extraction 0.137 ± 0.016 (`results/real_retrieval/REPORT.md`); this is a public benchmark run, not a blind held-out estimate.
- **Oracle-located control (same benchmark):** value extraction 0.968 ± 0.001, but evidence windows were centred on the answer; this is not real-retrieval performance.
- **Synthetic end-to-end validation:** held-out RMSE improved for the positive control and not for the negative control across 5/5 seeds (`results/v2/synthetic_validation/summary.md`); synthetic diagnostic only.

## Limitations

- No independent experimental validation. Synthetic recovery is not experimental validation, and a successful optimization does not prove identifiability.
- Real-data fitting claims are blocked until eligible, licensed, disjoint calibration/validation data is audited.
- Observability labels cover only protocols recorded in `results/p2/`; unobserved parameters remain `not_assessed`.
- The private v4 corpus/results are not published; public numbers cannot be reproduced externally from those artifacts.
- Experimental-condition extraction remains weak on the public v3 real-retrieval run; see [Scientific limitations](docs/SCIENTIFIC_LIMITATIONS.md).

## Documentation

- [Docs site](https://bruhpika.github.io/ParaLLM-PyBaMM/)
- [Installation](docs/INSTALLATION.md)
- [Quickstart](docs/QUICKSTART.md)
- [CLI guide](docs/CLI.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Scientific limitations](docs/SCIENTIFIC_LIMITATIONS.md)
- [Benchmark results](docs/BENCHMARK_RESULTS.md)
- [Data provenance](docs/DATA_PROVENANCE.md)

## Repository layout

| Path | Purpose |
|---|---|
| `src/pybamm_closed_loop/` | Engine, CLI, and deterministic decision layers |
| `docs/` | Documentation source (MkDocs) |
| `benchmarks/` / `configs/` / `scripts/` | Reproducible experiments and run configurations |
| `results/` | Committed scientific artifacts and summaries |
| `data/raw_documents/` | Provenance-tracked source documents |
| `tests/` | Software-correctness tests |

## AI assistance disclosure

AI assistance was used for the reported extraction-benchmark LLM arms (`mimo-v2.6-flash`, OpenAI-compatible, evidence interpretation only) and for code/documentation editing in this repository with an OpenCode AI agent; no LLM-generated value, source, or label was accepted as scientific evidence without deterministic checks and explicit human approval (details: [Scientific limitations](docs/SCIENTIFIC_LIMITATIONS.md)).

## Data and license

The MIT [LICENSE](LICENSE) covers PARALLM code only. Third-party documents and datasets retain their original licenses and terms; see [Data provenance](docs/DATA_PROVENANCE.md).

## Citation

If you use PARALLM in research, please cite the software metadata in [`CITATION.cff`](CITATION.cff) (current release: `v0.2.0b1`).

## Maintainer

**Harshith Bhardwaz Kenkary** ([@bruhpika](https://github.com/bruhpika), harshithkenkary@gmail.com)
