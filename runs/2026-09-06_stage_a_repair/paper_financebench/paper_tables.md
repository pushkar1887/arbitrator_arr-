# CONFAB Paper Tables

## Overall Automatic Supported-Correctness Screen / Cost / Latency
| Dataset | System | Family | Threshold | N | Automatic Supported-Correct Screen % | Numeric % | Evidence Supported % | Avg Tokens | Avg Latency | P95 Latency | Escalation % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| financebench | confab | llama | balanced | 100 | 77.0 | 81.0 | 93.0 | 6696 | 49.953 | 210.245 | 64.0 |
| financebench | confab | qwen | balanced | 100 | 83.0 | 84.0 | 94.0 | 6553 | 28.379 | 54.505 | 50.0 |
| financebench | confidence_only_routing | llama | balanced | 100 | 67.0 | 77.0 | 88.0 | 5025 | 40.096 | 139.118 | 4.0 |
| financebench | confidence_only_routing | qwen | balanced | 100 | 75.0 | 82.0 | 88.0 | 5033 | 36.730 | 53.085 | 1.0 |
| financebench | cross_family_confab | llama+qwen\|arb=llama | balanced | 100 | 78.0 | 84.0 | 92.0 | 7174 | 48.532 | 139.926 | 80.0 |
| financebench | cross_family_full_arbitration | llama+qwen\|arb=llama | balanced | 100 | 77.0 | 83.0 | 91.0 | 7640 | 50.074 | 100.080 | 100.0 |
| financebench | full_arbitration | llama | balanced | 100 | 76.0 | 81.0 | 92.0 | 7734 | 58.752 | 159.416 | 100.0 |
| financebench | full_arbitration | qwen | balanced | 100 | 78.0 | 82.0 | 93.0 | 8143 | 42.685 | 79.140 | 100.0 |
| financebench | random_budget_matched | llama | balanced | 100 | 68.0 | 76.0 | 89.0 | 5859 | 46.878 | 177.867 | 36.0 |
| financebench | random_budget_matched | qwen | balanced | 100 | 78.0 | 83.0 | 88.0 | 6069 | 36.012 | 59.873 | 36.0 |
| financebench | self_check | llama | balanced | 100 | 74.0 | 81.0 | 91.0 | 4287 | 53.427 | 130.724 | 0.0 |
| financebench | self_check | qwen | balanced | 100 | 78.0 | 83.0 | 89.0 | 4682 | 49.833 | 68.850 | 0.0 |
| financebench | self_consistency_k3 | llama | balanced | 100 | 64.0 | 74.0 | 85.0 | 7428 | 81.052 | 246.678 | 0.0 |
| financebench | self_consistency_k3 | qwen | balanced | 100 | 69.0 | 80.0 | 86.0 | 7849 | 75.591 | 93.661 | 0.0 |
| financebench | single_rag | llama | balanced | 100 | 69.0 | 79.0 | 87.0 | 2584 | 31.062 | 90.975 | 0.0 |
| financebench | single_rag | qwen | balanced | 100 | 74.0 | 81.0 | 85.0 | 2596 | 14.973 | 33.807 | 0.0 |

## CONFAB Tradeoffs
| Dataset | Family | Threshold | Gap vs Full % | Token Savings % | Gain vs Single % | Token Mult. |
| --- | --- | --- | --- | --- | --- | --- |
| financebench | llama | balanced | -1.0 | 13.4 | n/a | n/a |
| financebench | qwen | balanced | -5.0 | 19.5 | n/a | n/a |

## Complementarity Diagnostics
| Dataset | System | Family | Threshold | N | A/B Complementarity % | Wrong Agreement % | Auto Net Rescue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| financebench | confab | llama | balanced | 100 | 18.0 | 28.0 | 21 |
| financebench | confab | qwen | balanced | 100 | 7.0 | 23.0 | 12 |
| financebench | confidence_only_routing | llama | balanced | 100 | 19.0 | 28.0 | 9 |
| financebench | confidence_only_routing | qwen | balanced | 100 | 8.0 | 23.0 | 4 |
| financebench | cross_family_confab | llama+qwen\|arb=llama | balanced | 100 | 20.0 | 21.0 | 15 |
| financebench | cross_family_full_arbitration | llama+qwen\|arb=llama | balanced | 100 | 18.0 | 22.0 | 14 |
| financebench | full_arbitration | llama | balanced | 100 | 12.0 | 31.0 | 18 |
| financebench | full_arbitration | qwen | balanced | 100 | 8.0 | 24.0 | 8 |
| financebench | random_budget_matched | llama | balanced | 100 | 18.0 | 28.0 | 8 |
| financebench | random_budget_matched | qwen | balanced | 100 | 7.0 | 24.0 | 8 |
| financebench | self_consistency_k3 | llama | balanced | 100 | 7.0 | 37.0 | 7 |
| financebench | self_consistency_k3 | qwen | balanced | 100 | 12.0 | 25.0 | 0 |

## Stratified Calibration
| Dataset | System | Family | Evidence | N | ECE | Brier |
| --- | --- | --- | --- | --- | --- | --- |
| financebench | confab | llama | oracle_gold | 100 | 0.152 | 0.176 |
| financebench | confab | qwen | oracle_gold | 100 | 0.136 | 0.153 |
| financebench | confidence_only_routing | llama | oracle_gold | 100 | 0.256 | 0.274 |
| financebench | confidence_only_routing | qwen | oracle_gold | 100 | 0.213 | 0.227 |
| financebench | cross_family_confab | llama+qwen\|arb=llama | oracle_gold | 100 | 0.166 | 0.184 |
| financebench | cross_family_full_arbitration | llama+qwen\|arb=llama | oracle_gold | 100 | 0.171 | 0.194 |
| financebench | full_arbitration | llama | oracle_gold | 100 | 0.146 | 0.174 |
| financebench | full_arbitration | qwen | oracle_gold | 100 | 0.185 | 0.200 |
| financebench | random_budget_matched | llama | oracle_gold | 100 | 0.244 | 0.262 |
| financebench | random_budget_matched | qwen | oracle_gold | 100 | 0.184 | 0.199 |
| financebench | self_check | llama | oracle_gold | 100 | 0.177 | 0.201 |
| financebench | self_check | qwen | oracle_gold | 100 | 0.181 | 0.193 |
| financebench | self_consistency_k3 | llama | oracle_gold | 100 | 0.292 | 0.302 |
| financebench | self_consistency_k3 | qwen | oracle_gold | 100 | 0.282 | 0.288 |
| financebench | single_rag | llama | oracle_gold | 100 | 0.241 | 0.258 |
| financebench | single_rag | qwen | oracle_gold | 100 | 0.213 | 0.226 |

## Arbitration Outcomes
```json
{
  "cross_family_disagreements": 459,
  "arbitration_outcome_counts": {
    "both_correct_no_gain": 727,
    "both_wrong_fail": 271,
    "harm": 39,
    "rescue": 163
  },
  "arbitration_outcome_rates": {
    "both_correct_no_gain": 0.6058333333333333,
    "both_wrong_fail": 0.22583333333333333,
    "harm": 0.0325,
    "rescue": 0.13583333333333333
  }
}
```

## Manual Audit Summary
```json
{
  "n": 0
}
```
