# E2: the definition axis (zero API calls, exploratory)

- Graders: `value` (value only (v3.2 value check)), `value_strict` (value only, final reported number only), `answer` (value + unit + period, no evidence requirement), `supported` (frozen v3.2 supported correctness), `supported_no_fallback` (v3.2 supported, any-number fallback (evaluators.py:165) disabled), `supported_strict` (v3.2 supported, value judged on the final reported number only).
- Harness check: re-running v3.2 on the stored answers reproduces all 19584 stored judgments (0 mismatches), so each variant differs from the frozen grader only in the rule it switches off.
- Positive value judgments: 16126. Accepted only by the any-number fallback (evaluators.py:165): 36 (0.2%), listed in `fallback_acceptances.csv` with a blank `regrade_label` column for human review. Lost under the strict final-number rule: 229 (1.4%).

## Events under each grader (tie -> A)

| Arm | Grader | Rescue | Harm | Net | J(rescue) vs supported | J(harm) vs supported |
|---|---:|---:|---:|---:|---:|---:|
| finqa/cross | value | 35 | 27 | +8 | 0.77 | 0.86 |
| finqa/cross | value_strict | 37 | 27 | +10 | 0.69 | 0.69 |
| finqa/cross | answer | 36 | 29 | +7 | 0.75 | 0.81 |
| finqa/cross | supported | 34 | 27 | +7 | 1.00 | 1.00 |
| finqa/cross | supported_no_fallback | 34 | 27 | +7 | 1.00 | 1.00 |
| finqa/cross | supported_strict | 35 | 27 | +8 | 0.86 | 0.80 |
| finqa/minimax | value | 28 | 8 | +20 | 0.84 | 0.88 |
| finqa/minimax | value_strict | 30 | 10 | +20 | 0.85 | 0.70 |
| finqa/minimax | answer | 28 | 9 | +19 | 0.84 | 0.78 |
| finqa/minimax | supported | 31 | 7 | +24 | 1.00 | 1.00 |
| finqa/minimax | supported_no_fallback | 31 | 7 | +24 | 1.00 | 1.00 |
| finqa/minimax | supported_strict | 32 | 9 | +23 | 0.97 | 0.78 |
| finqa/nemotron | value | 21 | 15 | +6 | 0.83 | 0.77 |
| finqa/nemotron | value_strict | 24 | 14 | +10 | 0.67 | 0.53 |
| finqa/nemotron | answer | 20 | 14 | +6 | 0.86 | 0.81 |
| finqa/nemotron | supported | 21 | 15 | +6 | 1.00 | 1.00 |
| finqa/nemotron | supported_no_fallback | 21 | 15 | +6 | 1.00 | 1.00 |
| finqa/nemotron | supported_strict | 23 | 14 | +9 | 0.76 | 0.71 |
| tatqa/cross | value | 34 | 19 | +15 | 0.87 | 0.86 |
| tatqa/cross | value_strict | 35 | 18 | +17 | 0.80 | 0.74 |
| tatqa/cross | answer | 34 | 19 | +15 | 0.87 | 0.86 |
| tatqa/cross | supported | 37 | 22 | +15 | 1.00 | 1.00 |
| tatqa/cross | supported_no_fallback | 37 | 22 | +15 | 1.00 | 1.00 |
| tatqa/cross | supported_strict | 37 | 21 | +16 | 0.90 | 0.87 |
| tatqa/minimax | value | 17 | 11 | +6 | 0.77 | 0.71 |
| tatqa/minimax | value_strict | 18 | 13 | +5 | 0.67 | 0.62 |
| tatqa/minimax | answer | 17 | 11 | +6 | 0.77 | 0.71 |
| tatqa/minimax | supported | 22 | 13 | +9 | 1.00 | 1.00 |
| tatqa/minimax | supported_no_fallback | 22 | 13 | +9 | 1.00 | 1.00 |
| tatqa/minimax | supported_strict | 23 | 15 | +8 | 0.88 | 0.87 |
| tatqa/nemotron | value | 18 | 8 | +10 | 0.90 | 0.88 |
| tatqa/nemotron | value_strict | 20 | 10 | +10 | 0.82 | 0.70 |
| tatqa/nemotron | answer | 18 | 8 | +10 | 0.90 | 0.88 |
| tatqa/nemotron | supported | 20 | 7 | +13 | 1.00 | 1.00 |
| tatqa/nemotron | supported_no_fallback | 20 | 7 | +13 | 1.00 | 1.00 |
| tatqa/nemotron | supported_strict | 22 | 9 | +13 | 0.91 | 0.78 |

## Events that rest on the fallback or on a non-final number (supported, tie -> A)

- Fallback off: 0 rescues lost and 0 gained; 0 harms lost and 0 gained.
- Strict final number: 7 rescues lost and 14 gained; 8 harms lost and 12 gained.

| Arm | Grader | Rescues lost | Rescues gained | Harms lost | Harms gained |
|---|---:|---:|---:|---:|---:|
| finqa/cross | supported_no_fallback | 0 | 0 | 0 | 0 |
| finqa/cross | supported_strict | 2 | 3 | 3 | 3 |
| finqa/minimax | supported_no_fallback | 0 | 0 | 0 | 0 |
| finqa/minimax | supported_strict | 0 | 1 | 0 | 2 |
| finqa/nemotron | supported_no_fallback | 0 | 0 | 0 | 0 |
| finqa/nemotron | supported_strict | 2 | 4 | 3 | 2 |
| tatqa/cross | supported_no_fallback | 0 | 0 | 0 | 0 |
| tatqa/cross | supported_strict | 2 | 2 | 2 | 1 |
| tatqa/minimax | supported_no_fallback | 0 | 0 | 0 | 0 |
| tatqa/minimax | supported_strict | 1 | 2 | 0 | 2 |
| tatqa/nemotron | supported_no_fallback | 0 | 0 | 0 | 0 |
| tatqa/nemotron | supported_strict | 0 | 2 | 0 | 2 |

## Which check flipped (supported events, tie -> A)

For a rescue: the checks the baseline answer failed (the arbitrated answer passes all five). For a harm: the checks the arbitrated answer failed. `value` = the value check is among them.

| Arm | Event | Total | Value | Evidence only | Unit/period | Calc only | Other | E0 'value unchanged' |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| finqa/cross | rescue | 34 | 30 | 0 | 0 | 4 | 0 | 3 |
| finqa/cross | harm | 27 | 25 | 2 | 0 | 0 | 0 | 2 |
| finqa/minimax | rescue | 31 | 27 | 0 | 0 | 4 | 0 | 2 |
| finqa/minimax | harm | 7 | 7 | 0 | 0 | 0 | 0 | 0 |
| finqa/nemotron | rescue | 21 | 19 | 0 | 0 | 2 | 0 | 2 |
| finqa/nemotron | harm | 15 | 13 | 2 | 0 | 0 | 0 | 4 |
| tatqa/cross | rescue | 37 | 33 | 0 | 0 | 4 | 0 | 1 |
| tatqa/cross | harm | 22 | 19 | 3 | 0 | 0 | 0 | 3 |
| tatqa/minimax | rescue | 22 | 17 | 0 | 0 | 5 | 0 | 2 |
| tatqa/minimax | harm | 13 | 10 | 3 | 0 | 0 | 0 | 2 |
| tatqa/nemotron | rescue | 20 | 18 | 0 | 0 | 2 | 0 | 1 |
| tatqa/nemotron | harm | 7 | 7 | 0 | 0 | 0 | 0 | 0 |
