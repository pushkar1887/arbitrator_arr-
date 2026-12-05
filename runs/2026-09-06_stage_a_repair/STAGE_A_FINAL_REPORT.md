# CONFAB ARR Main-Track Stage-A Final Report

Date: 2026-09-06

## Decision

**G1: INSUFFICIENT_EVENTS**

**Directional result: NOT_CONSISTENT**

No new paid API run is authorized by the approved scientific gate.

The development set contains only 8 HARM outcomes, below the predeclared
minimum of 20. Independently of that power failure, financial contract and
combined primitive features do not consistently outperform hard rules or
calibrated confidence on the retrospective evaluation rows.

The event gate is enforced per target and per evaluation arm. None of the six
evaluation arms has at least 20 RESCUE and 20 HARM outcomes: FinanceBench arms
contain 5/4, 11/2, and 6/2 rescue/harm events; FinQA arms contain 23/18,
29/14, and 20/3. Thus pooled event counts cannot hide underpowered subgroup
comparisons.

This is retrospective diagnostic evidence because the existing final-run rows
were inspected during research redesign. It can falsify an overbroad claim but
cannot confirm a new one.

## Inputs

| Split role | Source | Exhaustive counterfactual rows |
|---|---|---:|
| Development | v8 FinQA full arbitration | 400 system rows |
| Development | v8 FinanceBench full arbitration | 100 system rows |
| Retrospective evaluation | final FinQA full + cross-family full arbitration | 1,500 rows |
| Retrospective evaluation | final FinanceBench full + cross-family full arbitration | 300 rows |

All six input/configuration hashes were checked before and after Stage A. There
were zero byte or SHA-256 mismatches.

The regenerated G1 JSON also records the resolved runtime arguments, ordered
feature names for all five groups, and SHA-256 hashes for four implementation
files. This is necessary because the repository is a dirty working tree and a
Git revision alone would not identify the executed code.

## Observable counterfactual labels

| Data | RESCUE | HARM | NEUTRAL | Total |
|---|---:|---:|---:|---:|
| Development | 28 | 8 | 464 | 500 |
| Retrospective evaluation | 94 | 43 | 1,663 | 1,800 |

Labels use the frozen A/B selector as the no-arbitration outcome and the
observed final answer from the same exhaustive-arbitration row as the treated
outcome. Selector parity against the live production selector was exact on all
1,800 exhaustive final rows.

## Same-row hard-rule decomposition

| Dataset | Family | Policy | Escalation | Supported accuracy | Net utility, kappa=1.5 |
|---|---|---|---:|---:|---:|
| FinQA | Qwen | hard rules only | 0.234 | 0.676 | 9.0 |
| FinQA | Qwen | legacy learned only | 0.100 | 0.664 | 3.5 |
| FinQA | Qwen | legacy union | 0.268 | 0.682 | 12.0 |
| FinQA | Llama | hard rules only | 0.334 | 0.668 | 7.0 |
| FinQA | Llama | legacy learned only | 0.202 | 0.660 | 4.0 |
| FinQA | Llama | legacy union | 0.400 | 0.674 | 9.5 |
| FinanceBench | Qwen | hard rules only | 0.320 | 0.780 | 3.5 |
| FinanceBench | Qwen | legacy learned only | 0.330 | 0.770 | 2.5 |
| FinanceBench | Qwen | legacy union | 0.510 | 0.780 | 3.5 |
| FinanceBench | Llama | hard rules only | 0.440 | 0.730 | 5.0 |
| FinanceBench | Llama | legacy learned only | 0.470 | 0.740 | 6.0 |
| FinanceBench | Llama | legacy union | 0.680 | 0.750 | 7.0 |

Hard rules are the dominant active mechanism. The learned component adds six
tenths of one accuracy point over hard rules on each FinQA family, no accuracy
on FinanceBench/Qwen, and two points on FinanceBench/Llama, always with more
escalation. These differences remain automatic-screen diagnostics.

## Rescue AUPRC by primitive signal group

| Dataset | Family | Best group | AUPRC | Contract | Combined | Calibrated confidence |
|---|---|---|---:|---:|---:|---:|
| FinQA | Qwen | generic conflict | 0.098 | 0.070 | 0.079 | 0.061 |
| FinQA | Llama | generic conflict | 0.124 | 0.076 | 0.119 | 0.058 |
| FinanceBench | Qwen | evidence | 0.262 | 0.067 | 0.168 | 0.062 |
| FinanceBench | Llama | evidence | 0.385 | 0.107 | 0.256 | 0.107 |

The proposed “financial contract signals are the general answer” hypothesis is
not supported. The apparent useful signal is dataset-dependent: generic answer
conflict on FinQA and evidence consistency on FinanceBench.

## Confidence calibration

Isotonic calibration is fit only against the observable baseline-error target.
It is not presented as a calibrated probability of rescue or harm. For those
two event targets, confidence is evaluated only as a ranking score with AUPRC.

| Dataset | Family | Raw-confidence Brier | Isotonic Brier |
|---|---|---:|---:|
| FinQA | Qwen | 0.2954 | 0.2159 |
| FinQA | Llama | 0.2903 | 0.2233 |
| FinanceBench | Qwen | 0.2424 | 0.1971 |
| FinanceBench | Llama | 0.3063 | 0.2349 |

The post-execution review also found that repeated confidence values were not
pooled before pool-adjacent-violators fitting. That implementation defect was
locked into a failing regression test, repaired, and the G1 artifacts were
regenerated. The G1 decision and matched-budget conclusion did not change.

## Matched arbitration-token comparison against hard rules

| Dataset | Family | Combined utility | Hard-rule utility | Delta | Combined accuracy | Hard-rule accuracy |
|---|---|---:|---:|---:|---:|---:|
| FinQA | Qwen | 7.0 | 9.0 | -2.0 | 0.672 | 0.676 |
| FinQA | Llama | 3.0 | 7.0 | -4.0 | 0.662 | 0.668 |
| FinanceBench | Qwen | 5.0 | 3.5 | +1.5 | 0.790 | 0.780 |
| FinanceBench | Llama | 6.0 | 5.0 | +1.0 | 0.740 | 0.730 |

The sign reverses by dataset. A pooled positive claim would conceal this
interaction and is not permitted.

## Repaired paired comparisons

The evaluator now reports 13 predeclared comparisons per dataset: six baselines
for each same-family CONFAB arm and one cross-family/full-arbitration pair.

- FinQA CONFAB/Qwen vs confidence-only: raw McNemar `p=0.0075`, Holm-adjusted
  `p=0.0754`; not significant after correction.
- FinanceBench CONFAB/Qwen vs confidence-only: raw `p=0.0215`, Holm-adjusted
  `p=0.1934`; not significant after correction.
- FinanceBench CONFAB/Llama vs confidence-only: raw `p=0.00195`, Holm-adjusted
  `p=0.0234`; significant under the expanded family.
- Neither same-family CONFAB arm differs significantly from full arbitration on
  FinQA after correction.
- The cross-family CONFAB/full-arbitration comparison is not significant on
  either dataset.

These comparisons remain automatic-screen results and do not replace manual
certification.

## Manual-audit status

- Numeric development audit, current re-score: 38/40 agreement = 0.950, FP=1,
  FN=1; one manual label requires fresh adjudication.
- Qualitative development audit: final-verdict agreement 11/15 = 0.733;
  evidence agreement 13/15 = 0.867; FP=2, FN=2.
- Final headline-output audit: 200 rows, zero completed labels.
- A blank 60-row second-annotator overlap has been prepared independently.

The final result cannot be described as manually certified until labeling,
double-annotation, agreement calculation, and adjudication are complete.

## Generated artifacts

- `counterfactual/g1_report.json`
- `counterfactual/g1_report.md`
- `counterfactual/counterfactual_train.csv`
- `counterfactual/counterfactual_eval.csv`
- `counterfactual/predictor_metrics.csv`
- `counterfactual/predictor_reliability.csv`
- `counterfactual/policy_operating_points.csv`
- `counterfactual/policy_curves.csv`
- `counterfactual/matched_budget_comparisons.csv`
- `eval_finqa_repaired/`
- `eval_financebench_repaired/`
- `paper_finqa/paper_numbers.tex`
- `paper_finqa/paper_numbers_manifest.csv`
- `paper_financebench/paper_numbers.tex`
- `paper_financebench/paper_numbers_manifest.csv`
- `audit/final_audit_200_blind_TO_LABEL.csv`
- `audit/auditor2_overlap_60_blind.csv`
- `audit/AUDIT_STATUS_AND_INSTRUCTIONS.md`
- `INPUT_MANIFEST_BEFORE.csv`
- `INPUT_MANIFEST_AFTER.csv`
- `VERIFICATION.md`

## Verification

- Focused tests: 47 passed before real execution.
- Full suite: 181 passed.
- Python compilation: passed for all four edited/new runtime files.
- Raw input/config hash check: 6 checked, 0 mismatches.
- Paid API/model calls: 0.

## Scientific consequence

The approved main-track hypothesis does not pass G1. More paid generation under
the current feature/policy design would scale an unsupported contribution.

The next action is human audit and scientific choice, not an automatic API run:

1. finish the final audit and resolve evaluator truth;
2. decide whether to pursue a narrower evidence-signal result, a deterministic
   finance-rule result, or an evaluator/instrument paper;
3. formulate a new pre-registered hypothesis before collecting untouched data.

No new benchmark should be run merely to search for a dataset on which the
current combined gate wins.
