# CONFAB Technical Plan v6

**Project:** CONFAB — Evidence-Aware Cost-Gated Arbitration for Financial Document QA
**Target venue (primary):** EMNLP 2026 Industry Track — **submission deadline June 16, 2026 AoE (verified June 10, 2026 from the official CFP).** Direct OpenReview submission; the track does **not** use ARR. Max 6 pages; a **Limitations section is mandatory or the paper is desk-rejected**; double-blind; code links must use anonymized repositories (no Google Drive/Dropbox links).
**Fallback venue:** FinNLP workshop @ EMNLP 2026 or ARR July 2026 cycle (AACL 2026 main closed May 25; EMNLP main via ARR May closed).
**Engineering status carried from v5:** Phase A passed, Phase B passed, Phase C unresolved (hybrid-safe ≈ old BM25 on FinQA-30), Phase D blocked.

---

## 0. Delta Log — what v6 changes versus v5 and why

*One-paragraph orientation: v5 fixed the science that v1 (the frozen plan) got wrong — supported correctness, evidence regimes, random budget-matched baseline, manual audit. v6 fixes what v5 still gets wrong: statistical power, undefined retrieval metrics, an untrainable hand-weighted gate, internally inconsistent GO criteria, judge-bias confounds, a self-contradicting schema, and a timeline that does not exist. Every change below has a stated reason; nothing is changed for taste.*

| # | Change | Reason (evidence) |
|---|--------|-------------------|
| 1 | Hard calendar: D-6 schedule + descope ladder; Phase C v3 retrieval R&D is **cancelled for this deadline**, old BM25 is frozen as the retrieval regime, hybrid becomes a negative ablation from existing v1/v2 runs | Deadline is June 16; v5's execution order (retrieval-only eval → live FinQA-30 → gate dev → pilot → audit → main run) is a 3–5 week pipeline. Arithmetic, not opinion. |
| 2 | Metric decomposition mandated everywhere: report `numeric_accuracy`, `evidence_supported_rate`, and `P(supported | numeric_correct)` side by side; never a lone `supported_accuracy` | At supported accuracy 0.067–0.10 you cannot localize failure. The conditional tells you whether the bottleneck is reasoning/retrieval (numeric low) or citation/evaluator strictness (numeric high, conditional low). |
| 3 | Power analysis added; FinQA-30 demoted to smoke-test only; no comparative decision may be made on n=30 | Wilson 95% CI at p̂=0.10, n=30 is [0.035, 0.256] — a 22-point-wide interval. Phase C v2's "no difference" verdict on FinQA-30 was never a verdict; it was noise. |
| 4 | Retrieval-only evaluation gets defined metrics: `all_operands_present@k`, `operand_recall@k`, `gold_inds_retrieved@k`, and a chunking-loss vs ranking-loss decomposition via `gold_inds_in_corpus_rate` | v5 says "coverage improves" without defining coverage. FinQA ships gold programs and `gold_inds`; operand-level recall is computable exactly, offline, free, at n=200+. |
| 5 | Gate redesigned around **counterfactual labels**: run full arbitration once on dev, label every row rescue/harm/neutral, fit/tune the gate supervised, and report the **oracle gate** ceiling and **random budget-matched** floor | A hand-weighted score with eight Greek letters and no training signal is indefensible at review. The dev full-arb pass converts gate design from guesswork into supervised threshold selection and yields the oracle ceiling for free. |
| 6 | GO criteria rewritten as Pareto/oracle-capture statements; the old "≥35% token savings" bar is reconciled with the 20–45% escalation target | Closed-form cost math (§8.6) shows ≥35% savings vs full arbitration requires escalation ≤~0.20–0.30 depending on arbitrator prompt length. v5's two targets contradict each other at the upper escalation range. |
| 7 | Schema v2: `unit` and `scale` strictly separated; compound tokens (`usd_million`) deprecated; equality predicate fully specified incl. percent↔ratio coercion and gold-precision rounding | v5's unit enum contains scales (`million`, `usd_billion`) alongside a separate `scale` field — two encodings of one quantity guarantees evaluator false negatives, the exact failure Phase A/B fought. |
| 8 | Structured output via NIM guided decoding (`nvext.guided_json` / `response_format=json_object`) as the primary mechanism; prompt-only JSON + one repair retry as fallback; schema-validity target raised 95%→99% | Constrained decoding eliminates parse failure by construction; with the mechanism available, 95% is settling. |
| 9 | Baselines: `self_consistency_k3` added; `confidence_only_routing` promoted from "if implemented" to required | Smit et al. (ICML 2024, arXiv:2311.17371) showed multi-agent debate often fails to beat self-consistency — this is the reviewer's first objection and must be preempted. Confidence routing is the standard cheap cascade (FrugalGPT, Chen et al. 2023, arXiv:2305.05176). |
| 10 | Cross-family arbitration: arbitrator A/B **position randomized and logged**; same-family-preference table required; Qwen-arbitrator swap promoted to required *if* any cross-family claim is made | Position bias and self-preference bias in LLM judges are documented (Zheng et al. 2023, arXiv:2306.05685; Wang et al. 2023, arXiv:2305.17926; Panickssery et al. 2024, arXiv:2404.13076). A Llama arbitrator judging Llama-vs-Qwen is a confound, not a design. |
| 11 | Decoding frozen and printed in the paper: temperature=0.0, top_p=1.0, max_tokens pinned, model snapshot strings + run dates logged | "Identical decoding" appears in both prior plans but no values are pinned anywhere. Unpinned decoding = unreproducible paper. |
| 12 | Abstention accounting: report `abstain_rate`, supported accuracy on answered subset, and overall (abstain = wrong) | Without dual reporting, a system can game supported accuracy by abstaining; selective-prediction literature standard (Kamath et al. 2020, ACL). |
| 13 | ConvFinQA cut from the June 16 submission; if revived later, gold-history conditioning + cluster bootstrap by conversation | Turns within a conversation are not i.i.d.; instance-level bootstrap is statistically invalid there. And there is no time. |
| 14 | Hard-escalation rule added: **agree-but-both-unsupported** | v5's own taxonomy names "wrong agreement" as a failure class, then never gates on it. Two models hallucinating identically from a bad evidence pack is exactly the case arbitration-with-evidence-recheck should catch. |
| 15 | Deterministic no-escalation tie-break specified: schema-valid > evidence-supported > higher confidence > answer A (logged) | v5 never restates the selection rule; v1's "higher confidence" rule relies on verbalized confidence, which is poorly calibrated (Tian et al. 2023, arXiv:2305.14975; Xiong et al. 2024, arXiv:2306.13063). |

---

# PART I — DEADLINE REALITY AND PATH DECISION

*Why this part exists: both prior plans schedule work as if time were a free variable. It is the binding constraint, and it dictates which paper can exist.*

## 1. The two papers that can exist by June 16

**Paper N (negative/diagnostic — feasible):** "Evidence-aware evaluation of financial RAG under deployment constraints." Headline: the gap between numeric accuracy and supported correctness; the audit-backed error taxonomy; what selective arbitration can and cannot rescue when retrieval is the bottleneck; the rescue/harm accounting of arbitration on weak evidence. This is v5 §17's "minimum viable paper," and the CFP explicitly invites it: the track lists *negative results related to real-world applications* and asks authors to *pay specific attention to evaluation methodologies (human vs. automated)* — which is precisely the manual-audit-vs-automatic-screen design. Six pages fit this paper.

**Paper P (positive cost-quality CONFAB — not feasible by June 16):** "CONFAB matches full arbitration at 25–40% lower cost." This paper requires Phase C resolved, a tuned gate, a main run at n≥500 per dataset for 5-point claims, and audit. At current supported accuracy (0.067–0.10 on FinQA-30), the effect sizes needed for significance at pilot n do not exist. Submitting Paper P's claims with Paper N's evidence is the fastest route to rejection.

**Decision rule:** commit to Paper N for June 16, or skip June 16 and build Paper P properly for FinNLP@EMNLP 2026 (workshop deadlines typically July–August; verify) or ARR July. Do not attempt a hybrid.

**Multiple-submission note:** the CFP extends the policy to near-identical co-author groups — if SUI (EMNLP) and CONFAB share authors and any topical overlap, they must mutually cite, discuss each other in the body, and include each other's anonymized PDFs in supplementary material. SUI (step utility) and CONFAB (financial QA arbitration) are topically distinct, so a one-line mutual citation likely suffices — but comply explicitly; the penalty is rejection of all non-compliant submissions.

---

# PART II — TECHNICAL PLAN (VENUE-AGNOSTIC; SECTIONS MAP 1:1 ONTO v5)

## 2. Thesis, claims, contribution boundary

*Why changed: v5's four "defensible outcomes" are kept, but each is now bound to the evidence object that proves it, so no claim can be written without its artifact.*

**Thesis:** Financial RAG should not pay for full arbitration on every query; escalation must be evidence-aware, finance-aware, and budget-aware — and when base evidence grounding is weak, arbitration cannot rescue what retrieval never delivered.

| Claim | Required evidence artifact |
|---|---|
| C1. CONFAB ≈ full-arbitration supported correctness at lower cost | Paired McNemar (Holm-corrected) showing no significant quality loss + token delta CI + Pareto plot |
| C2. Cost-only result (same quality, less cost) | Same as C1 with quality CI overlapping zero and cost CI excluding zero |
| C3. Same-family useful, cross-family noisy | Rescue/harm table per family pairing + arbitrator-preference bias table + audited disagreement sample |
| C4. Negative deployment lesson (arbitration blocked by retrieval) | Numeric-vs-supported decomposition + retrieval-only recall tables + audited error taxonomy with `RETRIEVAL_MISS` share |

**Non-claims (unchanged from v5, all retained):** no SOTA claims, no "first multi-agent," no solved retrieval, no cross-family usefulness without paired + audited evidence.

## 3. End-to-End System Flow (10 stages, upgraded)

*Why changed: three breaks existed in v5's flow — no specified non-escalation selection rule, no parallelism model for latency, and no constrained-decoding path. All three are closed; the stage list is otherwise stable because it was sound.*

```
S1 normalize → S2 evidence regime → S3 retrieval diagnostics → S4 generation (guided JSON)
→ S5 schema validate/repair → S6 automatic screen → S7 conflict features
→ S8 gate decision → S8a arbitrate | S8b deterministic select → S9 audit sampling → S10 artifacts
```

### S1 — Dataset normalization (unchanged schema, one addition)
Add `conversation_id` (null outside ConvFinQA) and `gold_program` (FinQA program string, offline use only — never enters any prompt).

### S2 — Evidence regimes (unchanged)
`oracle_gold | preselected_public | retrieved_bm25 | retrieved_bm25_table | retrieved_hybrid_v3 | no_evidence`. Per-row provenance block exactly as v5. **June 16 freeze: FinQA = `retrieved_bm25` (old), FinanceBench = `oracle_gold`, clearly labeled.**

### S3 — Retrieval diagnostics (metrics now defined — see §7)

### S4 — Structured generation
Primary: NIM guided decoding — `nvext.guided_json` with the canonical schema where the endpoint supports it, else `response_format={"type":"json_object"}` with schema in-prompt. Fallback: prompt-only JSON. One repair retry with the validator's error message echoed verbatim into the retry prompt. Log which mechanism produced each row (`gen_mode: guided|json_object|prompt_only|repair`).
Decoding frozen: `temperature=0.0, top_p=1.0`, `max_tokens=1024` (answerer/self-check), `1536` (arbitrator), seed pinned where the endpoint honors it. Model snapshot strings and run timestamps logged per row — NIM endpoints can be silently updated.

### S5 — Schema validation and repair (v5 rules retained; validator updated to schema v2, §4)

### S6 — Automatic screen (v5 conjunction retained; equality predicate now formal, §4.3)
`automatic_supported_correct_screen ≠ final truth` — naming rule retained verbatim.

### S7 — Conflict features (13 features, v5 list retained; now they are the gate's input vector x)

### S8 — Gate decision (full redesign, §8)
**S8b — deterministic selection when not escalating:** (1) schema-valid beats invalid; (2) automatic-evidence-supported beats unsupported; (3) higher verbalized confidence; (4) answer A. The applied rule is logged per row (`selection_rule_fired`). Rationale: verbalized confidence is the *last* resort, not the first, because it is poorly calibrated (Tian et al. 2023; Xiong et al. 2024).
**Abstention closure:** both abstain → system abstains; one abstains → hard-escalate (v5 rule kept); arbitrator may abstain → system abstains. `abstain_rate` is a first-class metric (§10).

### S9 — Audit sampling (blinding added, §11)

### S10 — Artifacts (v5 list + `gate_counterfactuals.csv`, `oracle_capture.csv`, `arbitrator_bias.csv`, `power_table.md`)

**Latency model (new):** answerers A and B run concurrently in deployment, so
`L_CONFAB = max(L_A, L_B) + L_gate(≈0, rule-based) + e·L_arb`.
Report both measured sequential latency (what the harness logs) and modeled parallel latency, labeled. Without the parallelism statement, latency comparisons across systems are meaningless.

## 4. Canonical Finance Schema v2

*Why changed: v5's `unit` enum mixes true units with scales (`million`, `usd_million`) while a separate `scale` field exists. One quantity, two encodings — the evaluator must then guess, and every guess it gets wrong is a false negative that corrupts Phase C/D comparisons. This is a silent-data-corruption class bug.*

### 4.1 Field changes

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
    {"name":"string","value":0.0,"unit":"string|null","scale":"string|null","period":"string|null","evidence_id":"string"}
  ],
  "evidence_ids": ["string"],
  "confidence": 0.0,
  "abstain": false,
  "risk_flags": ["string"]
}
```

Rules:
- `unit` carries **dimension only**; `scale` carries **magnitude only**. Compound tokens (`usd_million`, `usd_billion`, bare `million|billion|thousand` as units) are deprecated.
- A legacy normalizer maps old rows: `unit=usd_million → unit=usd, scale=million`, etc., so Phase A/B results remain comparable. Add unit tests for every legacy token.
- `normalized_value` is the value **as expressed at the stated unit×scale** (what the model read/derived); the evaluator canonicalizes: `value_base = normalized_value × scale_multiplier(scale)` with multipliers {ones:1, thousand:1e3, million:1e6, billion:1e9}.

### 4.2 Evidence IDs (formalized)
Display alias `E1..Ek` in the prompt; logged identity `evidence_id = sha1(doc_id + "|" + char_span)[:8]`. Both are stored per row so audit can re-resolve text even if chunking code changes between runs.

### 4.3 Equality predicate (the evaluator's single source of truth)

```python
def value_match(pred, gold):
    p = to_base(pred); g = to_base(gold)
    cands = {p}
    if pred.unit in {"percent","ratio"} or gold_is_ratio_like(gold):
        cands |= {p/100, p*100}              # percent <-> ratio coercion (classic FinQA eval bug)
    for c in cands:
        if abs(c - g) <= max(0.01*abs(g), abs_floor(g)):   # 1% relative tolerance
            return True
        if round(c, precision(g)) == g:                     # gold-precision rounding acceptance
            return True
    return False

abs_floor(g) = 0.005 if abs(g) < 1 else 0.0                 # protects ratios near zero
```

`unit_correct` compares dimension only; `scale_correct` is absorbed into `value_match` via base-unit canonicalization (a model that says "1,200 thousand" when gold is "1.2 million" is value-correct). Period/entity checks remain conditional as fixed in Phase A.

## 5. Prompt Contracts v2

*Why changed: v5's contracts state requirements but no compliance mechanism. Mechanisms added: guided decoding (S4), one few-shot exemplar, position randomization for the arbitrator, and explicit abstention triggers.*

**Answerer (per persona):** v5 requirements retained, plus: (a) exactly one in-context exemplar of a schema-true computed answer with operands and evidence aliases — in-context exemplars measurably raise format compliance; (b) explicit abstention triggers: "abstain if any required operand value is absent from the evidence, if the period requested is not present, or if unit/scale cannot be determined"; (c) "evidence_ids must reference only the supplied aliases E1..Ek."

**Self-check:** v5 list retained; output is the same canonical schema plus `revision_reason`.

**Arbitrator:** v5 rejection criteria retained, plus:
- **Order randomization:** the (A,B) presentation order is randomized per call and logged (`ab_order`). On a 50-row escalated subsample, run both orders and report `order_swap_rate`. If swap rate >15%, paper runs use both orders on escalated rows and take agreement (cost ×2 on escalated rows only). Evidence: position bias in LLM judges is robustly documented (Wang et al. 2023, arXiv:2305.17926; Zheng et al. 2023, arXiv:2306.05685).
- Family identity of the answerers is **never** revealed in the arbitrator prompt (no model names, no persona names that leak family).
- Arbitrator must re-verify operands against evidence, not merely pick: "reject any answer whose operands you cannot locate in the evidence; if neither is supported, abstain or synthesize only from located values."

**Schema-validity target:** ≥99% with guided decoding (was 95%). If a family cannot reach 99% even with guided decoding, that is itself a reportable deployment finding, not a reason to relax the gate.

## 6. Datasets and Evidence Regimes

*Why changed: roles unchanged from v5; what's added is the contamination statement, the ConvFinQA cut, and the explicit restriction of retrieval claims to FinQA.*

- **FinanceBench** (Islam et al. 2023, arXiv:2311.11944): `oracle_gold`, 150-case public subset, split 50 dev / 100 test. Role: long-document answer/evidence reliability under controlled evidence. **No retrieval claims may cite FinanceBench.** Never mix oracle rows into retrieved-regime aggregates (v5 rule retained).
- **FinQA** (Chen et al. 2021, EMNLP): primary engineering benchmark; native train/dev/test split respected — gate tuning on dev only, paper numbers on test. Retrieval claims come from FinQA alone.
- **ConvFinQA** (Chen et al. 2022, EMNLP): **cut from the June 16 submission.** If revived: gold-history conditioning for the pilot (isolates per-turn arbitration from error compounding), self-conditioned as ablation; all bootstrap resampling clustered by `conversation_id` because turns are not independent.
- **Contamination note (Limitations section):** FinQA/ConvFinQA predate the training cutoffs of Llama-3.3 and Qwen3; memorization may inflate absolute accuracy for all systems equally. The paper's claims are *policy comparisons under a paired design*, which contamination shifts uniformly; absolute numbers are not the contribution. One paragraph, mandatory.

## 7. Retrieval — Phase C, redefined

*Why changed: v5 orders the right experiments but never defines the decision metric, and runs the decision at n=30 where no decision is statistically possible. v6 defines the metrics, moves the decision offline to n≥200, and — for June 16 — freezes old BM25 and converts the table/hybrid story into a measured negative ablation.*

### 7.1 Retrieval-only metrics (offline, zero API cost, FinQA dev n≥200)

For each instance, extract gold operand values from `gold_program` (e.g., `subtract(5829, 606)` → {5829, 606}), scale-normalized:

- `gold_inds_in_corpus_rate` — fraction of gold evidence lines that survive chunking into the retrievable inventory at all. **Computed first.** If this is low, the bug is the chunker/table linearizer, and no ranker change can fix it.
- `gold_inds_retrieved@k` — gold `gold_inds` lines present in the top-k pack.
- `operand_recall@k` — fraction of gold operand values present (string- or value-matched after scale normalization) in the pack.
- `all_operands_present@k` — binary; the metric that matters, because a computed answer needs **all** operands. This is the primary Phase C decision metric.
- `unit_context_present@k`, `period_present@k`.

**Decision gate:** a retrieval variant may replace old BM25 only if `all_operands_present@8` improves with a paired bootstrap CI excluding zero at n≥200, **and** a subsequent live FinQA-100 run shows `supported_accuracy` and `evidence_supported_rate` non-inferior. FinQA-30 live runs are smoke tests for crashes and schema validity only — they are barred from appearing in any comparison table.

### 7.2 Diagnosis protocol for the current 0.067–0.10 supported accuracy

Run the decomposition on the existing FinQA-30 logs before anything else (zero API cost):

1. `numeric_accuracy` alone — if ≥0.30 while supported ≈0.07, the bottleneck is citation behavior or evaluator strictness → audit 15 numeric-correct-but-unsupported rows; expect `EVAL_FALSE_NEGATIVE` vs genuine `UNSUPPORTED_FINAL_CLAIM` split to decide.
2. If `numeric_accuracy` is also ≤0.15 under `retrieved_bm25`, run `gold_inds_in_corpus_rate` — FinQA corpora are single-document excerpts (tens of chunks); BM25 recall should be high there. Low recall on so small a corpus means the chunker is destroying tables, which is exactly what C3.3's table-block format targets — but verify before building.
3. Sanity ceiling: run the same 30 under `oracle_gold`. If supported accuracy is still <0.4 with perfect evidence, the problem is generation/prompt or evaluator, and **no retrieval work is justified at all.**

This three-step decomposition replaces v5's "Phase C v3 required" conclusion, which presumed retrieval was the bottleneck without isolating it.

### 7.3 Phase C v3 component list (retained for post-deadline work)
v5's C3.1–C3.6 (paired diagnostics, hybrid packing with old-BM25 retention, table-block format with neighbor rows, multi-query retrieval, coverage-feature reranking, retrieval-only eval) are all retained unchanged — they are good engineering. Only their *position* changes: after June 16, gated by §7.1's decision rule.

## 8. Gating and Arbitration — Phase D, redesigned

*Why changed: v5's weighted score `C = α·value_mismatch + β·unit_mismatch + …` has eight free weights, no training signal, and no defined procedure for setting them. A reviewer's first question — "why these weights?" — has no answer. The fix costs one full-arbitration pass over dev and converts the gate into a supervised, bracketable object.*

### 8.1 Counterfactual labeling (the core move)

Run **full arbitration once over the entire dev split** (FinQA-dev sample n≈150–200, FinanceBench-dev 50; both families). For every row you now know the counterfactual:

```
label(row) = RESCUE  if arbitration flips automatic_supported_correct 0→1
           = HARM    if it flips 1→0
           = NEUTRAL otherwise
```

Artifacts: `gate_counterfactuals.csv`. Three objects fall out for free:

- **Oracle gate (ceiling):** escalate exactly the RESCUE rows. Defines the maximum achievable gain at minimum budget.
- **Random budget-matched (floor):** v5 already required it; retained.
- **Headline metric — oracle capture:** `(CONFAB supported gain over no-arbitration) / (oracle gain)` at CONFAB's realized escalation budget. The paper's key figure plots oracle capture vs budget for CONFAB, random, and confidence-only routing.

### 8.2 Gate model

Primary: L2-regularized logistic regression on the 13 conflict features predicting escalation value; with thin dev data (n≈300–400 rows across families), fit `P(RESCUE)` and `P(HARM)` and escalate when `P(RESCUE) − κ·P(HARM) > θ`, κ=1.5 (harm-averse; a financial-QA harm is worse than a missed rescue). 5-fold CV on dev; coefficients frozen before any test row is generated.
Fallback if dev is too thin for stable coefficients: keep v5's hand-weighted score but **sweep τ on dev against the counterfactual labels and report the full escalation–quality curve**, not a point. Either way the bracket (oracle/random) is reported.

### 8.3 Hard-escalation rules (v5 list + one addition)

v5's seven rules retained. Added: **both answers agree AND both fail automatic evidence support** → escalate with an evidence-recheck arbitrator instruction. Rationale: v5's own conflict taxonomy names "wrong agreement"; agreement on unsupported answers is the highest-risk silent failure in financial QA and disagreement-only gates are blind to it by construction.

### 8.4 Tie-break when not escalating
Defined in S8b (§3). Logged per row.

### 8.5 Tuning hygiene
Dev-only tuning (v5 Rule 5 retained). The gate is frozen — coefficients, κ, θ, hard rules — in a versioned config (`gate_v6_frozen.json`) before the first test-split API call.

### 8.6 Cost model (closed form — resolves the v5/v1 inconsistency)

Let `T_A` = tokens per answerer call, `r = T_arb / T_A` (arbitrator sees question + evidence + two structured answers; empirically r ∈ [1.5, 2.0]), `e` = escalation rate.

```
single_rag        : T_A
self_consistency_3: 3·T_A
CONFAB            : (2 + e·r)·T_A
full_arbitration  : (2 + r)·T_A
savings vs full   : (1 − e)·r / (2 + r)
```

| r \ e | 0.20 | 0.35 | 0.45 |
|------|------|------|------|
| 1.5  | 34.3% | 27.9% | 23.6% |
| 2.0  | 40.0% | 32.5% | 27.5% |

Consequence: v1's GO bar "≥35% token savings vs full arbitration" is **unreachable** at v5's upper escalation target (45%) for any realistic r. v6 GO (§12) therefore states savings ≥25% at the chosen operating point, with the Pareto curve as the primary object — a defensible bar that the arithmetic actually permits.

## 9. Systems and Baselines

*Why changed: two baselines a reviewer will demand were missing or optional.*

Required:
1. `single_rag`
2. `self_check`
3. `self_consistency_k3` — **new.** k=3 samples at temperature 0.7 from the primary family, majority vote on canonicalized `value_base`; ties broken by evidence-support then confidence. Cost 3·T_A sits between CONFAB and full arbitration. Reason: Smit et al. (ICML 2024) report multi-agent debate frequently fails to beat self-consistency; without this baseline, "two agents + arbitrator beats one agent" is unfalsifiable against the cheaper alternative.
4. `confidence_only_routing` — **promoted to required.** Escalate iff min(conf_A, conf_B) < c or |conf_A − conf_B| > g, c/g dev-tuned. This is the standard cascade baseline (FrugalGPT, Chen et al. 2023); CONFAB's 13-feature gate must beat it to justify its existence.
5. `random_budget_matched` (v5, retained)
6. `full_arbitration`
7. `confab_llama`, `confab_qwen`, `cross_family_confab`

Cross-family integrity requirements (replaces "optional Qwen arbitrator ablation"):
- If **any** cross-family claim appears in the paper, both arbitrator families must be run on the escalated subset, and an **arbitrator-preference table** is mandatory: `P(arbitrator selects same-family answer | A correct only, B correct only, both, neither)`, computed from existing logs at zero extra cost. Self-preference in LLM judges is documented (Panickssery et al. 2024); the table either clears the confound or becomes a finding.
- Cost-unit caveat: Llama-3.3-70B is dense; Qwen3-Next-80B-A3B is MoE with ~3.9B active parameters — a token is not a FLOP is not a dollar across families. Report tokens as the primary cost unit, add published NIM per-token prices if available, and state the caveat in one sentence.

## 10. Metrics and Statistical Reporting

*Why changed: v5's stats section is the strongest part of the document (paired McNemar + Holm + bootstrap + CPSC-null handling — keep all of it). What it lacks is power awareness and abstention/coverage accounting.*

Additions to v5's metric list:
- The **decomposition triplet** everywhere: `numeric_accuracy`, `evidence_supported_rate`, `P(supported | numeric_correct)`.
- `abstain_rate`; supported accuracy reported both on the answered subset and overall (abstain counted as wrong). Two columns; prevents abstention gaming.
- `oracle_capture` (§8.1), `order_swap_rate` (§5), arbitrator-preference table (§9).
- ICER vs single RAG: `(cost_sys − cost_single) / (supported_sys − supported_single)` — the literal deployment question: marginal tokens per additional supported-correct answer.

**Power table (printed in the appendix, used for planning):**

| n | Wilson 95% CI at p̂=0.10 | Detectable paired Δ (≈80% power, McNemar) |
|---|---|---|
| 30 | [0.035, 0.256] | nothing < ~25–30 pts — smoke only |
| 100 | [0.055, 0.174] | ~12–15 pts |
| 200 | [0.063, 0.155] | ~8–10 pts |
| 500 | [0.076, 0.130] | ~5 pts |

Planning consequence: 5-point claims require the main run (n≈500+/dataset); the June 16 pilot at n=100–150/dataset supports only large effects and the diagnostic narrative — which is consistent with Paper N, not Paper P.

Decoding, model snapshots, and run dates are reported in the paper (reproducibility requirement in the CFP's evaluation criteria).

## 11. Manual Audit

*Why changed: one addition — blinding. Everything else in v5 §11 (strata, labels, κ on ≥50 rows) is retained.*

- **Blind the auditor to system identity:** audit rows are shuffled and stripped of system/family columns before annotation; the join key is restored after labeling. Confirmation bias toward one's own system is the textbook failure of self-audit, and blinding costs one script.
- June 16 budget: 100–120 rows, stratified per v5; single annotator (Pushkar) blinded, second annotator on 50 rows if a co-author has bandwidth; report κ or percent agreement either way, and say plainly in Limitations if it is single-annotator.

## 12. GO/NO-GO v2

*Why changed: criteria rewritten so they are mutually consistent (§8.6) and decidable at the available n (§10).*

- **Phase C GO (post-deadline track):** `all_operands_present@8` paired improvement, CI excluding zero, n≥200 offline; then live FinQA-100 non-inferiority on supported accuracy and evidence-supported rate; rescues ≥ harms in the paired file.
- **Phase D GO:** realized escalation meaningfully below 1.0 (target band 20–45% retained); CONFAB strictly above `random_budget_matched` **and** `confidence_only_routing` on the escalation–quality curve (paired, CI-backed); oracle capture ≥ 50% at the operating point; manual audit confirms rescues real, harms controlled.
- **Paper N GO (June 16):** pilot complete on FinanceBench-100-test + FinQA-150-test; decomposition triplet computed; 100+ audited rows; error taxonomy populated; rescue/harm accounting for full arbitration vs CONFAB at whatever the gate yields. The paper's value is the measured lesson, not a win.
- **Paper NO-GO:** evaluator unreliable on audit (auto–manual agreement < ~80% on supported correctness); or audit reveals evaluator artifacts driving the headline gap. Then nothing is submittable — fix the evaluator first.

## 13. Paper Structure (6-page Industry format)

*Why changed: v5's 7-table/5-figure inventory does not fit 6 pages. Cut list below; everything cut goes to the appendix (reviewers are not obliged to read it — the body must stand alone).*

Body: T1 main quality/cost table (systems × {numeric acc, supported acc, evidence-supported rate, abstain rate, tokens, escalation}); T2 rescue/harm/net per system; T3 audit error taxonomy. F1 Pareto (supported accuracy vs tokens, all systems); F2 oracle-capture vs budget (CONFAB / random / confidence-only). Appendix: threshold sweep, retrieval ablation, arbitrator-bias table, per-dataset splits, power table, prompts.
Mandatory sections: **Limitations** (desk-reject without it) — contamination, oracle_gold on FinanceBench, single-annotator audit if applicable, pilot-scale n, verbalized-confidence caveat. Anonymized repo link (Anonymous GitHub), no Drive links, no author-revealing artifacts in screenshots.

## 14. Related Work — additions to v5's list

All v5 citations retained (FinanceBench, FinQA, ConvFinQA, MAD arXiv:2305.19118, Self-Refine arXiv:2303.17651, MARCH arXiv:2603.24579, financial multi-agent benchmark arXiv:2603.22651 — the last two are <3 months old, hence formally *contemporaneous* under the CFP's citation policy: cite, no experimental comparison required). Add:

- Du et al. 2023, arXiv:2305.14325 — the other canonical multi-agent debate paper.
- Wang et al. 2023, ICLR, arXiv:2203.11171 — self-consistency (baseline §9).
- Smit et al. 2024, ICML, arXiv:2311.17371 — MAD vs self-consistency; the paper that makes `self_consistency_k3` non-optional.
- Chen et al. 2023, arXiv:2305.05176 (FrugalGPT) and Ong et al. 2024, arXiv:2406.18665 (RouteLLM) — LLM cascades/routing; CONFAB's gate is a cascade trigger, position it there.
- Zheng et al. 2023, arXiv:2306.05685; Wang et al. 2023, arXiv:2305.17926; Panickssery et al. 2024, arXiv:2404.13076 — judge position/self-preference bias; grounds §5 and §9.
- Tian et al. 2023, arXiv:2305.14975; Xiong et al. 2024, arXiv:2306.13063 — verbalized-confidence calibration; grounds the tie-break ordering and confidence-routing baseline.
- Kamath et al. 2020, ACL, arXiv:2006.09462 — selective prediction; grounds abstention accounting.
- Verify the two 2603.* arXiv IDs resolve before submission; a hallucinated citation is grounds for desk rejection under the 2026 integrity policy.

# PART III — EXECUTION

## 15. Day-by-day to June 16 (Paper N path)

*Each day has a hard exit criterion; missing two exits in a row triggers the fallback (§16).*

- **D-6, Jun 10 (today):** Freeze: retrieval = old BM25; schema v2 normalizer + unit tests; decoding params; guided-JSON gen mode verified on 5-row smoke per family. Run §7.2 decomposition on existing FinQA-30 logs + the 30-row `oracle_gold` ceiling check. **Exit: you know whether the bottleneck is retrieval, generation, or evaluator.**
- **D-5, Jun 11:** Dev counterfactual pass: full arbitration over FinQA-dev-150 + FinanceBench-dev-50, both families (heaviest API day). Fit/tune gate on counterfactuals; freeze `gate_v6_frozen.json`. **Exit: gate frozen, oracle/random brackets computed on dev.**
- **D-4, Jun 12:** Test runs: FinanceBench-test-100 (oracle_gold) + FinQA-test-150, all required systems. Automatic eval + paired stats. **Exit: `summary.csv`, paired files, audit queue built.**
- **D-3, Jun 13:** Blinded manual audit, 100–120 rows. **Exit: taxonomy table populated; auto–manual agreement computed.**
- **D-2, Jun 14:** Tables T1–T3, figures F1–F2; draft §1–4 of the paper.
- **D-1, Jun 15:** Full draft, Limitations, anonymized repo, co-author pass, SUI cross-citation compliance check.
- **D-0, Jun 16:** Buffer + submit before AoE.

API-volume sanity: ≈(200 dev × 2 fam × 3 calls) + (250 test × ~9 system-variants × ~2.3 calls avg) ≈ 6–7k calls. Confirm NIM rate limits/credits on D-6; if short, cut FinQA-test to 100 and drop `self_consistency_k3` to one family — log every descope.

## 16. Fallback (skip June 16)

If D-6 reveals the evaluator is the bottleneck (§7.2 step 3 fails), or two daily exits are missed: stop, target FinNLP@EMNLP 2026 / ARR July, and execute the full v6 plan in order — §7.2 diagnosis → Phase C v3 under §7.1's decision rule → §8 gate with counterfactuals → main run at n≥500/dataset → Paper P. The same document governs both paths; only the calendar differs.

## 17. Risk register

| Risk | Detection | Mitigation |
|---|---|---|
| Evaluator false negatives drive the headline gap | auto–manual agreement <80% on audited rows | Paper NO-GO; fix evaluator; this risk is why audit precedes writing |
| NIM rate limits / silent model updates | per-row snapshot string + timestamp diffs | pinned snapshots; descope ladder in §15 |
| Qwen guided-JSON unsupported on endpoint | D-6 5-row smoke | fall back to json_object mode; log gen_mode; report per-mode validity |
| Gate overfits thin dev data | CV variance across folds | fallback to hand-weights + swept τ; brackets reported regardless |
| Cross-family claim collapses under bias table | arbitrator-preference table skewed | demote to same-family claims; report bias as a finding (C3) |
| Both papers (SUI, CONFAB) flagged for group overlap | CFP multiple-submission policy | mutual citation + anonymized PDFs in supplementary, done on D-1 |
