# E6: slices (zero API calls, exploratory)

## Both personas give the same answer value and both are wrong

Flags: `hard rule` = any of the 8 frozen hard rules; `structural/grounding` = a unit, period, entity, operation or polarity mismatch, or agree-but-both-unsupported; `arithmetic probe` = the formula engine recomputes a persona's stated formula from its own quoted operands and finds it inconsistent (gold-free).

| Grader | Arm | Agree & both wrong | Share of both-wrong | Hard rule | Structural/grounding | Arithmetic probe | Repaired | Repaired & flagged |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| value | financebench/cross | 5 | 0.33 | 3 | 2 | 1 | 0 | 0 |
| value | financebench/llama | 13 | 0.68 | 3 | 2 | 2 | 1 | 0 |
| value | financebench/qwen | 11 | 0.61 | 4 | 4 | 2 | 2 | 2 |
| value | finqa/cross | 41 | 0.32 | 15 | 15 | 0 | 0 | 0 |
| value | finqa/llama | 71 | 0.49 | 17 | 15 | 5 | 1 | 0 |
| value | finqa/qwen | 115 | 0.76 | 20 | 18 | 5 | 5 | 2 |
| supported | financebench/cross | 8 | 0.36 | 6 | 5 | 1 | 2 | 2 |
| supported | financebench/llama | 22 | 0.71 | 11 | 10 | 4 | 7 | 6 |
| supported | financebench/qwen | 16 | 0.67 | 9 | 9 | 2 | 5 | 5 |
| supported | finqa/cross | 41 | 0.31 | 15 | 15 | 0 | 0 | 0 |
| supported | finqa/llama | 75 | 0.49 | 21 | 19 | 6 | 2 | 1 |
| supported | finqa/qwen | 120 | 0.74 | 25 | 23 | 5 | 4 | 2 |

## FinQA reasoning strata (gold program length and type; supported grader)

| Arm | Steps | Kind | n | Baseline acc | Arbitrated acc | Rescue | Harm | Repair | Tie share | Net bounds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| finqa/cross | 1 step | arithmetic | 272 | 72.1 | 71.3 | 11 | 13 | 2 | 0.23 | [-9, +1] |
| finqa/cross | 1 step | compare | 4 | 100.0 | 75.0 | 0 | 1 | 0 | 0.25 | [-1, -1] |
| finqa/cross | 1 step | table_op | 20 | 80.0 | 85.0 | 1 | 0 | 1 | 0.25 | [+1, +2] |
| finqa/cross | 2 steps | arithmetic | 159 | 62.9 | 66.7 | 8 | 2 | 3 | 0.29 | [+3, +7] |
| finqa/cross | 3+ steps | arithmetic | 44 | 52.3 | 52.3 | 2 | 2 | 0 | 0.34 | [+0, +2] |
| finqa/cross | 3+ steps | compare | 1 | 0.0 | 100.0 | 1 | 0 | 0 | 1.0 | [+0, +1] |
| finqa/llama | 1 step | arithmetic | 272 | 66.5 | 69.5 | 15 | 7 | 4 | 0.86 | [-3, +21] |
| finqa/llama | 1 step | compare | 4 | 100.0 | 75.0 | 0 | 1 | 0 | 0.75 | [-1, -1] |
| finqa/llama | 1 step | table_op | 20 | 80.0 | 80.0 | 1 | 1 | 1 | 1.0 | [+0, +1] |
| finqa/llama | 2 steps | arithmetic | 159 | 62.9 | 67.3 | 11 | 4 | 5 | 0.86 | [-1, +14] |
| finqa/llama | 3+ steps | arithmetic | 44 | 50.0 | 50.0 | 1 | 1 | 0 | 0.86 | [-1, +3] |
| finqa/llama | 3+ steps | compare | 1 | 0.0 | 100.0 | 1 | 0 | 1 | 1.0 | [+1, +1] |
| finqa/qwen | 1 step | arithmetic | 272 | 71.0 | 73.5 | 7 | 0 | 1 | 0.74 | [+0, +11] |
| finqa/qwen | 1 step | compare | 4 | 25.0 | 75.0 | 2 | 0 | 2 | 0.5 | [+1, +2] |
| finqa/qwen | 1 step | table_op | 20 | 75.0 | 75.0 | 0 | 0 | 0 | 0.6 | [+0, +0] |
| finqa/qwen | 2 steps | arithmetic | 159 | 62.3 | 66.7 | 9 | 2 | 8 | 0.63 | [+6, +10] |
| finqa/qwen | 3+ steps | arithmetic | 44 | 43.2 | 47.7 | 2 | 0 | 1 | 0.66 | [+1, +2] |
| finqa/qwen | 3+ steps | compare | 1 | 100.0 | 0.0 | 0 | 1 | 0 | 1.0 | [-1, -1] |
