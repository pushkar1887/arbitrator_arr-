# E0: escalation-target fragility (retrospective, zero API calls)

Rows: 1800 exhaustive full-arbitration rows from Stage A. Status: diagnostic only.

## Label sensitivity: grader x baseline tie-break (reference = supported, tie->A)

| Arm | A-default share | Grader | Tie | Rescue | Harm | J(rescue) | J(harm) | U(1.5) |
|---|---:|---|---|---:|---:|---:|---:|---:|
| financebench/llama | 0.81 | supported | A | 11 | 2 | 1.00 | 1.00 | +8.0 |
| financebench/llama | 0.81 | supported | B | 12 | 2 | 0.64 | 1.00 | +9.0 |
| financebench/llama | 0.81 | value | A | 4 | 2 | 0.36 | 0.33 | +1.0 |
| financebench/llama | 0.81 | value | B | 5 | 2 | 0.14 | 0.33 | +2.0 |
| financebench/llama+qwen|arb=llama | 0.31 | supported | A | 5 | 4 | 1.00 | 1.00 | -1.0 |
| financebench/llama+qwen|arb=llama | 0.31 | supported | B | 5 | 4 | 0.43 | 1.00 | -1.0 |
| financebench/llama+qwen|arb=llama | 0.31 | value | A | 2 | 2 | 0.40 | 0.50 | -1.0 |
| financebench/llama+qwen|arb=llama | 0.31 | value | B | 3 | 2 | 0.00 | 0.50 | +0.0 |
| financebench/qwen | 0.74 | supported | A | 6 | 2 | 1.00 | 1.00 | +3.0 |
| financebench/qwen | 0.74 | supported | B | 7 | 1 | 0.86 | 0.50 | +5.5 |
| financebench/qwen | 0.74 | value | A | 3 | 1 | 0.50 | 0.50 | +1.5 |
| financebench/qwen | 0.74 | value | B | 4 | 0 | 0.43 | 0.00 | +4.0 |
| finqa/llama | 0.86 | supported | A | 29 | 14 | 1.00 | 1.00 | +8.0 |
| finqa/llama | 0.86 | supported | B | 30 | 11 | 0.28 | 0.39 | +13.5 |
| finqa/llama | 0.86 | value | A | 23 | 13 | 0.79 | 0.80 | +3.5 |
| finqa/llama | 0.86 | value | B | 25 | 12 | 0.26 | 0.24 | +7.0 |
| finqa/llama+qwen|arb=llama | 0.26 | supported | A | 23 | 18 | 1.00 | 1.00 | -4.0 |
| finqa/llama+qwen|arb=llama | 0.26 | supported | B | 23 | 22 | 0.64 | 0.67 | -10.0 |
| finqa/llama+qwen|arb=llama | 0.26 | value | A | 21 | 15 | 0.83 | 0.74 | -1.5 |
| finqa/llama+qwen|arb=llama | 0.26 | value | B | 23 | 18 | 0.59 | 0.50 | -4.0 |
| finqa/qwen | 0.69 | supported | A | 20 | 3 | 1.00 | 1.00 | +15.5 |
| finqa/qwen | 0.69 | supported | B | 19 | 5 | 0.44 | 0.60 | +11.5 |
| finqa/qwen | 0.69 | value | A | 19 | 4 | 0.77 | 0.75 | +13.0 |
| finqa/qwen | 0.69 | value | B | 18 | 6 | 0.36 | 0.50 | +9.0 |

## Events whose answer value did not change (supported grader, tie->A)

| Arm | Rescues | of which value unchanged | Harms | of which value unchanged |
|---|---:|---:|---:|---:|
| financebench/llama | 11 | 5 | 2 | 0 |
| financebench/llama+qwen|arb=llama | 5 | 2 | 4 | 1 |
| financebench/qwen | 6 | 3 | 2 | 0 |
| finqa/llama | 29 | 3 | 14 | 2 |
| finqa/llama+qwen|arb=llama | 23 | 2 | 18 | 3 |
| finqa/qwen | 20 | 2 | 3 | 0 |

## Best rescue signal by grader (tie-grouped AP lift)

| Arm | Best (supported) | Best (value) | Bootstrap 95% CI of lift difference |
|---|---|---|---|
| financebench/llama | numeric_relative_diff | answer_dissimilarity | supported: [-0.90, +2.66]; value: [-10.11, +9.29] |
| financebench/llama+qwen|arb=llama | answer_dissimilarity | answer_dissimilarity | same signal |
| financebench/qwen | hard_rule_fired | legacy_conflict_score | supported: [-1.78, +2.70]; value: [-11.43, +2.23] |
| finqa/llama | numeric_relative_diff | answer_dissimilarity | supported: [-1.85, +2.63]; value: [-3.45, +1.10] |
| finqa/llama+qwen|arb=llama | legacy_conflict_score | legacy_conflict_score | same signal |
| finqa/qwen | legacy_conflict_score | legacy_conflict_score | same signal |

## Spurious share of observed rescues under symmetric per-answer grader error

| Arm | true rescue rate | eps | spurious (independent) | spurious (identical pairs protected) |
|---|---:|---:|---:|---:|
| financebench/llama | 0.110 | 0.01 | 0.07 | 0.01 |
| financebench/llama | 0.110 | 0.025 | 0.17 | 0.03 |
| financebench/llama | 0.110 | 0.05 | 0.29 | 0.06 |
| financebench/llama | 0.110 | 0.1 | 0.47 | 0.13 |
| financebench/llama | 0.110 | 0.165 | 0.61 | 0.20 |
| financebench/llama+qwen|arb=llama | 0.050 | 0.01 | 0.15 | 0.04 |
| financebench/llama+qwen|arb=llama | 0.050 | 0.025 | 0.32 | 0.11 |
| financebench/llama+qwen|arb=llama | 0.050 | 0.05 | 0.49 | 0.20 |
| financebench/llama+qwen|arb=llama | 0.050 | 0.1 | 0.67 | 0.34 |
| financebench/llama+qwen|arb=llama | 0.050 | 0.165 | 0.78 | 0.48 |
| financebench/qwen | 0.060 | 0.01 | 0.13 | 0.03 |
| financebench/qwen | 0.060 | 0.025 | 0.28 | 0.07 |
| financebench/qwen | 0.060 | 0.05 | 0.45 | 0.14 |
| financebench/qwen | 0.060 | 0.1 | 0.63 | 0.25 |
| financebench/qwen | 0.060 | 0.165 | 0.75 | 0.38 |
| finqa/llama | 0.058 | 0.01 | 0.14 | 0.03 |
| finqa/llama | 0.058 | 0.025 | 0.29 | 0.08 |
| finqa/llama | 0.058 | 0.05 | 0.45 | 0.15 |
| finqa/llama | 0.058 | 0.1 | 0.64 | 0.27 |
| finqa/llama | 0.058 | 0.165 | 0.76 | 0.40 |
| finqa/llama+qwen|arb=llama | 0.046 | 0.01 | 0.17 | 0.05 |
| finqa/llama+qwen|arb=llama | 0.046 | 0.025 | 0.34 | 0.11 |
| finqa/llama+qwen|arb=llama | 0.046 | 0.05 | 0.51 | 0.20 |
| finqa/llama+qwen|arb=llama | 0.046 | 0.1 | 0.69 | 0.35 |
| finqa/llama+qwen|arb=llama | 0.046 | 0.165 | 0.80 | 0.50 |
| finqa/qwen | 0.040 | 0.01 | 0.19 | 0.03 |
| finqa/qwen | 0.040 | 0.025 | 0.38 | 0.07 |
| finqa/qwen | 0.040 | 0.05 | 0.56 | 0.13 |
| finqa/qwen | 0.040 | 0.1 | 0.73 | 0.24 |
| finqa/qwen | 0.040 | 0.165 | 0.82 | 0.36 |

## Evaluator certification (Wilson 95% CI)

| Audit | Agreement | 95% CI | Upper bound on error rate |
|---|---:|---|---:|
| numeric_dev_audit_rescore | 38/40 = 0.950 | [0.835, 0.986] | 0.165 |
| qualitative_final_verdict | 11/15 = 0.733 | [0.480, 0.891] | 0.520 |
| qualitative_evidence | 13/15 = 0.867 | [0.621, 0.963] | 0.379 |
