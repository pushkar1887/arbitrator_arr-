# Manual audit summary

Rows audited: 58

## Boolean label counts

### value_correct
- TRUE: 36
- FALSE: 22

### unit_correct
- TRUE: 57
- FALSE: 1

### year_correct
- TRUE: 55
- FALSE: 3

### operation_correct
- TRUE: 40
- FALSE: 18

### evidence_supported
- TRUE: 57
- FALSE: 1

### unsupported_claim
- FALSE: 48
- TRUE: 10

### final_correct
- TRUE: 36
- FALSE: 22

## Error categories

- FORMULA_OR_OPERAND_PARSE_BUG: 26
- MODEL_OPERATION_ERROR: 16
- EVAL_FALSE_NEGATIVE: 10
- MODEL_NUMERIC_ERROR: 4
- RETRIEVAL_MISS: 1
- MODEL_YEAR_PERIOD_ERROR: 1

## Final correctness by stratum

final_correct                             FALSE  TRUE
audit_stratum                                        
diagnostic_value_correct_but_unsupported      0     1
escalated                                     2     5
formula_warning                              19    13
preview_suspect_reaudit                       1    17

## Main interpretation

Most final-correct rows were previously unsupported because the evaluator/provenance scorer struggled with formula parsing, named operands, percent/ratio handling, period handling, or direct lookup support. Rows marked false are mainly model operation/numeric errors rather than retrieval misses.
