# C1: confirmatory analysis of R1

**Decision under section 6.3: NO-GO** for the main-track framing. H2 holds in 4 of 4 primary arms. H1 holds in 1 of 4, where 2 are needed. H4 has no cell surviving Holm over its 24 cells. The registered rule needs H2 together with H1 or H4.

- Rule applied by `tools/c1_decision.py`, committed (616137f) before any confirmatory output on R1 existed, run once.
- Output: `decision/decision.json`.
- Null results are reported, as section 6.3 requires.

## Inputs and chain

1. `tools/finalize_run.py` on both R1 primary files: one clean row per run key; 0 keys still failed.
2. `scripts/evaluate_confab_outputs.py` with the frozen gate and `configs/r1_v1_1_config.json`:
   - writes `eval_finqa_repaired/` and `eval_tatqa_repaired/`;
   - 18,528 + 16,288 rescored rows.
3. `scripts/evaluate_counterfactual_policies.py`:
   - `--train` = the June dev full-arbitration runs, which feed only exploratory predictors (L-2026-12-05-08);
   - `--eval` = both R1 finals;
   - writes `counterfactual/`: 6,528 exhaustive rows, which are 3 systems × (1,158 + 1,018).
4. `scripts/analyze_target_fragility.py --n_boot 2000 --n_sim 2000 --seed 13`:
   - E1 → `e1_policy_bounds/`
   - E2 → `e2_definitions/`
   - E4 → `e4_signals/`
   - E4b → `e4b_target_differences/`
   - E5 → `e5_selectors/`

Each output folder has a `manifest.json` with input SHA-256 hashes and code hashes.

Primary arms are the four same-family arms: FinQA and TAT-QA, each × {Nemotron, MiniMax}. The cross-family arms are secondary and enter no test.

## Confirmatory hypotheses (section 6.1)

| ID | Registered test | R1 result | Holds |
|---|---|---|---|
| H1 | Rescue-set Jaccard, value-only vs supported (tie → A), below 0.8 in ≥ 2 of 4 arms | FinQA/MiniMax 0.844, FinQA/Nemotron 0.826, TAT-QA/MiniMax **0.773**, TAT-QA/Nemotron 0.900: 1 of 4 | **no** |
| H2 | Rescue-set Jaccard, tie → A vs tie → B (supported), below 0.8 in ≥ 2 of 4 arms | FinQA/MiniMax 0.450, FinQA/Nemotron 0.375, TAT-QA/MiniMax 0.361, TAT-QA/Nemotron 0.423: 4 of 4 | **yes** |
| H4 | Value/tieA minus supported/tieA for the 6 E4 comparisons × 4 arms; paired, filing-clustered bootstrap; Holm over the 24 cells | smallest Holm-24 p = 0.288 (TAT-QA/Nemotron, arbitration minus better persona, −0.69 points [−1.19, −0.10], raw p 0.012); 0 of 24 rejected | **no** |
| H6 | `calc_first` vs frozen S8b, supported grader, exact McNemar pooled over the 4 arms | 34 wrong → right, 3 right → wrong (FinQA/MiniMax 16/0, FinQA/Nemotron 7/1, TAT-QA/MiniMax 8/1, TAT-QA/Nemotron 3/1); p = 1.2 × 10⁻⁷ | **yes** (outside the decision) |
| H3, H5 | need the A2 audit | pending (around Dec 17) | |

Reported alongside H4, as registered: 5 of 36 arm × comparison cells change their Holm conclusion across the 4 target definitions (Stage A: 7 of 36); 7 cells flip the sign of a point estimate at least once.

## Model checks (section 6.2)

- **P4** (Prop. 2): passes. For every arm and grader, the counts under tie → A, tie → B and the seeded random tie-break lie inside the reported rescue and harm bounds (`c1_decision.py`; E1 `p4_bounds_contain_tieA_tieB_random` = true).
- **P3** (Prop. 3): passes on the data: repair and override events are identical under every tie-break policy (E1 `p3_repair_override_invariant_over_all_policies` = true). It is also a unit test (`tests/test_targets.py::test_p3_repair_and_override_are_policy_invariant`).
- E1 reproduced all 6,528 frozen counterfactual labels.
- **P1, P2**: need the audited error rates. Pending A2.

## Realized event counts (Amendment 1 said R1 reports these)

Supported grader, primary arms. "Split" means the two personas disagree.

| Arm | n | Split items | Tie rows | Policy-sensitive items | Rescues, tie A / B | Harms, tie A / B | Sign of net value identified |
|---|---|---|---|---|---|---|---|
| FinQA/MiniMax | 1,158 | 57 | 827 | 28 | 31 / 27 | 7 / 9 | yes |
| FinQA/Nemotron | 1,158 | 57 | 926 | 28 | 21 / 23 | 15 / 15 | **no** |
| TAT-QA/MiniMax | 1,018 | 53 | 786 | 31 | 22 / 27 | 13 / 9 | **no** |
| TAT-QA/Nemotron | 1,018 | 40 | 862 | 22 | 20 / 17 | 7 / 10 | **no** |

Splits run at 3.9–5.2% of items, against about 9% in June, as Amendment 1 predicted. Ties under verbalized confidence cover 71–85% of rows. The policy-sensitive items (22–31 per arm) still move a large share of each rescue set.

## Meaning

- **Confirmed.** The baseline policy moves the escalation target. Changing only the tie-break of the frozen S8b selector leaves rescue-set overlaps of 0.36–0.45 in all four primary arms.
- **Not confirmed.**
  - The definition axis does not replicate at the registered threshold. Value-only and supported grading agree more on these models (0.77–0.90) than on the June models (0.36–0.79).
  - No E4 conclusion moves significantly with the definition after Holm.
- **Consequence under section 6.3.** NO-GO for the main-track framing, which needed both axes. The registered alternative is a resource + replication paper (Findings, or the next ARR cycle). H2 and H6 can be reported as confirmed pre-registered results there, and H1 and H4 as registered nulls.
- **Exploratory, labelled as such (section 6.4).** In 3 of 4 primary arms, arbitration's net value (rescues minus harms) has no identified sign across tie-break policies.
