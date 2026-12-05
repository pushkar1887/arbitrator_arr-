# Manual Audit Summary — diagnostic_40_value_correct_but_unsupported

Rows audited: 40

## Label counts

- value_correct: 40/40
- unit_correct: 40/40
- operation_correct: 40/40
- evidence_supported: 21/40
- final_correct: 21/40

## Error categories

- EVAL_FALSE_NEGATIVE: 21
- RETRIEVAL_MISS: 19

## Interpretation

This diagnostic subset was selected from rows where the automatic evaluator marked value-correct answers as unsupported. Manual audit found many automatic false negatives: the final answer was supported by cited evidence/operands, but the automatic provenance check rejected it. The remaining failures are retrieval/evidence-preview misses where the final number matched the gold answer but the provided evidence preview did not contain enough operands to verify the calculation.

Caveat: audit judgments are based on the supplied audit CSV evidence_preview, not full source filings.
