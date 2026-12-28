# Decision record — 2026-12-13 (delegated owner decisions)

The owner delegated the open decisions to the assistant ("research the
decisions and choose the best option"). This record lists every open decision,
the options considered, the evidence used, the **chosen option** and how it
was enacted. Anything not enactable without owner credentials is marked
**BLOCKED (owner action)**. The owner can overturn any decision here; the
record exists so that each choice is auditable and reversible.

> **Status reconciliation (2026-12-28).** This is a dated decision record; the
> statements below describe the 2026-12-13 state. Since then: (1) under the
> owner's explicit 2026-12-21 override, a bounded, auditable SYNTHETIC V2.6
> workflow demo landed (`results/v2/closed_loop_demo/`) — V2.5 remains
> **formally closed with its exit criterion unmet** and V2.6 remains
> **hard-gated (D9)**; this is not scientific validation. (2) D-5's "keep
> `MEASURE`" wording describes the dossier at that date; owner decision C
> (conditional `CALIBRATE`) stands with its four prerequisites pending, and the
> committed `results/sensitivity/assembly_lgm50/report.json` records
> `neg_particle_diffusivity` as `FIX` / `UNOBSERVABLE` (rule 10;
> `docs/D_NEG_ACTION_DECISION.md`).
> `TODO.md` is fully closed (2026-12-28).

## D-1. PyPI release version: `0.2.0b2` (not `0.2.0`)

- **Options:** publish as `0.2.0` (final) · publish as `0.2.0b2` · hold.
- **Evidence:** v0.2 scope is not complete — the V2.5 exit criterion is
  formally closed *unmet* (0.398 / 0.067 vs ≥0.5 / 0.000) and V2.6 is not
  started. A `0.2.0` final would misrepresent completeness (scientific honesty
  rules; PEP 440 pre-releases signal exactly this). `0.2.0b1` is already
  tagged (2026-11-27) and the current state contains the trust-layer round,
  the real-retrieval results and rubric v6 — materially different.
- **Chosen:** next PyPI release is **`0.2.0b2`**, keeping the
  `Development Status :: 4 - Beta` classifier until D4 experimental
  validation exists.
- **Enacted:** release prep verified (`docs/CLI_RELEASE_CHECKLIST.md`);
  version strings stay `0.2.0b1` until the release commit so the repository
  never advertises an unpublished version. **BLOCKED (owner action):**
  PyPI credentials + the upload/tag/Zenodo step as one release action.

## D-2. D4 dataset: acquire the TEC candidate for feasibility; keep the Chen2020 author-request path

- **Options:** adopt TEC only · Chen2020 author request only · both · neither.
- **Evidence:** `docs/D4_DATASET_CANDIDATE_TEC.md` (read-only audit): exact
  LG M50, C/10–C/2–1C–2C at 25 °C, BSD-3-Clause, hash-verifiable. Caveats:
  cell temperature rises to 33.9 °C (1C) / 57.7 °C (2C); lot/generation
  equivalence unverified; no GITT block. Chen2020 raw traces remain the only
  direct parameter-set match but availability is unresolved.
- **Chosen:** **both.** The TEC dataset is acquired for **feasibility work
  only** (never as validation claims), and the Chen2020 author request stays
  the primary direct-match path. Nothing may be called calibration or
  validation data before a pre-declared split and protocol exist (rules 8/9).
- **Enacted:** `scripts/fetch_tec_dataset.py` (verify-then-archive against the
  pinned `v1.0` commit `978f8c38…`, 16 files, sha256-pinned), local archive
  `data/experimental/tec_lgm50_2021/` (gitignored raw data), committed manifest
  `data/registry/dataset_tec_lgm50_2021.json`. Next scientific step (new work,
  needs its own approval before fitting): pre-declare a cell-level
  calibration/validation split and run a simulation-only feasibility
  comparison on the isothermal C/10+C/2 subset.

## D-3. V2.5 stays closed (no reopening now)

- **Options:** reopen with evidence-flags/verifier package · stay closed ·
  stay closed + keep the reopen package documented.
- **Evidence:** frozen v27 0.398 / 0.067; dev-only explorations top out at
  0.454–0.457 association (below the 0.5 gate); 7 temperature fields are
  unreachable in the fixture; 3 repeats cannot demonstrate 0.000 false
  extraction in principle; owner's 2026-11-27 "stop here". The real-retrieval
  run (0.573 vs 0.968 value) independently shows the evidence layer is the
  bottleneck, which is an argument for a future, better-scoped attempt — not
  for reopening now.
- **Chosen:** **stay closed.** Reopening is a new milestone requiring explicit
  assignment; the tracked package and open sub-decisions stay in
  `docs/issues/V2.5_exit_criterion_not_met.md`. V2.6 remains hard-gated.
- **Enacted:** already recorded (2026-12-13 closure); nothing further.

## D-4. Graphite-SiOx → LFP transfer (STEP4): demote 4 of 11 to `REVIEW`

- **Options:** keep all 11 `USE`/`FIX` · demote all 11 · demote only measured
  material properties of the SiOx variant.
- **Evidence:** PyBaMM 26.8.0.0 introspection of the installed Prada2013 set:
  it **adopts** `graphite_LGM50_ocp_Chen2020` and
  `graphite_LGM50_electrolyte_exchange_current_density_Chen2020` itself (so
  those two transfer as the target's own parameterisation), but carries its
  **own** Bruggeman coefficient 1.5 (vs candidate 0) and particle diffusivity
  3e-15 m2.s-1 (vs candidate 3.3e-14). A SiOx-doped graphite is a different
  active material from plain graphite.
- **Chosen:** demote `neg_activation_energy`, `neg_bruggeman_electrode`,
  `neg_particle_diffusivity`, `neg_reaction_rate` to `REVIEW` on the LFP
  target; keep `neg_electrode_ocp` + `neg_exchange_current_density` `USE`
  (target set borrows exactly these functions); keep the zero-assumptions
  (`contact_resistance`, `neg_entropic_change`, `…lam_factor`) and topology
  (`number_of_cells…`, `number_of_electrodes…`) at `FIX`. LG M50 target
  unchanged.
- **Enacted:** rubric **v6** build-material transfer rule
  (`assembly/lexicon.py::BUILD_MATERIAL_VARIANT_PARAMETERS`,
  `rubric.py::stated_transfer_matches`; escalated via the v4 `_final_decision`
  mechanism). LFP counts: FIX 14→12, USE 7→5, REVIEW 66→70. v5 stays
  reproducible via `--rubric-version rubric-v5`. Tests:
  `tests/unit/test_siox_variant_transfer.py`. Full rationale in
  `docs/STEP4_TRANSFER_REVIEW.md`.

## D-5. `D_neg` action: keep `MEASURE` until all four gates

- **Options:** upgrade to `CALIBRATE` now · keep `MEASURE` · keep `MEASURE`
  and tighten the gate record.
- **Evidence:** the 2026-11-27 decision was already "option C, conditional
  CALIBRATE"; the dossier action stays `MEASURE` until the four gates are
  recorded (rule 10). Gates: licensed §2.7 GITT dataset, synthetic joint
  recovery, closed profile, pre-declared split. The TEC dataset has **no GITT
  block**, so gate 1 cannot close from D-2.
- **Chosen:** **keep `MEASURE`.** No change; the conditional upgrade is not
  triggered by anything in this decision round.
- **Enacted:** nothing to change; `docs/D_NEG_ACTION_DECISION.md` stands.

## D-6. `REJECTED` export override: none, ever

- **Options:** keep skip-with-reason only · add `--include-rejected` with
  loud labelling · allow override for debugging.
- **Evidence:** current code skips `GATE_REJECTED` / `VALIDATION_REJECTED`
  with a recorded reason and no override flag exists (export.py). Rules 6 and
  10 forbid silently substituting or shipping rejected values; a rejected
  value must never reach `pybamm.ParameterValues`. The JSON report already
  shows rejected entries for debugging.
- **Chosen:** **no override, ever.** Skip-with-reason is the terminal
  behaviour; the PyBaMM overlay contains only human-approved values.
- **Enacted:** documented in `docs/JSON_EXPORT_TRUST_MODEL.md` (the "override
  is an open decision" row is now closed); no code change needed.

## D-7. Ratified as previously decided (no change)

| Decision | Status | Reference |
|---|---|---|
| `current_function` USE→REVIEW on LFP (stays USE on LG M50) | ratified (rubric v5) | `docs/STEP4_TRANSFER_REVIEW.md` |
| Git history retained; no purge | ratified | CHANGELOG 2026-11-20 owner decisions |
| PyBOP pinned to 26.10 (26.12 changed `Dataset` internals) | ratified | `pyproject.toml`, `docs/INSTALLATION.md` |
| V2.5 formally closed with criterion unmet; V2.6 hard-gated | ratified | `docs/issues/V2.5_exit_criterion_not_met.md` |

## What remains genuinely owner-blocked

1. PyPI credentials + upload of `0.2.0b2` (D-1), with the git tag and Zenodo
   deposit as one release action.
2. macOS / Windows smoke test (only Linux available in this environment).
3. The Chen2020 author request itself (correspondence is an owner action).
4. Any decision to start *fitting* on real data: that needs the pre-declared
   split/protocol first and is new scientific work, not covered by this
   record.
