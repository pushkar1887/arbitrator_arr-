# CONFAB Stage-A G1 Retrospective Diagnostic

- Confirmation status: **retrospective_diagnostic_only**
- Diagnostic decision: **INSUFFICIENT_EVENTS**
- Directional result: **NOT_CONSISTENT**
- Train labels: `{"HARM": 8, "NEUTRAL": 464, "RESCUE": 28}`
- Evaluation labels: `{"HARM": 43, "NEUTRAL": 1663, "RESCUE": 94}`
- This report cannot establish a confirmatory main-track claim because the evaluation logs have been inspected during redesign.

## Exact Operating Points

| Dataset | System | Family | Policy | Escalation | Accuracy | Rescue | Harm | Net utility |
|---|---|---|---|---:|---:|---:|---:|---:|
| financebench | cross_family_full_arbitration | llama+qwen|arb=llama | never | 0.000 | 0.760 | 0 | 0 | 0.000 |
| financebench | cross_family_full_arbitration | llama+qwen|arb=llama | always | 1.000 | 0.770 | 5 | 4 | -1.000 |
| financebench | cross_family_full_arbitration | llama+qwen|arb=llama | historical_confidence | 0.020 | 0.760 | 0 | 0 | 0.000 |
| financebench | cross_family_full_arbitration | llama+qwen|arb=llama | hard_rules_only | 0.660 | 0.770 | 4 | 3 | -0.500 |
| financebench | cross_family_full_arbitration | llama+qwen|arb=llama | legacy_learned_only | 0.450 | 0.780 | 4 | 2 | 1.000 |
| financebench | cross_family_full_arbitration | llama+qwen|arb=llama | legacy_union | 0.790 | 0.760 | 4 | 4 | -2.000 |
| financebench | full_arbitration | llama | never | 0.000 | 0.670 | 0 | 0 | 0.000 |
| financebench | full_arbitration | llama | always | 1.000 | 0.760 | 11 | 2 | 8.000 |
| financebench | full_arbitration | llama | historical_confidence | 0.030 | 0.660 | 0 | 1 | -1.500 |
| financebench | full_arbitration | llama | hard_rules_only | 0.440 | 0.730 | 8 | 2 | 5.000 |
| financebench | full_arbitration | llama | legacy_learned_only | 0.470 | 0.740 | 9 | 2 | 6.000 |
| financebench | full_arbitration | llama | legacy_union | 0.680 | 0.750 | 10 | 2 | 7.000 |
| financebench | full_arbitration | qwen | never | 0.000 | 0.740 | 0 | 0 | 0.000 |
| financebench | full_arbitration | qwen | always | 1.000 | 0.780 | 6 | 2 | 3.000 |
| financebench | full_arbitration | qwen | historical_confidence | 0.020 | 0.740 | 0 | 0 | 0.000 |
| financebench | full_arbitration | qwen | hard_rules_only | 0.320 | 0.780 | 5 | 1 | 3.500 |
| financebench | full_arbitration | qwen | legacy_learned_only | 0.330 | 0.770 | 4 | 1 | 2.500 |
| financebench | full_arbitration | qwen | legacy_union | 0.510 | 0.780 | 5 | 1 | 3.500 |
| finqa | cross_family_full_arbitration | llama+qwen|arb=llama | never | 0.000 | 0.678 | 0 | 0 | 0.000 |
| finqa | cross_family_full_arbitration | llama+qwen|arb=llama | always | 1.000 | 0.688 | 23 | 18 | -4.000 |
| finqa | cross_family_full_arbitration | llama+qwen|arb=llama | historical_confidence | 0.052 | 0.676 | 0 | 1 | -1.500 |
| finqa | cross_family_full_arbitration | llama+qwen|arb=llama | hard_rules_only | 0.572 | 0.696 | 21 | 12 | 3.000 |
| finqa | cross_family_full_arbitration | llama+qwen|arb=llama | legacy_learned_only | 0.358 | 0.692 | 15 | 8 | 3.000 |
| finqa | cross_family_full_arbitration | llama+qwen|arb=llama | legacy_union | 0.656 | 0.694 | 22 | 14 | 1.000 |
| finqa | full_arbitration | llama | never | 0.000 | 0.646 | 0 | 0 | 0.000 |
| finqa | full_arbitration | llama | always | 1.000 | 0.676 | 29 | 14 | 8.000 |
| finqa | full_arbitration | llama | historical_confidence | 0.048 | 0.648 | 2 | 1 | 0.500 |
| finqa | full_arbitration | llama | hard_rules_only | 0.334 | 0.668 | 19 | 8 | 7.000 |
| finqa | full_arbitration | llama | legacy_learned_only | 0.202 | 0.660 | 13 | 6 | 4.000 |
| finqa | full_arbitration | llama | legacy_union | 0.400 | 0.674 | 23 | 9 | 9.500 |
| finqa | full_arbitration | qwen | never | 0.000 | 0.656 | 0 | 0 | 0.000 |
| finqa | full_arbitration | qwen | always | 1.000 | 0.690 | 20 | 3 | 15.500 |
| finqa | full_arbitration | qwen | historical_confidence | 0.018 | 0.658 | 1 | 0 | 1.000 |
| finqa | full_arbitration | qwen | hard_rules_only | 0.234 | 0.676 | 12 | 2 | 9.000 |
| finqa | full_arbitration | qwen | legacy_learned_only | 0.100 | 0.664 | 5 | 1 | 3.500 |
| finqa | full_arbitration | qwen | legacy_union | 0.268 | 0.682 | 15 | 2 | 12.000 |

## Falsification Boundary

A positive retrospective diagnostic still requires replication on untouched data. An insufficient-events result forbids a standalone harm-prediction or conformal guarantee.
