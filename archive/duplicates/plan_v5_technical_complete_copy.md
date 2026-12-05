# CONFAB Technical Complete Plan v5

**Project:** CONFAB for EMNLP Industry Track  
**Working title:** **CONFAB: Evidence-Aware Cost-Gated Arbitration for Financial Document Question Answering**  
**Short title:** **CONFAB: Cost-Gated Arbitration for Financial RAG**  
**Current engineering status:** Phase A and Phase B passed; Phase C v2 is safe but not yet a clear win; Phase C v3 is the immediate next milestone; Phase D gating/arbitration is blocked until Phase C is stable.  
**Core audience:** NLP researchers, applied ML engineers, financial RAG engineers, EMNLP Industry reviewers.

---

## 0. Plain-English Goal

CONFAB should answer financial-document questions with three deployment constraints in mind:

1. **Correctness:** the answer value should be right.
2. **Grounding:** the answer must be supported by cited evidence, especially operands for computed answers.
3. **Cost control:** expensive arbitration should happen only when the answer is risky or contested.

The system is not just trying to get the right number. It is trying to prove why the number is right, from which evidence it was derived, and whether paying for an arbitrator was worth it.

### 9/10 target goal

Build a paper-grade financial QA system where:

- every answer is structured and auditable;
- computed answers cite operands, not just final values;
- automatic evaluation is used only as a screening layer;
- manual audit validates supported correctness;
- CONFAB saves meaningful tokens versus full arbitration while preserving most of the supported-correctness quality;
- retrieval, gating, arbitration, and evaluation are separately diagnosable.

This is the realistic first target.

### 100/10 impossible goal

Build a near-perfect financial analyst that:

- always retrieves the exact required document table/paragraph;
- always identifies the correct entity, period, unit, operation, operands, formula, and answer;
- never hallucinates;
- never needs manual audit;
- always knows when to arbitrate;
- beats every single-model and full-arbitration baseline at lower cost across all datasets.

This is not the first target. It is the direction, not the required deliverable.

### What should be solid

The following must be non-negotiable:

- no gold-evidence leakage in retrieved regimes;
- strict run provenance: dataset, split, evidence regime, retriever, model family, system, threshold profile;
- canonical finance answer schema;
- operand-level evidence support for computed answers;
- manual audit for final paper claims;
- paired comparisons against baselines;
- explicit cost, latency, and escalation metrics.

### What should not be done

Do not:

- report numeric accuracy as final correctness;
- claim retrieval success before retrieval diagnostics prove it;
- claim cross-family disagreement is useful without rescue/harm evidence;
- tune gates on test data;
- call automatic supported correctness final truth without manual audit;
- replace old BM25 with table retrieval if table retrieval is not empirically better;
- run large API experiments before small diagnostic gates pass.

---

## 1. Current Status and Main Lesson

The original plan correctly targeted cost-gated arbitration, but the live experiments exposed that the project needed stronger evidence-aware infrastructure before arbitration could be scientifically tested.

### What happened so far

Phase A fixed the evaluation contract:

- automatic scoring now recomputes current evaluator fields from stored results;
- supported correctness is treated as value + unit + operation + evidence support;
- computed FinQA answers are judged by operand support, not by final-value string matching.

Phase B fixed structured generation:

- live 5-example smoke proved JSON schema, formula, operands, and evidence IDs can be produced reliably;
- evaluator false negatives were reduced by fixing conditional period/entity checks, scale-aware operand matching, and evidence-ID-to-text mapping;
- live smoke then reached nonzero evidence support and supported accuracy.

Phase C v1 failed:

- table-only retrieval was worse than old BM25.

Phase C v2 improved engineering safety:

- `retrieved_bm25_table` became hybrid-safe internally;
- it combines paragraph BM25 and table BM25;
- it logs retrieval diagnostics;
- it preserves old BM25 fallback.

But Phase C v2 is not yet a clear retrieval win:

- old BM25 and hybrid-safe BM25 currently show similar supported accuracy on FinQA-30;
- therefore Phase C v3 is required before moving to gating and arbitration.

### 9/10 target goal

Turn Phase C into a retrieval layer that measurably improves or at least never harms supported accuracy against old BM25, while exposing enough diagnostics to identify retrieval miss versus model reasoning failure.

### 100/10 impossible goal

A retriever that always selects the exact needed table row, nearby unit note, period header, and paragraph context for every FinQA/ConvFinQA/FinanceBench query.

### What should be solid

Current result reporting must say:

> Phase B is healthy. Phase C v2 is safe but not yet a retrieval win. Phase D is blocked.

Do not present Phase C v2 as an improvement until paired rescue/harm and retrieval-only diagnostics prove it.

---

## 2. Research Thesis and Contribution Boundary

### Main thesis

CONFAB is an evidence-aware cost-gated arbitration framework for financial RAG. It generates independent structured financial answers, detects finance-specific disagreement and evidence weakness, and escalates only risky cases to arbitration or human review.

### Actual claim to prove

The paper should prove one of these defensible outcomes:

1. **Positive CONFAB result:** CONFAB gives similar supported correctness to full arbitration at lower token/latency cost.
2. **Cost-only result:** CONFAB does not improve supported accuracy but saves cost at similar quality.
3. **Same-family result:** same-family CONFAB is useful, but cross-family disagreement is noisy.
4. **Negative deployment result:** arbitration is not useful until retrieval/evidence grounding is fixed; this becomes an Industry Track systems lesson.

### Contribution boundary

CONFAB contributes:

1. A cost-gated arbitration policy for financial document QA.
2. A canonical finance answer schema.
3. Operand-grounded supported-correctness evaluation for computed financial answers.
4. Retrieval/evidence-regime separation to prevent leakage.
5. Same-family versus cross-family arbitration analysis.
6. Manual-audit-backed rescue/harm/noise taxonomy.
7. Cost, latency, token, and escalation analysis for deployment.

### What the paper does not claim

Do not claim:

- SOTA on FinanceBench, FinQA, or ConvFinQA;
- first multi-agent QA system;
- first financial RAG system;
- fully solved retrieval;
- fully reliable automatic evidence verification;
- cross-family arbitration is useful unless paired and audited evidence proves it.

### 9/10 target goal

A reviewer should understand CONFAB as a production decision policy: when should a financial RAG system pay for extra reasoning/arbitration?

### 100/10 impossible goal

A universally optimal arbitration policy that dominates all baselines under every budget, model family, and dataset.

### What should be solid

The strongest claim should be framed as:

> Financial RAG should not blindly pay for full arbitration; escalation must be evidence-aware, finance-aware, and budget-aware.

---

## 3. End-to-End System Flow

The system has ten stages.

### Stage 1 — Dataset normalization

Input datasets are converted to a common JSONL schema:

```json
{
  "instance_id": "string",
  "dataset": "financebench|finqa|convfinqa",
  "split": "pilot|dev|test",
  "question": "string",
  "gold_answer": "string|number",
  "context": "string",
  "gold_evidence": [],
  "preselected_evidence": [],
  "metadata": {}
}
```

Normalization must preserve:

- source document/page;
- company/ticker/year if known;
- table text;
- paragraph context;
- unit notes;
- FinQA program fields if available for offline diagnostics.

### Stage 2 — Evidence regime selection

The system selects evidence under one explicit regime:

- `oracle_gold`
- `preselected_public`
- `retrieved_bm25`
- `retrieved_bm25_table` / hybrid-safe BM25
- future `retrieved_bm25_hybrid_v3`
- optional dense retrieval
- `no_evidence`

Every output row must log:

```json
{
  "evidence_regime": "retrieved_bm25",
  "gold_evidence_used": false,
  "retriever_variant": "old_bm25|hybrid_safe_bm25|hybrid_v3",
  "retriever_top_k_requested": 5,
  "retriever_top_k_used": 8
}
```

### Stage 3 — Retrieval diagnostics

Before model generation, retrieval should estimate whether the selected evidence is likely useful.

Diagnostics:

```json
{
  "line_item_coverage": 0.0,
  "unit_coverage": true,
  "year_coverage": true,
  "numeric_density": 12,
  "numeric_near_line_item_score": 0.4,
  "table_header_match": 0.5,
  "coverage_score": 0.62,
  "dynamic_top_k_triggered": true,
  "hybrid_selection_policy": "hybrid_rrf|min_old_keep|fallback_old"
}
```

### Stage 4 — Structured answer generation

Each model must output a canonical finance answer object, not free text.

Required schema:

```json
{
  "answer": "string",
  "normalized_value": 0.0,
  "unit": "usd|percent|bps|shares|ratio|million|billion|thousand|usd_million|usd_billion|null",
  "scale": "ones|thousand|million|billion|null",
  "currency": "USD|null",
  "period": "string|null",
  "entity": "string|null",
  "operation_type": "lookup|sum|difference|ratio|margin|growth_rate|percentage_change|percentage_point_change|bps_change|average|comparison|return_rate|sum_or_lookup|unknown",
  "formula": "string|null",
  "operands": [
    {
      "name": "string",
      "value": 0.0,
      "unit": "string|null",
      "scale": "string|null",
      "period": "string|null",
      "evidence_id": "string"
    }
  ],
  "evidence_ids": ["string"],
  "confidence": 0.0,
  "abstain": false,
  "risk_flags": ["string"]
}
```

### Stage 5 — Schema validation and repair

The runner validates the answer.

For computed operations:

- formula required;
- at least two operands required unless operation is lookup/sum_or_lookup;
- every operand must include value and evidence ID;
- formula should evaluate to normalized value after unit/scale handling.

If invalid, one repair retry is allowed.

The row logs:

```json
{
  "schema_valid": true,
  "schema_repair_attempted": false,
  "parse_warning": null,
  "json_failure": false
}
```

### Stage 6 — Automatic screen

Automatic evaluation checks:

- value correctness;
- unit/scale correctness;
- period correctness if applicable;
- entity correctness if applicable;
- operation compatibility;
- formula calculation consistency;
- operand evidence support;
- citation validity;
- unsupported claims.

Important naming rule:

```text
automatic_screen_pass != final truth
```

### Stage 7 — Conflict detection

For CONFAB systems, two independent answers are compared.

Features:

- value mismatch;
- unit mismatch;
- scale mismatch;
- period mismatch;
- entity mismatch;
- operation mismatch;
- formula mismatch;
- evidence ID overlap;
- operand overlap;
- confidence gap;
- abstain disagreement;
- evidence weakness.

### Stage 8 — Arbitration

If conflict risk crosses threshold, the arbitrator sees:

- question;
- evidence;
- answer A;
- answer B;
- structured fields from both answers.

The arbitrator outputs the same canonical schema and selected source:

```json
{
  "selected_source": "answer_a|answer_b|synthesized|abstain",
  "answer": "string",
  "normalized_value": 0.0,
  "unit": "string|null",
  "formula": "string|null",
  "operands": [],
  "evidence_ids": [],
  "confidence": 0.0,
  "arbitration_reason": "string",
  "rejected_answer_reasons": {
    "answer_a": [],
    "answer_b": []
  }
}
```

### Stage 9 — Manual audit sampling

Manual audit queue samples:

- automatic value-correct but evidence-unsupported rows;
- conflicts;
- arbitration harms;
- arbitration rescues;
- stale/parse failures;
- random clean rows.

### Stage 10 — Paper artifacts

Outputs:

- `summary.csv`
- `summary.json`
- `rescored_results.jsonl`
- `paired_comparisons.csv`
- `cost_per_corrected.csv`
- `complementarity.csv`
- `manual_auto_agreement.csv`
- `manual_audit_queue.csv`
- `go_no_go.md`
- paper tables and figures.

### 9/10 target goal

Every row must be traceable from dataset input → evidence selection → model answer → evaluation → arbitration decision → audit status.

### 100/10 impossible goal

A fully self-correcting financial QA pipeline that never needs manual audit and never produces unsupported claims.

### What should be solid

The row schema is the backbone. If row logging is weak, the paper collapses.

---

## 4. Dataset and Evidence Regime Plan

### 4.1 FinanceBench

Use FinanceBench as the enterprise long-document QA benchmark.

Current rule:

- If full public context is unavailable, use `oracle_gold` and label it clearly.
- Do not claim end-to-end retrieval for FinanceBench if only evidence snippets are available.

Role in paper:

```text
FinanceBench = long-document answer/evidence reliability under controlled evidence.
```

9/10 target:

- 50-pilot + full public subset under clearly labeled evidence regime;
- audited provenance correctness;
- no leakage ambiguity.

100/10 impossible target:

- full end-to-end retrieval over raw public filings with robust citation to pages/tables.

Solid requirement:

- Never mix FinanceBench oracle evidence with retrieved-regime claims.

### 4.2 FinQA

Use FinQA as the primary engineering benchmark.

Role:

```text
FinQA = computed-answer retrieval + reasoning + operand support stress test.
```

Current status:

- public context available;
- old BM25 valid;
- table-only retrieval failed;
- hybrid-safe retrieval implemented but not yet a clear win;
- hybrid v3 is next.

9/10 target:

- supported accuracy above old BM25 baseline using hybrid v3;
- manual audit confirms reduced retrieval misses or stable retrieval with better diagnostics.

100/10 impossible target:

- extract and cite exact operands for all FinQA program operations.

Solid requirement:

- FinQA supported correctness must be operand-grounded, not final-value-string-grounded.

### 4.3 ConvFinQA

Use only after FinQA pipeline is stable.

Role:

```text
ConvFinQA = multi-turn financial reasoning and context carryover stress test.
```

9/10 target:

- 50-example pilot with schema validity and evidence support stable.

100/10 impossible target:

- maintain perfect conversational state, evidence grounding, and operation tracking across turns.

Solid requirement:

- Do not start ConvFinQA until FinQA Phase C and D are stable.

---

## 5. Canonical Finance Schema and Prompt Contract

### Purpose

Free-form answers are not acceptable. The model must output fields that allow finance-aware validation.

### Answerer prompt requirements

The answerer must be told:

- use only supplied evidence;
- if evidence is insufficient, abstain;
- for lookup answers, cite one directly supported source value;
- for computed answers, cite every operand;
- normalized value must be the final answer, not an intermediate value;
- formula must evaluate to normalized value;
- return JSON only.

### Self-check prompt requirements

The self-checker must verify:

- value;
- unit/scale;
- period/entity where applicable;
- operation/formula;
- operand support;
- evidence ID validity;
- unsupported claims.

### Arbitrator prompt requirements

The arbitrator must reject answers with:

- wrong value;
- wrong unit/scale;
- wrong period/entity;
- wrong operation;
- unsupported operands;
- invalid evidence IDs;
- ungrounded explanation.

### 9/10 target goal

Schema validity should stay above 95% for Llama and Qwen in small and medium pilots.

### 100/10 impossible goal

Every generated answer has perfect structured fields and never needs schema repair.

### What should be solid

Schema compliance is a gate before all higher-level experiments.

### What should not be done

Do not relax schema because one model fails. Repair the prompt, parser, or model choice.

---

## 6. Evaluation Protocol

### Core metric: supported correctness

The main automatic screen is:

```text
supported_correct = value_correct
                    AND unit_correct
                    AND period_correct_if_required
                    AND entity_correct_if_required
                    AND operation_correct
                    AND evidence_supported
                    AND no_unsupported_claim
```

For computed answers:

```text
evidence_supported = citation_valid
                     AND operands_supported
                     AND formula_supported
                     AND calculation_consistent
                     AND no_unsupported_claim
```

For lookup answers:

```text
evidence_supported = citation_valid
                     AND source_value_supported
                     AND no_unsupported_claim
```

### Automatic screen versus manual truth

The automatic evaluator is a screening tool. Final paper claims require manual audit.

Use names:

- `automatic_value_correct`
- `automatic_evidence_supported`
- `automatic_supported_correct_screen`
- `manual_supported_correct`
- `manual_provenance_correct`

### Manual audit fields

Manual audit should label:

- value correctness;
- unit correctness;
- period correctness;
- operation correctness;
- evidence support;
- unsupported claims;
- final supported correctness;
- error category;
- rescue/harm/noise status.

### Error categories

Use controlled labels:

- `EVAL_FALSE_NEGATIVE`
- `RETRIEVAL_MISS`
- `MODEL_NUMERIC_ERROR`
- `MODEL_UNIT_SCALE_ERROR`
- `MODEL_YEAR_PERIOD_ERROR`
- `MODEL_OPERATION_ERROR`
- `EVIDENCE_ID_INVALID`
- `UNSUPPORTED_FINAL_CLAIM`
- `ARBITRATION_HARM`
- `ARBITRATION_RESCUE`
- `BOTH_MODELS_WRONG`
- `PROMPT_SCHEMA_ERROR`
- `UNCLEAR_NEEDS_REVIEW`

### 9/10 target goal

Manual audit should show automatic supported-correctness false-negative rate low enough for automatic metrics to be useful as screening, not final truth.

### 100/10 impossible goal

Automatic evaluator perfectly matches expert audit across all financial reasoning types.

### What should be solid

Manual audit is required for GO/NO-GO and paper claims.

### What should not be done

Do not claim final correctness from automatic metrics alone.

---

## 7. Retrieval Plan — Phase C

### Current Phase C verdict

Phase C v2 is safe but not yet a clear win.

Current FinQA-30 comparison:

```text
OLD retrieved_bm25:
  llama supported_accuracy = 0.0667
  qwen  supported_accuracy = 0.1000

HYBRID-SAFE retrieved_bm25_table:
  llama supported_accuracy = 0.0667
  qwen  supported_accuracy = 0.1000
```

Interpretation:

- hybrid-safe retrieval did not collapse;
- it did not clearly improve supported accuracy;
- therefore Phase C v3 is required.

### Phase C v3 goal

Build a retrieval variant that improves evidence coverage and supported correctness without reducing schema validity or numeric accuracy.

### Phase C v3 required components

1. Paired old-vs-hybrid diagnostics.
2. Retrieval-only evaluation before API calls.
3. Hybrid evidence packing with minimum old BM25 retention.
4. Multi-query retrieval.
5. Neighbor-aware table chunks.
6. Operand-near-line-item reranking.
7. Coverage diagnostics.

### C3.1 Paired comparison script

Inputs:

- old BM25 `rescored_results.jsonl`;
- hybrid `rescored_results.jsonl`.

Output:

```text
phase_c_old_vs_hybrid_paired.csv
phase_c_rescues.csv
phase_c_harms.csv
```

Columns:

```text
instance_id
family
old_supported_correct
hybrid_supported_correct
old_evidence_supported
hybrid_evidence_supported
old_numeric_correct
hybrid_numeric_correct
old_unsupported_reasons
hybrid_unsupported_reasons
old_evidence_ids
hybrid_evidence_ids
old_retrieval_diagnostics
hybrid_retrieval_diagnostics
```

### C3.2 Hybrid v3 evidence packing

Final evidence pack should include:

```text
top 3 old BM25 paragraph chunks
top 2 table chunks if table coverage is nonzero
up to 3 reranked extras
final top_k default = 8
```

Evidence order:

1. best operand-bearing paragraph;
2. best table row;
3. unit/header table context;
4. nearby paragraph context;
5. second operand row/chunk;
6. fallback old BM25 chunk.

### C3.3 Table chunk format

Table chunks should preserve:

```text
[table_block]
section: ...
table_title: ...
unit: ...
columns: ...
target_row: ...
previous_row: ...
next_row: ...
values: ...
nearby_text: ...
source: ...
```

### C3.4 Multi-query retrieval

Generate separate retrieval queries:

- raw question;
- line-item terms;
- operation synonyms;
- unit terms;
- year/period terms;
- entity/company/segment terms if applicable.

Do not put all terms into one long query.

### C3.5 Coverage scoring

Rerank by:

```text
RRF score
+ line_item_overlap
+ numeric_near_line_item_score
+ unit_match
+ period_match
+ table_header_match
+ operation_term_match
- boilerplate_penalty
```

### C3.6 Retrieval-only evaluation

Before live API, run retrieval-only evaluation on 100 FinQA rows.

Compare:

- old BM25;
- table v1;
- hybrid-safe v2;
- hybrid v3.

Output:

```text
retrieval_eval_old_bm25.csv
retrieval_eval_hybrid_v3.csv
retrieval_eval_comparison.csv
```

### Phase C success criteria

Hybrid v3 can proceed to live FinQA-30 only if retrieval-only coverage improves over old BM25.

Hybrid v3 can replace old BM25 only if live FinQA-30 shows:

```text
hybrid_supported_accuracy >= old_supported_accuracy
hybrid_evidence_supported_rate >= old_evidence_supported_rate
hybrid_numeric_accuracy does not collapse
schema_valid_rate >= old baseline
```

### 9/10 target goal

Hybrid v3 gives a measurable supported-accuracy or evidence-supported-rate improvement over old BM25 on FinQA-30 and then FinQA-100.

### 100/10 impossible goal

Retriever always selects the exact evidence needed for all operands, units, periods, and formulas.

### What should be solid

Do not spend API calls until retrieval-only diagnostics justify the variant.

### What should not be done

Do not continue table-only retrieval. It already failed.

---

## 8. Gating and Arbitration Plan — Phase D

### Current status

Phase D is blocked until Phase C passes.

Reason:

- if retrieval/evidence support is unstable, gating metrics are invalid;
- arbitration can only be evaluated after base answer quality is stable.

### Problem to avoid

Earlier cross-family escalation was too high, near full arbitration.

A gate with 95% escalation is not cost-gated arbitration. It is almost full arbitration.

### Required gate features

The gate should use finance-aware features:

```text
value_mismatch
unit_mismatch
scale_mismatch
period_mismatch
entity_mismatch
operation_mismatch
formula_mismatch
operand_overlap
evidence_overlap
evidence_weakness
confidence_gap
abstain_xor
schema_invalid_xor
```

### Conflict score

Use a weighted score:

```text
C = α * value_mismatch
  + β * unit_mismatch
  + γ * period_mismatch
  + δ * operation_mismatch
  + η * evidence_weakness
  + λ * confidence_gap
  + μ * abstain_xor
  + ν * schema_risk
```

Escalate when:

```text
C >= τ
```

Hard-escalate if:

- large numeric mismatch;
- unit/scale mismatch;
- period mismatch on period-required question;
- one answer abstains and one does not;
- one answer has invalid evidence IDs;
- one answer is unsupported but high-confidence;
- schema invalid after repair.

### Target escalation rate

For Industry Track cost-control:

```text
same-family CONFAB: 20–45%
cross-family CONFAB: 25–55%
```

Not 95%.

### Dev-only threshold tuning

Tune thresholds only on development/pilot data.

Compare against:

- random budget-matched arbitration;
- confidence-only selection;
- full arbitration;
- self-check;
- single RAG.

### Phase D success criteria

CONFAB must show at least one:

1. similar supported accuracy to full arbitration with lower tokens;
2. better supported accuracy than single RAG/self-check at acceptable cost;
3. lower unsupported-claim rate at similar numeric accuracy;
4. useful rescue/harm tradeoff in manual audit.

### 9/10 target goal

A finance-aware gate that saves 25–50% arbitration calls versus full arbitration while preserving most of full arbitration's supported-correctness benefit.

### 100/10 impossible goal

A perfect gate that escalates every case where arbitration helps and never escalates when arbitration does not help.

### What should be solid

Always compare to random budget-matched arbitration. Without that, selective gating is not proven.

### What should not be done

Do not tune the gate after looking at test results.

---

## 9. Systems to Run

### Baselines

1. `single_rag`
2. `self_check`
3. `full_arbitration`
4. `random_budget_matched`
5. `confidence_only_selection` if implemented

### CONFAB systems

1. `confab` Llama same-family
2. `confab` Qwen same-family
3. `cross_family_confab` Llama + Qwen, Llama arbitrator
4. Optional: Qwen arbitrator ablation

### Run only after gates pass

Do not run all systems until:

- Phase B schema remains stable;
- Phase C retrieval variant is selected;
- Phase D gate is defined and frozen.

### 9/10 target goal

All systems run on identical splits, evidence regimes, prompts, decoding settings, and evaluation metrics.

### 100/10 impossible goal

All systems are perfectly controlled, equal-cost, equal-evidence, and statistically powered across every dataset.

### What should be solid

The baseline set must include random budget-matched arbitration.

---

## 10. Metrics and Statistical Reporting

### Core metrics

Report:

- numeric accuracy;
- supported accuracy;
- evidence-supported rate;
- unsupported-claim rate;
- schema-valid rate;
- JSON failure rate;
- escalation rate;
- token cost;
- latency;
- cost per supported correct;
- rescue count;
- harm count;
- net rescue;
- random-budget comparison;
- manual-auto agreement.

### Cost metric

Use:

```text
CPSC = total_tokens_or_cost / number_of_supported_correct_answers
```

If supported correct is zero, CPSC is undefined and should be reported as null, not zero.

### Paired comparisons

Use paired rows by instance/system/family.

Report:

- supported accuracy delta;
- bootstrap CI;
- McNemar where applicable;
- Holm correction for multiple comparisons;
- cost delta CI.

### Calibration

Report ECE and Brier score only as diagnostic, not as primary paper result, unless supported-correctness labels are stable.

### 9/10 target goal

Every claimed improvement must have paired comparison, CI, and cost context.

### 100/10 impossible goal

Perfect statistical certainty across all datasets and model families.

### What should be solid

Never make a claim from aggregate means alone if paired harms/rescues disagree.

---

## 11. Manual Audit Plan

### Audit sampling

Pilot audit should include:

- all arbitration rescues/harms;
- all value-correct but evidence-unsupported rows;
- all schema failures;
- high-confidence wrong answers;
- random clean rows;
- retrieval-harm/retrieval-rescue rows from Phase C.

### Audit labels

Each row gets:

```text
manual_value_correct
manual_unit_correct
manual_period_correct
manual_operation_correct
manual_evidence_supported
manual_unsupported_claim
manual_supported_correct
manual_error_category
manual_notes
```

### Inter-annotator target

If possible:

- two annotators for at least 50 rows;
- adjudicate disagreements;
- report Cohen's kappa or percent agreement.

### 9/10 target goal

Manual audit confirms the automatic screen is directionally reliable and identifies the main failure mode.

### 100/10 impossible goal

Full expert audit of every run row across all systems and datasets.

### What should be solid

GO/NO-GO cannot pass without manual audit.

---

## 12. GO/NO-GO Criteria

### Phase A GO

Pass if:

- evaluator recomputes current fields;
- operand support works for computed FinQA answers;
- unit inheritance from question works;
- evidence ID mapping is preserved;
- tests pass.

Status: passed.

### Phase B GO

Pass if:

- schema validity high;
- JSON failure low;
- operands/formula/evidence IDs present;
- supported accuracy nonzero on live smoke;
- evaluator false negatives reduced.

Status: passed.

### Phase C GO

Pass only if:

- retrieval-only coverage improves over old BM25;
- live FinQA-30 hybrid v3 equals or beats old BM25;
- paired comparison shows more rescues than harms or at least no meaningful harm;
- manual sample does not expose evaluator cheating.

Status: not yet passed.

### Phase D GO

Pass only if:

- escalation rate is meaningfully below full arbitration;
- CONFAB beats random budget-matched arbitration or saves cost at similar quality;
- manual audit confirms rescues are real and harms are controlled.

Status: blocked.

### Paper GO

Paper is GO if one of these holds:

1. CONFAB improves supported correctness over baselines with acceptable cost.
2. CONFAB matches full arbitration quality at substantially lower token cost.
3. CONFAB exposes a strong negative result about cross-family arbitration/retrieval failure that is audit-backed and deployment-relevant.

### Paper NO-GO

Paper is NO-GO if:

- automatic evaluator remains unreliable;
- retrieval remains too weak to support evidence claims;
- arbitration adds cost without rescue;
- random budget-matched arbitration matches CONFAB;
- manual audit shows no provenance improvement.

---

## 13. Implementation Artifacts

Core files:

```text
configs/confab_pilot_config.json
configs/confab_main_config.json
scripts/prepare_public_data.py
scripts/run_confab_experiment.py
scripts/evaluate_confab_outputs.py
scripts/build_manual_audit_queue.py
scripts/make_paper_artifacts.py
scripts/make_go_no_go_report.py
confab/schemas.py
confab/finance.py
confab/provenance.py
confab/evaluators.py
confab/retrievers.py
confab/gating.py
confab/evidence.py
confab/audit.py
confab/significance.py
```

Required new/updated artifacts:

```text
scripts/compare_phase_c_retrieval.py
scripts/evaluate_retrieval_only.py
retrieval_eval_old_bm25.csv
retrieval_eval_hybrid_v3.csv
phase_c_old_vs_hybrid_paired.csv
phase_c_rescues.csv
phase_c_harms.csv
manual_auto_agreement.csv
```

### Tests that must remain green

- schema validation tests;
- unit inference tests;
- operation classifier tests;
- operand support tests;
- evidence ID mapping tests;
- retrieval hybrid tests;
- scientific guardrail tests;
- GO/NO-GO tests.

### 9/10 target goal

Every major claim has a test or diagnostic artifact backing it.

### 100/10 impossible goal

A fully automated CI system that catches every scientific and engineering validity failure.

---

## 14. Execution Order From Here

### Immediate next step: Phase C v3, no API

1. Build old-vs-hybrid paired comparison script.
2. Build retrieval-only evaluation script.
3. Add hybrid v3 evidence packing.
4. Add neighbor table rows.
5. Add multi-query retrieval.
6. Add operand-near-line-item scoring.
7. Run retrieval-only FinQA-100 comparison.

### Then Phase C v3 live small run

Only if retrieval-only coverage improves:

```text
FinQA-30
systems = single_rag
families = llama,qwen
evidence_regime = retrieved_bm25_table or hybrid_v3
```

### Then Phase C v3 decision

If hybrid v3 beats old BM25:

- freeze hybrid v3 as FinQA retrieval regime.

If hybrid v3 does not beat old BM25:

- use old BM25 as main retrieval;
- report table/hybrid retrieval as negative ablation.

### Then Phase D gate development

1. Run single RAG + self-check on selected retrieval.
2. Build finance-aware conflict features.
3. Tune gate on dev only.
4. Compare to random budget-matched arbitration.
5. Run CONFAB small pilot.

### Then pilot paper run

Run:

```text
FinanceBench 50
FinQA 100
optional ConvFinQA 50
```

Systems:

```text
single_rag
self_check
full_arbitration
random_budget_matched
confab llama
confab qwen
cross_family_confab
```

### Then manual audit

Audit 80–120 pilot rows.

### Then paper GO/NO-GO

Generate:

- tables;
- plots;
- audit summary;
- go/no-go report.

---

## 15. Paper Structure

### Title

**CONFAB: Evidence-Aware Cost-Gated Arbitration for Financial Document Question Answering**

### Abstract direction

The abstract should say:

- financial QA needs cost, latency, correctness, and evidence support;
- full arbitration is expensive;
- CONFAB selectively escalates risky cases;
- answers are structured and operand-grounded;
- evaluation separates numeric correctness from supported correctness;
- results show when selective arbitration helps or fails.

### Main tables

1. Overall quality/cost/latency table.
2. Dataset-specific supported correctness table.
3. Retrieval ablation table.
4. Same-family vs cross-family table.
5. CONFAB vs full arbitration cost table.
6. Random budget-matched comparison table.
7. Manual audit error taxonomy table.

### Main figures

1. Cost-quality Pareto curve.
2. Escalation rate versus supported correctness.
3. Token cost by system.
4. Retrieval failure flow.
5. Arbitration rescue/harm flow.

### 9/10 target goal

The paper should read like a deployment study, not a generic multi-agent benchmark.

### 100/10 impossible goal

A paper that simultaneously solves retrieval, reasoning, arbitration, and calibration across all financial QA settings.

### What should be solid

Manual-audit-backed claims must be front and center.

---

## 16. Final Researcher-Engineer Rules

### Rule 1

Do not run big experiments until small gates pass.

### Rule 2

Do not claim supported correctness without evidence support and manual audit.

### Rule 3

Do not let retrieval changes silently replace a stronger baseline.

### Rule 4

Do not evaluate gating until retrieval and base answer quality are stable.

### Rule 5

Do not tune thresholds on test.

### Rule 6

Do not treat cross-family disagreement as useful unless it produces real rescues with controlled harms.

### Rule 7

Do not hide negative results. Industry Track can accept strong negative deployment lessons if they are measured rigorously.

---

## 17. Final Target Ladder

### Minimum viable paper

A rigorous negative/diagnostic paper:

```text
Evidence-aware evaluation shows that many apparent numeric wins are not supported-correct. CONFAB infrastructure reveals where retrieval, reasoning, and arbitration fail under deployment constraints.
```

### Good paper

A cost-quality paper:

```text
CONFAB matches most full-arbitration supported correctness at meaningfully lower token cost on at least one dataset/regime.
```

### Strong paper

A deployment-ready policy paper:

```text
CONFAB beats single RAG/self-check and random budget-matched arbitration, while saving substantial cost versus full arbitration and reducing unsupported claims.
```

### 9/10 target

Reach the good or strong paper level with FinQA + FinanceBench, manual audit, and cost-quality plots.

### 100/10 impossible target

A universal financial QA arbitration system that is always more accurate, cheaper, better calibrated, and better grounded than all baselines.

---

## 18. Current Next Action

The next action is not Phase D.

The next action is:

```text
Phase C v3:
paired diagnostics + retrieval-only evaluation + hybrid v3 packing.
```

Only after Phase C v3 passes should CONFAB gating/arbitration be evaluated.

