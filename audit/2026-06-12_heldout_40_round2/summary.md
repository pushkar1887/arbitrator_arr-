# Manual Audit Summary — heldout_40_strict_blind_round2
## Overall
- Rows audited: 40
- final_correct = TRUE: 24
- final_correct = FALSE: 16

## Field counts

- value_correct: TRUE=25, FALSE=15
- unit_correct: TRUE=33, FALSE=7
- year_correct: TRUE=39, FALSE=1
- operation_correct: TRUE=28, FALSE=12
- evidence_supported: TRUE=34, FALSE=6
- unsupported_claim: TRUE=4, FALSE=36
- final_correct: TRUE=24, FALSE=16

## Error category counts

- FORMULA_OR_OPERAND_PARSE_BUG: 18
- MODEL_OPERATION_ERROR: 8
- MODEL_NUMERIC_ERROR: 5
- EVAL_FALSE_NEGATIVE: 4
- UNIT_SCALE_FALSE_NEGATIVE: 2
- RETRIEVAL_MISS: 2
- UNSUPPORTED_FINAL_CLAIM: 1

## Final correctness by audit stratum

- screen_fail: TRUE=0, FALSE=3
- formula_warning: TRUE=14, FALSE=10
- diagnostic_value_correct_but_unsupported: TRUE=3, FALSE=0
- escalated: TRUE=6, FALSE=3
- screen_pass: TRUE=1, FALSE=0

## Key interpretation

- Most false rows are model-side operation/numeric/abstention failures, not retrieval misses.
- Many true rows are formula/operand parse false negatives where the evidence contains the operands and the computation is valid.
- Retrieval miss remains low in this held-out batch, but operation mistakes still matter for final correctness.
