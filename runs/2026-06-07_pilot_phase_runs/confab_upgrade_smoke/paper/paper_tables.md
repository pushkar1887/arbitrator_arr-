# CONFAB Paper Tables

## Overall Automatic Supported-Correctness Screen / Cost / Latency
| Dataset | System | Family | Threshold | N | Automatic Supported-Correct Screen % | Numeric % | Evidence Supported % | Avg Tokens | Avg Latency | P95 Latency | Escalation % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| financebench | confab | llama | balanced | 3 | 0.0 | 33.3 | 0.0 | 320 | 0.020 | 0.020 | 0.0 |
| financebench | confab | qwen | balanced | 3 | 0.0 | 100.0 | 0.0 | 320 | 0.020 | 0.020 | 0.0 |
| financebench | cross_family_confab | llama+qwen\|arb=llama | balanced | 3 | 0.0 | 100.0 | 0.0 | 373 | 0.023 | 0.029 | 33.3 |
| financebench | self_check | llama | balanced | 3 | 0.0 | 100.0 | 0.0 | 320 | 0.020 | 0.020 | 0.0 |
| financebench | self_check | qwen | balanced | 3 | 0.0 | 66.7 | 0.0 | 320 | 0.020 | 0.020 | 0.0 |
| financebench | single_rag | llama | balanced | 3 | 0.0 | 100.0 | 0.0 | 160 | 0.010 | 0.010 | 0.0 |
| financebench | single_rag | qwen | balanced | 3 | 0.0 | 100.0 | 0.0 | 160 | 0.010 | 0.010 | 0.0 |

## CONFAB Tradeoffs
| Dataset | Family | Threshold | Gap vs Full % | Token Savings % | Gain vs Single % | Token Mult. |
| --- | --- | --- | --- | --- | --- | --- |
| financebench | llama | balanced | n/a | n/a | n/a | n/a |
| financebench | qwen | balanced | n/a | n/a | n/a | n/a |

## Complementarity Diagnostics
| Dataset | System | Family | Threshold | N | A/B Complementarity % | Wrong Agreement % | Auto Net Rescue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| financebench | confab | llama | balanced | 3 | 0.0 | 100.0 | 0 |
| financebench | confab | qwen | balanced | 3 | 0.0 | 100.0 | 0 |
| financebench | cross_family_confab | llama+qwen\|arb=llama | balanced | 3 | 0.0 | 100.0 | 0 |

## Stratified Calibration
| Dataset | System | Family | Evidence | N | ECE | Brier |
| --- | --- | --- | --- | --- | --- | --- |
| financebench | confab | llama | retrieved_bm25 | 3 | 0.640 | 0.426 |
| financebench | confab | qwen | retrieved_bm25 | 3 | 0.820 | 0.672 |
| financebench | cross_family_confab | llama+qwen\|arb=llama | retrieved_bm25 | 3 | 0.840 | 0.706 |
| financebench | self_check | llama | retrieved_bm25 | 3 | 0.820 | 0.672 |
| financebench | self_check | qwen | retrieved_bm25 | 3 | 0.730 | 0.549 |
| financebench | single_rag | llama | retrieved_bm25 | 3 | 0.820 | 0.672 |
| financebench | single_rag | qwen | retrieved_bm25 | 3 | 0.820 | 0.672 |

## Arbitration Outcomes
```json
{
  "cross_family_disagreements": 1,
  "arbitration_outcome_counts": {
    "both_wrong_fail": 9
  },
  "arbitration_outcome_rates": {
    "both_wrong_fail": 1.0
  }
}
```

## Manual Audit Summary
```json
{
  "n": 0
}
```
