# Frozen CONFAB Experiment Plan for EMNLP 2026 Industry Track

## 1. Summary

We will submit CONFAB as a **cost-gated arbitration framework for financial document QA**. The central claim is not that we invented multi-agent QA, but that **selective arbitration gives a better production cost-quality tradeoff than always debating or always arbitrating**.

Frozen paper thesis:

> CONFAB improves financial document QA reliability under production constraints by escalating only contested answers to arbitration. We evaluate this policy across two NVIDIA NIM-hosted model families, Llama and Qwen, showing whether same-family and cross-family disagreement are useful escalation signals.

Industry Track fit:
- EMNLP 2026 Industry Track explicitly values optimized speed, scale, cost, latency, deployment, human-in-the-loop design, system orchestration, and negative real-world results.
- Source: [EMNLP 2026 Industry Track](https://2026.emnlp.org/calls/industry_track/)

Frozen scope:
- Public-data sprint only.
- NVIDIA NIM-only for live LLM calls.
- Llama + Qwen model-family comparison.
- No proprietary data.
- No CUAD, no fake-review datasets, no fact-checking expansion.
- No claim of “first ever”; novelty is the **measured cost-gated arbitration policy**.

## 2. Datasets

Primary dataset:

- **FinanceBench**
  - Link: [FinanceBench arXiv](https://arxiv.org/abs/2311.11944)
  - Use: main audited long-document financial QA benchmark.
  - Frozen size: use the full public subset available to us; expected public evaluation set is 150 audited cases.
  - Why: directly tests open-book financial QA over public company documents, with answer/evidence strings and enterprise-relevant failure modes.

Secondary datasets:

- **FinQA**
  - Link: [ACL Anthology](https://aclanthology.org/2021.emnlp-main.300/)
  - Use: financial numerical reasoning stress test.
  - Pilot size: 100 examples.
  - Main size: up to 1,000 examples.
  - Why: tests calculations and multi-step reasoning over financial reports.

- **ConvFinQA**
  - Link: [ACL Anthology](https://aclanthology.org/2022.emnlp-main.421/)
  - Use: conversational/multi-hop financial numerical reasoning.
  - Pilot size: optional 50 examples.
  - Main size: 300-500 examples.
  - Why: tests whether arbitration helps in context-dependent finance QA.

Dataset order:
1. FinanceBench first.
2. FinQA second.
3. ConvFinQA only after FinanceBench + FinQA pipeline is stable.

## 3. Models

All live inference uses NVIDIA NIM compatible chat endpoints.

Llama family:

- Primary answerer/arbitrator: `meta/llama-3.3-70b-instruct`
  - Link: [NVIDIA model card](https://build.nvidia.com/meta/llama-3_3-70b-instruct/modelcard)
  - Reason: strong 70B general instruction model, 128k context, commercial/research use.

- Fallback: `meta/llama-3.1-70b-instruct`
  - Use only if Llama 3.3 availability/rate limits block pilot.

- Lightweight router/checker: `meta/llama-3.1-8b-instruct`
  - Use only in router-size ablation.

Qwen family:

- Primary answerer/arbitrator: `qwen/qwen3-next-80b-a3b-instruct`
  - Link: [NVIDIA model card](https://build.nvidia.com/qwen/qwen3-next-80b-a3b-instruct/modelcard)
  - Reason: instruction-optimized for chat/agentic use, 80B total / 3.9B active parameters, long context, non-thinking output.

- Optional upper-bound arbitrator: `qwen/qwen3-next-80b-a3b-thinking`
  - Use only as optional ablation, not main paper system.

- Lightweight Qwen router/checker: `qwen/qwq-32b`
  - Use only if router-cost ablation is needed.

Retrieval:

- Frozen pilot retrieval: shared local lexical/gold-evidence retrieval from normalized dataset context. This isolates arbitration from retrieval quality.
- Optional main retrieval ablation: NVIDIA embedding retrieval with `nvidia/llama-3.2-nv-embedqa-1b-v2`.
  - Link: [NVIDIA embedding API](https://docs.api.nvidia.com/nim/reference/nvidia-llama-3_2-nv-embedqa-1b-v2-infer)
- Reranker is optional only; do not block the paper on reranking.

## 4. Systems to Run

Run every system with identical dataset splits, retrieval, prompts, decoding, and metrics.

Frozen systems:

1. **Single RAG**
   - One answerer model.
   - No self-check, no arbitration.
   - Purpose: cheapest deployment baseline.

2. **Single RAG + Self-Check**
   - One answerer, then same family verifies/revises once.
   - Purpose: strong single-model refinement baseline.

3. **Full Arbitration**
   - Two independent answerers plus arbitrator on every question.
   - Purpose: quality upper bound and cost upper bound.

4. **CONFAB Same-Family**
   - Two answerers from same family with different personas.
   - Conflict gate decides whether to arbitrate.
   - Run separately for Llama-only and Qwen-only.

5. **CONFAB Cross-Family**
   - Llama answerer A + Qwen answerer B.
   - Default arbitrator: Llama.
   - Optional ablation: Qwen arbitrator.
   - Purpose: test whether model-family diversity improves conflict detection.

Do not run MARCH-style claim checking in the pilot. Mention it in related work and consider it only if time remains after main CONFAB tables are stable.

## 5. Methodology

Pipeline:

1. Normalize datasets into JSONL schema:
   - `instance_id`
   - `dataset`
   - `question`
   - `gold_answer`
   - `context`
   - `evidence`
   - `metadata`

2. Retrieve evidence:
   - Pilot: shared lexical/gold evidence.
   - Same evidence is passed to all systems.

3. Generate independent answers:
   - Answerer A persona: forensic/numeric.
   - Answerer B persona: analyst/concise.
   - Output must be JSON:
     - `answer`
     - `confidence`
     - `evidence_ids`
     - `numeric_derivation`
     - `abstain`

4. Conflict gate:
   - Compare answer similarity.
   - Compare numeric disagreement.
   - Compare evidence overlap.
   - Compare confidence gap.
   - Compare abstention disagreement.

5. Arbitration:
   - If conflict is major, call arbitrator.
   - If no conflict, accept the higher-confidence non-abstaining answer.
   - Final output must keep evidence IDs.

Frozen balanced conflict thresholds:
- `answer_similarity_min`: 0.72
- `evidence_overlap_min`: 0.34
- `numeric_relative_diff_max`: 0.01
- `confidence_gap_major`: 0.22

Threshold ablations:
- Conservative
- Balanced
- Aggressive

Main paper uses balanced threshold unless pilot shows it is clearly dominated.

## 6. Evaluation Metrics

Automatic metrics:

- Answer correctness.
- Numeric accuracy with 1% relative tolerance.
- Average prompt tokens.
- Average completion tokens.
- Average total tokens.
- Average latency.
- p95 latency if enough samples.
- Escalation rate.
- JSON failure rate.
- Cost per corrected answer vs Single RAG.
- Token savings vs Full Arbitration.
- Cross-family disagreement yield.

Manual audit metrics:

- Final answer correctness.
- Provenance correctness.
- Unsupported-claim presence.
- Conflict type:
  - real conflict
  - benign difference
  - wrong agreement
  - insufficient evidence
- Error category:
  - retrieval miss
  - numeric reasoning error
  - evidence misuse
  - conflict detector miss
  - arbitrator error
  - format error
  - other

Manual audit sizes:
- Pilot: all conflicts/errors plus random non-conflict examples, capped at 120 rows.
- Main: 200 stratified examples across datasets, systems, families, and conflict outcomes.

Statistical reporting:
- Use 95% bootstrap confidence intervals for accuracy/numeric accuracy.
- Do not claim a small win unless the confidence intervals make it defensible.

## 7. Pilot Experiment

Pilot data:

- FinanceBench: 50 questions.
- FinQA: 100 examples.
- ConvFinQA: 50 examples only if setup is stable.

Pilot systems:

- Llama Single RAG.
- Llama CONFAB.
- Llama Full Arbitration.
- Qwen Single RAG.
- Qwen CONFAB.
- Qwen Full Arbitration.
- Cross-family CONFAB.

Pilot deliverables:

- `summary.csv`
- `summary.json`
- `cost_per_corrected.csv`
- `manual_audit_queue.csv`
- `go_no_go.md`

Pilot GO if all are true:

- JSON failure rate is ≤5%.
- At least one substantive success path passes:
  - CONFAB saves ≥35% tokens vs Full Arbitration while staying within 2 accuracy/provenance points, or
  - CONFAB gains ≥5 absolute points over Single RAG on correctness/provenance, or
  - Cross-family disagreement yield is ≥20% and manual audit confirms disagreements are useful.

Pilot NO-GO if any of these dominate:

- Qwen JSON/format failure rate >5%.
- CONFAB does not save meaningful tokens.
- Full Arbitration is cheap enough that selective arbitration is unnecessary.
- Cross-family disagreement mostly adds noise.
- Manual audit shows no provenance improvement.

## 8. Main Experiment

Run only after pilot GO.

Main data:

- FinanceBench: full public subset available.
- FinQA: up to 1,000 examples.
- ConvFinQA: 300-500 examples.

Main systems:

- Single RAG.
- Self-Check.
- Full Arbitration.
- CONFAB Llama.
- CONFAB Qwen.
- CONFAB Cross-Family.

Main tables:

1. Overall quality/cost/latency table.
2. Dataset-specific performance table.
3. Llama vs Qwen family comparison.
4. Same-family vs cross-family comparison.
5. Full Arbitration vs CONFAB cost-savings table.
6. Threshold sweep table.
7. Manual error category table.

Main figures:

1. Cost-quality Pareto curve.
2. Escalation rate vs answer/provenance quality.
3. Token cost by system.
4. Cross-family disagreement yield.
5. Error flow: retrieval → answer disagreement → arbitration → final correctness.

## 9. Ablations

Required ablations:

- Llama-only CONFAB.
- Qwen-only CONFAB.
- Cross-family CONFAB.
- Llama arbitrator vs Qwen arbitrator.
- Full Arbitration vs selective arbitration.
- Single RAG vs Self-Check vs CONFAB.
- Conservative vs balanced vs aggressive conflict thresholds.
- Same-family prompt diversity vs cross-family model diversity.

Optional ablations:

- Qwen thinking-mode arbitrator.
- Lightweight router vs primary large-model router.
- NIM embedding retrieval vs lexical/gold evidence retrieval.
- Three-answerer setup.

Do not include optional ablations unless the required tables are already complete.

## 10. Expected Result

Target defensible result:

- CONFAB recovers 80-95% of Full Arbitration’s quality gain.
- CONFAB reduces token use by 35-60% relative to Full Arbitration.
- CONFAB improves provenance/unsupported-claim behavior more reliably than raw exact-match accuracy.
- Cross-family CONFAB reveals useful disagreements more often than same-family prompt diversity.

Acceptable negative result:

- If CONFAB does not improve accuracy but strongly reduces cost at similar quality, the Industry Track framing still works.
- If cross-family disagreement is noisy, report it as a negative deployment lesson and keep same-family CONFAB as the primary system.

Unacceptable result:

- Single RAG matches CONFAB after prompt/retrieval tuning.
- Arbitration adds cost without correcting meaningful errors.
- Manual audit shows final answers are not better grounded.

## 11. Related Work

Must cite:

- FinanceBench: [arXiv:2311.11944](https://arxiv.org/abs/2311.11944)
- FinQA: [ACL Anthology](https://aclanthology.org/2021.emnlp-main.300/)
- ConvFinQA: [ACL Anthology](https://aclanthology.org/2022.emnlp-main.421/)
- Multi-Agent Debate: [arXiv:2305.19118](https://arxiv.org/abs/2305.19118)
- Self-Refine: [arXiv:2303.17651](https://arxiv.org/abs/2303.17651)
- MARCH: [arXiv:2603.24579](https://arxiv.org/abs/2603.24579)
- Financial multi-agent benchmark: [arXiv:2603.22651](https://arxiv.org/abs/2603.22651)

Positioning:

- FinanceBench motivates enterprise financial QA failures.
- FinQA/ConvFinQA motivate numerical finance reasoning.
- MAD/Self-Refine are baselines.
- MARCH and the financial multi-agent benchmark are related/contemporaneous work, not necessarily hard baselines.
- Our contribution is the **deployment policy and cost-quality analysis**, not generic multi-agent novelty.

## 12. Paper Framing

Title:

> CONFAB: Cost-Gated Arbitration for Financial Document Question Answering

Abstract draft:

> Financial question answering systems must balance answer quality, evidence provenance, latency, and inference cost. Full multi-agent debate can improve reliability but is often impractical for enterprise deployments because it applies expensive deliberation uniformly. We present CONFAB, a cost-gated arbitration framework for financial document QA that generates independent evidence-grounded answers, detects answer-span conflicts, and escalates only contested cases to an arbitrator. We evaluate CONFAB across two independently developed NVIDIA NIM-hosted model families, Llama and Qwen, on public financial QA benchmarks. Our experiments report answer accuracy, numeric accuracy, provenance correctness, unsupported-claim rate, escalation rate, latency, and token cost. The results characterize when same-family and cross-family disagreement provide useful escalation signals, and provide threshold-selection guidance for production financial RAG systems.

Contributions:

1. A cost-gated arbitration framework for financial document QA.
2. A NIM-only public benchmark evaluation across Llama and Qwen.
3. A same-family vs cross-family disagreement analysis.
4. A threshold-selection guide for enterprise financial RAG deployments.

Main paper message:

> Financial RAG should not pay for full arbitration on every query; CONFAB shows when escalation is worth the cost.

## 13. Implementation Artifacts

Existing package:

- `confab_emnlp2026/configs/confab_pilot_config.json`
- `confab_emnlp2026/configs/confab_main_config.json`
- `confab_emnlp2026/scripts/prepare_public_data.py`
- `confab_emnlp2026/scripts/run_confab_experiment.py`
- `confab_emnlp2026/scripts/evaluate_confab_outputs.py`
- `confab_emnlp2026/scripts/build_manual_audit_queue.py`
- `confab_emnlp2026/scripts/make_go_no_go_report.py`
- `confab_emnlp2026/docs/KAGGLE_CONFAB_RUNBOOK.md`
- `confab_emnlp2026/docs/MANUAL_AUDIT_GUIDE.md`
- `confab_emnlp2026/docs/PAPER_BLUEPRINT.md`

Smoke status:
- Syntax check passed for 6 Python scripts.
- Mock end-to-end run produced experiment records, evaluation summary, manual audit queue, and go/no-go report.
- Live NIM calls have not been run yet.

## 14. Execution Order

Day 1:
- Normalize FinanceBench.
- Run 5-row live NIM shakedown for Llama and Qwen.
- Confirm JSON stability and rate limits.

Day 2:
- Run FinanceBench 50-question pilot.
- Evaluate automatic metrics.
- Build manual audit queue.

Day 3:
- Run FinQA 100-example pilot.
- Complete pilot manual audit.
- Produce go/no-go report.

After GO:
- Run full FinanceBench.
- Run FinQA main sample.
- Run ConvFinQA if time permits.
- Generate tables, figures, and paper draft.

## 15. Frozen Assumptions

- We prioritize acceptance odds over adding more experiments.
- We do not use multiple accounts as a methodological claim.
- We report token counts and latency from the API responses where available.
- We do not expose chain-of-thought; outputs use concise derivations only.
- We treat this as decision support, not financial advice.
- The main success criterion is cost-quality/provenance tradeoff, not raw SOTA accuracy.
- Any model availability issue is handled by the frozen fallbacks, not by changing the paper scope.
