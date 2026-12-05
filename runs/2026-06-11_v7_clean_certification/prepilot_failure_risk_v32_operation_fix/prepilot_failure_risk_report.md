# Pre-Pilot Failure Risk Report

This is a zero-API diagnostic. It predicts likely pilot failures from existing logs and candidate inputs; it is not a final evaluation.

## Inputs

- Run JSONL files: 2
- Candidate input files: 2

## Hard Risks

- Retrieval risk detected: 534 variant/top-k rows have missing operands, gold lines, unit, or period context.

## A/B Confound Summary

- financebench / full_arbitration / llama: A=0.48, B=0.44, final=0.52, B-A=-0.03999999999999998
- financebench / full_arbitration / qwen: A=0.48, B=0.5, final=0.48, B-A=0.020000000000000018
- finqa / full_arbitration / llama: A=0.56, B=0.6, final=0.68, B-A=0.039999999999999925
- finqa / full_arbitration / qwen: A=0.61, B=0.635, final=0.655, B-A=0.025000000000000022

## Failure Counts

- financebench / full_arbitration / llama / numeric_error: 7
- financebench / full_arbitration / llama / operation_error: 8
- financebench / full_arbitration / llama / unit_scale_error: 6
- financebench / full_arbitration / llama / unsupported_final_claim: 3
- financebench / full_arbitration / qwen / numeric_error: 5
- financebench / full_arbitration / qwen / operation_error: 12
- financebench / full_arbitration / qwen / unit_scale_error: 5
- financebench / full_arbitration / qwen / unsupported_final_claim: 4
- finqa / full_arbitration / llama / numeric_error: 34
- finqa / full_arbitration / llama / operation_error: 20
- finqa / full_arbitration / llama / schema_or_parse_error: 1
- finqa / full_arbitration / llama / unit_scale_error: 4
- finqa / full_arbitration / llama / unsupported_final_claim: 5
- finqa / full_arbitration / qwen / numeric_error: 35
- finqa / full_arbitration / qwen / operation_error: 28
- finqa / full_arbitration / qwen / unit_scale_error: 4
- finqa / full_arbitration / qwen / unsupported_final_claim: 2

## Gate Summary

- financebench / llama: rescue=3, harm=1, neutral=46
- financebench / qwen: rescue=1, harm=1, neutral=48
- finqa / llama: rescue=23, harm=1, neutral=176
- finqa / qwen: rescue=9, harm=4, neutral=187
- Best in-band curve row: logistic_gate threshold=0.0547 esc=0.45 net=21.5

## Retrieval Risk Summary

- financebench / hybrid_safe / top_k=5: risk=0.24, all_operands=None, operand_recall=None, period=0.9285714285714286
- financebench / hybrid_safe / top_k=8: risk=0.24, all_operands=None, operand_recall=None, period=0.9285714285714286
- financebench / hybrid_safe / top_k=10: risk=0.24, all_operands=None, operand_recall=None, period=0.9285714285714286
- financebench / old_bm25 / top_k=5: risk=0.24, all_operands=None, operand_recall=None, period=0.9285714285714286
- financebench / old_bm25 / top_k=8: risk=0.24, all_operands=None, operand_recall=None, period=0.9285714285714286
- financebench / old_bm25 / top_k=10: risk=0.24, all_operands=None, operand_recall=None, period=0.9285714285714286
- finqa / hybrid_safe / top_k=5: risk=0.385, all_operands=1.0, operand_recall=1.0, period=0.9863945578231292
- finqa / hybrid_safe / top_k=8: risk=0.385, all_operands=1.0, operand_recall=1.0, period=0.9863945578231292
- finqa / hybrid_safe / top_k=10: risk=0.385, all_operands=1.0, operand_recall=1.0, period=0.9863945578231292
- finqa / old_bm25 / top_k=5: risk=0.385, all_operands=1.0, operand_recall=1.0, period=0.9863945578231292
- finqa / old_bm25 / top_k=8: risk=0.385, all_operands=1.0, operand_recall=1.0, period=0.9863945578231292
- finqa / old_bm25 / top_k=10: risk=0.385, all_operands=1.0, operand_recall=1.0, period=0.9863945578231292

## Required Interpretation

Do not run the real pilot if a hard risk is present and the failure class is fixable without using pilot labels.
