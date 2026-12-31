# CLI capability matrix

Status: derived from direct source inspection on 2026-11-23 (not from
documentation claims). The `parallm` CLI exposes only capabilities in the first
two categories. Scientific algorithms are never reimplemented in command
handlers.

## Fully implemented (library-level, safe to expose)

| Capability | Public API | CLI exposure |
|---|---|---|
| Document ingestion (text, PDF) | `literature.ingest.DocumentStore.ingest_text/ingest_pdf` | `extract` (PDF/text file or directory of them) |
| BM25 retrieval + RAG context | `literature.index.build_index`, `literature.retrieval.build_rag_context` | `extract` (internal step) |
| Extraction: offline deterministic + opt-in OpenAI-compatible LLM | `literature.extraction.run_extraction`, `OfflineDeterministicExtractor`, `OpenAICompatibleClient` | `extract` (offline default; LLM only with explicit `--live`) |
| Extraction schema validation | `registry.model.validate_extraction_schema` | `validate`, `extract` |
| Deterministic scientific checks | `validation.checks.review_candidate` and its individual checks | `validate` |
| Units canonicalisation | `registry.units.to_canonical`, `dimension_of` | `validate`, `explain` (via checks) |
| Evidence windows, conditions, quote verification | `literature.evidence.*` | `evidence`, `explain`, `assemble` (verification) |
| Registry (append-first, revisioned) | `registry.store.RegistryStore` | `evidence`, `explain`, `export` (read-only) |
| Dossiers, rubric, conflict resolution, traceability, human gate | `assembly.*` | `assemble`, `explain` |
| Observability join | `assembly.observability.load_observability` | `assemble` |
| PyBaMM baseline simulation | `pybamm_engine.run`, `BaselineRunConfig.from_yaml` | `simulate` |
| Synthetic fitting + identifiability | `calibration.fitting.*`, `calibration.synthetic.*`, `calibration.identifiability.*` | `calibrate synthetic` (synthetic only) |
| Approved-only PyBaMM export | `assembly.AssemblyReport.pybamm_export(gate)` | `export` |

## Partially implemented (must be surfaced with limitations)

| Capability | Limitation |
|---|---|
| Experimental-condition extraction | Weak recall; offline extractor emits `temperature=None` / `cell_config=UNRESOLVED`; `condition_completeness` metric is 0.0 in offline reports. CLI renders `NOT CHECKED`/`UNRESOLVED`, never a pass. |
| Direct PyBaMM API containment | All `src/pybamm_closed_loop/` modules outside `pybamm_engine/` now route PyBaMM calls through `pybamm_engine` wrappers (enforced by `tests/unit/test_pybamm_containment.py`); benchmark scripts under `benchmarks/` may still call PyBaMM directly. |
| Export | Registry/assembly export is a dict of approved values. `parallm export` writes a JSON artifact and an optional PyBaMM overlay validated against installed names; it does **not** generate a Python module. (A separate assembly-produced `results/sensitivity/assembly_lgm50/lgm50_approved_parameters.py` is a static human-approved artifact, not CLI output.) |
| Diagnostics | No `diagnostics` package exists; `parallm doctor` is implemented in the CLI with stdlib-only checks. |

## Not implemented (must not be exposed as operational commands)

| Capability | Evidence |
|---|---|
| Real-data calibration / fitting | `docs/REAL_DATA_FITTING_FEASIBILITY.md:3` explicitly recommends against it. |
| DOI / URL / online document acquisition | Only local text/PDF ingestion exists; `scripts/fetch_chen2020.py` requires an owner-supplied hash-verified PDF. |
| Closed-loop orchestration (bounded) | `closed_loop/` implements diagnosis/evidence requests/reviewed recalibration requests/hash-chained log; `parallm loop` runs a bounded SYNTHETIC demo. No registry writes; V2.5 remains closed-unmet (owner override recorded). |
| Automatic registry writes from extraction | Scientific rule 10; proposals require deterministic validation and explicit human approval. |
| Fine-tuning / online LLM for basic commands | Explicitly out of scope; help, version and doctor are fully offline. |
