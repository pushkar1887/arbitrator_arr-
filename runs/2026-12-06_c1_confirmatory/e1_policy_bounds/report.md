# E1: policy bounds and the repair / selection / override split

Rows: 6528 exhaustive Stage A rows (FinanceBench N=100, FinQA N=500 per arm). Zero API calls. Exploratory: these rows were inspected during the redesign.

- Frozen RESCUE/HARM labels reproduced from the logs: 6528/6528.
- P3 (repair and override identical under all 8 registered policies): pass.
- P4 (bounds contain tie -> A, tie -> B and seeded random tie-breaks): pass (asserted).

Admissible policies: the frozen S8b selector on every row it decides, and either persona on its `answer_a_default` (tie) rows. Each bound is sharp on its own (Prop. 2).

## Bounds, supported grader (counts)

| Arm | Tie share | Rescues: frozen [bounds] | Harms: frozen [bounds] | Net: frozen [bounds] | Sign identified | Width (pts of N) | J(rescue) A vs B | Coin-flip rescues (mean +/- sd) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| finqa/cross | 0.06 | 34 [30, 37] | 27 [27, 28] | +7 [+2, +10] | yes | 0.7 | 0.81 | 33.5 +/- 1.32 |
| finqa/minimax | 0.71 | 31 [18, 40] | 7 [5, 11] | +24 [+7, +35] | yes | 2.4 | 0.45 | 29.0 +/- 2.35 |
| finqa/nemotron | 0.80 | 21 [12, 32] | 15 [11, 19] | +6 [-7, +21] | **no** | 2.4 | 0.38 | 22.0 +/- 2.24 |
| tatqa/cross | 0.07 | 37 [35, 39] | 22 [21, 23] | +15 [+12, +18] | yes | 0.6 | 0.90 | 37.0 +/- 1.0 |
| tatqa/minimax | 0.77 | 22 [13, 36] | 13 [7, 15] | +9 [-2, +29] | **no** | 3.0 | 0.36 | 24.5 +/- 2.4 |
| tatqa/nemotron | 0.85 | 20 [11, 26] | 7 [5, 12] | +13 [-1, +21] | **no** | 2.2 | 0.42 | 18.5 +/- 1.94 |

## Decomposition and headroom, supported grader (tie -> A)

| Arm | Rescues: repair + selection | Harms: override + selection | Measured gain (pts) | Selection headroom (pts) | Gain over oracle selector (pts) | Repair - override (pts) |
|---|---:|---:|---:|---:|---:|---:|
| finqa/cross | 2 + 32 | 3 + 24 | +0.6 | 4.0 | -3.4 | -0.1 |
| finqa/minimax | 4 + 27 | 1 + 6 | +2.1 | 2.8 | -0.7 | +0.3 |
| finqa/nemotron | 7 + 14 | 2 + 13 | +0.5 | 1.7 | -1.2 | +0.4 |
| tatqa/cross | 4 + 33 | 0 + 22 | +1.5 | 5.3 | -3.8 | +0.4 |
| tatqa/minimax | 7 + 15 | 2 + 11 | +0.9 | 2.2 | -1.3 | +0.5 |
| tatqa/nemotron | 8 + 12 | 1 + 6 | +1.3 | 1.7 | -0.4 | +0.7 |
| **All arms** | **32 + 133** | **9 + 82** |  |  |  |  |

## Bounds, value grader (counts)

| Arm | Tie share | Rescues: frozen [bounds] | Harms: frozen [bounds] | Net: frozen [bounds] | Sign identified | Width (pts of N) | J(rescue) A vs B | Coin-flip rescues (mean +/- sd) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| finqa/cross | 0.06 | 35 [32, 38] | 27 [27, 29] | +8 [+3, +11] | yes | 0.7 | 0.84 | 35.0 +/- 1.22 |
| finqa/minimax | 0.71 | 28 [17, 34] | 8 [6, 13] | +20 [+4, +28] | yes | 2.1 | 0.50 | 25.5 +/- 2.06 |
| finqa/nemotron | 0.80 | 21 [12, 28] | 15 [11, 20] | +6 [-8, +17] | **no** | 2.2 | 0.43 | 20.0 +/- 2.0 |
| tatqa/cross | 0.07 | 34 [32, 36] | 19 [18, 20] | +15 [+12, +18] | yes | 0.6 | 0.89 | 34.0 +/- 1.0 |
| tatqa/minimax | 0.77 | 17 [10, 30] | 11 [5, 13] | +6 [-3, +25] | **no** | 2.8 | 0.33 | 20.0 +/- 2.24 |
| tatqa/nemotron | 0.85 | 18 [10, 22] | 8 [6, 13] | +10 [-3, +16] | **no** | 1.9 | 0.46 | 16.0 +/- 1.73 |

## Decomposition and headroom, value grader (tie -> A)

| Arm | Rescues: repair + selection | Harms: override + selection | Measured gain (pts) | Selection headroom (pts) | Gain over oracle selector (pts) | Repair - override (pts) |
|---|---:|---:|---:|---:|---:|---:|
| finqa/cross | 3 + 32 | 4 + 23 | +0.7 | 4.2 | -3.5 | -0.1 |
| finqa/minimax | 5 + 23 | 2 + 6 | +1.7 | 2.7 | -0.9 | +0.3 |
| finqa/nemotron | 6 + 15 | 5 + 10 | +0.5 | 2.1 | -1.6 | +0.1 |
| tatqa/cross | 3 + 31 | 0 + 19 | +1.5 | 5.1 | -3.6 | +0.3 |
| tatqa/minimax | 4 + 13 | 1 + 10 | +0.6 | 2.0 | -1.4 | +0.3 |
| tatqa/nemotron | 7 + 11 | 1 + 7 | +1.0 | 1.7 | -0.7 | +0.6 |
| **All arms** | **28 + 125** | **13 + 75** |  |  |  |  |

Reading guide: a net-value interval that contains 0 means the logs do not identify the sign of arbitration's effect over the frozen baseline without an arbitrary tie-break. Selection events are rescues/harms on items where exactly one persona was right: a better selector could have produced the same outcome without escalating.
