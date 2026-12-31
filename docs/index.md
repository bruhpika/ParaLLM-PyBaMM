# PARALLM

LLM-assisted, provenance-grounded parameterization for PyBaMM.

PARALLM's unit of work is the **per-parameter dossier**: literature evidence ->
applicability/conflict assembly -> dossier with a mandatory human approval gate
-> observability-based CALIBRATE/FIX/MEASURE decisions. The LLM reads evidence
and proposes; it never decides values.

## Start here

<div class="pl-card-grid">
  <a class="pl-card" href="QUICKSTART/">
    <span class="pl-card__label">Quickstart</span>
    <span class="pl-card__hint">First end-to-end run</span>
  </a>
  <a class="pl-card" href="INSTALLATION/">
    <span class="pl-card__label">Installation</span>
    <span class="pl-card__hint">Environment and dependencies</span>
  </a>
  <a class="pl-card" href="CLI/">
    <span class="pl-card__label">CLI guide</span>
    <span class="pl-card__hint">Commands, statuses and error codes</span>
  </a>
  <a class="pl-card" href="BENCHMARK_RESULTS/">
    <span class="pl-card__label">Benchmark results</span>
    <span class="pl-card__hint">Committed scientific results</span>
  </a>
</div>

## Scientific stance

!!! note "Scientific stance"
    Every number in the results sections comes from a committed file under
    `results/`. Synthetic recovery is not experimental validation; a successful
    optimization is not parameter identifiability. See
    [Scientific limitations](SCIENTIFIC_LIMITATIONS.md).

V2.5 is formally closed with the exit criterion unmet; V2.6 remains
hard-gated on V2.5 (D9), but a bounded, auditable SYNTHETIC demo landed under
the owner's 2026-12-21 override — a software/workflow audit only, not
scientific validation. See the
[V2.5 closure record](issues/V2.5_exit_criterion_not_met.md).

## Current records

- [Sensitivity study](SENSITIVITY_STUDY.md) — §7.3 documents the first
  human-approved LG M50 export (82 values: 9 `USE` + 73 `FIX`; 14 `CALIBRATE`
  excluded) and §12.5 documents the exact-protocol convergence gate:
  default mesh unconverged, pre-declared `rp_480` mesh `MESH_CONVERGED`
  (13/13 pass, EIS mesh-only), prerequisite P2 met, and the T2 five-seed
  stage-specific converged fit completed (4/14 `CALIBRATE` within 10 %, 8/14
  within 25 % on the common intersection across all 5 seeds). All synthetic
  diagnostics; no identifiability or experimental validation claimed.
- [Diffusivity action decision](D_NEG_ACTION_DECISION.md) — owner decision C
  (conditional `CALIBRATE`) stands with its four prerequisites pending; under
  rule 10 the committed `results/sensitivity/assembly_lgm50/report.json`
  records `FIX` / `UNOBSERVABLE`, unchanged.
- [Roadmap v0.2](ROADMAP_V0.2.md) and
  [V2 execution plan](V2_EXECUTION_PLAN.md) — milestone status and D9 hard-gate
  context, including the recorded 2026-12-21 owner override.

<div class="pl-next">next: parallm doctor</div>
