# E4: signals and routers under every target (zero API calls, exploratory)

Targets: value or supported grader x tie -> A or tie -> B, plus the policy-invariant repair/override target. Rankers: the six E0 signals, the frozen gate v7 score, an SRR-style signed predictor (two L2-logistic heads on the 14 gate features, cross-fitted over 5 filing-grouped folds, refitted for every target), and random. Intervals and p-values: 95% percentile bootstrap resampling filings; Holm over the six comparisons within each arm x target.

## The six pre-specified comparisons

- `c1_hard_rules_vs_learned_gate`: net value per 100 items: hard-rule set minus the learned gate's top-k at the same k.
- `c2_conflict_vs_confidence`: AUROC: legacy conflict score minus low minimum confidence.
- `c3_evidence_overlap_vs_confidence`: AUROC: low evidence overlap minus low minimum confidence.
- `c4_srr_vs_confab_gate`: net value per 100 items: SRR-style signed predictor minus the CONFAB gate, same rate.
- `c5_confab_gate_vs_random`: net value per 100 items: CONFAB gate minus random escalation, same rate.
- `c6_arbitration_vs_best_single`: accuracy points: arbitrated answer minus the better persona.

## H4 check: 7 of 36 arm x comparison cells change their conclusion across the 4 definitions

A conclusion is significant-positive, significant-negative or not significant after Holm. For reference, 12 cells flip the sign of the point estimate at least once, mostly between non-significant estimates; those flips are not counted.

| Arm | Comparison | Conclusions | Conclusion changes | Estimates by target |
|---|---:|---:|---:|---:|
| financebench/cross | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: -2.00 (Holm p 1.000); value/tieB: -2.00 (Holm p 1.000); supported/tieA: -1.00 (Holm p 1.000); supported/tieB: -1.00 (Holm p 1.000) |
| financebench/cross | c2_conflict_vs_confidence | ns | no | value/tieA: +0.04 (Holm p 1.000); value/tieB: +0.12 (Holm p 1.000); supported/tieA: +0.07 (Holm p 1.000); supported/tieB: +0.05 (Holm p 1.000) |
| financebench/cross | c3_evidence_overlap_vs_confidence | ns | no | value/tieA: -0.03 (Holm p 1.000); value/tieB: -0.03 (Holm p 1.000); supported/tieA: +0.07 (Holm p 1.000); supported/tieB: +0.07 (Holm p 1.000) |
| financebench/cross | c4_srr_vs_confab_gate | ns | no | value/tieA: +0.00 (Holm p 1.000); value/tieB: -2.00 (Holm p 1.000); supported/tieA: +2.00 (Holm p 1.000); supported/tieB: +0.00 (Holm p 1.000) |
| financebench/cross | c5_confab_gate_vs_random | ns | no | value/tieA: -1.00 (Holm p 1.000); value/tieB: +0.21 (Holm p 1.000); supported/tieA: -0.79 (Holm p 1.000); supported/tieB: +0.21 (Holm p 1.000) |
| financebench/cross | c6_arbitration_vs_best_single | ns | no | value/tieA: +5.00 (Holm p 0.900); value/tieB: +5.00 (Holm p 0.900); supported/tieA: +6.00 (Holm p 0.648); supported/tieB: +6.00 (Holm p 0.648) |
| financebench/llama | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: -2.00 (Holm p 1.000); value/tieB: -1.00 (Holm p 1.000); supported/tieA: -1.00 (Holm p 1.000); supported/tieB: +0.00 (Holm p 1.000) |
| financebench/llama | c2_conflict_vs_confidence | ns | no | value/tieA: +0.10 (Holm p 1.000); value/tieB: +0.20 (Holm p 0.856); supported/tieA: +0.06 (Holm p 1.000); supported/tieB: +0.11 (Holm p 1.000) |
| financebench/llama | c3_evidence_overlap_vs_confidence | ns | no | value/tieA: +0.00 (Holm p 1.000); value/tieB: +0.00 (Holm p 1.000); supported/tieA: +0.05 (Holm p 1.000); supported/tieB: +0.04 (Holm p 1.000) |
| financebench/llama | c4_srr_vs_confab_gate | ns | no | value/tieA: +0.00 (Holm p 1.000); value/tieB: +0.11 (Holm p 1.000); supported/tieA: -0.56 (Holm p 1.000); supported/tieB: +0.00 (Holm p 1.000) |
| financebench/llama | c5_confab_gate_vs_random | ns | no | value/tieA: -0.36 (Holm p 1.000); value/tieB: -0.04 (Holm p 1.000); supported/tieA: +1.88 (Holm p 0.350); supported/tieB: +2.20 (Holm p 0.615) |
| financebench/llama | c6_arbitration_vs_best_single | +/ns | **yes** | value/tieA: +4.00 (Holm p 1.000); value/tieB: +4.00 (Holm p 1.000); supported/tieA: +12.00 (Holm p 0.000); supported/tieB: +12.00 (Holm p 0.000) |
| financebench/qwen | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: +1.00 (Holm p 1.000); value/tieB: +0.00 (Holm p 1.000); supported/tieA: +1.00 (Holm p 1.000); supported/tieB: +0.00 (Holm p 1.000) |
| financebench/qwen | c2_conflict_vs_confidence | ns | no | value/tieA: -0.17 (Holm p 1.000); value/tieB: -0.02 (Holm p 1.000); supported/tieA: -0.10 (Holm p 1.000); supported/tieB: -0.03 (Holm p 1.000) |
| financebench/qwen | c3_evidence_overlap_vs_confidence | -/ns | **yes** | value/tieA: -0.27 (Holm p 0.000); value/tieB: -0.15 (Holm p 0.997); supported/tieA: -0.03 (Holm p 1.000); supported/tieB: +0.01 (Holm p 1.000) |
| financebench/qwen | c4_srr_vs_confab_gate | ns | no | value/tieA: -2.00 (Holm p 1.000); value/tieB: -3.00 (Holm p 0.852); supported/tieA: -1.00 (Holm p 1.000); supported/tieB: -2.00 (Holm p 1.000) |
| financebench/qwen | c5_confab_gate_vs_random | ns | no | value/tieA: -0.02 (Holm p 1.000); value/tieB: +0.96 (Holm p 1.000); supported/tieA: +1.96 (Holm p 0.996); supported/tieB: +2.94 (Holm p 0.192) |
| financebench/qwen | c6_arbitration_vs_best_single | ns | no | value/tieA: +2.00 (Holm p 1.000); value/tieB: +2.00 (Holm p 1.000); supported/tieA: +5.00 (Holm p 0.996); supported/tieB: +5.00 (Holm p 0.830) |
| finqa/cross | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: +0.40 (Holm p 1.000); value/tieB: +0.00 (Holm p 1.000); supported/tieA: +0.00 (Holm p 1.000); supported/tieB: -0.40 (Holm p 1.000) |
| finqa/cross | c2_conflict_vs_confidence | + | no | value/tieA: +0.26 (Holm p 0.006); value/tieB: +0.28 (Holm p 0.000); supported/tieA: +0.23 (Holm p 0.006); supported/tieB: +0.25 (Holm p 0.006) |
| finqa/cross | c3_evidence_overlap_vs_confidence | ns | no | value/tieA: -0.02 (Holm p 1.000); value/tieB: +0.01 (Holm p 1.000); supported/tieA: -0.01 (Holm p 1.000); supported/tieB: +0.01 (Holm p 1.000) |
| finqa/cross | c4_srr_vs_confab_gate | ns | no | value/tieA: -0.40 (Holm p 1.000); value/tieB: -0.80 (Holm p 0.789); supported/tieA: -0.60 (Holm p 1.000); supported/tieB: -0.20 (Holm p 1.000) |
| finqa/cross | c5_confab_gate_vs_random | ns | no | value/tieA: +0.81 (Holm p 0.385); value/tieB: +0.74 (Holm p 0.585); supported/tieA: +0.94 (Holm p 0.240); supported/tieB: +0.67 (Holm p 0.832) |
| finqa/cross | c6_arbitration_vs_best_single | ns | no | value/tieA: +2.20 (Holm p 0.632); value/tieB: +2.20 (Holm p 0.632); supported/tieA: +2.60 (Holm p 0.412); supported/tieB: +2.60 (Holm p 0.515) |
| finqa/llama | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: -0.20 (Holm p 1.000); value/tieB: +0.20 (Holm p 1.000); supported/tieA: -0.20 (Holm p 0.906); supported/tieB: +0.00 (Holm p 1.000) |
| finqa/llama | c2_conflict_vs_confidence | +/ns | **yes** | value/tieA: +0.16 (Holm p 0.170); value/tieB: +0.24 (Holm p 0.012); supported/tieA: +0.19 (Holm p 0.030); supported/tieB: +0.21 (Holm p 0.008) |
| finqa/llama | c3_evidence_overlap_vs_confidence | ns | no | value/tieA: -0.10 (Holm p 0.728); value/tieB: -0.11 (Holm p 0.210); supported/tieA: -0.11 (Holm p 0.228); supported/tieB: -0.12 (Holm p 0.054) |
| finqa/llama | c4_srr_vs_confab_gate | ns | no | value/tieA: +0.20 (Holm p 1.000); value/tieB: -0.40 (Holm p 1.000); supported/tieA: -1.20 (Holm p 0.378); supported/tieB: -1.20 (Holm p 0.158) |
| finqa/llama | c5_confab_gate_vs_random | +/ns | **yes** | value/tieA: +0.80 (Holm p 0.728); value/tieB: +1.56 (Holm p 0.128); supported/tieA: +1.60 (Holm p 0.104); supported/tieB: +2.08 (Holm p 0.005) |
| finqa/llama | c6_arbitration_vs_best_single | + | no | value/tieA: +3.40 (Holm p 0.036); value/tieB: +3.40 (Holm p 0.030); supported/tieA: +4.60 (Holm p 0.000); supported/tieB: +4.60 (Holm p 0.000) |
| finqa/qwen | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: +0.20 (Holm p 1.000); value/tieB: -0.20 (Holm p 1.000); supported/tieA: +0.00 (Holm p 1.000); supported/tieB: -0.20 (Holm p 1.000) |
| finqa/qwen | c2_conflict_vs_confidence | ns | no | value/tieA: +0.02 (Holm p 1.000); value/tieB: +0.01 (Holm p 1.000); supported/tieA: +0.08 (Holm p 0.764); supported/tieB: +0.02 (Holm p 1.000) |
| finqa/qwen | c3_evidence_overlap_vs_confidence | -/ns | **yes** | value/tieA: -0.18 (Holm p 0.085); value/tieB: -0.25 (Holm p 0.006); supported/tieA: -0.21 (Holm p 0.012); supported/tieB: -0.28 (Holm p 0.000) |
| finqa/qwen | c4_srr_vs_confab_gate | ns | no | value/tieA: -1.40 (Holm p 0.285); value/tieB: -1.00 (Holm p 0.832); supported/tieA: -0.88 (Holm p 0.300); supported/tieB: -0.80 (Holm p 0.816) |
| finqa/qwen | c5_confab_gate_vs_random | +/ns | **yes** | value/tieA: +1.20 (Holm p 0.284); value/tieB: +0.96 (Holm p 0.832); supported/tieA: +1.69 (Holm p 0.024); supported/tieB: +1.45 (Holm p 0.212) |
| finqa/qwen | c6_arbitration_vs_best_single | +/ns | **yes** | value/tieA: +3.20 (Holm p 0.084); value/tieB: +3.20 (Holm p 0.070); supported/tieA: +3.80 (Holm p 0.015); supported/tieB: +3.80 (Holm p 0.015) |

## AUROC of each ranker for rescues, by target (mean over arms)

| Ranker | value/tieA | value/tieB | supported/tieA | supported/tieB | repair_override |
|---|---:|---:|---:|---:|---:|
| low_confidence_min | 0.600 | 0.584 | 0.537 | 0.538 | 0.562 |
| hard_rule_fired | 0.586 | 0.634 | 0.675 | 0.684 | 0.675 |
| legacy_conflict_score | 0.668 | 0.723 | 0.625 | 0.641 | 0.555 |
| answer_dissimilarity | 0.673 | 0.698 | 0.580 | 0.592 | 0.506 |
| numeric_relative_diff | 0.592 | 0.646 | 0.590 | 0.615 | 0.543 |
| low_evidence_overlap | 0.501 | 0.496 | 0.498 | 0.494 | 0.480 |
| gate_v7_score | 0.708 | 0.770 | 0.753 | 0.784 | 0.710 |
| srr_signed | 0.412 | 0.483 | 0.640 | 0.647 | 0.652 |

Per-arm metrics (AUROC, AP lift, net value at 10/20/30% escalation) are in `ranker_metrics.csv`; every comparison with its interval is in `comparisons.csv`.
