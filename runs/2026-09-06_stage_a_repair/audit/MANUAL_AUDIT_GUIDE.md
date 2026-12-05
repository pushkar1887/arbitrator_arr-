# CONFAB Manual Audit Guide

Use the audit queue produced by `build_manual_audit_queue.py`.

Each audited item is identified by the composite key:
`run_id`, `instance_id`, `dataset`, `system`, `family`,
`threshold_profile`, and `evidence_regime`. Do not collapse labels only by
`instance_id`; the same question can appear under several systems and evidence
regimes.

For paper-facing claims, use at least two annotators per audited item and fill
`auditor_id`. Inter-annotator agreement is computed over matched composite
items, not over all rows with the same question.

Rows marked `audit_duplicate=1` are duplicate-label rows for IAA. If duplicate
labels disagree on `final_correct` or `evidence_supported`, adjudicate before
using the item in paper-facing manual metrics. A GO decision requires acceptable
kappa/alpha, not only a large row count.

## Labels

- `final_correct`: `1` if the final answer is correct, `0` otherwise.
- `value_correct`: `1` if the main numeric/boolean/text answer value is correct.
- `unit_correct`: `1` if the unit or scale is correct.
- `entity_correct`: `1` if the company, segment, or named entity is correct.
- `year_correct`: `1` if the period or fiscal year is correct.
- `operation_correct`: `1` if the arithmetic/comparison operation is correct.
- `evidence_supported`: `1` if the cited evidence directly supports the answer.
- `unsupported_claim`: `1` if the answer includes a material claim not supported by evidence.
- `provenance_correct`: legacy alias for `evidence_supported`.
- `unsupported_claim_present`: legacy alias for `unsupported_claim`.
- `source_answer_a_correct` / `source_answer_b_correct`: correctness of each
  source answer before arbitration.
- `selected_source_correct`: `1` if the selected/arbitrated source is the
  correct source when the answer is copied or merged from a candidate.
- `calculation_valid`: `1` if the arithmetic or formula is valid.
- `scale_correct`: `1` if million/billion/thousand/percent/bps scale is correct.
- `period_correct`: alias for period/fiscal-year correctness when a finer label
  is needed.
- `evidence_ids_valid`: `1` if every cited evidence ID exists in the supplied
  evidence set.
- `answer_supported_by_cited_evidence`: `1` if the cited evidence directly
  supports the final answer, not merely the answer text appearing somewhere in
  the context.
- `conflict_label`: one of `real_conflict`, `benign_difference`, `wrong_agreement`, `insufficient_evidence`.
- `arbitration_outcome`: one of `rescue`, `harm`, `both_wrong_fail`, `both_correct_no_gain`, `needs_manual_review`, `noise_or_unclear`.
- `error_category`: one of `retrieval_miss`, `numeric_reasoning`, `evidence_misuse`, `conflict_detector_miss`, `arbitrator_error`, `format_error`, `other`.

## Audit sample

Audit at least:

- all cross-family disagreements in the pilot;
- all cases where CONFAB disagrees with Single RAG;
- 30 randomly sampled non-conflict cases;
- every case with malformed JSON or abstention.

The paper should report manual provenance and unsupported-claim metrics from
this audit rather than relying only on automatic string matching.

Automatic fields such as `automatic_correct`, `automatic_value_correct`,
`automatic_evidence_supported`, and `automatic_arbitration_outcome` are
screening hints. They are not final truth labels and must not be used as the
primary correctness metric in the paper.

Manual gains versus Single RAG, self-check, or random budget-matched arbitration
must be paired by the composite key above. Do not subtract unpaired system means
from a priority-biased audit queue.

Do not treat cross-family disagreement as useful unless the manual audit labels
show a `rescue` outcome without introducing evidence-support failures.
