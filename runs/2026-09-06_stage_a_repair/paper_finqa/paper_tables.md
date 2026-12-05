# CONFAB Paper Tables

## Overall Automatic Supported-Correctness Screen / Cost / Latency
| Dataset | System | Family | Threshold | N | Automatic Supported-Correct Screen % | Numeric % | Evidence Supported % | Avg Tokens | Avg Latency | P95 Latency | Escalation % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| finqa | confab | llama | balanced | 500 | 66.4 | 68.4 | 96.2 | 7879 | 43.090 | 150.006 | 39.4 |
| finqa | confab | qwen | balanced | 500 | 68.6 | 70.4 | 97.0 | 7133 | 25.423 | 70.964 | 26.2 |
| finqa | confidence_only_routing | llama | balanced | 500 | 64.6 | 66.6 | 96.8 | 6770 | 52.945 | 152.334 | 4.2 |
| finqa | confidence_only_routing | qwen | balanced | 500 | 66.2 | 68.0 | 96.4 | 6207 | 39.628 | 115.836 | 1.6 |
| finqa | cross_family_confab | llama+qwen\|arb=llama | balanced | 500 | 70.2 | 71.4 | 96.6 | 8634 | 39.419 | 116.177 | 66.0 |
| finqa | cross_family_full_arbitration | llama+qwen\|arb=llama | balanced | 500 | 68.8 | 70.4 | 96.4 | 9653 | 52.737 | 142.177 | 100.0 |
| finqa | full_arbitration | llama | balanced | 500 | 67.6 | 69.0 | 96.0 | 9849 | 71.032 | 191.224 | 100.0 |
| finqa | full_arbitration | qwen | balanced | 500 | 69.0 | 70.6 | 96.2 | 9801 | 56.122 | 123.711 | 100.0 |
| finqa | random_budget_matched | llama | balanced | 500 | 65.6 | 67.2 | 97.4 | 7715 | 52.919 | 162.721 | 35.6 |
| finqa | random_budget_matched | qwen | balanced | 500 | 67.2 | 69.4 | 95.8 | 7522 | 42.076 | 101.812 | 34.4 |
| finqa | self_check | llama | balanced | 500 | 65.4 | 66.6 | 95.0 | 5912 | 76.239 | 200.832 | 0.0 |
| finqa | self_check | qwen | balanced | 500 | 65.2 | 67.4 | 95.0 | 5937 | 59.252 | 135.953 | 0.0 |
| finqa | self_consistency_k3 | llama | balanced | 500 | 63.0 | 65.2 | 93.6 | 10272 | 108.138 | 274.025 | 0.0 |
| finqa | self_consistency_k3 | qwen | balanced | 500 | 62.8 | 64.6 | 93.2 | 9313 | 84.407 | 208.415 | 0.0 |
| finqa | single_rag | llama | balanced | 500 | 64.4 | 66.6 | 95.0 | 3382 | 37.469 | 113.805 | 0.0 |
| finqa | single_rag | qwen | balanced | 500 | 63.6 | 65.6 | 94.0 | 3041 | 33.471 | 60.422 | 0.0 |

## CONFAB Tradeoffs
| Dataset | Family | Threshold | Gap vs Full % | Token Savings % | Gain vs Single % | Token Mult. |
| --- | --- | --- | --- | --- | --- | --- |
| finqa | llama | balanced | 1.2 | 20.0 | n/a | n/a |
| finqa | qwen | balanced | 0.4 | 27.2 | n/a | n/a |

## Complementarity Diagnostics
| Dataset | System | Family | Threshold | N | A/B Complementarity % | Wrong Agreement % | Auto Net Rescue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| finqa | confab | llama | balanced | 500 | 11.4 | 31.2 | 28 |
| finqa | confab | qwen | balanced | 500 | 6.2 | 32.2 | 32 |
| finqa | confidence_only_routing | llama | balanced | 500 | 10.8 | 30.8 | 7 |
| finqa | confidence_only_routing | qwen | balanced | 500 | 7.0 | 31.8 | 13 |
| finqa | cross_family_confab | llama+qwen\|arb=llama | balanced | 500 | 17.2 | 26.4 | 50 |
| finqa | cross_family_full_arbitration | llama+qwen\|arb=llama | balanced | 500 | 16.8 | 26.8 | 38 |
| finqa | full_arbitration | llama | balanced | 500 | 13.2 | 30.8 | 42 |
| finqa | full_arbitration | qwen | balanced | 500 | 6.8 | 32.2 | 36 |
| finqa | random_budget_matched | llama | balanced | 500 | 12.2 | 30.2 | 17 |
| finqa | random_budget_matched | qwen | balanced | 500 | 6.8 | 31.4 | 18 |
| finqa | self_consistency_k3 | llama | balanced | 500 | 10.8 | 33.8 | 21 |
| finqa | self_consistency_k3 | qwen | balanced | 500 | 6.6 | 34.0 | -1 |

## Stratified Calibration
| Dataset | System | Family | Evidence | N | ECE | Brier |
| --- | --- | --- | --- | --- | --- | --- |
| finqa | confab | llama | retrieved_bm25 | 500 | 0.253 | 0.275 |
| finqa | confab | qwen | retrieved_bm25 | 500 | 0.284 | 0.289 |
| finqa | confidence_only_routing | llama | retrieved_bm25 | 500 | 0.275 | 0.292 |
| finqa | confidence_only_routing | qwen | retrieved_bm25 | 500 | 0.309 | 0.313 |
| finqa | cross_family_confab | llama+qwen\|arb=llama | retrieved_bm25 | 500 | 0.244 | 0.257 |
| finqa | cross_family_full_arbitration | llama+qwen\|arb=llama | retrieved_bm25 | 500 | 0.250 | 0.265 |
| finqa | full_arbitration | llama | retrieved_bm25 | 500 | 0.240 | 0.260 |
| finqa | full_arbitration | qwen | retrieved_bm25 | 500 | 0.278 | 0.286 |
| finqa | random_budget_matched | llama | retrieved_bm25 | 500 | 0.265 | 0.283 |
| finqa | random_budget_matched | qwen | retrieved_bm25 | 500 | 0.301 | 0.306 |
| finqa | self_check | llama | retrieved_bm25 | 500 | 0.238 | 0.257 |
| finqa | self_check | qwen | retrieved_bm25 | 500 | 0.308 | 0.308 |
| finqa | self_consistency_k3 | llama | retrieved_bm25 | 500 | 0.276 | 0.291 |
| finqa | self_consistency_k3 | qwen | retrieved_bm25 | 500 | 0.342 | 0.341 |
| finqa | single_rag | llama | retrieved_bm25 | 500 | 0.263 | 0.281 |
| finqa | single_rag | qwen | retrieved_bm25 | 500 | 0.329 | 0.330 |

## Arbitration Outcomes
```json
{
  "cross_family_disagreements": 1829,
  "arbitration_outcome_counts": {
    "both_correct_no_gain": 3499,
    "both_wrong_fail": 1800,
    "harm": 200,
    "rescue": 501
  },
  "arbitration_outcome_rates": {
    "both_correct_no_gain": 0.5831666666666667,
    "both_wrong_fail": 0.3,
    "harm": 0.03333333333333333,
    "rescue": 0.0835
  }
}
```

## Manual Audit Summary
```json
{
  "n": 0
}
```
