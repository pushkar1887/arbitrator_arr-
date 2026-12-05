# Adjudication of the Claude Opus Main-Track Consultation

Date: 2026-09-06

## Consultation provenance

- Claude Code version: 2.1.177
- Model reported by Claude Code: `claude-opus-4-8`
- Consultation session: `209ab3c7-10ce-4231-b70b-4c8db3c06b66`
- Primary report: `CLAUDE_OPUS_MAIN_TRACK_CONSULTATION.md`
- Consultation status: completed successfully after reading the manuscript,
  evidence ledger, audit, roadmap, implementation files, configuration, and
  canonical result summaries.
- A follow-up correction request was attempted, but the Claude account reached
  its session limit before producing an amended answer. The CLI reported that
  the limit resets at midnight Asia/Calcutta.

## High-level agreement

Claude independently agreed with the evidence ledger on the central decision:

1. The current manuscript is not ready for ACL/NAACL main track.
2. The FinQA headline values and cross-family claim do not match the canonical
   artifacts.
3. Existing paired comparison, gate ablation, gate calibration, and oracle
   capture artifacts do not support the stated routing claims.
4. The latent three-head `p_g/p_c/p_r` design is not identifiable from current
   labels.
5. Classical Learning-to-Defer already covers fallible experts and
   cost-sensitive deferral.
6. `kappa=1.5` is a utility preference, not a contribution.
7. Conformal harm control is not feasible as a core claim with eight
   development harms.
8. Agreement-and-both-wrong recovery is sparse and post hoc.
9. The smallest plausible main-track contribution is incremental predictive
   value from answer-contract/evidence signals over calibrated confidence and
   hard rules at matched cost.
10. The correct order is zero-call scientific repair, a falsification gate,
    and only then one new confirmatory finance benchmark.

## Correction to Claude's evaluator-certification finding

Claude originally stated that the numeric `0.975` and qualitative `0.867`
certification values had no artifact provenance. That statement is too broad.

### Existing development-audit materials

The following materials exist:

- `D:\emnlp_indus\connfab_down\heldout_40_round3_strict_blind_labeled.csv`
- `D:\emnlp_indus\New folder\confab_runs_v7_clean\e1_round3_certification\heldout_40_round3_strict_blind.csv.blind_key.csv`
- `D:\emnlp_indus\New folder\confab_runs_v7_clean\e1_round3_certification\round3_auto_manual_disagreements_8.csv`
- `D:\emnlp_indus\New folder\confab_runs_v8_dev\check_b_qualitative_cert_v2qual\check_b_15_qualitative_certification_summary.json`

Therefore, evaluator-development audits were performed. The problem is broken
lineage, ambiguous reporting, and lack of final-output certification, not total
absence of audit work.

### Current numeric re-score

The 40 labeled numeric-round rows were matched to the saved combined JSONL and
re-evaluated with the current evaluator implementation. The result was:

| Quantity | Value |
|---|---:|
| Labeled rows | 40 |
| Matched rows | 40 |
| Agreement | 38/40 = 0.950 |
| True positive | 24 |
| True negative | 14 |
| False positive | 1 |
| False negative | 1 |
| FN rate among manual positives | 0.040 |

This does not reproduce the manuscript's `0.975` with zero false negatives.
No current scored summary artifact establishing that exact claim was located.

One disagreement is itself a likely manual-label error: the manual audit calls
the FIS lease-payment example a retrieval miss, but the displayed `chunk_3`
contains both cited operands (`35269` and `249038`). This row requires fresh
blind adjudication rather than automatic relabeling.

### Qualitative certification

The current saved v2 qualitative summary reports:

| Quantity | Value |
|---|---:|
| Rows | 15 |
| Final-verdict agreement | 11/15 = 0.733 |
| Evidence agreement | 13/15 = 0.867 |
| False positives | 2 |
| False negatives | 2 |

The manuscript's phrase `qualitative support-path agreement 0.867` is only
defensible if explicitly defined as evidence-support agreement. It is not the
overall final-correctness agreement.

### Final-system audit remains missing

The final 200-row blind queue still has zero completed human labels. Even if
the evaluator-development audits are repaired and documented, they do not
replace a manual audit of the final headline-system outputs.

## Corrected severity

- **Fatal for the current manuscript**: the final 200-row audit is empty while
  the manuscript presents automatic-screen results as headline supported
  correctness.
- **Major-to-fatal provenance issue**: exact evaluator certification numbers do
  not currently reproduce from a single versioned script and artifact bundle.
- **Major reporting error**: `0.867` is evidence agreement, not overall
  qualitative verdict agreement.
- **Repairable**: reconstruct the certification bundle, adjudicate disputed
  rows, rerun one versioned scoring script, and report separate numeric,
  qualitative-final, and qualitative-evidence agreement with FP/FN counts.

## Effect on the consultation recommendation

The correction does not change the recommended Stage A and falsification-gate
sequence. It changes only the wording of Claude's F3:

> Evaluator development was manually audited, but the certification lineage is
> fragmented, the current exact headline rates do not reproduce cleanly, the
> qualitative rate is ambiguously labeled, and the final 200-row output audit
> remains unlabelled.

No claim from the original consultation should be forwarded without this
correction attached.
