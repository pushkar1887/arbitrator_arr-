# E5: selector headroom (zero API calls, exploratory)

Accuracy (%) of the non-escalating answer under each selector, and of the arbitrated answer. `evidence_first` and `calc_first` keep S8b rules 0-2 and insert a gold-free key before the confidence rule (master section 8, item 4). `oracle` needs the truth: an upper bound, not a policy. Intervals: 95% bootstrap, resampling source filings (FinQA company/year; FinanceBench doc_name).

## supported grader

| Arm | tie -> A (frozen) | tie -> B | tie random | evidence-first | calc-first | oracle | arbitrated | Gain over frozen [CI] | Gain over best deterministic [CI] | Headroom captured |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| financebench/cross | 76.0 | 76.0 | 76.0 | 75.0 | 75.0 | 78.0 | 77.0 | +1.0 [-4.9, +6.9] | +2.0 [-4.3, +7.8] | -0.50 |
| financebench/llama | 67.0 | 66.0 | 66.0 | 67.0 | 67.0 | 69.0 | 76.0 | +9.0 [+2.8, +15.5] | +9.0 [+2.8, +15.5] | 0.00 |
| financebench/qwen | 74.0 | 72.0 | 74.0 | 75.0 | 74.0 | 76.0 | 78.0 | +4.0 [-1.2, +9.4] | +3.0 [-4.0, +9.1] | 0.50 |
| finqa/cross | 67.8 | 68.6 | 68.4 | 68.6 | 69.6 | 73.2 | 68.8 | +1.0 [-1.4, +3.4] | -0.8 [-3.1, +1.6] | 0.33 |
| finqa/llama | 64.6 | 63.8 | 64.2 | 65.6 | 66.0 | 69.2 | 67.6 | +3.0 [+0.6, +5.4] | +1.6 [-0.4, +3.8] | 0.30 |
| finqa/qwen | 65.6 | 66.2 | 66.4 | 65.6 | 66.2 | 67.8 | 69.0 | +3.4 [+1.5, +5.5] | +2.8 [+1.0, +4.8] | 0.27 |

## value grader

| Arm | tie -> A (frozen) | tie -> B | tie random | evidence-first | calc-first | oracle | arbitrated | Gain over frozen [CI] | Gain over best deterministic [CI] | Headroom captured |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| financebench/cross | 83.0 | 82.0 | 83.0 | 82.0 | 82.0 | 85.0 | 83.0 | +0.0 [-4.0, +3.9] | +1.0 [-3.3, +5.2] | -0.50 |
| financebench/llama | 79.0 | 78.0 | 78.0 | 79.0 | 79.0 | 81.0 | 81.0 | +2.0 [-2.1, +7.0] | +2.0 [-2.1, +7.0] | 0.00 |
| financebench/qwen | 80.0 | 78.0 | 80.0 | 81.0 | 80.0 | 82.0 | 82.0 | +2.0 [-2.1, +5.9] | +1.0 [-3.7, +5.4] | 0.50 |
| finqa/cross | 69.2 | 69.4 | 69.4 | 69.4 | 70.4 | 74.6 | 70.4 | +1.2 [-1.2, +3.6] | +0.0 [-2.2, +2.2] | 0.22 |
| finqa/llama | 67.0 | 66.4 | 66.6 | 67.4 | 67.8 | 71.2 | 69.0 | +2.0 [+0.0, +4.1] | +1.2 [-0.8, +3.2] | 0.19 |
| finqa/qwen | 67.6 | 68.2 | 68.4 | 67.4 | 68.0 | 69.8 | 70.6 | +3.0 [+1.0, +5.1] | +2.6 [+0.8, +4.6] | 0.18 |

## New selector vs frozen (supported grader): paired tests, Holm over the 12 comparisons

| Arm | Comparison | Delta (pts) [CI] | frozen wrong, new right | frozen right, new wrong | McNemar p | Holm p |
|---|---:|---:|---:|---:|---:|---:|
| financebench/cross | evidence_first - s8b_tieA | -1.0 [-3.1, +0.0] | 0 | 1 | 1.000 | 1.000 |
| financebench/cross | calc_first - s8b_tieA | -1.0 [-3.1, +0.0] | 0 | 1 | 1.000 | 1.000 |
| financebench/llama | evidence_first - s8b_tieA | +0.0 [+0.0, +0.0] | 0 | 0 | 1.000 | 1.000 |
| financebench/llama | calc_first - s8b_tieA | +0.0 [+0.0, +0.0] | 0 | 0 | 1.000 | 1.000 |
| financebench/qwen | evidence_first - s8b_tieA | +1.0 [+0.0, +3.3] | 1 | 0 | 1.000 | 1.000 |
| financebench/qwen | calc_first - s8b_tieA | +0.0 [+0.0, +0.0] | 0 | 0 | 1.000 | 1.000 |
| finqa/cross | evidence_first - s8b_tieA | +0.8 [-0.6, +2.3] | 9 | 5 | 0.424 | 1.000 |
| finqa/cross | calc_first - s8b_tieA | +1.8 [+0.8, +3.0] | 9 | 0 | 0.004 | 0.047 |
| finqa/llama | evidence_first - s8b_tieA | +1.0 [+0.0, +2.1] | 6 | 1 | 0.125 | 1.000 |
| finqa/llama | calc_first - s8b_tieA | +1.4 [+0.4, +2.4] | 7 | 0 | 0.016 | 0.172 |
| finqa/qwen | evidence_first - s8b_tieA | +0.0 [-0.8, +0.8] | 2 | 2 | 1.000 | 1.000 |
| finqa/qwen | calc_first - s8b_tieA | +0.6 [+0.0, +1.4] | 3 | 0 | 0.250 | 1.000 |
