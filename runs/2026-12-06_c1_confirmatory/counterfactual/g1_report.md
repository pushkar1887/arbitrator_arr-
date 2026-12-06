# CONFAB Stage-A G1 Retrospective Diagnostic

- Confirmation status: **retrospective_diagnostic_only**
- Diagnostic decision: **INSUFFICIENT_EVENTS**
- Directional result: **NOT_CONSISTENT**
- Train labels: `{"HARM": 8, "NEUTRAL": 464, "RESCUE": 28}`
- Evaluation labels: `{"HARM": 91, "NEUTRAL": 6272, "RESCUE": 165}`
- This report cannot establish a confirmatory main-track claim because the evaluation logs have been inspected during redesign.

## Exact Operating Points

| Dataset | System | Family | Policy | Escalation | Accuracy | Rescue | Harm | Net utility |
|---|---|---|---|---:|---:|---:|---:|---:|
| finqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | never | 0.000 | 0.764 | 0 | 0 | 0.000 |
| finqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | always | 1.000 | 0.770 | 34 | 27 | -6.500 |
| finqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | historical_confidence | 0.035 | 0.757 | 1 | 9 | -12.500 |
| finqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | hard_rules_only | 0.508 | 0.769 | 30 | 25 | -7.500 |
| finqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | legacy_learned_only | 0.225 | 0.770 | 21 | 14 | 0.000 |
| finqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | legacy_union | 0.546 | 0.769 | 30 | 25 | -7.500 |
| finqa | full_arbitration | minimax | never | 0.000 | 0.752 | 0 | 0 | 0.000 |
| finqa | full_arbitration | minimax | always | 1.000 | 0.773 | 31 | 7 | 20.500 |
| finqa | full_arbitration | minimax | historical_confidence | 0.009 | 0.751 | 0 | 1 | -1.500 |
| finqa | full_arbitration | minimax | hard_rules_only | 0.186 | 0.760 | 14 | 5 | 6.500 |
| finqa | full_arbitration | minimax | legacy_learned_only | 0.069 | 0.757 | 9 | 3 | 4.500 |
| finqa | full_arbitration | minimax | legacy_union | 0.216 | 0.760 | 14 | 5 | 6.500 |
| finqa | full_arbitration | nemotron | never | 0.000 | 0.744 | 0 | 0 | 0.000 |
| finqa | full_arbitration | nemotron | always | 1.000 | 0.750 | 21 | 15 | -1.500 |
| finqa | full_arbitration | nemotron | historical_confidence | 0.035 | 0.743 | 1 | 3 | -3.500 |
| finqa | full_arbitration | nemotron | hard_rules_only | 0.241 | 0.745 | 13 | 12 | -5.000 |
| finqa | full_arbitration | nemotron | legacy_learned_only | 0.058 | 0.745 | 6 | 5 | -1.500 |
| finqa | full_arbitration | nemotron | legacy_union | 0.251 | 0.745 | 13 | 12 | -5.000 |
| tatqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | never | 0.000 | 0.870 | 0 | 0 | 0.000 |
| tatqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | always | 1.000 | 0.885 | 37 | 22 | 4.000 |
| tatqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | historical_confidence | 0.011 | 0.869 | 1 | 2 | -2.000 |
| tatqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | hard_rules_only | 0.340 | 0.880 | 25 | 15 | 2.500 |
| tatqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | legacy_learned_only | 0.213 | 0.879 | 19 | 10 | 4.000 |
| tatqa | cross_family_full_arbitration | nemotron+minimax|arb=nemotron | legacy_union | 0.366 | 0.880 | 25 | 15 | 2.500 |
| tatqa | full_arbitration | minimax | never | 0.000 | 0.881 | 0 | 0 | 0.000 |
| tatqa | full_arbitration | minimax | always | 1.000 | 0.890 | 22 | 13 | 2.500 |
| tatqa | full_arbitration | minimax | historical_confidence | 0.007 | 0.880 | 0 | 1 | -1.500 |
| tatqa | full_arbitration | minimax | hard_rules_only | 0.093 | 0.884 | 9 | 6 | 0.000 |
| tatqa | full_arbitration | minimax | legacy_learned_only | 0.031 | 0.883 | 3 | 1 | 1.500 |
| tatqa | full_arbitration | minimax | legacy_union | 0.103 | 0.884 | 9 | 6 | 0.000 |
| tatqa | full_arbitration | nemotron | never | 0.000 | 0.862 | 0 | 0 | 0.000 |
| tatqa | full_arbitration | nemotron | always | 1.000 | 0.875 | 20 | 7 | 9.500 |
| tatqa | full_arbitration | nemotron | historical_confidence | 0.013 | 0.862 | 1 | 1 | -0.500 |
| tatqa | full_arbitration | nemotron | hard_rules_only | 0.138 | 0.869 | 12 | 5 | 4.500 |
| tatqa | full_arbitration | nemotron | legacy_learned_only | 0.048 | 0.866 | 7 | 3 | 2.500 |
| tatqa | full_arbitration | nemotron | legacy_union | 0.142 | 0.869 | 12 | 5 | 4.500 |

## Falsification Boundary

A positive retrospective diagnostic still requires replication on untouched data. An insufficient-events result forbids a standalone harm-prediction or conformal guarantee.
