# V2.6 Closed-Loop Demo (SYNTHETIC)

This folder is an auditable V2.6 closed-loop demonstration over **5 parameters**.
It is labelled **SYNTHETIC** where synthetic fitting/approvals are used.

## Owner gate override (recorded)

V2.5 exit criterion remains **NOT MET** and V2.5 is formally closed-unmet
(frozen v27 0.398 / 0.067 vs >= 0.5 / 0.000). V2.6 was hard-gated on V2.1-V2.5.
The project owner explicitly instructed proceeding with V2.6 implementation/demo
(message: "v2.5 is hard u go with v2.6..." / 2026-12-21). This demo exists under
that explicit owner override; it does **not** change V2.5 status, thresholds, or
frozen benchmark results.

## What was run

- Assembly: `configs/v2/target_lgm50.yaml` + `data/registry/registry.json` + local
  `data/literature_store/` documents + `results/p2` observability artifacts.
- Loop: 5 parameters, deterministic offline evidence retrieval/extraction/validation,
  and **SYNTHETIC** recalibration (PyBOP adapter, Chen2020 DFN, 1C 900 s synthetic
  discharge, noise sigma 0.001 V, seed 20261127, maxiter 40) for the two observable
  volume-fraction parameters.
- Approvals used for recalibration execution were **SYNTHETIC_DEMO_APPROVER** labels
  (not real scientific approval).

## Replay / verify

```bash
.venv/bin/python - <<'PY'
from pybamm_closed_loop.closed_loop.log import IterationLog
log = IterationLog('results/v2/closed_loop_demo/loop/iteration_log.jsonl')
print(log.verify())
print(len(log.replay()), 'events')
PY
```

## Limitations

- Synthetic recovery is not experimental validation (AGENTS rule 8).
- Recalibration results do not prove identifiability (rule 7).
- No registry values were written; evidence/recalibration outputs are proposals.
- Offline deterministic extractor produced no accepted evidence candidates for
  some parameters; this is reported, not hidden.
