# PARALLM

**Provenance-grounded parameter assembly for PyBaMM.**

PARALLM is a research prototype that turns literature evidence into reviewable PyBaMM parameter sets. Each parameter is tracked as a dossier with provenance, applicability/conflict decisions, observability context, and an explicit human-approval gate before export. LLM components interpret evidence; deterministic code handles validation and export eligibility.

> **Status:** Research prototype (`v0.2.0b1`, pre-release). No independent experimental validation is claimed.

## Get started

<div class="pl-card-grid">
  <a class="pl-card" href="QUICKSTART/">
    <span class="pl-card__label">Quickstart</span>
    <span class="pl-card__hint">First end-to-end run</span>
  </a>
  <a class="pl-card" href="INSTALLATION/">
    <span class="pl-card__label">Installation</span>
    <span class="pl-card__hint">PyPI, source, and pinned environments</span>
  </a>
  <a class="pl-card" href="CLI/">
    <span class="pl-card__label">CLI guide</span>
    <span class="pl-card__hint">Commands, statuses, and error codes</span>
  </a>
  <a class="pl-card" href="BENCHMARK_RESULTS/">
    <span class="pl-card__label">Benchmark results</span>
    <span class="pl-card__hint">Committed scientific artifacts</span>
  </a>
</div>

## Install

```bash
pip install parallm-pybamm
parallm --version
```

See [Installation](INSTALLATION.md) for ecosystem extras, lockfiles, and source installs.

## Scientific stance

!!! note "Evidence and limits"
    Every reported number is backed by a committed artifact under `results/`. Synthetic recovery is not experimental validation, and a successful optimization does not prove parameter identifiability. See [Scientific limitations](SCIENTIFIC_LIMITATIONS.md).

## Key references

- [Benchmark results](BENCHMARK_RESULTS.md) — committed extraction, assembly, and synthetic-validation summaries.
- [Sensitivity study](SENSITIVITY_STUDY.md) — observability evidence and approved-export records.
- [Scientific validation](SCIENTIFIC_VALIDATION.md) — validation scope and evidence boundaries.
- [Data provenance](DATA_PROVENANCE.md) — source-document terms and acquisition records.
- [Architecture](ARCHITECTURE.md) — system design and module boundaries.

<div class="pl-next">next: parallm doctor</div>
