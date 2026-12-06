# E5: selector headroom (zero API calls, exploratory)

Accuracy (%) of the non-escalating answer under each selector, and of the arbitrated answer. `evidence_first` and `calc_first` keep S8b rules 0-2 and insert a gold-free key before the confidence rule (master section 8, item 4). `oracle` needs the truth: an upper bound, not a policy. Intervals: 95% bootstrap, resampling source filings (FinQA company/year; FinanceBench doc_name).

## supported grader

| Arm | tie -> A (frozen) | tie -> B | tie random | evidence-first | calc-first | oracle | arbitrated | Gain over frozen [CI] | Gain over best deterministic [CI] | Headroom captured |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| finqa/cross | 76.4 | 76.6 | 76.5 | 77.0 | 77.7 | 80.4 | 77.0 | +0.6 [-0.6, +1.9] | -0.7 [-1.9, +0.5] | 0.33 |
| finqa/minimax | 75.2 | 75.7 | 75.6 | 76.4 | 76.6 | 78.0 | 77.3 | +2.1 [+1.0, +3.1] | +0.7 [-0.1, +1.5] | 0.50 |
| finqa/nemotron | 74.4 | 74.3 | 74.4 | 74.7 | 75.0 | 76.2 | 75.0 | +0.5 [-0.5, +1.5] | +0.0 [-1.0, +1.0] | 0.30 |
| tatqa/cross | 87.0 | 87.0 | 87.0 | 87.7 | 87.4 | 92.3 | 88.5 | +1.5 [+0.0, +2.9] | +0.8 [-0.6, +2.2] | 0.13 |
| tatqa/minimax | 88.1 | 87.2 | 87.8 | 88.8 | 88.8 | 90.3 | 89.0 | +0.9 [-0.2, +2.0] | +0.2 [-0.9, +1.2] | 0.32 |
| tatqa/nemotron | 86.2 | 86.8 | 86.5 | 86.7 | 86.4 | 87.9 | 87.5 | +1.3 [+0.3, +2.3] | +0.8 [-0.1, +1.7] | 0.29 |

## value grader

| Arm | tie -> A (frozen) | tie -> B | tie random | evidence-first | calc-first | oracle | arbitrated | Gain over frozen [CI] | Gain over best deterministic [CI] | Headroom captured |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| finqa/cross | 78.0 | 78.2 | 78.1 | 78.2 | 78.8 | 82.2 | 78.7 | +0.7 [-0.6, +2.0] | -0.2 [-1.4, +1.1] | 0.20 |
| finqa/minimax | 76.9 | 77.5 | 77.2 | 77.7 | 77.9 | 79.5 | 78.6 | +1.7 [+0.7, +2.8] | +0.7 [-0.1, +1.5] | 0.39 |
| finqa/nemotron | 76.9 | 77.1 | 76.9 | 77.1 | 77.4 | 78.9 | 77.4 | +0.5 [-0.4, +1.5] | +0.0 [-0.9, +0.9] | 0.25 |
| tatqa/cross | 87.6 | 87.6 | 87.6 | 88.0 | 87.7 | 92.7 | 89.1 | +1.5 [+0.2, +2.8] | +1.1 [-0.3, +2.4] | 0.08 |
| tatqa/minimax | 88.8 | 87.8 | 88.3 | 89.2 | 89.2 | 90.8 | 89.4 | +0.6 [-0.4, +1.6] | +0.2 [-0.7, +1.1] | 0.20 |
| tatqa/nemotron | 87.2 | 87.9 | 87.5 | 87.6 | 87.3 | 88.9 | 88.2 | +1.0 [+0.0, +2.0] | +0.6 [-0.3, +1.5] | 0.24 |

## New selector vs frozen (supported grader): paired tests, Holm over the 12 comparisons

| Arm | Comparison | Delta (pts) [CI] | frozen wrong, new right | frozen right, new wrong | McNemar p | Holm p |
|---|---:|---:|---:|---:|---:|---:|
| finqa/cross | evidence_first - s8b_tieA | +0.6 [-0.1, +1.3] | 12 | 5 | 0.143 | 0.625 |
| finqa/cross | calc_first - s8b_tieA | +1.3 [+0.7, +1.9] | 15 | 0 | 0.000 | 0.001 |
| finqa/minimax | evidence_first - s8b_tieA | +1.2 [+0.6, +1.9] | 14 | 0 | 0.000 | 0.001 |
| finqa/minimax | calc_first - s8b_tieA | +1.4 [+0.7, +2.1] | 16 | 0 | 0.000 | 0.000 |
| finqa/nemotron | evidence_first - s8b_tieA | +0.3 [-0.2, +0.7] | 5 | 2 | 0.453 | 0.906 |
| finqa/nemotron | calc_first - s8b_tieA | +0.5 [+0.0, +1.0] | 7 | 1 | 0.070 | 0.458 |
| tatqa/cross | evidence_first - s8b_tieA | +0.7 [+0.2, +1.3] | 9 | 2 | 0.065 | 0.458 |
| tatqa/cross | calc_first - s8b_tieA | +0.4 [-0.1, +1.0] | 6 | 2 | 0.289 | 0.867 |
| tatqa/minimax | evidence_first - s8b_tieA | +0.7 [+0.2, +1.3] | 8 | 1 | 0.039 | 0.352 |
| tatqa/minimax | calc_first - s8b_tieA | +0.7 [+0.2, +1.3] | 8 | 1 | 0.039 | 0.352 |
| tatqa/nemotron | evidence_first - s8b_tieA | +0.5 [+0.0, +1.0] | 6 | 1 | 0.125 | 0.625 |
| tatqa/nemotron | calc_first - s8b_tieA | +0.2 [-0.1, +0.6] | 3 | 1 | 0.625 | 0.906 |
