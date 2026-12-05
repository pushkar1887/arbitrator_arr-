# Operation/Numeric Failure Decomposition

Rows analyzed: 146

## Main Subtypes

- numeric_error / large_scale_or_wrong_operand_error: 20
- numeric_error / wrong_value_despite_plausible_contract: 15
- numeric_error / formula_calculation_inconsistent: 14
- operation_error / pred_ratio_expected_sum: 10
- operation_error / pred_lookup_expected_sum: 10
- numeric_error / missing_or_non_numeric_value: 10
- numeric_error / sign_direction_error: 9
- operation_error / missing_or_unknown_operation_type: 9
- operation_error / pred_lookup_expected_ratio: 5
- operation_error / pred_percentage_change_expected_difference: 3
- operation_error / pred_percentage_point_change_expected_margin: 3
- operation_error / pred_ratio_expected_percentage_point_change: 3
- operation_error / pred_average_expected_margin: 3
- operation_error / pred_percentage_change_expected_average: 2
- numeric_error / percent_ratio_scale_error: 2
- operation_error / pred_percentage_change_expected_ratio: 2
- operation_error / pred_lookup_expected_average: 2
- operation_error / pred_percentage_expected_ratio: 2
- operation_error / pred_sum_expected_percentage_point_change: 2
- operation_error / pred_average_expected_percentage_point_change: 2

## Candidate/Arbitrator Pattern

- all_candidates_failed: 137
- final_harm_correct_candidate_available: 9

## Interpretation

If most rows are all_candidates_failed, the pilot risk is base model financial reasoning, not arbitration.
If final_harm_correct_candidate_available is non-trivial, inspect the arbitrator prompt/selection logic before pilot.
If operation_eval_semantic_mismatch is high, inspect evaluator operation compatibility before changing model prompts.
