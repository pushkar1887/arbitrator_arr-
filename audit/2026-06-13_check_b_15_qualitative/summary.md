# check_b_15 qualitative blind audit summary

## Overall

- Rows audited: 15
- final_correct TRUE: 12
- final_correct FALSE: 3

## Field counts

- value_correct: TRUE=13, FALSE=2
- unit_correct: TRUE=15, FALSE=0
- entity_correct: TRUE=15, FALSE=0
- year_correct: TRUE=14, FALSE=1
- operation_correct: TRUE=13, FALSE=2
- evidence_supported: TRUE=13, FALSE=2
- unsupported_claim: TRUE=2, FALSE=13
- final_correct: TRUE=12, FALSE=3

## Error-category counts

- CORRECT: 12
- ARBITRATION_HARM: 1
- MODEL_YEAR_PERIOD_ERROR: 1
- UNSUPPORTED_FINAL_CLAIM: 1

## Dataset counts

- financebench: 15

## Audit-stratum counts

- escalated: 4
- formula_warning: 7
- diagnostic_value_correct_but_unsupported: 1
- parse_error: 1
- human_review_recommended: 2

## Main conclusion

- Most rows are FinanceBench oracle-gold qualitative or lookup rows; 12/15 are manually final-correct.
- The incorrect cases are not retrieval misses. They are mostly final-answer selection / unsupported-year-or-extra-claim / missing expected quantitative detail.
- For FinQA-style computed answers, the usual rule still applies: operands can support a computed final answer even when the final number is not written directly.