# Frozen CONFAB Experiment Protocol for EMNLP 2026 Industry Track

Date frozen: 2026-06-01

## Thesis

CONFAB is a cost-gated arbitration framework for financial document QA. The
paper claim is that selective arbitration can improve the production
cost-quality tradeoff versus both single-agent RAG and full arbitration.

We evaluate this policy across two NVIDIA NIM-hosted model families, Llama and
Qwen, and test whether same-family and cross-family disagreement are useful
escalation signals.

## Frozen Scope

- Public datasets only.
- NVIDIA NIM-only for live LLM calls.
- Llama + Qwen model-family comparison.
- No proprietary data.
- No CUAD, fake-review, or fact-checking expansion.
- No "first ever" novelty claim.
- Primary contribution: deployment-grade cost-quality/provenance analysis.

## Datasets

Run in this order:

1. FinanceBench: primary benchmark and manual audit focus.
2. FinQA: financial numerical reasoning stress test.
3. ConvFinQA: optional after FinanceBench and FinQA stabilize.

Pilot sizes:

- FinanceBench: 50.
- FinQA: 100.
- ConvFinQA: 50 if setup is stable.

Main sizes:

- FinanceBench: full public subset available.
- FinQA: up to 1,000.
- ConvFinQA: 300-500.

## Models

Llama:

- Main answerer/arbitrator: `meta/llama-3.3-70b-instruct`.
- Fallback: `meta/llama-3.1-70b-instruct`.
- Lightweight checker/router ablation: `meta/llama-3.1-8b-instruct`.

Qwen:

- Main answerer/arbitrator: `qwen/qwen3-next-80b-a3b-instruct`.
- Optional upper-bound arbitrator: `qwen/qwen3-next-80b-a3b-thinking`.
- Lightweight checker/router ablation: `qwen/qwq-32b`.

Retrieval:

- Pilot: explicit evidence regime per run: `oracle_gold`, `preselected_public`,
  `retrieved_bm25`, or `no_evidence`.
- Any GO claim must be based on a public non-oracle evidence regime or must
  explicitly frame oracle-gold results as an upper-bound ablation.
- Optional main ablation: `nvidia/llama-3.2-nv-embedqa-1b-v2`.
- Reranking is optional and must not block main experiments.

## Systems

Required systems:

1. Single RAG.
2. Single RAG + Self-Check.
3. Full Arbitration.
4. Random budget-matched arbitration.
5. CONFAB Same-Family, run separately for Llama and Qwen.
6. CONFAB Cross-Family, Llama answerer A + Qwen answerer B.

Do not run MARCH-style claim checking in the pilot.

## Conflict Gate

Balanced threshold is the primary setting:

- `answer_similarity_min`: 0.72.
- `evidence_overlap_min`: 0.34.
- `numeric_relative_diff_max`: 0.01.
- `confidence_gap_major`: 0.22.
- weighted `conflict_score` threshold: 0.50.
- human-review recommendation threshold: 0.80.

The live gate is centralized in `confab/gating.py`. It combines text
similarity, normalized numeric disagreement, evidence overlap, confidence gap,
abstention disagreement, unit/period/entity/operation/polarity mismatch, and
evidence-support mismatch. Unit, period, operation, polarity, abstention, and
large numeric mismatches are hard-escalation rules.

Cost-aware expected utility is a diagnostic only until manual labels are
sufficient to estimate rescue and harm reliably. It must not be used as a GO
criterion without manual audit support.

Threshold ablations:

- Conservative.
- Balanced.
- Aggressive.

Use balanced for the main paper unless pilot results show it is clearly
dominated.

## Metrics

Automatic:

- Automatic supported-correctness screen. This is not final truth.
- Numeric accuracy with 1% tolerance.
- Evidence ID validity, claim coverage, unsupported reasons, and calculation
  consistency.
- Prompt/completion/total tokens.
- Average and p95 latency.
- Escalation rate.
- JSON failure rate.
- Cost per corrected answer vs Single RAG.
- Token savings vs Full Arbitration.
- Arbitration outcome counts: rescue, harm, both-wrong failure, both-correct
  no-gain, and unclear/noise.
- Complementarity: A-only correct, B-only correct, wrong agreement, automatic
  rescue/harm diagnostics.
- Calibration: ECE and Brier score, stratified by dataset/system/family/evidence
  regime.
- Paired comparisons with McNemar tests, paired bootstrap intervals, token-cost
  deltas, and Holm correction.

Manual audit:

- Final correctness.
- Value, unit, entity, year, and operation correctness.
- Evidence support.
- Unsupported-claim presence.
- Conflict label.
- Arbitration outcome.
- Error category.
- IAA: kappa/alpha over duplicate-labeled composite items and adjudication of
  disagreements.

Manual audit sizes:

- Pilot: all conflicts/errors plus sampled non-conflicts. The 120-row limit is
  a cap for optional sampled rows, not for required high-risk rows.
- Main: 200 stratified examples.

## Go/No-Go Rule

GO requires all of the following:

- at least 100 labeled manual audit rows;
- acceptable IAA for final correctness and evidence support;
- JSON failure rate <= 5%;
- manual final correctness improves by >= 5 absolute points over Single RAG;
- manual rescue rate above the configured minimum and manual harm rate <= 2%;
- evidence-supported rate >= 90%;
- stale output rate = 0;
- public non-oracle evidence regime;
- paired confidence interval lower bounds above 0 when pairwise criteria are
  configured;
- cost per supported correct answer is no worse than Full Arbitration.

NO-GO if Qwen formatting is unstable, arbitration does not save cost, Single RAG
matches CONFAB after tuning, or manual audit shows no grounding improvement.
Cross-family disagreement yield is a diagnostic analysis only and cannot trigger
GO by itself.

Conditional outputs are permitted only for paper framing:

- `GO-SAME-FAMILY-ONLY`: same-family policy satisfies safety/cost but
  cross-family does not.
- `GO-COST-ONLY`: the policy is cost-saving but lacks manual quality gain; this
  cannot support a quality-improvement claim.
- `NO-GO`: required whenever safety, public evidence, freshness, IAA, or manual
  support gates fail.

## Deliverables

Pilot:

- `summary.csv`
- `summary.json`
- `tradeoffs.csv`
- `cost_per_corrected.csv`
- `manual_audit_queue.csv`
- `go_no_go.md`
- `paper_tables.md`
- `fig_accuracy.svg`
- `fig_token_cost.svg`
- `fig_token_savings.svg`

Main:

- all pilot deliverables plus threshold sweep outputs and final manual audit.
