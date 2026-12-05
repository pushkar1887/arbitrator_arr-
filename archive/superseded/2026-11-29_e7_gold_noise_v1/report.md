# E7: public gold noise on Stage A FinQA items (zero API calls, exploratory)

An item's gold is *program-inconsistent* when the value its annotated FinQA program executes to is graded wrong against its gold string by the frozen grader (`confab/targets.py: gold_audit`; plain, x100 with %, or with %). A model that runs the annotated program exactly is graded wrong on such items.

- 36 of 500 Stage A FinQA items (7.2%) are program-inconsistent: {'different_value': 28, 'power_of_ten': 3, 'sign_flip': 4, 'unit_or_format': 1}.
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
