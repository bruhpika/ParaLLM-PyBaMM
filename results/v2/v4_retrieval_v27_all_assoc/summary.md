# V2.5 — private v4 condition benchmark

extractor: `unknown` @ `unknown` date `2026-12-13` (identical across arms; not comparable with the v0.1/v3 numbers, which used a different model)

30 items (PRIVATE fixture, not published), categories: A=9, B=5, C=7, D=3, E=6

discipline: `association` (split: all); prompt: `v27`; deterministic post-extraction rules, identical for every arm.

- oracle-located (probe window; NOT a performance upper bound): compact/expanded/v25/v25+ctx locate evidence from the probe; location oracle, not retrieval and not a performance upper bound.
- real retrieval (BM25): query from parameter name/unit only; full-store BM25; no probe, target document or gold condition used.

## Arms (mean +/- std over repeats)

| metric | real retrieval (BM25): retrieval |
|---|---|
| condition_field_accuracy | 0.481 +/- 0.036 |
| parameter_value_accuracy | 0.244 +/- 0.016 |
| parameter_unit_accuracy | 0.400 +/- 0.027 |
| value_found_rate | 0.244 +/- 0.016 |
| invented_condition_rate | 0.089 +/- 0.042 |
| abstention_rate | 0.011 +/- 0.016 |
| mean_dropped_conditions | 8.200 +/- 0.309 |
| quote_in_evidence_rate | 0.817 +/- 0.036 |
| raw_condition_field_accuracy | 0.587 +/- 0.002 |
| raw_invented_condition_rate | 0.656 +/- 0.068 |

## Per condition field (mean +/- std over repeats)

| field | real retrieval (BM25): retrieval |
|---|---|
| chemistry | 0.224 +/- 0.039 |
| cell | 0.471 +/- 0.091 |
| format | 0.527 +/- 0.078 |
| temperature_k | 0.337 +/- 0.023 |
| soc | 0.596 +/- 0.022 |
| method | 0.652 +/- 0.068 |
| protocol | 0.595 +/- 0.028 |

transport errors excluded from scoring: retrieval=0


Per-repeat summaries:

| metric | real retrieval (BM25): retrieval (0) | real retrieval (BM25): retrieval (1) | real retrieval (BM25): retrieval (2) |
|---|---|---|---|
| condition_field_accuracy | 0.471 | 0.529 | 0.443 |
| parameter_value_accuracy | 0.267 | 0.233 | 0.233 |
| parameter_unit_accuracy | 0.400 | 0.367 | 0.433 |
| value_found_rate | 0.267 | 0.233 | 0.233 |
| invented_condition_rate | 0.133 | 0.100 | 0.033 |
| abstention_rate | 0.000 | 0.000 | 0.033 |
| mean_dropped_conditions | 8.633 | 7.933 | 8.033 |
| quote_in_evidence_rate | 0.833 | 0.767 | 0.851 |
| raw_condition_field_accuracy | 0.590 | 0.586 | 0.586 |
| raw_invented_condition_rate | 0.667 | 0.733 | 0.567 |

## Association discipline

Fallback rate = share of candidates whose quote could not be located and which therefore fell back to the evidence-wide trace check (lower is better). Rule counts tally unsupported field decisions.

| tag | fallback rate |
|---|---|
| retrieval_r0 | 0.100 |
| retrieval_r1 | 0.133 |
| retrieval_r2 | 0.092 |

rule counts (unsupported field decisions):

- `not_in_local_scope_chemistry`: 186
- `not_in_local_scope_method`: 155
- `not_in_local_scope_format`: 113
- `not_in_local_scope_cell`: 104
- `explicit_abstention`: 53
- `not_in_local_scope_protocol`: 48
- `not_in_local_scope_soc`: 37
- `not_in_local_scope_temperature_k`: 28
- `quote_unavailable_unsupported`: 23
