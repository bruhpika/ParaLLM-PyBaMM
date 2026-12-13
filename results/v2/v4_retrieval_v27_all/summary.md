# V2.5 — private v4 condition benchmark

extractor: `mimo-v2.6-flash` @ `https://token-plan-sgp.xiaomimimo.com/v1` (identical across arms; not comparable with the v0.1/v3 numbers, which used a different model)

30 items (PRIVATE fixture, not published), categories: A=9, B=5, C=7, D=3, E=6

discipline: `trace` (split: all); prompt: `v27`

| metric | retrieval_r0 | retrieval_r1 | retrieval_r2 |
|---|---|---|---|
| condition_field_accuracy | 0.571 | 0.548 | 0.552 |
| parameter_value_accuracy | 0.267 | 0.233 | 0.233 |
| parameter_unit_accuracy | 0.400 | 0.400 | 0.433 |
| value_found_rate | 0.267 | 0.233 | 0.233 |
| invented_condition_rate | 0.333 | 0.433 | 0.267 |
| abstention_rate | 0.000 | 0.000 | 0.033 |
| mean_dropped_conditions | 2.667 | 2.667 | 2.700 |
| quote_in_evidence_rate | 0.833 | 0.767 | 0.851 |
| raw_condition_field_accuracy | 0.590 | 0.586 | 0.586 |
| raw_invented_condition_rate | 0.667 | 0.733 | 0.567 |

Per-field accuracy:

| field | retrieval_r0 | retrieval_r1 | retrieval_r2 |
|---|---|---|---|
| chemistry | 0.633 | 0.567 | 0.586 |
| cell | 0.600 | 0.667 | 0.690 |
| format | 0.767 | 0.767 | 0.759 |
| temperature_k | 0.300 | 0.300 | 0.241 |
| soc | 0.533 | 0.567 | 0.586 |
| method | 0.667 | 0.533 | 0.655 |
| protocol | 0.500 | 0.433 | 0.483 |
