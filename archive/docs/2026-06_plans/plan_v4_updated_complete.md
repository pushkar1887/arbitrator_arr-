# CONFAB Updated Complete Plan v4 — Current Upgraded Experimental Roadmap

**Project:** CONFAB for EMNLP Industry Track  
**Current status:** Phase A and Phase B repaired; Phase C v2 implemented but not yet a clear retrieval win; Phase D not started.  
**Working title:** **CONFAB: Evidence-Aware Cost-Gated Arbitration for Financial Document Question Answering**  
**Short title:** **CONFAB: Cost-Gated Arbitration for Financial RAG**

---

## 0. Current Executive Verdict

CONFAB should now be framed as an **evidence-aware, audit-backed, cost-gated arbitration system for financial RAG**, not as a generic multi-agent debate system.

The original plan had the correct high-level thesis: selective arbitration may provide a better cost-quality tradeoff than single-pass RAG or full arbitration. However, after the live FinQA runs and manual audit, the plan must be upgraded in four ways:

1. **Correctness must mean supported correctness**, not raw numeric match.
2. **FinQA answers must be structured**, including normalized value, unit, operation, formula, operands, and evidence IDs.
3. **Computed answers must be judged by operand support**, not by whether the final computed number appears verbatim in evidence.
4. **Retrieval and gating must be developed only after the evaluator and answer schema are stable.**

The live work so far has shown:

- Phase A evaluator/schema repair was necessary.
- Phase B structured prompting and schema compliance became healthy.
- Phase C table-only retrieval was harmful; Phase C v2 hybrid-safe retrieval is safer but not yet clearly better than old BM25.
- Phase D gating must wait until retrieval and supported correctness are stable.

---

## 1. Revised Thesis

### 1.1 Main thesis

> CONFAB improves deployment-facing financial document QA by generating auditable evidence-grounded answers, measuring finance-specific conflict and uncertainty, and escalating only high-risk cases to arbitration or human review. The paper evaluates whether same-family and cross-family disagreement are reliable escalation signals under token, latency, evidence, and manual-audit constraints.

### 1.2 What the paper is not claiming

Do **not** claim:

- first multi-agent financial QA system,
- SOTA on FinQA or FinanceBench,
- full end-to-end RAG success before retrieval is stable,
- cross-family disagreement is useful without rescue/harm proof,
- automatic evaluation is final truth without manual audit.

### 1.3 Contribution boundary

CONFAB contributes:

1. A **cost-gated arbitration policy** for financial RAG.
2. A **canonical finance answer schema** for auditable financial QA.
3. A **supported-correctness evaluation protocol** for computed financial answers.
4. Same-family vs cross-family arbitration analysis under cost and latency.
5. Manual-audit-backed rescue/harm/noise taxonomy.

---

## 2. Core System Invariants

Every result row must answer:

```text
Which dataset and split was used?
Which evidence regime was used?
Was gold evidence used?
Which retriever was used?
Which evidence IDs were selected?
Which model family generated the answer?
Was the answer schema valid?
Was the answer numeric value correct?
Was unit/scale correct?
Was period/entity/operation correct when applicable?
Were cited operands supported by evidence?
Was the formula calculation consistent?
Was the final answer supported correct?
Was arbitration triggered?
If arbitration was skipped, why?
If arbitration was triggered, did it rescue, harm, or do nothing?
What were token cost, latency, and cost per supported correct?
Was the example manually audited?
```

A row that cannot answer these questions is not paper-grade.

---

## 3. Dataset Plan

### 3.1 FinanceBench

Use for long-document enterprise-style QA.

Current rule:

- Public FinanceBench sample may not contain full public context.
- If only gold evidence snippets are available, use `oracle_gold`.
- Do **not** claim end-to-end retrieved RAG on FinanceBench unless full public context is available.

Primary use:

```text
FinanceBench = audited long-document reader/arbitration benchmark under oracle_gold or preselected_public evidence.
```

### 3.2 FinQA

Use for financial numerical reasoning and computed-answer support.

Current status:

- Public context is available after normalization.
- `retrieved_bm25` is valid.
- `retrieved_bm25_table` now internally means hybrid-safe paragraph + table retrieval.
- FinQA is the current main engineering benchmark for Phase A/B/C.

Primary use:

```text
FinQA = retrieval + numerical reasoning stress test.
```

### 3.3 ConvFinQA

Use only after FinanceBench + FinQA are stable.

Do not run ConvFinQA until:

```text
FinQA 100 supported metrics are nonzero and stable.
Manual audit does not show evaluator failure.
Gate behavior is sane on FinQA.
```

---

## 4. Evidence Regimes

Every run must explicitly declare `evidence_regime`.

### 4.1 Required regimes

```text
oracle_gold
preselected_public
retrieved_bm25
retrieved_bm25_table
no_evidence
```

### 4.2 Current semantics

| Regime | Current meaning | Valid claim |
|---|---|---|
| `oracle_gold` | Dataset gold evidence. | Reader/arbitrator performance with oracle evidence. |
| `preselected_public` | Public non-gold context/evidence packaged with instance. | Performance under public packaged evidence. |
| `retrieved_bm25` | Old paragraph/local lexical retrieval from public context. | Local lexical RAG baseline. |
| `retrieved_bm25_table` | Current Phase C v2 hybrid-safe retrieval: old BM25 + table chunks + fallback. | Hybrid lexical/table retrieval ablation. |
| `no_evidence` | No supplied evidence. | Hallucination / stress baseline. |

### 4.3 Non-negotiable leakage rules

- `gold_evidence` must never be copied into generic `evidence`.
- Retrieved regimes must set `gold_evidence_used=false`.
- Result rows must include selected evidence IDs and retrieval diagnostics.
- Evaluation scripts must preserve evidence ID-to-text mapping.

---

## 5. Canonical Finance Answer Schema

The old schema was too weak. Every answerer, self-checker, and arbitrator must output structured JSON.

### 5.1 Required answer schema

```json
{
  "answer": "string",
  "normalized_value": 0.0,
  "unit": "usd|percent|bps|shares|ratio|million|billion|thousand|usd_million|usd_billion|null",
  "scale": "ones|thousand|million|billion|null",
  "currency": "USD|null",
  "period": "string|null",
  "fiscal_period": "string|null",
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
  "numeric_derivation": "short formula only, no hidden reasoning",
  "confidence": 0.0,
  "abstain": false,
  "risk_flags": ["string"]
}
```

### 5.2 Schema validation

Hard checks:

```text
confidence in [0, 1]
evidence_ids must refer to supplied evidence
computed answers must include formula and operands
every formula operand must have value and evidence_id
lookup answers may cite one source operand and set formula=null
normalized_value must be final answer, not an intermediate operand
```

### 5.3 Repair retry

If schema is invalid:

1. Retry once with a schema-repair prompt.
2. Do not let malformed output score correct.
3. Record `parse_warning`, `schema_valid=false`, and `manual_required=true` if repair fails.

---

## 6. Prompting Rules

### 6.1 Answerer prompt requirements

The answerer must be told:

```text
Use ONLY supplied evidence.
Do not use outside knowledge.
Do not invent missing values.
If evidence does not contain required operands, abstain=true.
For lookup answers, cite the direct source value as one operand and set formula=null.
For computed answers, cite the evidence for every operand.
The final computed value does not need to appear verbatim in evidence if it is derived from cited operands.
normalized_value must be the final answer to the question, not an operand.
Return exactly one JSON object.
```

### 6.2 Self-check prompt requirements

The self-checker must verify:

```text
value
unit/scale
period
entity/line item
operation/formula
operand support
evidence ID validity
unsupported claims
```

It must output the same final answer schema or a structured revised answer.

### 6.3 Arbitrator prompt requirements

The arbitrator must choose:

```text
answer_a
answer_b
synthesized
abstain
```

It must reject an answer if the answer has:

```text
wrong value
wrong unit/scale
wrong period/entity when applicable
wrong operation
unsupported operands
invalid evidence IDs
unsupported explanatory claim
```

---

## 7. Supported-Correctness Evaluation

### 7.1 Main metric

The main automatic screen is:

\[
SC_i = \mathbf{1}[V_i \land U_i \land T_i \land O_i \land P_i]
\]

where:

- \(V_i\): value correctness,
- \(U_i\): unit/scale correctness,
- \(T_i\): period/entity correctness when applicable,
- \(O_i\): operation/formula correctness,
- \(P_i\): evidence/provenance support.

### 7.2 FinQA evidence support

For computed FinQA answers, do **not** require final value string to appear in evidence.

Correct rule:

\[
P_i =
\mathbf{1}[
CitationValid_i
\land OperandsSupported_i
\land FormulaSupported_i
\land CalculationConsistent_i
\land NoUnsupportedClaim_i
]
\]

A computed answer such as:

```text
120 - 80 = 40
```

is supported if:

```text
120 appears in cited evidence
80 appears in cited evidence
formula is valid
40 is calculation-consistent
```

The final `40` need not appear in the evidence.

### 7.3 Conditional period/entity checks

Do not hard-fail missing period/entity unless the question requires them.

Correct:

```text
if question asks FY2024, answer cannot use FY2023.
if question asks Apple, answer cannot use Microsoft.
if question does not require explicit entity/period, missing entity/period is not fatal.
```

### 7.4 Unit/scale support

Gold answers inherit units from the question.

Example:

```text
Question: What is the amount in millions?
Gold: 11.2
Prediction: 11.2 million
```

This is unit-correct.

Scale-aware operand matching must support:

```text
5.583333 million == 5,583,333 dollars
0.3 million == 300,000 dollars
(3.8) == -3.8
10% == 10 percent
120 bps == 1.2 percentage points
```

### 7.5 Automatic screen vs manual truth

Rename internally:

```text
automatic_supported_correct_screen
automatic_evidence_supported_screen
automatic_screen_pass
```

Final paper truth must be:

```text
manual_supported_correct
```

or explicitly labeled automatic screening.

---

## 8. Manual Audit Protocol

Manual audit exists to separate:

```text
model failure
retrieval failure
evaluator false negative
arbitration harm/rescue
```

### 8.1 Audit labels

For each sampled row, label:

```text
value_correct
unit_correct
period_correct
entity_correct
operation_correct
evidence_supported
unsupported_claim
final_supported_correct
error_category
audit_notes
```

### 8.2 Error categories

Use these fixed categories:

```text
EVAL_FALSE_NEGATIVE
RETRIEVAL_MISS
MODEL_NUMERIC_ERROR
MODEL_UNIT_SCALE_ERROR
MODEL_PERIOD_ENTITY_ERROR
MODEL_OPERATION_ERROR
EVIDENCE_ID_INVALID
UNSUPPORTED_FINAL_CLAIM
ARBITRATION_RESCUE
ARBITRATION_HARM
BOTH_MODELS_WRONG
SCHEMA_FORMAT_ERROR
UNCLEAR_NEEDS_REVIEW
```

### 8.3 Current manual-audit lesson

The first diagnostic audit found a high evaluator false-negative rate. This justified Phase A evaluator repair.

Current rule:

```text
If automatic evaluator false-negative rate > 20% on diagnostic audit, GO/NO-GO must be NO-GO.
```

---

## 9. Phase A — Completed / Current Status

### 9.1 What Phase A fixed

Phase A repaired:

```text
canonical finance answer schema
schema validation and repair retry
unit inference from question
operation classifier
operand-based evidence support
scale-aware numeric matching
conditional period/entity support
safe formula calculation checks
evidence ID-to-text preservation
automatic rescore of stored results
manual-audit diagnostics
```

### 9.2 Key lesson

Rescoring old outputs was not enough because old outputs were generated before strict operand/formula prompting. This proved the need for Phase B regeneration.

### 9.3 Phase A status

```text
Status: PASS
Evaluator active: finqa_operand_support_v2
Caveat: automatic screen remains only a screen, not final paper truth.
```

---

## 10. Phase B — Completed / Current Status

### 10.1 Goal

Show that live model outputs can satisfy the structured finance schema and produce auditable operands/formulas/evidence IDs.

### 10.2 Phase B gate metrics

Required:

```text
schema_valid_rate >= 0.85
json_failure_rate <= 0.05
operand_presence_rate >= 0.60 on computed questions
formula_presence_rate >= 0.60 on computed questions
valid_citation_rate high
evidence_supported_rate > 0.10
supported_accuracy > 0.05
```

### 10.3 Current result

Phase B is treated as passed based on live structured-output smoke and the user's completed Phase B run.

Known Phase B tiny-smoke result after evaluator repair:

```text
single_rag llama: schema_valid=1.0, evidence_supported=0.6, supported_accuracy=0.4
single_rag qwen:  schema_valid=1.0, evidence_supported=0.6, supported_accuracy=0.4
```

For the full Phase B run, insert exact `summary.csv` values into the experiment log before paper writing.

### 10.4 Phase B status

```text
Status: PASS
Next allowed step: Phase C retrieval repair
Not yet allowed: Phase D gate tuning
```

---

## 11. Phase C — Current Status and Updated Plan

### 11.1 Goal

Improve retrieved evidence quality for FinQA without sacrificing schema compliance or numeric accuracy.

Phase C success is not:

```text
table retrieval sounds better
```

Phase C success is:

```text
retrieval improves evidence-supported rate and supported accuracy over old BM25
```

### 11.2 Current Phase C v1 result

Table-only BM25 was worse than old BM25. It reduced supported accuracy and numeric accuracy. Therefore, table-only retrieval is rejected.

### 11.3 Current Phase C v2 implementation

`retrieved_bm25_table` is now hybrid-safe internally.

It combines:

```text
old paragraph BM25 chunks
table-row BM25 chunks
reciprocal-rank / usefulness reranking
fallback to old BM25 when table-specific coverage is worse
diagnostics: line_item_coverage, unit_coverage, year_coverage, numeric_density, operand_coverage_estimate
retrieval_diagnostics alias in result records
evidence ID-to-text mapping preserved
```

### 11.4 Current Phase C v2 result

FinQA-30 single-RAG comparison:

```text
OLD retrieved_bm25:
llama supported_accuracy = 0.0667
qwen  supported_accuracy = 0.1000

NEW hybrid-safe retrieved_bm25_table:
llama supported_accuracy = 0.0667
qwen  supported_accuracy = 0.1000
```

Interpretation:

```text
Phase C v2 is safe but not clearly better.
It improves some diagnostics/numeric movement, but supported accuracy is unchanged.
Do not claim retrieval improvement yet.
```

### 11.5 Phase C v3 required next

Before more live API runs, implement:

1. **Paired old-vs-hybrid comparison script**
   - Compare by `instance_id` and `family`.
   - Output rescues, harms, unchanged failures, unchanged successes.

2. **Retrieval-only evaluation mode**
   - No API calls.
   - Compare old BM25 vs hybrid over 100 FinQA rows.
   - Measure coverage before spending tokens.

3. **Hybrid v3 packing**
   - Always keep top 3 old BM25 chunks.
   - Always keep top 2 table chunks if table coverage is nonzero.
   - Use final top-k 8 for hybrid.
   - Order by operand coverage, unit/header context, paragraph context.

4. **Multi-query retrieval**
   - Raw question.
   - Line-item query.
   - Operation-synonym query.
   - Unit/year query.

5. **Better table chunks**
   - Target row.
   - Previous row.
   - Next row.
   - Table title.
   - Section heading.
   - Unit note.
   - Column/year headers.
   - Cell values.

6. **Better coverage scoring**
   - line-item overlap
   - numeric-near-line-item score
   - unit match
   - period match
   - table-header match
   - boilerplate penalty

### 11.6 Phase C v3 acceptance gate

Only proceed to Phase D if hybrid v3 satisfies:

```text
hybrid supported_accuracy >= old BM25 supported_accuracy for both families
hybrid evidence_supported_rate >= old BM25 evidence_supported_rate for both families
numeric_accuracy does not collapse
schema_valid_rate remains >= old baseline
manual audit of changed rows does not show evaluator cheating
```

---

## 12. Phase D — Gating and Arbitration Plan

Do not start Phase D until Phase C v3 is stable.

### 12.1 Why Phase D is blocked

Current gate/arbitration results are invalid if:

```text
base answer schema is unstable
retrieval quality is unstable
supported correctness remains too low
```

Phase D begins only after:

```text
FinQA single_rag and self_check results are stable
retrieval variant is selected
manual audit confirms evaluator reliability
```

### 12.2 Gate features

Use finance-aware features:

```text
normalized_value_mismatch
unit_scale_mismatch
period_mismatch
entity_mismatch
operation_mismatch
evidence_overlap
operand_overlap
evidence_weakness
confidence_gap
abstention_disagreement
parse/schema failure
```

Conflict score:

\[
C_i =
\alpha V_i^{mis}
+
\beta U_i^{mis}
+
\gamma T_i^{mis}
+
\delta O_i^{mis}
+
\eta E_i^{weak}
+
\lambda A_i
+
\mu(1-\max(c_A,c_B))
+
\kappa P_i
\]

Escalate if:

\[
C_i \ge \tau
\]

### 12.3 Hard escalation rules

Always escalate when:

```text
parse/schema failure
large numeric mismatch
unit/scale mismatch
explicit period mismatch
invalid evidence IDs
one answer abstains and the other answers
one answer has supported evidence and the other does not
```

### 12.4 Target escalation rate

For cost-control:

```text
CONFAB escalation_rate should target 25%-50%
```

Avoid:

```text
cross_family_confab escalation_rate ≈ 95%
```

because that is effectively full arbitration.

### 12.5 Required baselines for Phase D

Run:

```text
single_rag
structured_self_check
full_arbitration
confab_same_family_llama
confab_same_family_qwen
confab_cross_family
random_budget_matched
confidence_only_selection
```

CONFAB must beat random budget-matched arbitration at the same escalation rate.

---

## 13. Current Systems to Run

### 13.1 Current allowed systems

Until Phase C v3 is complete:

```text
single_rag
structured_self_check
```

Do not run full CONFAB yet.

### 13.2 Systems after Phase C passes

After retrieval is selected:

```text
single_rag
structured_self_check
full_arbitration
confab_same_family_llama
confab_same_family_qwen
confab_cross_family
random_budget_matched
confidence_only_selection
```

---

## 14. Current Experiment Order

### Step 1 — Phase C diagnostics, no API

```text
Run paired old-vs-hybrid comparison.
Run retrieval-only old vs hybrid_v3 on FinQA 100.
Manually inspect hybrid rescues/harms.
```

### Step 2 — Phase C v3 live check

Only if retrieval-only improves:

```text
FinQA 30
systems = single_rag
families = llama,qwen
evidence_regime = retrieved_bm25_table
top_k = 8
```

### Step 3 — structured self-check check

If single-RAG retrieval is stable:

```text
FinQA 30
systems = single_rag,self_check
families = llama,qwen
selected retrieval regime
```

### Step 4 — Phase D gate development

```text
FinQA dev 50
systems = confab_same_family + cross_family + random_budget_matched
tune thresholds on dev only
```

### Step 5 — FinQA pilot

```text
FinQA 100
systems = all required systems
retrieval = selected regime
manual audit queue
go/no-go
```

### Step 6 — FinanceBench pilot

```text
FinanceBench 50
evidence_regime = oracle_gold or preselected_public depending public context
systems = all required systems
manual audit
```

### Step 7 — Main experiment

Only after GO:

```text
FinanceBench full public subset
FinQA main sample
ConvFinQA optional
```

---

## 15. Evaluation Tables

### 15.1 Main table

Columns:

```text
dataset
evidence_regime
system
family
n
manual_supported_accuracy
automatic_supported_correct_screen
numeric_accuracy
evidence_supported_rate
unsupported_claim_rate
schema_valid_rate
escalation_rate
avg_total_tokens
avg_latency_s
cost_per_supported_correct
```

### 15.2 Retrieval table

Columns:

```text
dataset
retriever
top_k
line_item_coverage
unit_coverage
period_coverage
numeric_density
answer_value_seen
operand_coverage_estimate
evidence_supported_rate
supported_accuracy
```

### 15.3 Gate table

Columns:

```text
system
family
threshold_profile
escalation_rate
supported_accuracy
token_savings_vs_full_arbitration
harm_rate
rescue_rate
noise_rate
random_budget_matched_delta
```

### 15.4 Manual audit table

Columns:

```text
error_category
count
rate
examples
dominant_systems
dominant_dataset
```

---

## 16. Required Figures

1. Cost-quality Pareto curve using cost per supported correct.
2. Escalation rate vs supported accuracy.
3. Token cost by system.
4. Rescue / harm / noise flow diagram.
5. Evidence-regime degradation: oracle → retrieved.
6. Retrieval coverage vs supported accuracy.
7. Same-family vs cross-family complementarity.
8. Gate feature ablation plot.

---

## 17. GO / NO-GO Rules

### 17.1 GO requires

```text
schema_valid_rate >= 0.95 for main systems
json_failure_rate <= 0.05
manual audit completed
manual-auto agreement acceptable
CONFAB beats random budget-matched arbitration or clearly reduces cost at similar supported quality
CONFAB token savings vs full arbitration meaningful
harm rate controlled
unsupported-claim rate not worse than baselines
```

### 17.2 NO-GO if

```text
manual audit shows evaluator false negatives > 20%
retrieval is dominant bottleneck and CONFAB cannot compensate
single_rag matches CONFAB after tuning
CONFAB fails to beat random budget-matched arbitration
arbitration increases unsupported claims
cross-family disagreement mostly causes harm/noise
```

### 17.3 Acceptable negative result

The paper can still work if:

```text
CONFAB does not improve raw accuracy but reduces cost at similar supported accuracy.
Cross-family disagreement is noisy but same-family CONFAB is stable.
Retrieved evidence sharply degrades performance relative to oracle evidence.
```

This becomes an Industry Track deployment lesson.

---

## 18. Current Implementation Status

### Completed

```text
Mock end-to-end pipeline
Official public dataset runner
NVIDIA key integration
Evidence-regime separation
Gold-evidence leakage guards
Canonical finance schema
Prompt schema + repair loop
FinQA operand-based evaluator
Scale-aware numeric matching
Evidence ID-to-text mapping fix
Manual diagnostic audit
Phase B structured-output smoke
Phase C v2 hybrid-safe retrieval implementation
Phase C tests and smoke verification
```

### Current blocked / next

```text
Phase C v3 paired diagnostics
Retrieval-only evaluation
Hybrid v3 packing
Manual audit of Phase C rescues/harms
Phase D gating
Full CONFAB pilot
```

---

## 19. Immediate Codex Task List

Give Codex this exact order:

```text
1. Add phase_c_compare_retrievers.py:
   compare old vs hybrid rescored_results.jsonl by instance_id and family.

2. Add retrieval-only evaluation mode:
   old_bm25 vs retrieved_bm25_table over FinQA 100 with no API calls.

3. Implement hybrid v3 packing:
   keep top 3 old BM25 chunks;
   keep top 2 table chunks if nonzero coverage;
   top_k default 8 for hybrid;
   order by operand coverage and unit/header context.

4. Implement multi-query retrieval:
   raw question;
   line-item query;
   operation query;
   unit/year query.

5. Improve table chunk construction:
   target row + previous row + next row;
   section title;
   table title;
   unit note;
   columns;
   values.

6. Improve coverage score:
   line_item_overlap;
   numeric_near_line_item;
   unit_match;
   period_match;
   table_header_match;
   boilerplate_penalty.

7. Add tests:
   hybrid v3 never drops old top BM25 chunks;
   table chunks preserve neighbor/header/unit context;
   retrieval diagnostics are logged;
   retrieval-only eval outputs coverage CSV.

8. Run retrieval-only FinQA 100.

9. Only if retrieval-only improves, run live FinQA 30 single_rag llama/qwen.

10. Do not run Phase D until Phase C passes.
```

---

## 20. Paper Framing Update

### Updated abstract draft

> Financial question answering systems must balance answer quality, evidence provenance, latency, and inference cost. Full arbitration can improve reliability, but applying expensive deliberation to every query is often impractical in enterprise deployments. We present CONFAB, an evidence-aware, cost-gated arbitration framework for financial document QA. CONFAB generates structured evidence-grounded answers, verifies value, unit, operation, and provenance support, and escalates only high-risk cases to arbitration or human review. We evaluate CONFAB across NVIDIA NIM-hosted Llama and Qwen model families on public financial QA benchmarks under explicit evidence regimes. Our experiments report supported correctness, unsupported-claim rate, rescue/harm behavior, escalation rate, latency, and token cost. The results characterize when same-family and cross-family disagreement are useful deployment signals and when retrieval or arbitration becomes the limiting factor.

### Updated contributions

1. **Evidence-aware cost-gated arbitration** for financial document QA.
2. **Canonical finance answer schema** with operand-level evidence grounding.
3. **Supported-correctness evaluation** for computed financial answers.
4. **Same-family vs cross-family disagreement analysis** under cost and audit constraints.
5. **Deployment diagnostics** for retrieval bottlenecks, arbitration rescue/harm, and manual audit.

---

## 21. Final Current Recommendation

Do not run full CONFAB yet.

The correct next step is:

```text
Phase C v3 diagnostics and retrieval-only evaluation.
```

After Phase C v3 passes:

```text
Run FinQA 30 single_rag+self_check.
Then begin Phase D gate tuning on dev.
Then run FinQA 100 full pilot.
```

This keeps the paper scientifically defensible and avoids wasting model calls on unstable retrieval/gating.
