# Frozen CONFAB Experiment Plan for EMNLP 2026 Industry Track — Implementation-Grade v2

## 0. Reviewer-Critical Revision

This version replaces the earlier prototype-level plan with an implementation-grade plan for a paper-safe CONFAB system. The old plan had the correct high-level direction, but it still allowed three scientifically unsafe behaviors:

1. **Evidence leakage**: gold evidence could be silently passed as normal retrieval evidence.
2. **Weak automatic correctness**: substring and loose numeric matching could over-credit financial answers.
3. **Invalid cross-family usefulness**: disagreement was treated as useful even when the final answer was not correct or supported.

The revised plan makes the following constraints mandatory:

- Every run must specify an explicit `evidence_regime`.
- Gold evidence and retrieved evidence must never share the same field.
- The main metric is **supported correctness per unit cost**, not raw exact-match accuracy.
- Cross-family disagreement is useful only if it causes a **rescue**, a valid **human-review trigger**, or a measurable reduction in unsupported claims.
- GO/NO-GO must require manual audit. Cross-family yield alone cannot trigger GO.
- CONFAB must be compared against a **random budget-matched arbitration baseline**.

The paper should be framed as an **auditable, evidence-aware, cost-gated arbitration system for financial RAG**, not as a generic multi-agent debate paper.

---

## 1. Summary

We will submit CONFAB as a **cost-gated arbitration framework for financial document QA**. The central claim is not that we invented multi-agent QA, but that selective arbitration can provide a better production cost-quality-provenance tradeoff than either single-model RAG or full arbitration on every query.

Frozen paper thesis:

> CONFAB improves deployment-facing financial document QA by separating evidence regimes, generating independent evidence-grounded answers, measuring answer conflict and uncertainty, and escalating only high-risk cases to arbitration or human review. We evaluate whether same-family and cross-family disagreement are reliable escalation signals under token, latency, evidence, and manual-audit constraints.

Industry Track fit:

- The contribution is a deployable orchestration policy, not a new foundation model.
- The system directly measures cost, latency, supported correctness, unsupported claims, and human-review load.
- Negative results are acceptable if they show where arbitration or cross-family disagreement fails.

Frozen scope:

- Public-data sprint only.
- NVIDIA NIM-only live inference.
- Llama + Qwen model-family comparison.
- No proprietary data.
- No CUAD, fake-review datasets, or broad fact-checking expansion.
- No claim of “first ever.”
- No learned router in the main experiment.
- Main novelty: **evidence-aware, audit-backed, cost-gated arbitration for financial RAG**.

---

## 2. Core System Invariant

Every result must answer these questions mechanically:

```text
Was evidence oracle, preselected, retrieved, or absent?
Was gold evidence used?
Which two answerers were called?
Did they disagree?
Which conflict features fired?
Was arbitration called?
If no arbitration, why was one answer selected?
Was the final answer correct?
Was the final answer evidence-supported?
Did arbitration rescue, harm, or do nothing?
What was the token cost, latency, and cost per supported correct answer?
Was the example manually audited?
```

If the result row cannot answer these questions, it is not paper-grade evidence.

---

## 3. Datasets

Primary dataset:

- **FinanceBench**
  - Use: main audited long-document financial QA benchmark.
  - Frozen size: use the full public subset available to us; expected public evaluation set is approximately 150 audited cases.
  - Why: directly tests open-book financial QA over public company documents, with answer/evidence strings and enterprise-relevant provenance failures.

Secondary datasets:

- **FinQA**
  - Use: financial numerical reasoning stress test.
  - Pilot size: 100 examples.
  - Main size: up to 1,000 examples.
  - Why: tests calculations and multi-step reasoning over financial reports.

- **ConvFinQA**
  - Use: conversational/multi-hop financial numerical reasoning.
  - Pilot size: optional 50 examples.
  - Main size: 300-500 examples only if stable.
  - Why: tests whether arbitration helps under context-dependent financial QA.

Dataset order:

1. FinanceBench first.
2. FinQA second.
3. ConvFinQA only after FinanceBench + FinQA pipeline is stable.

Mandatory dataset split fields:

```json
{
  "instance_id": "...",
  "dataset": "financebench|finqa|convfinqa",
  "split": "pilot|main|dev|test",
  "question": "...",
  "gold_answer": "...",
  "context": "...",
  "gold_evidence": [],
  "preselected_evidence": [],
  "metadata": {}
}
```

Do **not** write `gold_evidence` into a generic `evidence` field during normalization.

---

## 4. Evidence Regimes

The old plan used “shared lexical/gold evidence” too loosely. That is not acceptable. The revised system must support explicit evidence regimes.

### 4.1 Evidence Regime Definition

Let each instance be:

\[
x_i = (q_i, c_i, y_i, g_i)
\]

where:

- \(q_i\): question
- \(c_i\): full context/document text
- \(y_i\): gold answer
- \(g_i\): gold evidence, if provided by the dataset

Evidence supplied to the model is:

\[
e_i = R(q_i, c_i, g_i; \rho)
\]

where \(\rho\) is the evidence regime:

```text
oracle_gold
preselected_public
retrieved_bm25
retrieved_dense
no_evidence
```

### 4.2 Regime Semantics

| Regime | Meaning | Valid claim |
|---|---|---|
| `oracle_gold` | Use dataset gold evidence. | Reader/arbitration performance given gold evidence. |
| `preselected_public` | Use non-gold evidence already packaged with the public instance. | Performance under preselected context. |
| `retrieved_bm25` | Retrieve chunks from context with lexical retrieval. | End-to-end local RAG under lexical retrieval. |
| `retrieved_dense` | Retrieve chunks with embedding retrieval. | End-to-end dense RAG ablation. |
| `no_evidence` | Answer without evidence. | Stress test / hallucination baseline. |

Main paper must separate tables by evidence regime. Do not merge oracle and retrieved results without labeling.

### 4.3 Implementation Files

Add:

```text
confab_emnlp2026/confab/schemas.py
confab_emnlp2026/confab/evidence.py
confab_emnlp2026/confab/retrievers.py
```

Modify:

```text
confab_emnlp2026/scripts/prepare_public_data.py
confab_emnlp2026/scripts/run_confab_experiment.py
confab_emnlp2026/scripts/evaluate_confab_outputs.py
```

### 4.4 Required Evidence Fields in Every Result Row

```json
{
  "evidence_regime": "retrieved_bm25",
  "gold_evidence_used": false,
  "retriever_name": "bm25_like",
  "retriever_top_k": 5,
  "selected_evidence_ids": ["chunk_3", "chunk_7"],
  "selected_evidence_sources": ["retrieved_bm25", "retrieved_bm25"]
}
```

Leakage test:

```python
def test_retrieved_mode_never_uses_gold_evidence():
    evidence, gold_used = select_evidence(instance, regime="retrieved_bm25")
    assert gold_used is False
    assert all(not e.is_gold for e in evidence)
    assert all(not e.evidence_id.startswith("gold_") for e in evidence)
```

---

## 5. Models

All live inference uses NVIDIA NIM-compatible chat endpoints.

Llama family:

- Primary answerer/arbitrator: `meta/llama-3.3-70b-instruct`
- Fallback: `meta/llama-3.1-70b-instruct`
- Lightweight checker/router ablation only: `meta/llama-3.1-8b-instruct`

Qwen family:

- Primary answerer/arbitrator: `qwen/qwen3-next-80b-a3b-instruct`
- Optional upper-bound arbitrator: `qwen/qwen3-next-80b-a3b-thinking`
- Lightweight Qwen checker/router ablation only: `qwen/qwq-32b`

Frozen decoding roles:

```yaml
decoding:
  answerer:
    temperature: 0.0
    top_p: 1.0
    max_tokens: 512

  self_check:
    temperature: 0.0
    top_p: 1.0
    max_tokens: 512

  arbitrator:
    temperature: 0.0
    top_p: 1.0
    max_tokens: 768
```

Mandatory bug fix:

```python
def get_decoding_config(config: dict, role: str) -> dict:
    if role not in config["decoding"]:
        raise ValueError(f"Missing decoding config for role={role}")
    return config["decoding"][role]
```

Self-check must call:

```python
get_decoding_config(config, role="self_check")
```

It must not reuse `role="answerer"`.

---

## 6. Systems to Run

Run every system with identical dataset splits, evidence regime, prompts, decoding, and metrics.

### 6.1 Required Systems

1. **Single RAG — Llama**
   - One Llama answerer.
   - No self-check, no arbitration.
   - Cheapest Llama baseline.

2. **Single RAG — Qwen**
   - One Qwen answerer.
   - No self-check, no arbitration.
   - Cheapest Qwen baseline.

3. **Single RAG + Structured Self-Check — Llama**
   - Llama answerer, then Llama self-checker.
   - Must use self-check decoding.
   - Outputs value/unit/year/entity/evidence checks.

4. **Single RAG + Structured Self-Check — Qwen**
   - Qwen answerer, then Qwen self-checker.

5. **Full Arbitration — Same-Family Llama**
   - Two Llama answerers with different answerer prompts.
   - Llama arbitrator on every query.
   - Quality upper-bound and cost upper-bound.

6. **Full Arbitration — Same-Family Qwen**
   - Two Qwen answerers.
   - Qwen arbitrator on every query.

7. **Full Arbitration — Cross-Family**
   - Llama answerer + Qwen answerer.
   - Llama arbitrator by default.
   - Qwen arbitrator optional ablation.

8. **CONFAB Same-Family Llama**
   - Two Llama answerers.
   - Conflict gate decides arbitration.

9. **CONFAB Same-Family Qwen**
   - Two Qwen answerers.
   - Conflict gate decides arbitration.

10. **CONFAB Cross-Family**
   - Llama answerer + Qwen answerer.
   - Conflict gate decides arbitration.
   - Default arbitrator: Llama.

11. **Random Budget-Matched Arbitration**
   - Same answerers as CONFAB.
   - Escalates a random subset with the same escalation rate as CONFAB.
   - Required to prove the gate is better than spending the same extra compute randomly.

12. **Confidence-Only Selection Baseline**
   - Runs two answerers.
   - Chooses higher-confidence non-abstaining answer.
   - No arbitrator.

### 6.2 System Rationale

The random budget-matched baseline is non-negotiable. If CONFAB cannot beat random arbitration at the same escalation rate, the conflict gate is not intelligent.

---

## 7. Answer and Self-Check Output Schemas

### 7.1 Answerer JSON

Every answerer must output:

```json
{
  "answer": "...",
  "confidence": 0.0,
  "evidence_ids": ["..."],
  "numeric_derivation": "...",
  "abstain": false
}
```

Rules:

- `confidence` must be in `[0, 1]`.
- `evidence_ids` must refer only to supplied evidence IDs.
- `numeric_derivation` must be concise and must not expose chain-of-thought.
- `abstain=true` is allowed if evidence is insufficient.

### 7.2 Structured Self-Check JSON

Self-check must output:

```json
{
  "value_check": "pass|fail|uncertain",
  "unit_check": "pass|fail|uncertain",
  "year_check": "pass|fail|uncertain",
  "entity_check": "pass|fail|uncertain",
  "operation_check": "pass|fail|uncertain",
  "evidence_check": "pass|fail|uncertain",
  "revised_answer": "...",
  "revised_evidence_ids": ["..."],
  "final_verdict": "correct|incorrect|uncertain"
}
```

Purpose:

- Self-check is a strong baseline, not a weak “please verify” prompt.
- It allows direct comparison against cross-family disagreement.

Required analysis:

```text
self-check catches error
cross-family disagreement catches error
both catch error
neither catches error
```

---

## 8. Conflict and Uncertainty Gate

The conflict gate must be implemented as a separate module, not buried in the experiment runner.

Add:

```text
confab_emnlp2026/confab/gating.py
```

### 8.1 Conflict Features

For answerers A and B:

- Answer semantic/text similarity: \(s_i\)
- Numeric relative difference: \(d_i\)
- Evidence ID Jaccard overlap: \(o_i\)
- Confidence gap: \(g_i\)
- Abstention disagreement: \(r_i\)
- Parse failure flag: \(p_i\)

Evidence overlap:

\[
o_i = \frac{|E_i^A \cap E_i^B|}{|E_i^A \cup E_i^B|}
\]

Numeric relative difference:

\[
d_i = \frac{|n_i^A - n_i^B|}{\max(|n_i^A|, |n_i^B|, \epsilon)}
\]

Composite conflict score:

\[
C_i = \alpha(1 - s_i) + \beta d_i + \gamma(1 - o_i) + \delta(1 - \max(c_i^A, c_i^B)) + \eta r_i + \kappa p_i
\]

Escalation decision:

\[
z_i = \mathbb{1}[C_i \geq \tau]
\]

### 8.2 Frozen Balanced Gate

```yaml
gating:
  balanced:
    answer_similarity_min: 0.72
    evidence_overlap_min: 0.34
    numeric_relative_diff_max: 0.01
    confidence_gap_major: 0.22
    confidence_min_direct_accept: 0.65
    parse_failure_forces_arbitration: true
```

Direct accept is allowed only when:

```text
answer similarity ≥ threshold
numeric disagreement ≤ threshold or no numeric answer exists
evidence overlap ≥ threshold
at least one non-abstaining answer has confidence ≥ confidence_min_direct_accept
no parse failure
```

Otherwise arbitrate.

### 8.3 Gate Ablations

Required:

```text
answer-only gate
numeric-only gate
evidence-only gate
confidence-only gate
combined CONFAB gate
```

Report which feature predicts rescue and which feature predicts harm/noise.

---

## 9. Arbitration and Non-Arbitrated Selection

### 9.1 Arbitration Path

If \(z_i = 1\):

```text
question + selected evidence + answer A + answer B → arbitrator
```

Arbitrator must output the same JSON answer schema:

```json
{
  "answer": "...",
  "confidence": 0.0,
  "evidence_ids": ["..."],
  "numeric_derivation": "...",
  "abstain": false
}
```

### 9.2 Non-Arbitrated Selection Path

If \(z_i = 0\):

Selection order:

1. Reject parse-failed answers.
2. Reject abstaining answers unless both abstain.
3. Prefer answer with valid evidence IDs.
4. Prefer higher confidence.
5. If tie, prefer answer A for deterministic reproducibility.

Record:

```json
{
  "decision_source": "non_arbitrated_selection",
  "selection_reason": "higher_confidence_with_valid_evidence"
}
```

---

## 10. Supported-Correctness Evaluation

The old automatic correctness metric is not acceptable as a final paper metric. It can remain only as a weak diagnostic.

Add:

```text
confab_emnlp2026/confab/evaluators.py
confab_emnlp2026/confab/provenance.py
```

### 10.1 Evaluation Components

Each final answer must be evaluated for:

```text
value_correct
unit_correct
entity_correct
year_correct
operation_correct
evidence_supported
unsupported_claim
parse_error
```

Supported correctness:

\[
SC_i = \mathbb{1}[V_i \wedge U_i \wedge Ent_i \wedge T_i \wedge Op_i \wedge S_i]
\]

where:

- \(V_i\): value correct
- \(U_i\): unit correct
- \(Ent_i\): entity correct
- \(T_i\): time/year/period correct
- \(Op_i\): operation correct
- \(S_i\): evidence-supported

Supported accuracy:

\[
SA = \frac{1}{N}\sum_{i=1}^{N} SC_i
\]

Cost per supported correct:

\[
CPSC = \frac{\sum_i Cost_i}{\sum_i SC_i}
\]

This is the main Industry Track metric.

### 10.2 Metrics to Report

Automatic diagnostic metrics:

```text
raw exact/numeric accuracy
value correctness
unit correctness if parsable
evidence ID validity
JSON parse rate
```

Manual-audited metrics:

```text
manual supported accuracy
provenance correctness
unsupported claim rate
human-review precision
harm rate
rescue rate
```

Do not claim quality improvement from automatic numeric matching alone.

---

## 11. Rescue / Harm / Noise Taxonomy

Replace “cross-family disagreement yield” with outcome accounting.

For each example:

```text
RESCUE:
  At least one initial answer is wrong/unsupported, and final answer is correct and supported.

HARM:
  At least one initial answer is correct/supported, but final answer is wrong or unsupported.

BOTH_WRONG_FAIL:
  Both initial answers are wrong/unsupported, and final remains wrong/unsupported.

NO_GAIN:
  Both initial answers are correct/supported, and final is also correct/supported.

NOISE:
  Disagreement occurs, but final answer has no supported-correctness gain.

HUMAN_REVIEW_NEEDED:
  Conflict remains unresolved, evidence support is insufficient, or confidence remains low.
```

Rates:

\[
RescueRate = \frac{\#RESCUE}{\#Escalated}
\]

\[
HarmRate = \frac{\#HARM}{\#Escalated}
\]

Deployment utility:

\[
U = RescueRate - \lambda HarmRate - \mu Cost - \nu HumanReviewRate
\]

Use \(\lambda > 1\) because a harmful arbitration is worse than a missed improvement in financial QA.

Main claim must be based on rescue/harm, not raw disagreement.

---

## 12. Confidence Calibration

Add:

```text
confab_emnlp2026/confab/calibration.py
```

Do not trust raw LLM confidence. Measure calibration.

Confidence buckets:

```text
[0.0,0.2), [0.2,0.4), [0.4,0.6), [0.6,0.8), [0.8,1.0]
```

Expected calibration error:

\[
ECE = \sum_b \frac{|B_b|}{N} |acc(B_b) - conf(B_b)|
\]

Report:

```text
bucket
count
mean_confidence
automatic_accuracy
manual_supported_accuracy
evidence_supported_rate
```

If confidence is poorly calibrated, do not use it as a primary gate signal. Treat it as a secondary feature behind evidence disagreement and numeric disagreement.

---

## 13. Complementarity Analysis

Before claiming cross-family usefulness, prove that Llama and Qwen have complementary errors.

For correctness indicators \(c_i^A, c_i^B \in \{0,1\}\):

\[
Acc_A = \frac{1}{N}\sum_i c_i^A
\]

\[
Acc_B = \frac{1}{N}\sum_i c_i^B
\]

\[
Acc_{oracle} = \frac{1}{N}\sum_i \max(c_i^A, c_i^B)
\]

Complementarity gap:

\[
Gap = Acc_{oracle} - \max(Acc_A, Acc_B)
\]

Required table:

```text
Dataset | Llama Acc | Qwen Acc | Both Correct | Both Wrong | Oracle Choose-Best | Complementarity Gap | CONFAB Gap Closed
```

Gap closed:

\[
GapClosed = \frac{Acc_{CONFAB} - \max(Acc_A, Acc_B)}{Acc_{oracle} - \max(Acc_A, Acc_B)}
\]

If complementarity gap is near zero, cross-family CONFAB has weak scientific justification.

---

## 14. Evaluation Metrics

### 14.1 Quality Metrics

```text
raw accuracy
numeric accuracy
supported accuracy
manual supported accuracy
provenance correctness
unsupported claim rate
abstention precision
```

### 14.2 Cost and Latency Metrics

```text
prompt tokens
completion tokens
total tokens
API cost
mean latency
p50 latency
p95 latency
calls per query
cost per supported correct
```

### 14.3 Arbitration Metrics

```text
escalation rate
rescue rate
harm rate
both-wrong-fail rate
no-gain rate
noise rate
missed-arbitration rate
unnecessary-arbitration rate
human-review-needed rate
```

### 14.4 Reliability Metrics

```text
JSON failure rate
schema failure rate
invalid evidence ID rate
API failure rate
timeout rate
empty-answer rate
parse-repair rate
```

### 14.5 Statistical Reporting

Use paired bootstrap confidence intervals for:

```text
supported accuracy
cost per supported correct
rescue rate
harm rate
latency
```

Use McNemar-style paired comparison for correctness where possible.

Do not claim a small win unless the confidence interval supports it.

---

## 15. Manual Audit

Manual audit is mandatory, not optional.

### 15.1 Audit Columns

```text
run_id
instance_id
dataset
system
evidence_regime
question
gold_answer
selected_evidence
answer_a
answer_b
final_answer
final_correct
value_correct
unit_correct
entity_correct
year_correct
operation_correct
evidence_supported
unsupported_claim
outcome_class
error_category
auditor_id
audit_notes
```

### 15.2 Audit Sampling

Pilot:

```text
all escalated examples
all parse/schema failures
all cases where A/B disagree numerically
all cases with invalid evidence IDs
random non-escalated examples
cap: 120 rows
```

Main:

```text
at least 200 stratified examples
stratify by dataset, system, evidence regime, escalation status, and predicted outcome class
```

### 15.3 Manual Audit GO Requirement

Pilot GO is impossible if:

```text
manual_audit_n = 0
```

No exception.

---

## 16. Pilot Experiment

### 16.1 Pilot Data

```text
FinanceBench: 50 questions
FinQA: 100 examples
ConvFinQA: skip unless setup is stable
```

### 16.2 Pilot Evidence Regimes

Minimum:

```text
oracle_gold
retrieved_bm25
```

Reason:

- `oracle_gold` isolates answer/arbitration behavior.
- `retrieved_bm25` tests deployable RAG behavior.

Do not collapse the two.

### 16.3 Pilot Systems

```text
Llama Single RAG
Qwen Single RAG
Llama Self-Check
Qwen Self-Check
Llama Full Arbitration
Qwen Full Arbitration
Cross-Family Full Arbitration
Llama CONFAB
Qwen CONFAB
Cross-Family CONFAB
Random Budget-Matched Arbitration
Confidence-Only Selection
```

If compute is tight, drop ConvFinQA first. Do not drop random budget-matched arbitration.

### 16.4 Pilot Deliverables

```text
results.jsonl
summary.csv
summary.json
supported_accuracy.csv
cost_per_supported_correct.csv
rescue_harm_taxonomy.csv
complementarity_summary.csv
calibration_summary.csv
manual_audit_queue.csv
manual_audit_labeled.csv
go_no_go.md
```

### 16.5 Pilot GO Criteria

Pilot GO only if all hard gates pass:

```text
manual_audit_n >= 50 for pilot
JSON/schema failure rate <= 5%
invalid evidence ID rate <= 3%
manual harm rate <= 3%
evidence-supported rate >= 85% in oracle_gold OR >= 75% in retrieved_bm25
```

And at least one success path passes:

```text
CONFAB saves >=35% tokens vs Full Arbitration while staying within 2 manual supported-accuracy points
OR CONFAB improves manual supported accuracy by >=5 absolute points over Single RAG
OR CONFAB improves cost per supported correct by >=20% vs Full Arbitration
OR cross-family CONFAB has positive net utility: RescueRate - λ HarmRate > 0 with λ=2
```

Forbidden GO condition:

```text
Cross-family disagreement yield alone cannot trigger GO.
```

### 16.6 Pilot NO-GO Criteria

Pilot NO-GO if any of these dominate:

```text
manual audit shows no provenance improvement
CONFAB fails to beat random budget-matched arbitration
CONFAB adds cost without supported-correctness gain
cross-family disagreement is mostly NOISE or HARM
retrieved_bm25 performance collapses relative to oracle_gold and retrieval is not analyzed
self-check outperforms CONFAB at lower cost
```

---

## 17. Main Experiment

Run only after pilot GO.

Main data:

```text
FinanceBench: full public subset available
FinQA: up to 1,000 examples
ConvFinQA: 300-500 examples only if stable
```

Main evidence regimes:

```text
oracle_gold
retrieved_bm25
```

Optional:

```text
retrieved_dense
```

Main systems:

```text
Single RAG
Structured Self-Check
Full Arbitration
CONFAB Same-Family Llama
CONFAB Same-Family Qwen
CONFAB Cross-Family
Random Budget-Matched Arbitration
Confidence-Only Selection
```

Main tables:

1. Overall supported quality / cost / latency table.
2. Dataset-specific supported-accuracy table.
3. Evidence-regime comparison: oracle vs retrieved.
4. Llama vs Qwen complementarity table.
5. Same-family vs cross-family CONFAB table.
6. Full Arbitration vs CONFAB cost-savings table.
7. Random budget-matched baseline comparison.
8. Rescue/harm/noise taxonomy table.
9. Confidence calibration table.
10. Manual error category table.

Main figures:

1. Cost-quality Pareto curve using cost per supported correct.
2. Escalation rate vs supported accuracy.
3. Token cost by system.
4. Rescue/harm flow diagram.
5. Evidence-regime degradation chart: oracle → retrieved.
6. Complementarity gap and gap-closed bar chart.

---

## 18. Ablations

Required:

```text
Llama-only CONFAB
Qwen-only CONFAB
Cross-family CONFAB
Llama arbitrator vs Qwen arbitrator
Full Arbitration vs selective arbitration
Single RAG vs Structured Self-Check vs CONFAB
Conservative vs balanced vs aggressive conflict thresholds
Same-family prompt diversity vs cross-family model diversity
Random budget-matched arbitration
Gate feature ablations: answer, numeric, evidence, confidence, combined
```

Optional only after main tables are stable:

```text
Qwen thinking-mode arbitrator
Lightweight router/checker
NIM embedding retrieval
Three-answerer setup
```

Do not add Bayesian routing, generated-data routing, hidden-state routing, or large learned router training in this paper cycle. That is scope creep.

---

## 19. Expected Results

### 19.1 Target Defensible Result

```text
CONFAB recovers 80-95% of Full Arbitration's supported-accuracy gain.
CONFAB reduces token use by 35-60% relative to Full Arbitration.
CONFAB improves cost per supported correct by at least 20% vs Full Arbitration.
CONFAB has lower unsupported-claim rate than Single RAG.
Cross-family CONFAB has higher rescue rate than same-family prompt diversity, without unacceptable harm.
```

### 19.2 Acceptable Negative Results

```text
CONFAB does not improve raw accuracy but reduces cost at similar supported accuracy.
Cross-family disagreement is noisy, while same-family CONFAB is stable.
Self-check is competitive, but fails on different examples than CONFAB.
Retrieved evidence sharply degrades performance relative to oracle evidence; report retrieval as deployment bottleneck.
```

### 19.3 Unacceptable Results

```text
Single RAG matches CONFAB after prompt/retrieval tuning.
CONFAB fails to beat random budget-matched arbitration.
Manual audit shows final answers are not better grounded.
Arbitration increases unsupported claims.
Cross-family disagreement mostly causes HARM or NOISE.
```

---

## 20. Related Work and How It Maps to CONFAB

Core related work groups:

1. **Financial QA benchmarks**
   - FinanceBench
   - FinQA
   - ConvFinQA

2. **Self-refinement / self-checking**
   - Self-Refine
   - Learning-to-Check-style structured checking
   - Used to justify structured self-check baseline.

3. **Multi-agent debate and arbitration**
   - Multi-Agent Debate
   - MARCH-style claim checking
   - Used as contrast: full deliberation is expensive; CONFAB is selective.

4. **LLM routing and cost-aware model selection**
   - ACAR-style auditable routing traces
   - LLMRouterBench-style unified baselines and warning against weak routers
   - SATER-style confidence-aware cascading
   - Smoothie-style label-free output-agreement signals
   - Zooter-style latent model expertise, used only as conceptual contrast

Positioning:

```text
Existing routing work asks: Which model should answer?
Existing debate work asks: Does deliberation improve answers?
CONFAB asks: When is arbitration worth paying for in financial RAG, under evidence and audit constraints?
```

This distinction is the paper's novelty boundary.

---

## 21. Paper Framing

Title:

> CONFAB: Evidence-Aware Cost-Gated Arbitration for Financial Document Question Answering

Alternative shorter title:

> CONFAB: Cost-Gated Arbitration for Financial RAG

Abstract draft:

> Financial question answering systems must balance answer quality, evidence provenance, latency, and inference cost. Full multi-agent arbitration can improve reliability, but applying expensive deliberation to every query is often impractical for enterprise deployment. We present CONFAB, an evidence-aware, cost-gated arbitration framework for financial document QA. CONFAB separates oracle and retrieved evidence regimes, generates independent evidence-grounded answers from same-family or cross-family model pairs, computes conflict and uncertainty features, and escalates only high-risk cases to arbitration or human review. We evaluate CONFAB across NVIDIA NIM-hosted Llama and Qwen models on public financial QA benchmarks. We report supported correctness, provenance correctness, unsupported-claim rate, rescue and harm rates, escalation rate, token cost, latency, and cost per supported correct answer. Our results characterize when cross-family disagreement is a useful escalation signal and when it merely adds cost or noise, providing deployment guidance for production financial RAG systems.

Contributions:

1. An evidence-regime-controlled CONFAB framework for cost-gated arbitration in financial RAG.
2. A supported-correctness evaluation protocol that separates value, unit, entity, year, operation, and evidence support.
3. A rescue/harm/noise taxonomy for measuring whether arbitration actually improves final decisions.
4. A same-family vs cross-family complementarity analysis over Llama and Qwen.
5. A cost-quality evaluation with random budget-matched arbitration, structured self-check, and full arbitration baselines.

Main message:

> Financial RAG should not pay for full arbitration on every query. CONFAB measures when arbitration is worth the cost, and when disagreement is only noise.

---

## 22. Implementation Artifact Map

Existing package:

```text
confab_emnlp2026/configs/confab_pilot_config.json
confab_emnlp2026/configs/confab_main_config.json
confab_emnlp2026/scripts/prepare_public_data.py
confab_emnlp2026/scripts/run_confab_experiment.py
confab_emnlp2026/scripts/evaluate_confab_outputs.py
confab_emnlp2026/scripts/build_manual_audit_queue.py
confab_emnlp2026/scripts/make_go_no_go_report.py
confab_emnlp2026/docs/KAGGLE_CONFAB_RUNBOOK.md
confab_emnlp2026/docs/MANUAL_AUDIT_GUIDE.md
confab_emnlp2026/docs/PAPER_BLUEPRINT.md
```

Add:

```text
confab_emnlp2026/confab/__init__.py
confab_emnlp2026/confab/schemas.py
confab_emnlp2026/confab/evidence.py
confab_emnlp2026/confab/retrievers.py
confab_emnlp2026/confab/gating.py
confab_emnlp2026/confab/evaluators.py
confab_emnlp2026/confab/provenance.py
confab_emnlp2026/confab/calibration.py
confab_emnlp2026/confab/audit.py
confab_emnlp2026/confab/significance.py
confab_emnlp2026/tests/test_no_gold_leakage.py
confab_emnlp2026/tests/test_self_check_config_used.py
confab_emnlp2026/tests/test_cross_family_usefulness.py
confab_emnlp2026/tests/test_go_no_go_requires_manual_audit.py
confab_emnlp2026/tests/test_supported_correctness_evaluator.py
```

Modify:

```text
prepare_public_data.py:
  separate gold_evidence from preselected_evidence and context

run_confab_experiment.py:
  add evidence_regime CLI
  add role-specific decoding
  call select_evidence()
  call compute_conflict()
  write complete ResultRecord fields
  add random budget-matched arbitration
  add confidence-only selection

evaluate_confab_outputs.py:
  compute supported correctness
  compute rescue/harm taxonomy
  compute complementarity gap
  compute calibration
  compute cost per supported correct

build_manual_audit_queue.py:
  stratify by outcome class, escalation, evidence regime, and failure type

make_go_no_go_report.py:
  require manual audit
  remove cross-family-yield-only GO
```

---

## 23. Result Record Schema

Every JSONL result row must contain:

```json
{
  "run_id": "...",
  "protocol_version": "frozen_v2",
  "dataset": "financebench",
  "split": "pilot",
  "instance_id": "...",
  "system": "confab_cross_family",
  "evidence_regime": "retrieved_bm25",
  "gold_evidence_used": false,
  "retriever_name": "bm25_like",
  "retriever_top_k": 5,
  "prompt_version": "answerer_v3",
  "model_a": "meta/llama-3.3-70b-instruct",
  "model_b": "qwen/qwen3-next-80b-a3b-instruct",
  "arbitrator_model": "meta/llama-3.3-70b-instruct",
  "answer_a": {},
  "answer_b": {},
  "conflict_features": {},
  "escalated": true,
  "decision_source": "arbitrator",
  "selection_reason": null,
  "final_answer": {},
  "automatic_eval": {},
  "manual_eval": null,
  "outcome_class": "RESCUE|HARM|BOTH_WRONG_FAIL|NO_GAIN|NOISE|HUMAN_REVIEW_NEEDED|null",
  "usage": {},
  "latency_ms": {},
  "api_errors": [],
  "json_parse_errors": 0,
  "schema_errors": []
}
```

If any field is missing, the record is incomplete for paper reporting.

---

## 24. GO / NO-GO Logic

Replace old GO logic with hard manual-audit-gated logic.

Pseudo-code:

```python
def go_no_go(metrics):
    failures = []

    if metrics["manual_audit_n"] < metrics["min_manual_audit_n"]:
        failures.append("insufficient manual audit")

    if metrics["json_failure_rate"] > 0.05:
        failures.append("json failure rate > 5%")

    if metrics["invalid_evidence_id_rate"] > 0.03:
        failures.append("invalid evidence id rate > 3%")

    if metrics["manual_harm_rate"] > 0.03:
        failures.append("manual harm rate > 3%")

    if metrics["confab_vs_random_budget_matched_delta"] <= 0:
        failures.append("CONFAB does not beat random budget-matched arbitration")

    if metrics["cost_per_supported_correct_delta_vs_full_arbitration"] >= 0:
        failures.append("no cost-per-supported-correct improvement vs full arbitration")

    if failures:
        return "NO-GO", failures

    return "GO", []
```

Do not allow this condition:

```text
cross-family disagreement yield >= threshold → GO
```

That is scientifically invalid unless manually audited as rescue or valid review triggers.

---

## 25. Execution Order

Day 0 — Code repair before any live run:

```text
Add schemas.py
Fix prepare_public_data.py evidence separation
Add evidence.py and retrievers.py
Add gating.py
Fix self-check role-specific decoding
Add supported evaluator and provenance checker
Add rescue/harm taxonomy
Add random budget-matched arbitration baseline
Fix GO/NO-GO logic
Add leakage and self-check unit tests
```

Day 1:

```text
Normalize FinanceBench under new schema
Run mock 5-row oracle_gold and retrieved_bm25
Run 5-row live NIM shakedown for Llama and Qwen
Verify JSON/schema stability
Verify no gold leakage in retrieved mode
```

Day 2:

```text
Run FinanceBench 50-question pilot
Run required systems
Evaluate automatic supported metrics
Build manual audit queue
```

Day 3:

```text
Run FinQA 100-example pilot
Complete pilot manual audit
Produce go/no-go report
```

After GO:

```text
Run full FinanceBench
Run FinQA main sample
Run ConvFinQA only if stable
Generate tables, figures, and paper draft
```

---

## 26. Frozen Assumptions

- Acceptance odds matter more than adding more experiments.
- We do not use multiple accounts as a methodological claim.
- We report token counts and latency from API responses where available.
- We do not expose chain-of-thought; outputs use concise derivations only.
- We treat the system as decision support, not financial advice.
- The main success criterion is cost-quality-provenance tradeoff, not raw SOTA accuracy.
- Any model availability issue is handled by frozen fallbacks.
- Oracle evidence and retrieved evidence must remain separated.
- Manual audit is required for paper-grade quality claims.
- A router that does not beat random budget-matched arbitration is not useful.

---

## 27. Minimal Acceptance-Safe Claim

If the strongest result is positive:

> CONFAB reduces cost per supported correct answer relative to full arbitration while preserving most of its manual-audited quality gains.

If cross-family helps:

> Cross-family disagreement improves rescue rate over same-family prompt diversity under controlled evidence regimes.

If cross-family fails:

> Cross-family disagreement is not reliably useful in financial RAG; evidence disagreement and numeric disagreement are better escalation signals than model-family diversity alone.

If retrieval fails:

> Arbitration cannot compensate for poor retrieval; oracle-vs-retrieved evidence analysis exposes retrieval as the dominant bottleneck.

These are all acceptable Industry Track outcomes if measured cleanly.

---

## 28. Final Implementation Priority

Implement in this exact order:

```text
1. schemas.py
2. prepare_public_data.py evidence separation
3. evidence.py + retrievers.py
4. self-check decoding bug fix
5. gating.py
6. evaluators.py + provenance.py
7. result record schema expansion
8. rescue/harm taxonomy
9. random budget-matched arbitration
10. calibration.py
11. audit.py
12. significance.py
13. GO/NO-GO rewrite
14. table/figure generation
```

Stop here. Do not add learned routers, Bayesian routing, generated-data routing, hidden-state routing, or large multi-agent deliberation unless the main system is already stable and audited.
