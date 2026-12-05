# E7: public gold noise on Stage A FinQA items (zero API calls, exploratory)

An item's gold is *program-inconsistent* when the value its annotated FinQA program executes to is graded wrong against its gold string by the frozen grader (`confab/targets.py: gold_audit`; plain, x100 with %, or with %). A model that runs the annotated program exactly is graded wrong on such items.

- 36 of 500 Stage A FinQA items (7.2%) are program-inconsistent: {'different_value': 28, 'power_of_ten': 3, 'unit_or_format': 1, 'sign_flip': 4}.
- Gold not accepted as its own answer: 9; no executed value: 13.

Arms share the same items, so the rows below are not independent.

| Grader | Arm | Inconsistent | Rescues (on inc.) | Harms (on inc.) | Both wrong on inc. | Persona answers wrong but = program |
|---|---:|---:|---:|---:|---:|---:|
| value | finqa/cross | 36 (7.2%) | 21 (1) | 15 (1) | 18 | 19 / 72 |
| value | finqa/llama | 36 (7.2%) | 23 (2) | 13 (0) | 17 | 18 / 72 |
| value | finqa/qwen | 36 (7.2%) | 19 (3) | 4 (0) | 20 | 20 / 72 |
| supported | finqa/cross | 36 (7.2%) | 23 (2) | 18 (1) | 18 | 19 / 72 |
| supported | finqa/llama | 36 (7.2%) | 29 (2) | 14 (0) | 18 | 18 / 72 |
| supported | finqa/qwen | 36 (7.2%) | 20 (3) | 3 (0) | 20 | 20 / 72 |

## Fragility with the 44 gold-noise items removed (program-inconsistent or not self-accepted; supported grader)

| Arm | Subset | n | Rescue overlap tie A vs B | Rescue overlap supported vs value | Rescue bounds | Net bounds | Net sign identified |
|---|---:|---:|---:|---:|---:|---:|---:|
| finqa/cross | all | 500 | 0.64 | 0.83 | [18, 28] | [-6, +12] | no |
| finqa/cross | without_gold_noise | 456 | 0.65 | 0.86 | [17, 26] | [-6, +11] | no |
| finqa/llama | all | 500 | 0.28 | 0.79 | [13, 46] | [-5, +39] | no |
| finqa/llama | without_gold_noise | 456 | 0.28 | 0.78 | [12, 43] | [-5, +36] | no |
| finqa/qwen | all | 500 | 0.44 | 0.77 | [12, 27] | [+7, +24] | yes |
| finqa/qwen | without_gold_noise | 456 | 0.42 | 0.74 | [10, 24] | [+5, +21] | yes |
