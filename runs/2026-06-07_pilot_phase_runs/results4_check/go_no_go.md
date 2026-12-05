# CONFAB Pilot Go/No-Go Report

Decision: **NO-GO**

## Checks
- decision rule: GO requires manual labels, IAA, non-stale outputs, public non-oracle evidence, and cost no worse than full arbitration.
- diagnostic only: finqa/llama/balanced/retrieved_bm25: CONFAB vs full arbitration savings=19.9%, quality_gap=0.0% -> fails automatic screen
- diagnostic only: finqa/qwen/balanced/retrieved_bm25: CONFAB vs full arbitration savings=13.6%, quality_gap=0.0% -> fails automatic screen
- required check failed: manual_audit_n < 100
- required check failed: manual_final_accuracy_delta_vs_single missing
- required check failed: manual_harm_rate missing
- required check failed: manual_rescue_rate missing
- required check failed: evidence_supported_rate missing
- required check failed: cohen_kappa_final_correct missing
- required check failed: cohen_kappa_evidence_supported missing
- required check failed: cost_per_supported_correct_delta_vs_full_arbitration missing
- required check failed: CONFAB does not beat self-check on paired supported accuracy
- required check failed: paired_ci_low_vs_self_check <= 0
- required check failed: CONFAB does not beat random budget-matched arbitration
- required check failed: paired_ci_low_vs_random_budget_matched <= 0
- arbitration outcome counts: {"both_wrong_fail": 696, "harm": 4}
- metrics: {"cohen_kappa_evidence_supported": null, "cohen_kappa_final_correct": null, "cost_per_supported_correct_delta_vs_full_arbitration": null, "evidence_supported_rate": null, "has_public_non_oracle_confab": true, "json_failure_rate": 0.0, "manual_audit_n": 0, "manual_audit_queued_n": 0, "manual_final_accuracy_delta_vs_random_budget_matched": null, "manual_final_accuracy_delta_vs_self_check": null, "manual_final_accuracy_delta_vs_single": null, "manual_harm_rate": null, "manual_rescue_rate": null, "paired_ci_low_vs_random_budget_matched": 0.0, "paired_ci_low_vs_self_check": 0.0, "paired_delta_vs_random_budget_matched": 0.0, "paired_delta_vs_self_check": 0.0, "stale_output_rate": 0.0}

## Reminder

Automatic correctness is only a screening signal. Final paper claims require manual supported-correctness and provenance audit.
