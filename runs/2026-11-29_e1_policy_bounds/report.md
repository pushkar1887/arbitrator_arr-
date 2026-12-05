# E1: policy bounds and the repair / selection / override split

Rows: 1800 exhaustive Stage A rows (FinanceBench N=100, FinQA N=500 per arm). Zero API calls. Exploratory: these rows were inspected during the redesign.

- Frozen RESCUE/HARM labels reproduced from the logs: 1800/1800.
- P3 (repair and override identical under all 7 registered policies): pass.
- P4 (bounds contain tie -> A, tie -> B and seeded random tie-breaks): pass (asserted).

Admissible policies: the frozen S8b selector on every row it decides, and either persona on its `answer_a_default` (tie) rows. Each bound is sharp on its own (Prop. 2).

## Bounds, supported grader (counts)

| Arm | Tie share | Rescues: frozen [bounds] | Harms: frozen [bounds] | Net: frozen [bounds] | Sign identified | Width (pts of N) | J(rescue) A vs B | Coin-flip rescues (mean +/- sd) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| financebench/cross | 0.31 | 5 [3, 7] | 4 [4, 4] | +1 [-1, +3] | **no** | 4.0 | 0.43 | 5.0 +/- 1.0 |
| financebench/llama | 0.81 | 11 [9, 14] | 2 [2, 2] | +9 [+7, +12] | yes | 5.0 | 0.64 | 11.5 +/- 1.12 |
| financebench/qwen | 0.74 | 6 [6, 7] | 2 [1, 2] | +4 [+4, +6] | yes | 2.0 | 0.86 | 6.5 +/- 0.5 |
| finqa/cross | 0.26 | 23 [18, 28] | 18 [16, 24] | +5 [-6, +12] | **no** | 3.6 | 0.64 | 23.0 +/- 1.58 |
| finqa/llama | 0.86 | 29 [13, 46] | 14 [7, 18] | +15 [-5, +39] | **no** | 8.8 | 0.28 | 29.5 +/- 2.87 |
| finqa/qwen | 0.69 | 20 [12, 27] | 3 [3, 5] | +17 [+7, +24] | yes | 3.4 | 0.44 | 19.5 +/- 1.94 |

## Decomposition and headroom, supported grader (tie -> A)

| Arm | Rescues: repair + selection | Harms: override + selection | Measured gain (pts) | Selection headroom (pts) | Gain over oracle selector (pts) | Repair - override (pts) |
|---|---:|---:|---:|---:|---:|---:|
| financebench/cross | 3 + 2 | 1 + 3 | +1.0 | 2.0 | -1.0 | +2.0 |
| financebench/llama | 9 + 2 | 1 + 1 | +9.0 | 2.0 | +7.0 | +8.0 |
| financebench/qwen | 5 + 1 | 1 + 1 | +4.0 | 2.0 | +2.0 | +4.0 |
| finqa/cross | 6 + 17 | 4 + 14 | +1.0 | 5.4 | -4.4 | +0.4 |
| finqa/llama | 11 + 18 | 3 + 11 | +3.0 | 4.6 | -1.6 | +1.6 |
| finqa/qwen | 12 + 8 | 2 + 1 | +3.4 | 2.2 | +1.2 | +2.0 |
| **All arms** | **46 + 48** | **12 + 31** |  |  |  |  |

## Bounds, value grader (counts)

| Arm | Tie share | Rescues: frozen [bounds] | Harms: frozen [bounds] | Net: frozen [bounds] | Sign identified | Width (pts of N) | J(rescue) A vs B | Coin-flip rescues (mean +/- sd) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| financebench/cross | 0.31 | 2 [0, 5] | 2 [2, 2] | +0 [-2, +3] | **no** | 5.0 | 0.00 | 2.5 +/- 1.12 |
| financebench/llama | 0.81 | 4 [2, 7] | 2 [2, 2] | +2 [+0, +5] | **no** | 5.0 | 0.29 | 4.5 +/- 1.12 |
| financebench/qwen | 0.74 | 3 [3, 4] | 1 [0, 1] | +2 [+2, +4] | yes | 2.0 | 0.75 | 3.5 +/- 0.5 |
| finqa/cross | 0.26 | 21 [17, 27] | 15 [12, 21] | +6 [-4, +15] | **no** | 3.8 | 0.63 | 22.0 +/- 1.58 |
| finqa/llama | 0.86 | 23 [11, 37] | 13 [6, 19] | +10 [-8, +31] | **no** | 7.8 | 0.30 | 24.0 +/- 2.55 |
| finqa/qwen | 0.69 | 19 [11, 26] | 4 [4, 6] | +15 [+5, +22] | yes | 3.4 | 0.42 | 18.5 +/- 1.94 |

## Decomposition and headroom, value grader (tie -> A)

| Arm | Rescues: repair + selection | Harms: override + selection | Measured gain (pts) | Selection headroom (pts) | Gain over oracle selector (pts) | Repair - override (pts) |
|---|---:|---:|---:|---:|---:|---:|
| financebench/cross | 0 + 2 | 0 + 2 | +0.0 | 2.0 | -2.0 | +0.0 |
| financebench/llama | 2 + 2 | 1 + 1 | +2.0 | 2.0 | +0.0 | +1.0 |
| financebench/qwen | 2 + 1 | 0 + 1 | +2.0 | 2.0 | +0.0 | +2.0 |
| finqa/cross | 5 + 16 | 2 + 13 | +1.2 | 5.4 | -4.2 | +0.6 |
| finqa/llama | 9 + 14 | 2 + 11 | +2.0 | 4.2 | -2.2 | +1.4 |
| finqa/qwen | 11 + 8 | 2 + 2 | +3.0 | 2.2 | +0.8 | +1.8 |
| **All arms** | **29 + 43** | **7 + 30** |  |  |  |  |

Reading guide: a net-value interval that contains 0 means the logs do not identify the sign of arbitration's effect over the frozen baseline without an arbitrary tie-break. Selection events are rescues/harms on items where exactly one persona was right: a better selector could have produced the same outcome without escalating.
