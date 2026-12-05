# E2: the definition axis (zero API calls, exploratory)

- Graders: `value` (value only (v3.2 value check)), `value_strict` (value only, final reported number only), `answer` (value + unit + period, no evidence requirement), `supported` (frozen v3.2 supported correctness), `supported_no_fallback` (v3.2 supported, any-number fallback (evaluators.py:165) disabled), `supported_strict` (v3.2 supported, value judged on the final reported number only).
- Harness check: re-running v3.2 on the stored answers reproduces all 5400 stored judgments (0 mismatches), so each variant differs from the frozen grader only in the rule it switches off.
- Positive value judgments: 3753. Accepted only by the any-number fallback (evaluators.py:165): 2 (0.1%), listed in `fallback_acceptances.csv` with a blank `regrade_label` column for human review. Lost under the strict final-number rule: 89 (2.4%).

## Events under each grader (tie -> A)

| Arm | Grader | Rescue | Harm | Net | J(rescue) vs supported | J(harm) vs supported |
|---|---:|---:|---:|---:|---:|---:|
| financebench/cross | value | 2 | 2 | +0 | 0.40 | 0.50 |
| financebench/cross | value_strict | 3 | 1 | +2 | 0.33 | 0.25 |
| financebench/cross | answer | 2 | 2 | +0 | 0.40 | 0.50 |
| financebench/cross | supported | 5 | 4 | +1 | 1.00 | 1.00 |
| financebench/cross | supported_no_fallback | 5 | 4 | +1 | 1.00 | 1.00 |
| financebench/cross | supported_strict | 5 | 3 | +2 | 1.00 | 0.75 |
| financebench/llama | value | 4 | 2 | +2 | 0.36 | 0.33 |
| financebench/llama | value_strict | 4 | 2 | +2 | 0.36 | 0.33 |
| financebench/llama | answer | 4 | 2 | +2 | 0.36 | 0.33 |
| financebench/llama | supported | 11 | 2 | +9 | 1.00 | 1.00 |
| financebench/llama | supported_no_fallback | 11 | 2 | +9 | 1.00 | 1.00 |
| financebench/llama | supported_strict | 10 | 2 | +8 | 0.91 | 1.00 |
| financebench/qwen | value | 3 | 1 | +2 | 0.50 | 0.50 |
| financebench/qwen | value_strict | 3 | 2 | +1 | 0.50 | 0.33 |
| financebench/qwen | answer | 3 | 1 | +2 | 0.50 | 0.50 |
| financebench/qwen | supported | 6 | 2 | +4 | 1.00 | 1.00 |
| financebench/qwen | supported_no_fallback | 6 | 2 | +4 | 1.00 | 1.00 |
| financebench/qwen | supported_strict | 6 | 3 | +3 | 1.00 | 0.67 |
| finqa/cross | value | 21 | 15 | +6 | 0.83 | 0.74 |
| finqa/cross | value_strict | 23 | 14 | +9 | 0.70 | 0.60 |
| finqa/cross | answer | 21 | 15 | +6 | 0.83 | 0.74 |
| finqa/cross | supported | 23 | 18 | +5 | 1.00 | 1.00 |
| finqa/cross | supported_no_fallback | 24 | 18 | +6 | 0.96 | 1.00 |
| finqa/cross | supported_strict | 24 | 17 | +7 | 0.88 | 0.84 |
| finqa/llama | value | 23 | 13 | +10 | 0.79 | 0.80 |
| finqa/llama | value_strict | 22 | 14 | +8 | 0.76 | 0.75 |
| finqa/llama | answer | 24 | 13 | +11 | 0.83 | 0.80 |
| finqa/llama | supported | 29 | 14 | +15 | 1.00 | 1.00 |
| finqa/llama | supported_no_fallback | 29 | 14 | +15 | 1.00 | 1.00 |
| finqa/llama | supported_strict | 28 | 15 | +13 | 0.97 | 0.93 |
| finqa/qwen | value | 19 | 4 | +15 | 0.77 | 0.75 |
| finqa/qwen | value_strict | 21 | 5 | +16 | 0.64 | 0.60 |
| finqa/qwen | answer | 20 | 4 | +16 | 0.82 | 0.75 |
| finqa/qwen | supported | 20 | 3 | +17 | 1.00 | 1.00 |
| finqa/qwen | supported_no_fallback | 20 | 3 | +17 | 1.00 | 1.00 |
| finqa/qwen | supported_strict | 22 | 4 | +18 | 0.83 | 0.75 |

## Events that rest on the fallback or on a non-final number (supported, tie -> A)

- Fallback off: 0 rescues lost and 1 gained; 0 harms lost and 0 gained.
- Strict final number: 4 rescues lost and 5 gained; 3 harms lost and 4 gained.

| Arm | Grader | Rescues lost | Rescues gained | Harms lost | Harms gained |
|---|---:|---:|---:|---:|---:|
| financebench/cross | supported_no_fallback | 0 | 0 | 0 | 0 |
| financebench/cross | supported_strict | 0 | 0 | 1 | 0 |
| financebench/llama | supported_no_fallback | 0 | 0 | 0 | 0 |
| financebench/llama | supported_strict | 1 | 0 | 0 | 0 |
| financebench/qwen | supported_no_fallback | 0 | 0 | 0 | 0 |
| financebench/qwen | supported_strict | 0 | 0 | 0 | 1 |
| finqa/cross | supported_no_fallback | 0 | 1 | 0 | 0 |
| finqa/cross | supported_strict | 1 | 2 | 2 | 1 |
| finqa/llama | supported_no_fallback | 0 | 0 | 0 | 0 |
| finqa/llama | supported_strict | 1 | 0 | 0 | 1 |
| finqa/qwen | supported_no_fallback | 0 | 0 | 0 | 0 |
| finqa/qwen | supported_strict | 1 | 3 | 0 | 1 |

## Which check flipped (supported events, tie -> A)

For a rescue: the checks the baseline answer failed (the arbitrated answer passes all five). For a harm: the checks the arbitrated answer failed. `value` = the value check is among them.

| Arm | Event | Total | Value | Evidence only | Unit/period | Calc only | Other | E0 'value unchanged' |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| financebench/cross | rescue | 5 | 2 | 3 | 0 | 0 | 0 | 2 |
| financebench/cross | harm | 4 | 2 | 2 | 0 | 0 | 0 | 1 |
| financebench/llama | rescue | 11 | 4 | 5 | 0 | 2 | 0 | 5 |
| financebench/llama | harm | 2 | 1 | 1 | 0 | 0 | 0 | 0 |
| financebench/qwen | rescue | 6 | 3 | 3 | 0 | 0 | 0 | 3 |
| financebench/qwen | harm | 2 | 1 | 0 | 0 | 1 | 0 | 0 |
| finqa/cross | rescue | 23 | 20 | 0 | 0 | 3 | 0 | 2 |
| finqa/cross | harm | 18 | 14 | 2 | 0 | 2 | 0 | 3 |
| finqa/llama | rescue | 29 | 23 | 0 | 1 | 5 | 0 | 3 |
| finqa/llama | harm | 14 | 12 | 1 | 0 | 1 | 0 | 2 |
| finqa/qwen | rescue | 20 | 17 | 2 | 1 | 0 | 0 | 2 |
| finqa/qwen | harm | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
