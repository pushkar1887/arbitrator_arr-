# FinQA R1 input: untouched pool and gold audit (zero API calls)

Built by `prepare_public_data.py --dataset finqa_r1` from the official FinQA test and dev files with `normalize_finqa`, the normalizer the June runs used. Rows are not modified; per-item flags are in the strata CSV. Input SHA-256 values are in `manifest.json`.

| Split | Rows | Excluded (answered by an earlier run) | Untouched |
|---|---:|---:|---:|
| test | 1,147 | 104 | 1,043 |
| dev | 883 | 748 | 135 |
| total | 2,030 | 852 | 1,178 |

- **In scope: 1,158.** An item is in scope when the frozen grader accepts its own gold as an answer, both as written and, for a gold that is only a number, in canonical form (no $ or commas, a leading zero, % kept). Otherwise the correct value, written normally, cannot be graded correct. Out of scope: 20 items {'empty_gold': 15, 'canonical_form_rejected': 5}. `canonical_form_rejected` items have golds such as ".385", which the frozen grader reads as 385: it accepts "385" and rejects "0.385".
- Retrieval-inspected items in scope (June retrieval diagnostic only; sensitivity split): 275.
- **Gold string vs annotated program:** in 72 in-scope items the value the gold program executes to is graded wrong against the gold string ({'different_value': 51, 'sign_flip': 11, 'power_of_ten': 9, 'gold_not_a_number': 1}). A model that runs the annotated program exactly is graded wrong on these items. They stay in scope (the frozen grader defines correct) and form a pre-registered sensitivity split; `program_inconsistent_golds.csv` lists them.
- Gold units: {'percent': 668, 'none': 497, 'shares': 1, 'usd': 7, 'usd_million': 4, 'usd_thousand': 1}. A gold carrying a currency or share unit rejects a bare-number answer unless the answer's `unit` field is filled.
