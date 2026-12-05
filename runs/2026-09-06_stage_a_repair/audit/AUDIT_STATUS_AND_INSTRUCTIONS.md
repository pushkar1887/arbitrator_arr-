# CONFAB Stage-A Manual Audit Status

Date: 2026-09-06

## Blocking status

**Status: HUMAN LABELING REQUIRED**

The final audit queue contains 200 rows and currently has zero completed
`final_correct`, `evidence_supported`, or `auditor_id` values. Automatic
analysis must not fill these fields.

Label this working copy:

`final_audit_200_blind_TO_LABEL.csv`

Do not open or use the private key while labeling:

`private/final_audit_200_blind_key.csv`

Use:

`MANUAL_AUDIT_GUIDE.md`

The second annotator labels this separate, still-blank 60-row file:

`auditor2_overlap_60_blind.csv`

Its deterministic assignment manifest is private:

`private/auditor2_overlap_assignment.csv`

## Required human protocol

1. Keep system, family, automatic verdict, and arbitration outcome blinded.
2. Label `value_correct`, `unit_correct`, `entity_correct`, `year_correct`,
   `operation_correct`, `evidence_supported`, `unsupported_claim`, and
   `final_correct` from the question, answer, and complete visible evidence.
3. Use `final_correct = value AND unit AND entity AND year AND operation AND
   evidence support AND NOT unsupported claim` where each dimension applies.
4. Record a diagnostic `error_category` and one-line `audit_notes`.
5. Assign a real nonempty `auditor_id`.
6. A second independent annotator must label a predeclared overlap before
   identities are unblinded. Do not let the first annotator's labels appear in
   the second annotator's file.
7. Adjudicate every disagreement and preserve both original labels.

## Existing evaluator-development lineage

The earlier development audits exist but do not replace this final-output
audit.

| Audit | Current verified result | Limitation |
|---|---:|---|
| Numeric round-3, 40 rows | current evaluator agreement 38/40 = 0.950; FP=1, FN=1 | one manual retrieval-miss label appears inconsistent with its displayed evidence and needs re-adjudication |
| Qualitative Check B, 15 rows | final-verdict agreement 11/15 = 0.733 | too small and below the stated 0.85 gate |
| Qualitative evidence support | evidence agreement 13/15 = 0.867 | this is evidence agreement, not overall final-correctness agreement |
| Final headline systems, 200 rows | 0/200 labeled | blocking |

## Completion gate

Do not describe headline supported accuracy as manually certified until:

- at least 100 final-output rows carry valid labels;
- the planned double-labeled overlap is complete;
- Cohen's kappa and raw agreement are reported for final correctness and
  evidence support;
- automatic false positives and false negatives are reported separately;
- all disagreements are adjudicated;
- the labeled file is joined back to the private key only after labeling ends;
- the exact labeled file and scoring script are checksum-pinned.
