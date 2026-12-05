# CONFAB Final End-to-End System Plan v8

**Project:** CONFAB — Evidence-Aware Cost-Gated Arbitration for Financial Document Question Answering  
**Working title:** CONFAB: Evidence-Aware Cost-Gated Arbitration for Financial Document QA  
**Target:** Paper P — positive cost-quality CONFAB paper for FinNLP@EMNLP 2026 / ARR July 2026, unless results force a diagnostic negative paper.  
**Current decision:** EMNLP Industry June 16 path is skipped. Build the full paper properly.

---

## 0. One-line goal

CONFAB should answer financial-document questions with the right value, the right financial interpretation, cited operand-level evidence, and lower cost than full arbitration by escalating only cases where arbitration is likely to help.

Plain English:

> We do not only want the model to get the number right. We want the system to prove why the number is right, from which evidence it was derived, and whether paying for an arbitrator was worth it.

---

## 1. Current measured facts driving v8

This plan is not theoretical. It is based on the current experiments and audit.

| ID | Measured fact | Consequence |
|---|---|---|
| F1 | FinQA-30 numeric accuracy is moderate: old BM25 Llama ≈0.333, Qwen ≈0.400; hybrid Llama ≈0.367, Qwen ≈0.433. | Generation is not dead. Models often get the number right. |
| F2 | Supported accuracy is much lower: ≈0.067–0.100. | The bottleneck is not only answer generation; it is support/provenance certification. |
| F3 | Audit of 36 numeric-correct-but-unsupported rows: 30/36 were manually supported-correct. | Automatic evaluator/provenance scorer has high false-negative rate on this stratum. |
| F4 | Error categories from audit: FORMULA_OR_OPERAND_PARSE_BUG 16, PERIOD_ONLY_FALSE_NEGATIVE 9, EVAL_FALSE_NEGATIVE 4, UNIT_SCALE_FALSE_NEGATIVE 1, MODEL_CITES_WRONG_EVIDENCE 2, MODEL_OPERATION_ERROR 2, RETRIEVAL_MISS 2. | Critical path is Evaluator v2, especially formula/operand parsing and period normalization. |
| F5 | Hybrid retrieval did not change supported correctness in paired FinQA-30: supported improved 0, worse 0, same 60. | Do not continue retrieval engineering until evaluator v2 is fixed. |
| F6 | Hybrid retrieval slightly changed numeric answers: numeric improved 3, worse 1, same 56. | Retrieval may matter later, but current support gap is dominated by evaluator/provenance behavior. |
| F7 | Raw normalized FinQA pilot lacks usable program fields in the current file. | Re-normalization must preserve `gold_program`, `gold_inds`, and executed answer for offline retrieval/evaluator diagnostics. |

**Main v8 correction:**

```text
Old wrong next step: Phase C retrieval → gating → arbitration
Correct next step: E0 data repair → E1 evaluator v2 → E2 retrieval adjudication → E3 generation contract → E4 supervised gate → E5 main run → E6 audit/paper
```

---

## 2. Target ladder

### 2.1 9/10 target goal

Build a paper-grade financial QA arbitration system where:

- every model output is structured and auditable;
- every computed answer cites operands, not only final values;
- automatic supported correctness is validated against manual audit;
- retrieval, generation, evaluation, gating, and arbitration are separately diagnosable;
- CONFAB matches most of full arbitration's supported correctness at meaningfully lower token cost;
- CONFAB beats random budget-matched arbitration and confidence-only routing.

### 2.2 100/10 impossible goal

A near-perfect financial analyst system that:

- always retrieves exact table rows, unit notes, period headers, and context;
- always identifies entity, period, unit, operation, operands, and formula;
- never hallucinates unsupported claims;
- never needs manual audit;
- escalates exactly the rows where arbitration helps and never escalates useless rows;
- dominates full arbitration, self-consistency, single RAG, and all routing baselines at lower cost.

This is the direction, not the required first deliverable.

### 2.3 Minimum publishable goal

If the positive CONFAB result fails, the paper should still be publishable as a rigorous diagnostic systems paper:

> Numeric correctness substantially overstates financial QA reliability; supported correctness requires operand-level provenance, and naive arbitration cannot repair broken evidence/provenance pipelines.

---

## 3. What must be solid

These are non-negotiable.

1. **No gold evidence leakage** in retrieved regimes.
2. **Strict provenance logging** for dataset, split, evidence regime, retriever, model, system, threshold, evaluator version, and gate version.
3. **Canonical finance schema** for every answer.
4. **Evaluator v2 validated before live API scale-up.**
5. **Manual audit required for final claims.**
6. **Paired comparisons** for system improvements.
7. **Random budget-matched baseline** for any gating claim.
8. **Confidence-only routing baseline** for any selective escalation claim.
9. **Full arbitration upper bound** for cost-quality tradeoff.
10. **No test-set tuning.**

---

## 4. What must not be done

Do not:

- report numeric accuracy as final correctness;
- report evaluator-v1 supported accuracy in the paper;
- continue retrieval experiments while evaluator false negatives dominate;
- tune gates on test rows;
- claim cross-family disagreement is useful without rescue/harm evidence;
- claim hybrid retrieval is better without retrieval-only and paired live evidence;
- hide negative results;
- run large API experiments before evaluator and small gates pass;
- use raw confidence as the main selection rule;
- let gold programs or gold evidence enter prompts.

---

# PART I — SYSTEM ARCHITECTURE

## 5. End-to-end pipeline overview

The final system should have seven stages:

```text
E0 Data Re-normalization
  ↓
E1 Evaluator v2 / Provenance Scorer
  ↓
E2 Retrieval Adjudication
  ↓
E3 Structured Generation Contract
  ↓
E4 Counterfactual Gate Training
  ↓
E5 Main System Runs
  ↓
E6 Manual Audit, Statistics, Paper Artifacts
```

Run-order law:

```text
No large live API spend before E1 passes.
No gating/arbitration claim before E2 and E3 are stable.
No paper claim before E6 audit.
```

---

## 6. E0 — Data re-normalization

### Purpose

Fix the dataset foundation. Current normalized FinQA rows are missing the program/evidence annotations needed for retrieval-only and evaluator diagnostics.

### Files to change

```text
scripts/prepare_public_data.py
confab/schemas.py
confab/finance.py
```

### Required normalized fields

For every FinQA row, preserve:

```json
{
  "instance_id": "string",
  "dataset": "finqa",
  "split": "dev|test|pilot",
  "question": "string",
  "gold_answer": "string",
  "gold_answer_numeric": 0.0,
  "gold_answer_string": "string",
  "gold_program": "string",
  "gold_inds": {},
  "gold_evidence": [],
  "pre_text": [],
  "post_text": [],
  "table": [],
  "context": "string",
  "metadata": {
    "company": "string|null",
    "year": "string|null",
    "source_page": "string|null"
  }
}
```

### FinQA program parser

Build a parser for FinQA DSL operations:

```text
add
subtract
multiply
divide
exp
greater
table_sum
table_average
table_max
table_min
```

Extract only document-grounded numeric operands. Exclude:

```text
const_*
#k intermediate step references
```

### What E0 should be able to do

- Preserve `gold_program` on ≥99% of FinQA rows.
- Resolve `gold_inds` back to normalized context lines.
- Extract gold operand values for retrieval-only evaluation.
- Prevent gold fields from ever entering prompts.

### 9/10 target

`gold_program` and `gold_inds` are available and verified on at least 50 manually checked FinQA rows.

### 100/10 impossible target

Perfect lossless normalization of every financial table, row span, merged cell, and filing format.

### What should be solid

Stable line IDs. If evidence IDs shift between runs, audit and retrieval diagnostics become unreliable.

### What should not be done

Do not use gold program/evidence during live answer generation. It is offline-only.

---

## 7. E1 — Evaluator v2 and provenance scorer

### Purpose

This is the current critical path. Manual audit showed that the existing automatic evaluator falsely rejects many correct and supported answers.

### Files to change

```text
confab/evaluators.py
confab/provenance.py
confab/finance.py
confab/formula_engine.py   # new
tests/test_evaluator_regression.py
```

### E1.1 Formula engine

Replace brittle string formula checking with a safe evaluator:

```text
sanitize formula
→ parse with Python ast
→ whitelist allowed nodes
→ evaluate numeric result
→ compare to normalized_value with unit/scale handling
```

Allowed formula operations:

```text
+
-
*
/
()
unary negative
percentage tokens like 10%
```

Sanitization rules:

```text
$1,200 → 1200
(606) → -606 when accounting negative
10% → 0.10
unicode minus → -
```

Formula outputs:

```json
{
  "formula_parse_ok": true,
  "calculation_consistent": true,
  "formula_operand_bound": true,
  "formula_warning": null
}
```

Important scoring split:

- `calculation_inconsistent` should fail support.
- `formula_parse_error` should route to audit, not automatically fail, if operands and answer are otherwise supportable.

Reason: the audit found many formula/operand parser false negatives.

### E1.2 Period normalizer

Implement `canon_period()`.

Equivalent forms:

```text
FY2019
fiscal 2019
year ended December 31, 2019
2019
```

For change/growth operations, allow two-period spans:

```text
2018–2019
from 2018 to 2019
later year only if operands carry both years
```

Period checks remain conditional:

```text
Only enforce period if the question/gold metadata requires a period.
```

### E1.3 Unit and scale canonicalization

Use schema v2:

```text
unit = dimension only: usd, percent, bps, shares, ratio, count
scale = magnitude only: ones, thousand, million, billion
```

Deprecated legacy tokens must be normalized:

```text
usd_million → unit=usd, scale=million
million → unit=usd or null depending context, scale=million
usd_billion → unit=usd, scale=billion
```

Value comparison should use base units:

```text
value_base = normalized_value × scale_multiplier(scale)
```

Handle percent/ratio equivalence:

```text
0.12 == 12%
12 == 12 percent
120 bps == 1.2 percentage points
```

### E1.4 Operand evidence support

For each operand:

1. Check `source_quote` exact/normalized substring match if available.
2. Otherwise scan cited evidence text for numeric equivalent under scale transformations.

Support tiers:

```text
quote
scan
none
```

Every operand logs:

```json
{
  "operand_name": "string",
  "operand_value": 0.0,
  "evidence_id": "E3",
  "support_tier": "quote|scan|none",
  "supported": true
}
```

### E1.5 Evidence support rule

For computed answers:

```text
evidence_supported = citation_valid
                     AND operands_supported
                     AND calculation_consistent
                     AND no_unsupported_claim
```

The final computed answer does not need to appear directly in evidence.

For lookup answers:

```text
evidence_supported = citation_valid
                     AND source_value_supported
                     AND no_unsupported_claim
```

### E1.6 Evaluator validation protocol

Use the 36 audited rows as regression set.

Target:

```text
≥34/36 agreement with manual_supported_correct
```

Then create a fresh held-out audit set of 40 rows.

Target:

```text
auto-manual agreement ≥0.85
false-negative rate on numeric-correct stratum ≤0.15
```

### What E1 should be able to do

- Re-score all historical results with evaluator v2.
- Flip genuine false negatives without making evaluator too lenient.
- Preserve true retrieval misses and model errors as unsupported.
- Produce diagnostic reasons that map to actionable fixes.

### 9/10 target

Evaluator v2 matches audit on ≥34/36 regression rows and ≥85% held-out rows.

### 100/10 impossible target

Automatic evaluator perfectly matches expert human audit on every financial reasoning pattern.

### What should be solid

Evaluator versioning. Every summary must say which evaluator produced it.

### What should not be done

Do not set `evidence_supported = value_correct`. That destroys the paper.

---

## 8. E2 — Retrieval adjudication

### Purpose

Only after Evaluator v2 is fixed, decide whether retrieval is actually limiting numeric/support correctness.

The audit showed only 2/36 retrieval misses in numeric-correct-but-unsupported rows, but that stratum is conditioned on numeric correctness. Retrieval may still explain the numeric-wrong mass. E2 measures retrieval unconditionally.

### Files to change

```text
confab/retrievers.py
confab/evidence.py
scripts/evaluate_retrieval_only.py
scripts/compare_phase_c_retrieval.py
```

### Retrieval variants

Compare:

```text
retrieved_bm25_old
retrieved_bm25_table_v1
retrieved_bm25_table_hybrid_safe_v2
retrieved_hybrid_v3
```

### Offline retrieval metrics

Use FinQA dev/test without API calls.

Metrics:

```text
gold_inds_in_corpus_rate
gold_inds_retrieved@k
operand_recall@k
all_operands_present@k
unit_context_present@k
period_context_present@k
line_item_coverage
numeric_near_line_item_score
```

Primary retrieval metric:

```text
all_operands_present@8
```

A computed answer needs all operands, not just one.

### Hybrid v3 retrieval design

Hybrid v3 should include:

1. Old paragraph BM25.
2. Table-row BM25.
3. Multi-query retrieval.
4. Neighbor-aware table chunks.
5. Coverage-aware reranking.
6. Safe packing with old BM25 minimum retention.

Evidence packing rule:

```text
top 3 old BM25 chunks
top 2 table chunks if coverage > 0
up to 3 reranked extras
final top_k = 8
```

Table chunk format:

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

### E2 decision rule

Hybrid v3 can replace old BM25 only if:

```text
all_operands_present@8 improves over old BM25
paired bootstrap CI excludes zero
live FinQA-100 confirms non-inferior or better supported accuracy under evaluator v2
```

### What E2 should be able to do

- Separate chunking loss from ranking loss.
- Decide if old BM25 is already sufficient.
- Decide if hybrid v3 is worth live API spend.
- Produce retrieval ablation table for the paper.

### 9/10 target

A frozen retrieval regime chosen by offline retrieval evidence and confirmed by live FinQA-100.

### 100/10 impossible target

Retriever always provides every operand, unit note, period header, and supporting context.

### What should be solid

Do not evaluate retrieval through broken evaluator v1.

### What should not be done

Do not make hybrid default because it sounds better. It must win empirically.

---

## 9. E3 — Structured generation contract v2

### Purpose

Make model outputs auditable and easier for evaluator v2 to verify.

### Files to change

```text
scripts/run_confab_experiment.py
scripts/confab_lib.py
confab/schemas.py
```

### Required answer schema v2

```json
{
  "answer": "string",
  "normalized_value": 0.0,
  "unit": "usd|eur|percent|bps|shares|ratio|count|null",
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
      "evidence_id": "string",
      "source_quote": "string"
    }
  ],
  "evidence_ids": ["string"],
  "confidence": 0.0,
  "abstain": false,
  "risk_flags": ["string"]
}
```

### New field: `source_quote`

Each operand should include a short quote from the evidence chunk containing the value.

Example:

```json
{
  "name": "lease termination costs",
  "value": 0.1,
  "unit": "usd",
  "scale": "million",
  "evidence_id": "E2",
  "source_quote": "lease termination costs 0.1"
}
```

This makes citation checking much stronger.

### Prompt contract

Answerer must be told:

```text
Use only supplied evidence.
Return exactly one JSON object.
For lookup answers, cite one directly supported source value.
For computed answers, cite every operand.
Every operand must include evidence_id and source_quote.
normalized_value must be the final answer, not an operand.
If evidence lacks required operands, abstain=true.
```

### Guided JSON

Prefer:

```text
NIM guided JSON / response_format=json_object
```

Fallback:

```text
prompt-only JSON + one repair retry
```

Log:

```text
gen_mode = guided_json | json_object | prompt_only | repair
```

### What E3 should be able to do

- Keep schema validity ≥99%.
- Reduce wrong-evidence citations.
- Give evaluator v2 exact evidence snippets to verify.
- Preserve auditability under all systems.

### 9/10 target

Schema validity ≥99%, source_quote match ≥90% among supported rows, wrong-evidence citations <2%.

### 100/10 impossible target

Perfect structured financial output with zero repairs and zero citation errors.

### What should be solid

Prompt conventions and evaluator conventions must match exactly.

### What should not be done

Do not relax the schema because one model struggles. Fix decoding/prompting.

---

## 10. E4 — Counterfactual gate and arbitration policy

### Purpose

Replace hand-weighted gating with a supervised, defensible escalation policy.

### Files to change

```text
confab/gating.py
scripts/run_confab_experiment.py
scripts/run_threshold_sweep.py
scripts/evaluate_confab_outputs.py
```

### Counterfactual labeling

Run full arbitration once on dev.

For each row:

```text
RESCUE  = arbitration flips unsupported/wrong → supported-correct
HARM    = arbitration flips supported-correct → wrong/unsupported
NEUTRAL = no useful change
```

Artifact:

```text
gate_counterfactuals.csv
```

### Gate model

Input features:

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

Primary model:

```text
L2 logistic regression predicting RESCUE and HARM
```

Escalate if:

```text
P(RESCUE) - 1.5 * P(HARM) > threshold
```

Also report:

```text
oracle gate = escalate exactly rescue rows
random budget-matched gate
confidence-only routing gate
```

### Hard escalation rules

Always escalate when:

```text
large numeric mismatch
unit/scale mismatch
period mismatch on period-required question
one answer abstains and the other does not
invalid evidence IDs
high-confidence unsupported answer
both answers agree but both are unsupported
```

### Target escalation rate

```text
20%–45%
```

Not 95%.

### What E4 should be able to do

- Learn a gate from counterfactual dev labels.
- Produce oracle-capture curve.
- Beat random budget-matched and confidence-only routing.
- Freeze gate before test.

### 9/10 target

Oracle capture ≥0.5 at 20–45% escalation, and dev curve above random/confidence baselines.

### 100/10 impossible target

Perfect oracle gate: all rescues, no harms, no wasted escalation.

### What should be solid

Gate config must be frozen before test.

### What should not be done

Do not tune thresholds after seeing test metrics.

---

## 11. E5 — Main systems and experiments

### Required systems

```text
single_rag
self_check
self_consistency_k3
confidence_only_routing
random_budget_matched
full_arbitration
confab_llama
confab_qwen
cross_family_confab
```

### Datasets

Primary:

```text
FinQA test n ≥ 500
FinanceBench public n ≈ 100–150 under clearly labeled evidence regime
```

Optional later:

```text
ConvFinQA 300–500 with conversation-cluster bootstrap
```

### Model families

```text
Llama: meta/llama-3.3-70b-instruct
Qwen: qwen/qwen3-next-80b-a3b-instruct
```

### Decoding

```text
temperature = 0.0 for deterministic answerers/arbitrators
top_p = 1.0
max_tokens answerer/self-check = 1024
max_tokens arbitrator = 1536
```

For self-consistency:

```text
k = 3
temperature = 0.7
majority over canonicalized value_base
```

### Cross-family bias controls

If making cross-family claims:

- randomize answer A/B order;
- hide family identity from arbitrator;
- run both Llama and Qwen arbitrators on escalated subset;
- report arbitrator preference table.

### What E5 should be able to do

- Run all systems on identical splits/evidence/prompts.
- Produce comparable cost-quality statistics.
- Enable paired significance testing.
- Enable rescue/harm accounting.

### 9/10 target

CONFAB within 5 points of full arbitration supported accuracy with ≥25% token savings, and above random/confidence baselines.

### 100/10 impossible target

CONFAB dominates all baselines on accuracy, support, cost, latency, and calibration.

### What should be solid

Run manifest per row:

```text
data_hash
config_hash
evaluator_version
gate_version
retriever_version
model_snapshot
prompt_hash
run_timestamp
```

### What should not be done

Do not change prompts, evaluator, retriever, or gate mid-run. Any change requires rerunning affected systems.

---

## 12. E6 — Manual audit, statistics, and paper artifacts

### Manual audit

Audit 200 test rows, stratified across:

```text
supported_correct screen positives
numeric-correct but unsupported
arbitration rescues
arbitration harms
retrieval misses
schema warnings
high-confidence wrong answers
random clean rows
```

Blind system/family identity during annotation.

Manual labels:

```text
manual_value_correct
manual_unit_correct
manual_period_correct
manual_entity_correct
manual_operation_correct
manual_evidence_supported
manual_unsupported_claim
manual_supported_correct
manual_error_category
manual_notes
```

### Statistics

Report:

```text
numeric_accuracy
evidence_supported_rate
supported_accuracy
P(supported | numeric_correct)
abstain_rate
schema_valid_rate
json_failure_rate
escalation_rate
token cost
latency
cost per supported correct
ICER vs single_rag
rescue/harm/net rescue
oracle_capture
manual-auto agreement
```

Use:

```text
paired McNemar
Holm correction
bootstrap confidence intervals
Wilson intervals
cluster bootstrap for ConvFinQA if used
```

### Paper artifacts

Generate:

```text
summary.csv
summary.json
rescored_results.jsonl
paired_comparisons.csv
cost_per_corrected.csv
oracle_capture.csv
gate_counterfactuals.csv
manual_auto_agreement.csv
manual_audit_labeled.csv
paper_tables.md
fig_pareto.svg
fig_oracle_capture.svg
fig_error_flow.svg
```

### What E6 should be able to do

- Prove whether CONFAB is useful.
- Identify failure modes if it is not useful.
- Support both positive and negative paper framings.

### 9/10 target

Manual audit confirms automatic evaluator is reliable enough for screening and paper claims are paired/statistically defensible.

### 100/10 impossible target

Every row is expert-audited and all metrics are perfectly certain.

### What should be solid

Manual audit is final truth, not the automatic evaluator.

### What should not be done

Do not hide harms or failed ablations.

---

# PART II — PAPER CLAIMS AND GO/NO-GO

## 13. Claim hierarchy

### Strong positive claim

```text
CONFAB matches full arbitration supported correctness within a 5-point non-inferiority margin while saving ≥25% tokens, and it beats random budget-matched and confidence-only routing.
```

### Good positive claim

```text
CONFAB improves supported correctness over single RAG/self-check at acceptable extra cost and reduces unsupported claims.
```

### Cost-only claim

```text
CONFAB achieves similar supported correctness to full arbitration with lower token cost.
```

### Negative deployment claim

```text
Arbitration cannot rescue weak evidence/provenance pipelines; numeric accuracy alone overstates financial QA reliability.
```

---

## 14. GO/NO-GO rules

### E0 GO

```text
gold_program present ≥99%
gold_inds resolvable
operand parser spot-check passes
no gold leakage into prompts
```

### E1 GO

```text
≥34/36 agreement on regression audit
≥0.85 held-out auto-manual agreement
FN rate on numeric-correct stratum ≤0.15
```

### E2 GO

```text
retrieval regime chosen by offline all_operands_present@8 and confirmed by live FinQA-100
```

### E3 GO

```text
schema validity ≥99%
source_quote match ≥90%
wrong-evidence citations <2%
```

### E4 GO

```text
oracle_capture ≥0.5 on dev
gate beats random and confidence-only routing
escalation 20–45%
```

### Paper P GO

```text
CONFAB within 5 points of full arbitration supported accuracy
≥25% token savings
beats random budget-matched and confidence-only routing
audit confirms rescues real and harms controlled
```

### Paper N demotion

If CONFAB fails but diagnostics are strong:

```text
Submit a diagnostic paper on numeric-vs-supported correctness, evaluator false negatives, retrieval/gating failure modes, and deployment lessons.
```

### Paper NO-GO

No paper if:

```text
evaluator v2 fails audit
manual audit contradicts headline metrics
random budget-matched matches CONFAB
arbitration adds cost without real rescues
```

---

# PART III — IMPLEMENTATION ROADMAP

## 15. Week-by-week execution

### Week 1 — E0 + E1

1. Re-normalize FinQA with gold program and gold inds.
2. Build formula engine.
3. Fix period normalizer.
4. Fix unit/scale canonicalization.
5. Add source quote support path.
6. Re-score 36 audit rows.
7. Build held-out 40-row audit.
8. Exit only if E1 GO passes.

### Week 2 — E2 + E3

1. Run retrieval-only evaluation on FinQA dev n≥300.
2. Decide old BM25 vs hybrid v3.
3. Implement generation contract v2 with source_quote.
4. Verify guided JSON / response_format support.
5. Run 5-row and 30-row smokes.
6. Exit only if E2/E3 pass.

### Week 3 — E4 + dev runs

1. Run full arbitration on dev.
2. Build gate_counterfactuals.csv.
3. Train logistic gate.
4. Build oracle/random/confidence curves.
5. Freeze gate config.
6. Exit only if E4 GO passes.

### Week 4 — E5 main run + E6 audit

1. Run FinQA-test n≥500.
2. Run FinanceBench public set.
3. Run all required systems.
4. Generate automatic summaries.
5. Build audit queue.
6. Audit 200 rows.
7. Generate paper tables/figures.
8. Decide Paper P vs Paper N.

---

## 16. Implementation file map

### Data

```text
scripts/prepare_public_data.py
confab/schemas.py
```

### Finance normalization/evaluation

```text
confab/finance.py
confab/formula_engine.py
confab/provenance.py
confab/evaluators.py
```

### Retrieval

```text
confab/retrievers.py
confab/evidence.py
scripts/evaluate_retrieval_only.py
scripts/compare_phase_c_retrieval.py
```

### Generation

```text
scripts/confab_lib.py
scripts/run_confab_experiment.py
```

### Gating

```text
confab/gating.py
scripts/run_threshold_sweep.py
scripts/build_gate_counterfactuals.py
```

### Evaluation and artifacts

```text
scripts/evaluate_confab_outputs.py
scripts/build_manual_audit_queue.py
scripts/make_paper_artifacts.py
scripts/make_go_no_go_report.py
confab/significance.py
confab/audit.py
```

### Infrastructure

```text
confab/keypool.py
confab/cache.py
confab/provenance.py
```

---

## 17. Infrastructure plan

### Key pool

Use a safe key pool only if allowed by provider/account policy.

Features:

```text
round-robin keys
per-key cooldown
429/5xx backoff
request/token budget tracking
local key_id logging only
```

### Response cache

Cache by:

```text
sha256(model_snapshot + decoding_params + messages)
```

Evaluator changes should not invalidate generation cache.

### Run manifest

Every output row logs:

```text
run_id
data_hash
config_hash
prompt_hash
model_snapshot
evaluator_version
retriever_version
gate_version
created_unix
```

---

## 18. Final researcher-engineer rules

1. Fix measurement before optimizing systems.
2. Run no large API experiment before small diagnostic gates pass.
3. Keep gold data offline only.
4. Separate numeric correctness from supported correctness.
5. Treat automatic evaluator as screen, manual audit as truth.
6. Compare every routing method against random budget-matched and confidence-only routing.
7. Freeze gate before test.
8. Log everything needed to reproduce a row.
9. Report harms, not just wins.
10. If the positive result fails, write the negative deployment lesson honestly.

---

## 19. Immediate next action

The next action is **not retrieval and not gating**.

The next action is:

```text
E1 Evaluator v2:
formula engine + period normalizer + unit/scale canonicalizer + operand quote support + regression against the 36 audited rows.
```

Only after E1 passes should the system move to retrieval adjudication and then arbitration.
