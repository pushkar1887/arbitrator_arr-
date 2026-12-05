# CONFAB Paper Tables

## Overall Automatic Supported-Correctness Screen / Cost / Latency
| Dataset | System | Family | Threshold | N | Automatic Supported-Correct Screen % | Numeric % | Evidence Supported % | Avg Tokens | Avg Latency | P95 Latency | Escalation % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| finqa | confab | llama | balanced | 100 | 0.0 | 57.0 | 0.0 | 3744 | 52.136 | 112.977 | 50.0 |
| finqa | confab | qwen | balanced | 100 | 0.0 | 58.0 | 0.0 | 4765 | 15.333 | 24.227 | 68.0 |
| finqa | cross_family_confab | llama+qwen\|arb=llama | balanced | 100 | 0.0 | 59.0 | 0.0 | 4835 | 47.029 | 90.158 | 95.0 |
| finqa | full_arbitration | llama | balanced | 100 | 0.0 | 55.0 | 0.0 | 4675 | 58.504 | 119.921 | 100.0 |
| finqa | full_arbitration | qwen | balanced | 100 | 0.0 | 57.0 | 0.0 | 5515 | 18.572 | 27.329 | 100.0 |
| finqa | random_budget_matched | llama | balanced | 100 | 0.0 | 53.0 | 0.0 | 3431 | 46.775 | 92.710 | 34.0 |
| finqa | random_budget_matched | qwen | balanced | 100 | 0.0 | 54.0 | 1.0 | 3844 | 13.073 | 21.753 | 28.0 |
| finqa | self_check | llama | balanced | 100 | 0.0 | 55.0 | 0.0 | 2961 | 44.371 | 80.022 | 0.0 |
| finqa | self_check | qwen | balanced | 100 | 0.0 | 53.0 | 0.0 | 3441 | 11.768 | 17.512 | 0.0 |
| finqa | single_rag | llama | balanced | 100 | 0.0 | 55.0 | 0.0 | 1393 | 18.729 | 45.330 | 0.0 |
| finqa | single_rag | qwen | balanced | 100 | 0.0 | 47.0 | 1.0 | 1586 | 5.455 | 8.136 | 0.0 |

## CONFAB Tradeoffs
| Dataset | Family | Threshold | Gap vs Full % | Token Savings % | Gain vs Single % | Token Mult. |
| --- | --- | --- | --- | --- | --- | --- |
| finqa | llama | balanced | 0.0 | 19.9 | n/a | n/a |
| finqa | qwen | balanced | 0.0 | 13.6 | n/a | n/a |

## Complementarity Diagnostics
| Dataset | System | Family | Threshold | N | A/B Complementarity % | Wrong Agreement % | Auto Net Rescue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| finqa | confab | llama | balanced | 100 | 0.0 | 100.0 | 0 |
| finqa | confab | qwen | balanced | 100 | 1.0 | 99.0 | -1 |
| finqa | cross_family_confab | llama+qwen\|arb=llama | balanced | 100 | 1.0 | 99.0 | -1 |
| finqa | full_arbitration | llama | balanced | 100 | 0.0 | 100.0 | 0 |
| finqa | full_arbitration | qwen | balanced | 100 | 1.0 | 99.0 | -1 |
| finqa | random_budget_matched | llama | balanced | 100 | 0.0 | 100.0 | 0 |
| finqa | random_budget_matched | qwen | balanced | 100 | 1.0 | 99.0 | -1 |

## Stratified Calibration
| Dataset | System | Family | Evidence | N | ECE | Brier |
| --- | --- | --- | --- | --- | --- | --- |
| finqa | confab | llama | retrieved_bm25 | 100 | 0.896 | 0.851 |
| finqa | confab | qwen | retrieved_bm25 | 100 | 0.954 | 0.927 |
| finqa | cross_family_confab | llama+qwen\|arb=llama | retrieved_bm25 | 100 | 0.920 | 0.878 |
| finqa | full_arbitration | llama | retrieved_bm25 | 100 | 0.887 | 0.840 |
| finqa | full_arbitration | qwen | retrieved_bm25 | 100 | 0.957 | 0.934 |
| finqa | random_budget_matched | llama | retrieved_bm25 | 100 | 0.898 | 0.862 |
| finqa | random_budget_matched | qwen | retrieved_bm25 | 100 | 0.965 | 0.943 |
| finqa | self_check | llama | retrieved_bm25 | 100 | 0.884 | 0.834 |
| finqa | self_check | qwen | retrieved_bm25 | 100 | 0.955 | 0.929 |
| finqa | single_rag | llama | retrieved_bm25 | 100 | 0.886 | 0.832 |
| finqa | single_rag | qwen | retrieved_bm25 | 99 | 0.904 | 0.867 |

## Arbitration Outcomes
```json
{
  "cross_family_disagreements": 456,
  "arbitration_outcome_counts": {
    "both_wrong_fail": 696,
    "harm": 4
  },
  "arbitration_outcome_rates": {
    "both_wrong_fail": 0.9942857142857143,
    "harm": 0.005714285714285714
  }
}
```

## Manual Audit Summary
```json
{
  "n": 0
}
```
