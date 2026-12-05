# CONFAB project audit — D:\emnlp_indus
Date: 2026-09-02. Source of truth: `New folder/confab_runs_final/eval_*/summary.csv` (Jun 14, 01:05) —
the only n=500 FinQA eval and n=100 FinanceBench eval in the tree.
Paper under audit: `New folder/confab_emnlp_format_fixed.tex` (Jun 15) + `confab_emnlp_polished.tex`
+ `confab_acl_structure_rewrite.tex` (identical numbers) and `confab/confab_26/docs/PAPER_TECH_DOC.md`.

## 1. BLOCKER — FinQA headline numbers do not match any artifact

| Quantity (FinQA, n=500) | Paper | Artifact `eval_finqa/summary.csv` | Status |
|---|---|---|---|
| confab/qwen supported acc | 0.706 | **0.686** | inflated +0.020 |
| full arbitration/qwen supported acc | 0.710 | **0.690** | inflated +0.020 |
| cross-family CONFAB supported acc | 0.686 / .69 | **0.702** | deflated −0.016 |
| confab/qwen numeric acc | .72 | **0.704** | inflated |
| full arb/qwen numeric acc | .72 | **0.706** | inflated |
| confab/qwen avg tokens | 6968 | **7133** | understated |
| token savings vs full arb | 28.9% | **27.2%** | overstated |
| cost/supported-correct | 9870 vs 13804 (−28.5%) | **10398 vs 14205 (−26.8%)** | overstated |
| escalation 0.26, latency 2.2x, harm .006/.012/.044 | — | matches exactly | OK |
| ALL FinanceBench cells | — | match exactly | OK |
| confidence-only route 0.662 @ esc 1.6% | — | matches exactly | OK |

Two independent problems, not one typo:

**1a. Claim C2 is inverted.** Paper: "same-family confab/qwen wins (FinQA 0.706 vs 0.686)".
Artifact: cross-family 0.702 **beats** same-family confab/qwen 0.686 by 1.6 pts on FinQA.
The value 0.686 appears in both places assigned to different systems — the signature of a
row swap: confab/qwen's real number was relabelled as cross-family, and cross-family's 0.702
was written up (rounded wrong) as confab/qwen's 0.706.
C2 ("engineered persona diversity beats model-family diversity") therefore holds on
FinanceBench only, and fails on the larger, better-powered dataset.

**1b. Claim C1's levels are wrong, its delta is right.** `paired_comparisons.csv` gives
confab vs full-arb delta −0.004256, McNemar p=0.79 — exactly the paper's "0.4 pt, n.s.".
So the non-inferiority argument survives; only the two absolute numbers and the token/cost
savings need restating (0.686 vs 0.690, 27.2% fewer tokens, 26.8% cheaper per correct answer).

The same wrong numbers are in all three .tex drafts and in PAPER_TECH_DOC.md lines 26/33/34/162/232.

## 2. BLOCKER — the final manual audit was never done
`confab_runs_final/audit/final_audit_200_blind.csv`: 200 rows, **0 of 200 labelled**.
Every human-judgement column (`final_correct`, `value_correct`, `evidence_supported`,
`auditor_id`, ...) is empty. README states "manual audit is final for headline numbers"
and the paper claims a "human-certified supported-correctness evaluator". As of now every
reported number is the automatic screen alone. Either label the 200 or drop the
human-certified framing from the abstract.

## 3. Significance gaps a reviewer will find
- `paired_comparisons.csv` has **no row for `confidence_only_routing`** on either dataset —
  yet the README calls it "the cascade baseline CONFAB must beat". No test, no claim.
- No paired test vs `cross_family_confab` either, i.e. C2 is asserted with zero statistics.
- FinQA/qwen vs `random_budget_matched`: +0.0143, McNemar p=0.065, **Holm-adjusted 0.393,
  not rejected**. Selective gating is not distinguishable from random budget-matched routing
  on the primary dataset.
- FinanceBench: **`holm_reject_0_05 = False` on all 8 comparisons**, including vs single_rag.
  n=100 with 5 discordant pairs against full arbitration (p=0.0625) carries the "exceeds
  always-arbitrate" claim in the abstract. That is one flipped answer from disappearing.

## 4. What is genuinely strong
- `gate_ablation.csv` (FinQA/qwen): confidence_only 0.638 → numeric_only 0.656 →
  full_finance_gate 0.684, with 23 rescues / 0 harms at esc 0.262. Clean, monotone,
  mechanism-level evidence that the finance features do the work. This is the paper's
  best result and it is under-used relative to the contested accuracy comparison.
- Harm-rate story is fully reproducible: every harm figure in the failure-taxonomy table
  matches `rescue_harm.csv` exactly.
- Cost model, escalation rates and latency all reconcile.
- 158 regression tests, no `lastfailed` as of the 2026-09-02 16:45 run. Engineering is sound.

## 5. Hygiene
- `nvidia_keys.txt` — 24 plaintext NVIDIA API keys in the project root. Outside the git repo,
  but inside a folder now shared with tools. Rotate and move to an env var / key vault.
- `confab_26` git has 2 commits and 20+ uncommitted modified artifact files; the tree that
  produced the paper (`New folder/confab_runs_final`) is **not under version control at all**.
- Duplicated corpora: `.codex_tmp` is mirrored under both the repo and `New folder`;
  `connfab_down` holds v2-v8 plan copies. ~2.5 GB total, most of it dead.
- Nothing substantive has changed since 2026-06-15 (the Aug 6 `tmp/` HTML table preview aside).

## 6. Order of work
1. Re-derive every table cell from `summary.csv` with a script; never hand-transcribe again.
   Add it as `scripts/make_paper_artifacts.py` output and diff the .tex against it in CI.
2. Decide C2. Either restrict it to FinanceBench and say plainly that cross-family wins on
   FinQA, or retire C2 and promote the gate ablation to the second contribution.
3. Label the 200-row audit, or rewrite the evaluator claims.
4. Add the missing paired tests (confidence-only, cross-family) before anything else.
