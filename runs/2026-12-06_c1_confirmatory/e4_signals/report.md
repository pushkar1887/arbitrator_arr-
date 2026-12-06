# E4: signals and routers under every target (zero API calls, exploratory)

Targets: value or supported grader x tie -> A or tie -> B, plus the policy-invariant repair/override target. Rankers: the six E0 signals, the frozen gate v7 score, an SRR-style signed predictor (two L2-logistic heads on the 14 gate features, cross-fitted over 5 filing-grouped folds, refitted for every target), and random. Intervals and p-values: 95% percentile bootstrap resampling filings; Holm over the six comparisons within each arm x target.

## The six pre-specified comparisons

- `c1_hard_rules_vs_learned_gate`: net value per 100 items: hard-rule set minus the learned gate's top-k at the same k.
- `c2_conflict_vs_confidence`: AUROC: legacy conflict score minus low minimum confidence.
- `c3_evidence_overlap_vs_confidence`: AUROC: low evidence overlap minus low minimum confidence.
- `c4_srr_vs_confab_gate`: net value per 100 items: SRR-style signed predictor minus the CONFAB gate, same rate.
- `c5_confab_gate_vs_random`: net value per 100 items: CONFAB gate minus random escalation, same rate.
- `c6_arbitration_vs_best_single`: accuracy points: arbitrated answer minus the better persona.

## H4 check: 5 of 36 arm x comparison cells change their conclusion across the 4 definitions

A conclusion is significant-positive, significant-negative or not significant after Holm. For reference, 7 cells flip the sign of the point estimate at least once, mostly between non-significant estimates; those flips are not counted.

| Arm | Comparison | Conclusions | Conclusion changes | Estimates by target |
|---|---:|---:|---:|---:|
| finqa/cross | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: -0.34 (Holm p 1.000); value/tieB: -0.26 (Holm p 1.000); supported/tieA: -0.43 (Holm p 1.000); supported/tieB: -0.26 (Holm p 1.000) |
| finqa/cross | c2_conflict_vs_confidence | ns | no | value/tieA: +0.14 (Holm p 0.210); value/tieB: +0.10 (Holm p 0.515); supported/tieA: +0.15 (Holm p 0.162); supported/tieB: +0.11 (Holm p 0.396) |
| finqa/cross | c3_evidence_overlap_vs_confidence | ns | no | value/tieA: -0.13 (Holm p 0.265); value/tieB: -0.16 (Holm p 0.114); supported/tieA: -0.07 (Holm p 1.000); supported/tieB: -0.11 (Holm p 0.536) |
| finqa/cross | c4_srr_vs_confab_gate | ns | no | value/tieA: +0.17 (Holm p 1.000); value/tieB: -0.09 (Holm p 1.000); supported/tieA: +0.43 (Holm p 1.000); supported/tieB: +0.26 (Holm p 1.000) |
| finqa/cross | c5_confab_gate_vs_random | ns | no | value/tieA: +0.23 (Holm p 1.000); value/tieB: +0.15 (Holm p 1.000); supported/tieA: +0.10 (Holm p 1.000); supported/tieB: +0.11 (Holm p 1.000) |
| finqa/cross | c6_arbitration_vs_best_single | ns | no | value/tieA: +1.04 (Holm p 0.720); value/tieB: +1.04 (Holm p 0.720); supported/tieA: +1.29 (Holm p 0.350); supported/tieB: +1.29 (Holm p 0.396) |
| finqa/minimax | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: +0.17 (Holm p 1.000); value/tieB: +0.00 (Holm p 1.000); supported/tieA: +0.09 (Holm p 1.000); supported/tieB: +0.00 (Holm p 1.000) |
| finqa/minimax | c2_conflict_vs_confidence | ns | no | value/tieA: +0.00 (Holm p 1.000); value/tieB: +0.00 (Holm p 1.000); supported/tieA: -0.02 (Holm p 1.000); supported/tieB: +0.05 (Holm p 1.000) |
| finqa/minimax | c3_evidence_overlap_vs_confidence | ns | no | value/tieA: -0.09 (Holm p 0.725); value/tieB: -0.16 (Holm p 0.072); supported/tieA: -0.11 (Holm p 0.275); supported/tieB: -0.12 (Holm p 0.325) |
| finqa/minimax | c4_srr_vs_confab_gate | ns | no | value/tieA: +0.09 (Holm p 1.000); value/tieB: +0.09 (Holm p 1.000); supported/tieA: +0.00 (Holm p 1.000); supported/tieB: +0.17 (Holm p 1.000) |
| finqa/minimax | c5_confab_gate_vs_random | ns | no | value/tieA: +0.40 (Holm p 0.788); value/tieB: +0.29 (Holm p 1.000); supported/tieA: +0.33 (Holm p 1.000); supported/tieB: +0.35 (Holm p 1.000) |
| finqa/minimax | c6_arbitration_vs_best_single | +/ns | **yes** | value/tieA: +0.95 (Holm p 0.534); value/tieB: +0.95 (Holm p 0.445); supported/tieA: +1.55 (Holm p 0.018); supported/tieB: +1.55 (Holm p 0.018) |
| finqa/nemotron | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: -0.26 (Holm p 1.000); value/tieB: -0.09 (Holm p 1.000); supported/tieA: -0.60 (Holm p 0.415); supported/tieB: -0.34 (Holm p 0.951) |
| finqa/nemotron | c2_conflict_vs_confidence | +/ns | **yes** | value/tieA: +0.12 (Holm p 0.640); value/tieB: +0.20 (Holm p 0.035); supported/tieA: +0.13 (Holm p 0.415); supported/tieB: +0.25 (Holm p 0.000) |
| finqa/nemotron | c3_evidence_overlap_vs_confidence | - | no | value/tieA: -0.20 (Holm p 0.012); value/tieB: -0.18 (Holm p 0.030); supported/tieA: -0.20 (Holm p 0.012); supported/tieB: -0.13 (Holm p 0.035) |
| finqa/nemotron | c4_srr_vs_confab_gate | ns | no | value/tieA: +0.09 (Holm p 1.000); value/tieB: -0.52 (Holm p 0.424); supported/tieA: +0.34 (Holm p 0.820); supported/tieB: -0.34 (Holm p 0.951) |
| finqa/nemotron | c5_confab_gate_vs_random | ns | no | value/tieA: +0.21 (Holm p 1.000); value/tieB: +0.19 (Holm p 1.000); supported/tieA: -0.04 (Holm p 0.862); supported/tieB: +0.34 (Holm p 0.951) |
| finqa/nemotron | c6_arbitration_vs_best_single | ns | no | value/tieA: +0.17 (Holm p 1.000); value/tieB: +0.17 (Holm p 1.000); supported/tieA: +1.04 (Holm p 0.415); supported/tieB: +1.04 (Holm p 0.332) |
| tatqa/cross | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: -0.10 (Holm p 1.000); value/tieB: -0.20 (Holm p 1.000); supported/tieA: -0.20 (Holm p 1.000); supported/tieB: -0.29 (Holm p 1.000) |
| tatqa/cross | c2_conflict_vs_confidence | +/ns | **yes** | value/tieA: +0.15 (Holm p 0.030); value/tieB: +0.15 (Holm p 0.012); supported/tieA: +0.11 (Holm p 0.192); supported/tieB: +0.11 (Holm p 0.192) |
| tatqa/cross | c3_evidence_overlap_vs_confidence | ns | no | value/tieA: -0.02 (Holm p 1.000); value/tieB: -0.02 (Holm p 1.000); supported/tieA: -0.07 (Holm p 0.628); supported/tieB: -0.07 (Holm p 0.408) |
| tatqa/cross | c4_srr_vs_confab_gate | ns | no | value/tieA: +0.00 (Holm p 1.000); value/tieB: +0.10 (Holm p 1.000); supported/tieA: +0.20 (Holm p 1.000); supported/tieB: +0.20 (Holm p 1.000) |
| tatqa/cross | c5_confab_gate_vs_random | ns | no | value/tieA: +0.34 (Holm p 1.000); value/tieB: +0.25 (Holm p 1.000); supported/tieA: +0.44 (Holm p 0.927); supported/tieB: +0.34 (Holm p 1.000) |
| tatqa/cross | c6_arbitration_vs_best_single | ns | no | value/tieA: +1.67 (Holm p 0.075); value/tieB: +1.67 (Holm p 0.075); supported/tieA: +1.57 (Holm p 0.192); supported/tieB: +1.57 (Holm p 0.192) |
| tatqa/minimax | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: +0.10 (Holm p 1.000); value/tieB: +0.10 (Holm p 1.000); supported/tieA: +0.00 (Holm p 1.000); supported/tieB: +0.00 (Holm p 1.000) |
| tatqa/minimax | c2_conflict_vs_confidence | ns | no | value/tieA: +0.03 (Holm p 1.000); value/tieB: +0.01 (Holm p 1.000); supported/tieA: -0.04 (Holm p 1.000); supported/tieB: -0.05 (Holm p 1.000) |
| tatqa/minimax | c3_evidence_overlap_vs_confidence | -/ns | **yes** | value/tieA: -0.21 (Holm p 0.012); value/tieB: -0.13 (Holm p 0.090); supported/tieA: -0.18 (Holm p 0.054); supported/tieB: -0.11 (Holm p 0.318) |
| tatqa/minimax | c4_srr_vs_confab_gate | ns | no | value/tieA: +0.49 (Holm p 0.060); value/tieB: +0.00 (Holm p 1.000); supported/tieA: +0.39 (Holm p 0.115); supported/tieB: +0.10 (Holm p 1.000) |
| tatqa/minimax | c5_confab_gate_vs_random | ns | no | value/tieA: +0.23 (Holm p 1.000); value/tieB: +0.33 (Holm p 1.000); supported/tieA: +0.20 (Holm p 1.000); supported/tieB: +0.11 (Holm p 1.000) |
| tatqa/minimax | c6_arbitration_vs_best_single | ns | no | value/tieA: +0.00 (Holm p 1.000); value/tieB: +0.00 (Holm p 1.000); supported/tieA: +0.59 (Holm p 1.000); supported/tieB: +0.59 (Holm p 1.000) |
| tatqa/nemotron | c1_hard_rules_vs_learned_gate | ns | no | value/tieA: +0.10 (Holm p 0.950); value/tieB: +0.10 (Holm p 1.000); supported/tieA: +0.10 (Holm p 1.000); supported/tieB: +0.00 (Holm p 1.000) |
| tatqa/nemotron | c2_conflict_vs_confidence | ns | no | value/tieA: +0.14 (Holm p 0.170); value/tieB: +0.07 (Holm p 1.000); supported/tieA: +0.14 (Holm p 0.116); supported/tieB: +0.06 (Holm p 1.000) |
| tatqa/nemotron | c3_evidence_overlap_vs_confidence | - | no | value/tieA: -0.17 (Holm p 0.000); value/tieB: -0.21 (Holm p 0.000); supported/tieA: -0.15 (Holm p 0.000); supported/tieB: -0.18 (Holm p 0.000) |
| tatqa/nemotron | c4_srr_vs_confab_gate | ns | no | value/tieA: -0.39 (Holm p 0.872); value/tieB: +0.20 (Holm p 1.000); supported/tieA: -0.29 (Holm p 1.000); supported/tieB: +0.29 (Holm p 1.000) |
| tatqa/nemotron | c5_confab_gate_vs_random | ns | no | value/tieA: +0.35 (Holm p 0.872); value/tieB: -0.14 (Holm p 1.000); supported/tieA: +0.51 (Holm p 0.387); supported/tieB: -0.10 (Holm p 1.000) |
| tatqa/nemotron | c6_arbitration_vs_best_single | +/ns | **yes** | value/tieA: +0.59 (Holm p 0.872); value/tieB: +0.59 (Holm p 1.000); supported/tieA: +1.28 (Holm p 0.030); supported/tieB: +1.28 (Holm p 0.030) |

## AUROC of each ranker for rescues, by target (mean over arms)

| Ranker | value/tieA | value/tieB | supported/tieA | supported/tieB | repair_override |
|---|---:|---:|---:|---:|---:|
| low_confidence_min | 0.652 | 0.657 | 0.651 | 0.640 | 0.786 |
| hard_rule_fired | 0.701 | 0.699 | 0.682 | 0.686 | 0.646 |
| legacy_conflict_score | 0.750 | 0.748 | 0.730 | 0.729 | 0.707 |
| answer_dissimilarity | 0.655 | 0.652 | 0.652 | 0.644 | 0.601 |
| numeric_relative_diff | 0.666 | 0.644 | 0.650 | 0.627 | 0.548 |
| low_evidence_overlap | 0.516 | 0.515 | 0.520 | 0.521 | 0.560 |
| gate_v7_score | 0.714 | 0.709 | 0.707 | 0.698 | 0.571 |
| srr_signed | 0.610 | 0.500 | 0.611 | 0.537 | 0.375 |

Per-arm metrics (AUROC, AP lift, net value at 10/20/30% escalation) are in `ranker_metrics.csv`; every comparison with its interval is in `comparisons.csv`.
