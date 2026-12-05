# CONFAB Stage-A Verification Record

Date: 2026-09-06

## Runtime Verification

- Command: `python -m unittest discover -s tests`
- Result: `181` tests ran; `OK`; exit code `0`.
- Command: `python -m py_compile confab\counterfactuals.py scripts\evaluate_counterfactual_policies.py scripts\evaluate_confab_outputs.py scripts\make_paper_artifacts.py`
- Result: exit code `0`.
- Tracked-diff whitespace check: exit code `0`; only Git's Windows LF-to-CRLF warning was emitted.

## G1 Artifact Validation

- Confirmation scope: `retrospective_diagnostic_only`.
- Decision: `INSUFFICIENT_EVENTS`.
- Directional result: `NOT_CONSISTENT`.
- Development counterfactual rows: `500`.
- Retrospective evaluation counterfactual rows: `1,800`.
- Predictor summary rows: `96`.
- Reliability-bin rows: `720`.
- Exact policy operating points: `36`.
- Policy-curve rows: `1,134`.
- Matched-budget comparison rows: `36`.
- Resolved runtime arguments are present in `counterfactual/g1_report.json`.
- Ordered names for all five feature groups are present in `counterfactual/g1_report.json`.

## Provenance Validation

- Protected input/configuration files checked: `6`.
- Before/after hash or length mismatches: `0`.
- Executed implementation files hashed in the G1 report: `4`.
- Current implementation-hash mismatches: `0`.
- Raw result JSONL files modified by Stage A: `0`.
- Paid API/model-generation calls made by Stage A: `0`.

## Calibration Validation

- Equal confidence values are pooled before isotonic PAV fitting.
- Brier scores and reliability bins for confidence target `BASELINE_ERROR` only.
- Confidence-to-RESCUE and confidence-to-HARM comparisons are ranking-only AUPRC diagnostics; their Brier fields are blank.
- Invalid confidence reliability rows against RESCUE/HARM: `0`.

## Manual-Audit Boundary

- Final blind audit queue: `200` rows, `0` labels completed.
- Independent second-annotator overlap: `60` rows, `0` labels completed.
- No human label was generated or inferred automatically.
- Manual certification therefore remains incomplete.
