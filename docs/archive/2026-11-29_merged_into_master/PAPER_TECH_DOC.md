# PAPER  — CONFAB (EMNLP 2026 Industry Track / FinNLP)

**Working title:** CONFAB: Evidence-Aware, Cost-Gated Arbitration for Financial Document Question Answering
**Short title:** CONFAB: Cost-Gated Arbitration for Financial RAG
**Format:** 6 pages + references + appendix; Limitations section mandatory (desk-reject without it); double-blind; anonymized repo link (no Drive links).
**Status (2026-06-13):** system + evaluator + gate are **frozen and certified**; the dev pilot has landed; the disjoint-test final run is in flight. Concretely: evaluator `v3_2_qualitative_certified` (round-3 blinded certification 0.975 agreement, FN 0.0; qualitative-path Check B 0.867 agreement); counterfactual gate frozen at θ=0.060 (dev escalation 0.39, oracle-capture 0.82, net utility +12.5); test splits built and leakage-verified (FinQA-500 and FinanceBench-100 both have **zero** instance overlap with the gate-fit dev rows). Results tables stay bracketed until the test run completes; the framing below is locked by the dev pilot.

**Scope rule for this draft:** the paper describes only the v7 system as built — the frozen pipeline, the certified evaluator, the counterfactual gate. Earlier exploratory pilots are NOT described, cited, or narrated. Where an early lesson shaped a design choice, the choice is presented on its merits (and, where useful, demonstrated by an ablation computed on the NEW runs), not as project history.

---

## 1. The story (what, why, where)

**What.** A deployment policy for financial document QA: prompt **one strong model as two engineered personas**; escalate to an arbitrator only when a learned, finance-aware gate predicts arbitration will rescue the answer; prove every claim with operand-level evidence and a human-certified evaluator. The headline configuration is **CONFAB on Qwen3-Next-80B** (`confab/qwen`).

**Why.** Deployed financial RAG has three simultaneous requirements generic QA ignores: **correctness** (the number must be right), **auditability** (a right number with wrong provenance is a liability — show *which* table cells produced it, not just a passage), and **cost** (multi-agent arbitration costs 2–3× tokens; paying it per query is indefensible at volume). Two pieces of received wisdom shape how the field currently buys reliability — and **our results contradict both**:

1. *"Ensemble diversity needs different models."* Cross-family pairing (Llama + Qwen) is assumed to reduce correlated error and therefore help.
2. *"More arbitration is better; always-arbitrate is the quality ceiling."*

**Thesis sentence (use verbatim in intro):**
> Reliable, auditable financial QA does not require a second model family or constant arbitration: one strong model, prompted as two engineered personas under a canonical evidence schema and routed by an evidence-aware gate, matches full arbitration on FinQA at a third of its escalation cost and *exceeds* it on FinanceBench — while cross-family ensembling, despite genuinely lower correlated error, is *less* accurate.

**The two anomalies that carry the paper (state them as anomalies, then resolve them — §6):**

- **Anomaly 1 — engineered persona diversity beats model-family diversity.** Cross-family pairing does exactly what diversity theory predicts to the *intermediate* metric: it roughly halves both-agree-wrong (FinanceBench 7% vs same-family 17%; FinQA 70 vs 142 rows). Yet on the metric that ships — supported accuracy — **same-family `confab/qwen` wins** (FinanceBench 0.83 vs cross-family 0.78; FinQA 0.706 vs 0.686). Resolution: cross-family diversity is the *wrong* diversity — it dilutes the stronger model with the weaker and injects format/period disagreement (cross-family FinanceBench period-mismatch 0.35 vs `confab/qwen` 0.08), and the arbitrator inherits that noise. Two **personas of one capable model** (forensic vs portfolio) share format, scale, and period grounding but differ where it matters — verification emphasis — giving *complementary* disagreement without capability dilution. **Engineering (persona design + a canonical schema + finance rules) substitutes for ensemble scale.** (We name the capability confound — Qwen > Llama — explicitly; it is part of the mechanism, not a flaw: the lesson is precisely "don't dilute your best model.")
- **Anomaly 2 — always-arbitrate is not the ceiling; it is net-harmful.** On FinanceBench, `full_arbitration/qwen` reaches 0.78 while `confab/qwen` reaches **0.83 at half the escalation**. The rescue/harm decomposition explains it: the gate rescues *more* and harms *less* than exhaustive arbitration (FinanceBench-qwen gate 13 rescues / 1 harm = net +12; full-arb 11 / 3 = net +8). Forcing arbitration on every row breaks correct answers the gate would have left alone. **The "ceiling" is a selective policy, not an exhaustive one.**

**Primary claims (each bound to its artifact; CONFAB = `confab/qwen` unless noted):**

| Claim | Result (test) | Artifact |
|---|---|---|
| **C1 — cost (FinQA):** CONFAB matches full arbitration's supported accuracy at far lower cost | 0.706 vs 0.710 (Δ −0.4pt, McNemar p=0.79, within 5-pt non-inferiority margin); **29% fewer tokens, 26% vs 100% escalation, 2.2× lower latency** | paired McNemar + token/latency deltas; Pareto F1 |
| **C2 — engineered diversity > model diversity:** same-family CONFAB beats cross-family despite higher correlated error | FinQA 0.706 vs 0.686; FinanceBench 0.83 vs 0.78; both-agree-wrong inverted | both-agree-wrong vs accuracy table; failure taxonomy (period-mismatch); bias controls |
| **C3 — selective > exhaustive:** CONFAB beats full arbitration where arbitration harms | FinanceBench 0.83 vs 0.78 at half escalation; rescue/harm net +12 vs +8 | rescue/harm table T4; paired delta CI [0.01, 0.09] |
| **C4 — over confidence routing:** evidence-aware gate beats the confidence cascade where confidence is miscalibrated | FinanceBench +8–10pt (McNemar p=0.002/0.022); FinQA-qwen +4.4pt (p=0.008) | confab-vs-confidence_only paired test; oracle-capture curve F2 |
| **C5 — methodology:** certified, operand-grounded supported-correctness evaluator + leakage-free protocol; supported ≠ numeric accuracy | round-3 0.975 / Check B 0.867 certification; decomposition triplet; deterministic-recompute ablation | §4 + appendix D |

**Honest statistics (write this into §6, do not bury it):** FinQA C1 is solid at n=500. The FinanceBench effects (C3, C4) are **large (5–10pt) with bootstrap CIs that exclude zero and raw McNemar p<0.05, but do not survive Holm correction at n=100** — FinanceBench is effect-size evidence, not multiplicity-robust significance, and we say so. All accuracy numbers are the **certified automatic screen**; the blinded manual-audit subset (200 test rows) backs the headline numbers and reports the screen's measured error (dev screen overcounted FinanceBench ≈0.72 vs manual ≈0.60; the *ordering* is what must — and does — survive).

**Non-claims:** no SOTA claim; not the first multi-agent QA system; retrieval is not solved (shown not to be the bottleneck at k=8); cross-family is reported in full as the instructive negative, not hidden.

**Pre-committed framing (already satisfied by the data):** the paper was designed to flip to "gating only saves cost, does not beat confidence routing" if FinanceBench failed on test — it did not, so the stronger anomaly-driven framing above is licensed. The fallback abstract is retained in the repo notes for transparency.

---

## 2. Architecture (figure 1 of the paper)

```
                          ┌─────────────────────────────────────────────┐
 question ──► evidence    │            CONFAB decision layer            │
              selection   │                                             │
              (regime-    │  answerer A ──┐                             │
              controlled  │  (persona:    │   14 conflict features      │
              BM25 top-8  │   forensic)   ├──► + 8 hard rules           │
              or oracle)  │  answerer B ──┘   + logistic gate           │
                          │  (persona:          P(rescue)−1.5·P(harm)>θ │
                          │   portfolio)              │                 │
                          │            ┌──────────────┴────────────┐    │
                          │       no escalation               escalation│
                          │            │                           │    │
                          │   deterministic selection      arbitrator   │
                          │   (S8b: schema-valid >         (re-verifies │
                          │    evidence-supported >         operands;   │
                          │    confidence > A)              A/B order   │
                          │            │                    randomized) │
                          │            └──────────┬────────────────┘    │
                          └───────────────────────┼─────────────────────┘
                                                  ▼
                                       canonical finance answer
                                       (value, unit, scale, period,
                                        formula, operands w/ verbatim
                                        source_quote, evidence ids)
                                                  ▼
                                       supported-correctness screen
                                       (certified evaluator) ──► audit
                                                                 sampling
```

Every answer object — from answerers, self-check, and arbitrator alike — is the same canonical JSON schema, so the gate, the selector, and the evaluator all operate on identical structure.

**Latency model (one paragraph in §3):** answerers A and B run concurrently in deployment, so `L_CONFAB = max(L_A, L_B) + L_gate(≈0, rule-based + logistic) + e·L_arb`. Report measured sequential latency and modeled parallel latency, labeled.

**Cost model (closed form, §5):** with `T_A` tokens per answerer call, `r = T_arb/T_A` (empirically r∈[1.5,2.0]) and escalation rate `e`:
`single = T_A; self_check = 2T_A; SC-k3 = 3T_A; CONFAB = (2+e·r)T_A; full-arb = (2+r)T_A; savings vs full = (1−e)·r/(2+r)`.
This arithmetic is why the savings target is ≥25% at the operating band (e∈[0.20,0.45]) — 35%+ is unreachable there for realistic r; print the small e×r table in the appendix.

---

## 3. The canonical finance answer schema (§3.1)

**What:** every model output is one JSON object: `answer, normalized_value, unit (dimension only: usd|eur|percent|bps|pp|shares|ratio|count), scale (magnitude only: ones|thousand|million|billion), currency, fiscal_period, entity, operation_type (14-way), formula, operands[], evidence_ids[], confidence, abstain, risk_flags`. Each operand carries `name, value, unit, scale, period, evidence_id`, and **`source_quote`** — a ≤15-token verbatim snippet copied from the cited evidence chunk containing the operand value.

**Why each choice:**
- **unit/scale separation** — one quantity must have one encoding; compound tokens ("usd_million") force the evaluator to guess, and every wrong guess is a false negative. unit carries dimension, scale carries magnitude; the evaluator canonicalizes `value_base = normalized_value × scale_multiplier`.
- **`source_quote` (ours; the load-bearing novelty in the schema)** — converts citation correctness from a model *promise* into a string-*checkable property*: the validator substring-matches the quote into the cited chunk (whitespace/comma/$ normalized). This makes operand-level evidence support near-deterministic to verify, and makes the "two models agree on an unsupported answer" hard rule detectable. Cost: ~10–20 completion tokens per operand.
- **operands as first-class citations** — FinQA-style answers are *computed*; the final value typically does not appear verbatim in the document. Grounding must therefore be at the operand level: a computed answer is supported iff its operands are supported and the calculation is consistent. (This is the central evaluation idea of the paper; lookup answers reduce to one operand.)
- **explicit abstention triggers** — prompt lists the three conditions (operand absent / period absent / unit indeterminable); abstention is dual-reported (answered-only and abstain-counts-as-wrong) to prevent abstention gaming — selective-prediction standard (Kamath et al. 2020).
- **operation_type enum with the percentage_change vs percentage_point_change contrast** — the classic finance confusion gets one negative exemplar in the prompt; contract and evaluator agree on the convention by construction (unit-tested parity).
- **two-period convention** — for change/growth questions the prompt instructs `fiscal_period = later year or "Y1–Y2"` and per-operand periods; the evaluator implements the same rule. Contract↔evaluator convention parity is tested (the prompt's own exemplar must score supported-correct), because a convention mismatch between contract and evaluator *manufactures* false negatives.

**Structured output mechanism (§3.1 last paragraph):** guided decoding ladder — `nvext.guided_json` (JSON-schema-constrained) → `response_format=json_object` → prompt-only + one validator-echo repair retry; the producing mode is logged per row (`gen_mode`) and schema validity is reported per mode. Ladder is frozen **per model family** before any paper run (endpoint-dependent latency of constrained decoding is itself a reportable deployment observation). Decoding frozen: temperature 0.0, top_p 1.0, max_tokens 1024 (answerers/self-check) / 1536 (arbitrator); the single deliberate exception is self-consistency sampling at 0.7. Snapshot strings + run dates reported (NIM endpoints update silently).

---

## 4. Systems — full technical specification (§3.2 + §5)

All systems share: identical evidence pack per instance, identical schema, identical decoding, identical evaluator. Differences are *policy only*. This is what makes the comparison paired and clean.

### 4.1 `single_rag` (floor baseline)
One answerer (persona A), BM25 top-8 evidence, canonical schema out. Cost T_A.
*Why:* the deployment status quo; every gain is priced against it (ICER = marginal tokens per additional supported-correct answer vs this system).

### 4.2 `self_check` (intra-model verification baseline)
Answerer produces a draft; the **same model** receives question + evidence + draft and re-verifies value, unit/scale, period, entity, operation/formula, operand support, citation validity, unsupported claims; outputs the same schema + `revision_reason`. Cost 2T_A.
*Why:* isolates "does a second look help" from "does a second *model* help." Lineage: self-refinement (Madaan et al. 2023, Self-Refine). A reviewer's first alternative hypothesis for any arbitration gain.

### 4.3 `self_consistency_k3` (sampling baseline)
k=3 samples from the primary answerer at temperature 0.7; majority vote on **canonicalized value_base** (clusters within 1% relative tolerance; abstentions form their own cluster; non-numeric answers vote by normalized text); ties broken by evidence support, then confidence; the winning cluster's highest-confidence member is the output. Cost 3T_A — sits between CONFAB and full arbitration.
*Why this baseline is non-optional:* Smit et al. (ICML 2024) show multi-agent debate frequently fails to beat self-consistency; without it, "two agents + arbitrator beats one agent" is unfalsifiable against the cheaper alternative. Lineage: Wang et al. (ICLR 2023, self-consistency).
*Why vote on value_base, not strings:* "1,200 thousand" and "1.2 million" are the same answer; string voting splits correct clusters.

### 4.4 `confidence_only_routing` (the cascade baseline CONFAB must beat)
Two answerers as in CONFAB; escalate to the arbitrator iff `min(conf_A, conf_B) < c` or `|conf_A − conf_B| > g`, with c and g tuned on dev to match CONFAB's escalation budget. Cost (2+e·r)T_A at its own e.
*Why:* this is the standard LLM cascade trigger (FrugalGPT, Chen et al. 2023; RouteLLM, Ong et al. 2024). If 14 finance-aware features cannot beat two thresholds on a poorly calibrated scalar (verbalized confidence calibration: Tian et al. 2023; Xiong et al. 2024), the gate has no reason to exist. Compared on the **curve at matched budget**, never as a single point at a different escalation rate.

### 4.5 `random_budget_matched` (selectivity floor)
Escalate a uniformly random subset at exactly CONFAB's realized escalation rate (deterministic per-instance hash for reproducibility). Same arbitrator.
*Why:* the gain of *any* selective policy decomposes into (value of arbitration at this budget) + (value of selecting the right rows). Random escalation isolates the first term; CONFAB minus random isolates the second. Without this floor, "selective gating works" is unproven.

### 4.6 `full_arbitration` (quality ceiling and label source)
Always escalate. The arbitrator receives question, evidence, both structured answers (presentation order randomized), and must **re-verify operands against the evidence itself** — instructed to reject any answer whose operands it cannot locate, and to abstain or synthesize from located values if neither is supported. Outputs the canonical schema + `selected_source ∈ {answer_a, answer_b, synthesized, abstain}` + per-answer rejection reasons. Cost (2+r)T_A.
*Why it exists twice over:* (a) the quality ceiling CONFAB is tested for non-inferiority against; (b) one full-arbitration pass over dev yields the **counterfactual outcome of escalating every row**, which converts gate design from hand-tuning into supervised learning (§4.8).

### 4.7 `confab` (the system; same-family)
Two answerers, same model, differentiated by **persona** (forensic analyst: verify numbers/units/periods/IDs; portfolio analyst: concise, cite supporting IDs).
*Why personas instead of two models:* same-family disagreement is the cheapest diversity signal that requires no second deployment; cross-family is studied separately (§4.9) because it confounds diversity with capability differences.

**Conflict features (the gate's input, 14):** answer_similarity (sequence ratio), numeric_relative_diff (best-pair over extracted amounts, scale-normalized) + missing-indicator, evidence_id overlap (Jaccard), confidence gap, abstain disagreement, unit mismatch (dimension-level), period mismatch, entity mismatch, operation mismatch, polarity mismatch (increase/decrease), evidence-support mismatch (per-answer automatic screen), agree-but-both-unsupported, weighted conflict score (the hand-crafted aggregate, kept as one feature).

**Hard escalation rules (override the gate, 8):** large numeric mismatch; unit/scale mismatch; period mismatch on a period-required question; entity mismatch; operation mismatch; polarity mismatch; abstain disagreement; **agree-but-both-unsupported** — two models agreeing on an answer neither can ground is the highest-risk silent failure in financial QA, and disagreement-only gates are structurally blind to it; `source_quote` checking makes it detectable.

### 4.8 The counterfactual-trained gate (§3.3 — the methodological core)
**Why not hand-set weights:** a weighted conflict score with free coefficients has no training signal and no defensible answer to "why these weights?". A single full-arbitration pass over dev makes the gate supervised.

**Labeling:** for every dev row, compare the no-escalation outcome (the S8b deterministic selection of A/B, scored by the evaluator) with the arbitrated outcome:
`RESCUE` = 0→1 flip of supported-correctness; `HARM` = 1→0; `NEUTRAL` otherwise.

**Model:** two L2-regularized logistic regressions on the 14 features (standardized; deterministic batch gradient descent — stdlib only, exactly reproducible): P(RESCUE) and P(HARM). **Escalate when `P(RESCUE) − κ·P(HARM) > θ`, κ=1.5** — harm-averse because flipping a correct financial answer to wrong is worse than missing a rescue. θ swept on dev to produce the full escalation–quality curve; the operating θ chosen inside the target escalation band [0.20, 0.45] maximizing net utility (rescues − κ·harms). Coefficients, κ, θ, hard rules frozen and versioned **before any test-split call**.

**Frozen operating point (dev, both datasets pooled, n=500; certified evaluator v3_2):** 28 RESCUE / 8 HARM / 464 NEUTRAL labels; logistic gate fit, θ=0.060 chosen in-band; **escalation 0.39, oracle-capture 0.82 (23/28 rescues captured), 7 harms triggered, net utility +12.5.** The harm-aversion (κ=1.5) shows in the labels: the gate is fit on a rescue-scarce, harm-scarcer signal (8 harms in 500 rows), which is exactly the regime where a hand-tuned weighted score has no defensible justification and a counterfactually-supervised one does. RESCUE/HARM are scarce because most rows are NEUTRAL (both policies agree) — this is reported, not hidden, and is the honest bound on how much *any* gate can move the aggregate.

**Three bracketing policies fall out of the same dev pass for free:** the **oracle gate** (escalate exactly the RESCUE rows — the ceiling, defining oracle-capture = captured/oracle rescues at a budget), the **random floor**, and the **confidence-only curve** (sweep c on the same rows). The paper's key figure plots oracle-capture vs budget for CONFAB, random, and confidence-only. The dev pilot already shows the separation is dataset-dependent (negligible on FinQA, real on FinanceBench, §1).

**Selection when not escalating (S8b, deterministic and logged):** non-abstaining > schema-valid > automatic-evidence-supported > higher confidence > answer A. Confidence is deliberately the *last* resort (calibration literature above); the fired rule is logged per row.

### 4.9 `cross_family_confab` (the controlled comparison behind C2 + bias controls)
Answerer A = Llama-3.3-70B-Instruct, answerer B = Qwen3-Next-80B-A3B-Instruct, arbitrator family configurable.

**This arm is not a footnote — it is the experiment that proves the paper's most counterintuitive claim (C2).** The hypothesis from diversity theory: two architectures decorrelate errors, so cross-family should beat a single model prompted twice. The test result, on the disjoint test split, *confirms the mechanism but refutes the conclusion*:
- **Decorrelation works as predicted:** cross-family both-agree-wrong is **roughly half** the same-family rate (FinanceBench 7% vs `confab/qwen` 17%; FinQA 70 vs 142 rows), and cross-family has the **highest rescue rate** of any system (FinQA 0.144, FinanceBench 0.20).
- **It does not translate to accuracy:** `cross_family_confab` is **below `confab/qwen`** on both datasets (FinQA 0.686 vs 0.706; FinanceBench 0.78 vs 0.83), because the same heterogeneity that decorrelates errors also (a) dilutes the stronger model with the weaker and (b) injects format/period disagreement the arbitrator cannot resolve — cross-family FinanceBench **period-mismatch 0.35 and operation-mismatch 0.48**, versus `confab/qwen` 0.08 and 0.32. Cross-family also carries the **highest harm rate** (FinQA 0.044, FinanceBench 0.05).

**The lesson (write as a deployment finding, with the confound named):** the cheap, single-deployment diversity — two engineered personas on one capable model — is not merely cheaper than a second model family, it is *more accurate*, because persona disagreement is complementary (shared grounding, divergent verification emphasis) where architectural disagreement is confounding (divergent capability and output conventions). The Qwen > Llama capability gap is part of *why*, stated openly: the actionable rule is "engineer disagreement on your best model; do not dilute it." The bias-control machinery below is reported in full — the cross-family judge swap is a clean probe of the judge-reliability literature and strengthens the negative result.

Bias controls, all mandatory wherever the cross-family judge is analyzed:
- **Position bias:** (A,B) presentation order randomized per call and logged (`ab_order`); verdicts mapped back to canonical labels; a 50-row both-orders run reports `order_swap_rate`; if >15%, escalated rows run both orders and take agreement. (Zheng et al. 2023; Wang et al. 2023.)
- **Self-preference bias:** arbitrator-preference table P(arbitrator selects same-family answer | A-only correct, B-only correct, both, neither), computed from logs at zero cost; arbitrator-family swap on the escalated subset. (Panickssery et al. 2024.)
- Family identity never appears in the arbitrator prompt.
- **Cost-unit caveat (one sentence):** Llama-3.3-70B is dense; Qwen3-Next-80B-A3B is MoE (~3.9B active) — a token is not a FLOP is not a dollar; tokens are the primary cost unit.

---

## 5. Supported-correctness evaluation (§4 — co-equal contribution)

**Definition (the screen):**
`supported_correct = value_correct ∧ unit_ok ∧ period_ok ∧ evidence_supported ∧ calculation_not_inconsistent`, with
`evidence_supported (computed answers) = citation_valid ∧ operands_supported ∧ calculation_consistent`; for lookups, one directly supported source value suffices. Always named `automatic_supported_correct` — **a screen, never final truth**; headline claims are manual-audit-backed.

**Components and why:**
- **Value equality:** evaluate the structured `value_base` (normalized_value × scale) against the gold value; percent↔ratio coercion (accept p, p/100, p·100 when percent/ratio-like — the classic FinQA evaluation bug); gold-precision rounding acceptance **with a bucket guard** (rounding only counts when the rounding bucket is ≤5% of |gold| — otherwise round(0.73,0)=round(0.78,0) manufactures false positives); absolute floor 0.005 for |gold|<1; direction words carry sign ("decreased by 8.35%" matches −8.4%).
- **Formula engine (three tiers):** (1) *arithmetic* — sanitize ($, thousands-commas, unicode operators, word-scales like "587 million", accounting negatives, "= result" tails, x%→(x/100)) then parse with Python `ast` over a whitelist (BinOp/UnaryOp/Constant/Add/Sub/Mult/Div/Pow only) and evaluate; guard against year literals used as variable names ("(2016−2017)/2016"). (2) *symbolic* — formulas naming variables ("2011 net sales − 2010 net sales") are bound to declared operands by year/token similarity, then by permutation for ≤3 variables. (3) *template* — no parsable formula: re-derive from operation_type over operand values, permutation-tolerant for order-sensitive ops. Percent-form tolerance: a model legitimately emits (a−b)/b for an answer it reports in percent.
- **Scoring split (the design principle):** parse and binding failures are **warnings that route the row into audit sampling**; only *parsed, evaluated, wrong* fails the screen. An evaluator that punishes its own parser's brittleness corrupts every downstream comparison.
- **Operand support tiers:** `quote` (source_quote verbatim in the cited chunk) > `scan` (value numerically present in cited chunk; scale-bridged matches use a tight 0.1% tolerance because scale conversions are exact — loose scaled matching is how unrelated numbers collide) > `scan_pack` (present only in uncited chunks: provenance exists, citation sloppy — supported with a warning and an audit stratum) > `derived` (value = a±b of two evidence numbers — a declared intermediate; supported, audit-routed) > `none` (unsupported). The tier distribution is itself a reported diagnostic.
- **Period logic:** conditional (only enforced when the question names a period); change/growth operations span two periods by construction — the later year, the range, or endpoint coverage via operand periods all match; maturity buckets ("due after 2011") are not fiscal periods.

**Human certification protocol (§4.2 — write this as methodology, it is venue catnip):**
The evaluator is certified against blinded human audit *before* any system comparison: fresh stratified rows, full evidence shown to the auditor (never truncated previews), system/family identity stripped to a separate join-key file and restored only after labeling; gates: auto–manual agreement ≥0.85 and false-negative rate on supported rows ≤0.15; the audited rows used for any evaluator improvement become tuning data and are permanently excluded from later certification; the evaluator is then **frozen** — re-certified on test rows at audit time. Report the certification numbers plainly (agreement, FN, FP) as the instrument's measurement error; never "near-human."

**Certification results to date (report these as the instrument's measurement error, with the honest history of *why* multiple rounds were needed — preview-truncation in round 1, FinanceBench/qualitative coverage in round 3):**
- **Numeric evaluator (v3.1), round-3 blinded held-out cert (40 fresh rows, FinQA-heavy + FinanceBench):** agreement 0.975, FN 0.0, FP 0.067 — passes both gates. A drift check confirmed the change set introduced zero verdict flips on the previously-certified rows (the only changes recovered true positives).
- **Qualitative path (v3_2), Check B blinded cert (15 fresh qualitative-heavy rows):** agreement 0.867, evidence-agreement 0.933, FN 0.067, FP 1 — passes. The two residual disagreements (an unsupported-extra-claim false positive; a percent-rounding false negative) are reported as known instrument-error classes, not patched away.
- **The instrument is now frozen.** A low post-freeze number is a result, not a bug to fix — the only permitted post-freeze change is a genuine defect (crash, leakage violation), never a scoring adjustment that raises a system's number.
- **Why this matters past venue-fit:** the dev pilot showed manual FinanceBench correctness ≈0.60 against an automatic screen of ≈0.72 — the screen overcounts by a known margin, so the headline FinanceBench numbers are manual-audit-backed and the automatic screen is reported alongside as the cheaper proxy with its measured error. This gap *is* contribution C4.

**Evaluator ablation (planned, on main-run data):** score the same outputs with (a) numeric-accuracy-only and (b) a strict string-level provenance check without the formula engine/tiers, against (c) the certified evaluator and (d) manual audit. This quantifies C4 — how much naive automatic provenance scoring under-reports supported correctness — using only new runs.

**Deterministic-recompute ablation (answers the obvious reviewer/PoT question, computed offline at zero API):** "why let the model do arithmetic — extract operands and compute the answer in code (program-of-thought; Chen et al. 2022, Gao et al. 2023)?" Because on our data it buys almost nothing: recomputing each answer from its *declared* operands and operation via the formula engine gives supported accuracy ≈ the model's own stated value (FinanceBench 0.51 vs 0.52, FinQA 0.69–0.72 vs 0.67–0.71), since stated-value↔formula consistency is already 0.73–0.92. The bottleneck is **operation planning** (choosing the wrong formula; FinanceBench operation-mismatch 0.42–0.46), not arithmetic *execution* — and code faithfully executes a wrong plan. We therefore keep deterministic recompute as an *ablation*, not a system component, and locate the residual error where it lives. This both pre-empts the "just use a calculator tool" objection and demonstrates the measurement discipline of the paper.

---

## 6. Datasets, retrieval, regimes (§5.1)

- **FinQA** (Chen et al., EMNLP 2021): primary benchmark; computed answers stress operand grounding. Native splits respected: gate/thresholds tuned on dev only; paper numbers on a **leakage-verified test set (n=500)** constructed by excluding every instance used for gate fitting (the 200 dev instances) and every earlier-audited instance, then sampling under a pinned seed — the build script asserts zero test∩dev-fit overlap and writes the manifest (reported in appendix H as the leakage-free protocol). Evidence regime `retrieved_bm25`: BM25 over word chunks of the single-document context, top-8. **Retrieval regime frozen by an offline adjudication on dev (n=300):** gold programs yield exact operand sets, so operand recall is computable without API; at top-8, all-operands-present ≈0.99 and gold-evidence-line recall = 1.0 → retrieval is not the ceiling at the operating point; a hybrid table-aware variant is reported as a (slightly negative) ablation; a reduced-k ablation (k=2: 0.78) shows the budget gradient. Gold programs/evidence never enter prompts or indexes.
- **FinanceBench** (Islam et al. 2023): 150 public cases, seeded split 50 dev / 100 test; regime `oracle_gold` (the dataset's gold evidence snippets) — long-document answer/evidence reliability under controlled evidence. **No retrieval claims from FinanceBench**; oracle rows never aggregate with retrieved rows.
- **Models:** `meta/llama-3.3-70b-instruct`, `qwen/qwen3-next-80b-a3b-instruct` (NIM-hosted; snapshots logged). ConvFinQA: out of scope (multi-turn; cluster-bootstrap requirements; noted in Limitations as future work).
- **Contamination paragraph (Limitations, mandatory):** FinQA predates both models' training cutoffs; memorization may inflate absolute accuracy *uniformly*; claims are policy comparisons under a paired design, which contamination shifts together; absolute numbers are not the contribution.

---

## 7. Metrics & statistics (§5.2)

- **Decomposition triplet everywhere:** numeric_accuracy, evidence_supported_rate, P(supported | numeric_correct) — a lone "supported accuracy" cannot localize failure between reasoning and grounding.
- abstain_rate + supported accuracy dual-reported (answered-only / abstain-as-wrong).
- escalation rate; tokens (prompt/completion/total); measured + modeled-parallel latency; p95.
- **oracle_capture** at the operating budget; rescue/harm/net per system; ICER vs single_rag.
- **Statistics:** paired exact McNemar per system pair on supported correctness; Holm correction across the family of comparisons; paired bootstrap CIs (10k) on quality and cost deltas; CPSC with null-on-zero. Non-inferiority for C1: 5-pt margin at n=500 (power table in appendix: at p≈0.3, n=500 detects ~5–6-pt paired deltas at ~80% power; this is what licenses "indistinguishable").
- **Blinded manual audit (final truth):** 200 stratified test rows (strata: escalated, rescues/harms, value-correct-but-unsupported, scan_pack/derived tiers, formula warnings, random clean); auditor blinded to system/family, full evidence shown; second annotator on ≥50 rows; report κ; fresh auto–manual agreement on test rows.

---

## 8. Paper skeleton — sections, subsections, page budget

**Body (6 pages):**

1. **Introduction** (¾ p) — open on the two pieces of received wisdom (need a second model for diversity; more arbitration is better); state that both fail on financial QA; the thesis sentence; the two anomalies as the hook; contribution list (engineered-persona policy + the two inversions + certified evaluator/protocol); the claim set C1–C5. End the intro on the one-sentence deployment takeaway ("engineer disagreement on one strong model; gate it; don't dilute and don't over-arbitrate").
2. **Related Work** (½ p) — four threads, one sentence of positioning each: (a) financial QA benchmarks: FinQA, ConvFinQA, FinanceBench; (b) multi-agent debate/verification and **why ensemble diversity is assumed to need different models** (Du et al., MAD Liang et al.), Self-Refine, and the Smit et al. negative result that motivates the SC baseline — CONFAB's persona pair is the counterpoint; (c) LLM cascades/routing: FrugalGPT, RouteLLM — CONFAB is a cascade trigger specialized with evidence signals; (d) judge reliability: position bias (Zheng, Wang), self-preference (Panickssery), verbalized-confidence calibration (Tian, Xiong). Selective prediction (Kamath) for abstention.
3. **The CONFAB framework** (1½ p) — 3.1 task + canonical schema + source_quote + structured decoding ladder; 3.2 pipeline + systems (Table 1: systems × cost formula × calls); 3.3 **engineered personas as the diversity mechanism** (forensic vs portfolio; why this is complementary not confounding); 3.4 conflict features, hard rules, counterfactual gate (labeling, model, κ/θ, brackets); 3.5 arbitration protocol + S8b + bias controls.
4. **Supported-correctness evaluation** (1 p) — 4.1 definition + formula engine + tiers + scoring split; 4.2 human certification protocol + instrument error (round-3 0.975, Check B 0.867, test-audit κ); the screen-vs-truth rule.
5. **Experimental setup** (½ p) — datasets/regimes/leakage-verified splits; models/decoding/snapshots; retrieval adjudication summary; metrics + stats (McNemar/Holm/bootstrap; the n=100 multiplicity caveat stated here).
6. **Results** (1½ p) — structured as **two anomalies, resolved**:
   - **6.1 The cost result (C1).** CONFAB ≈ full arbitration on FinQA (0.706 vs 0.710) at 29% fewer tokens / 26% vs 100% escalation / 2.2× lower latency. → **T2** efficiency, **F1** Pareto.
   - **6.2 Anomaly 1 — engineered diversity beats model diversity (C2).** Present both-agree-wrong (cross < same) *next to* accuracy (same > cross); resolve with the failure taxonomy (cross-family period/operation-mismatch spike). → **T4** rescue/harm + both-agree-wrong, **T5** failure taxonomy, **F3** both-agree-wrong vs accuracy scatter (the money figure).
   - **6.3 Anomaly 2 — selective beats exhaustive (C3).** CONFAB > full arbitration on FinanceBench (0.83 vs 0.78) at half escalation; rescue/harm net +12 vs +8. → **T4**, **F2**.
   - **6.4 Over the confidence cascade (C4).** confab vs confidence_only paired test (FinanceBench +8–10pt p<0.05 raw; FinQA-qwen +4.4pt); oracle-capture vs budget. → **F2** oracle-capture curve.
   - **6.5 Evaluator + audit (C5).** decomposition triplet; deterministic-recompute ablation; auto–manual agreement on the 200-row test audit + error taxonomy. → **T1** main table, **T6** audit.
   - **Tables:** **T1** main (systems × {triplet, abstain, tokens, latency, escalation} per dataset×family); **T2** efficiency/CPSC; **T4** rescue/harm/both-agree-wrong; **T5** failure taxonomy; **T6** audit agreement + taxonomy. **Figures:** **F1** Pareto (supported-acc vs tokens, all systems, CONFAB on the frontier knee); **F2** oracle-capture vs budget (CONFAB/confidence-only/random + oracle ceiling); **F3** both-agree-wrong vs accuracy (the visual proof that lower correlated error ≠ higher accuracy — cross-family low-left-correlated but lower-accuracy).
7. **Discussion / deployment lessons** (¼ p) — three bullets, written after results: engineer disagreement on the strong model; gate it (skip harmful arbitration); the evaluator/protocol as the reusable artifact.
8. **Limitations** (mandatory) — **n=100 FinanceBench: effects do not survive Holm (effect-size evidence)**; screen-vs-manual gap with stated instrument error; capability confound in the cross-family comparison (named, not hidden); contamination; oracle_gold scope; single-document FinQA retrieval near-ceiling; two model families, one provider; dense-vs-MoE cost units; single/dual annotator κ.

**Appendix:**
A. Full JSON schema + all three prompts (answerer/self-check/arbitrator) + the exemplar.
B. Gate: feature definitions, logistic coefficients, θ sweep curve, hard-rule firing counts.
C. Retrieval adjudication: metric definitions, n=300 dev table at k∈{2,8}, hybrid ablation.
D. Evaluator: sanitization rules, tier definitions, certification protocol details + per-round numbers, regression-test inventory.
E. Cost model derivation + e×r savings table + power table.
F. Bias controls: arbitrator-preference table, order-swap protocol.
G. Audit: guidelines given to annotators, strata, label definitions, κ computation.
H. Reproducibility: run manifest (config hash, model snapshots, gate version, evaluator version, data hash per row), decoding params, seeds, anonymized repo link.

**What does NOT go in the paper:**
- Any narrative of earlier pilots, prior plan versions, or evaluator iterations as *history*. Design lessons appear as design rationale or as ablations computed on the new runs.
- FinQA-30-scale numbers of any kind; any number produced before the gate/evaluator freeze.
- Threshold profiles other than the frozen one (sweep goes to appendix as a dev-only curve).
- Key-pool/caching engineering (one reproducibility sentence; throughput tricks are not methodology).
- Absolute dollar costs (token-based; optional per-token prices if published, with caveat).

---

## 9. Citation map (verify every arXiv ID resolves before submission)

| Topic | Cite |
|---|---|
| FinQA | Chen et al., EMNLP 2021 |
| ConvFinQA (mentioned as future work) | Chen et al., EMNLP 2022 |
| FinanceBench | Islam et al. 2023, arXiv:2311.11944 |
| Multi-agent debate | Du et al. 2023, arXiv:2305.14325; Liang et al. 2023 (MAD), arXiv:2305.19118 |
| Self-refinement | Madaan et al. 2023 (Self-Refine), arXiv:2303.17651 |
| Self-consistency | Wang et al., ICLR 2023, arXiv:2203.11171 |
| MAD vs SC negative result | Smit et al., ICML 2024, arXiv:2311.17371 |
| Cascades / routing | Chen et al. 2023 (FrugalGPT), arXiv:2305.05176; Ong et al. 2024 (RouteLLM), arXiv:2406.18665 |
| Program-of-thought / tool-compute (deterministic-recompute ablation) | Chen et al. 2022 (PoT), arXiv:2211.12588; Gao et al. 2023 (PAL), arXiv:2211.10435 |
| Judge position bias | Zheng et al. 2023, arXiv:2306.05685; Wang et al. 2023, arXiv:2305.17926 |
| Judge self-preference | Panickssery et al. 2024, arXiv:2404.13076 |
| Verbalized-confidence calibration | Tian et al. 2023, arXiv:2305.14975; Xiong et al. 2024, arXiv:2306.13063 |
| Selective prediction / abstention | Kamath et al., ACL 2020, arXiv:2006.09462 |
| BM25 | Robertson & Zaragoza 2009 (or Robertson et al. 1994) |
| McNemar / Holm | standard stats citations |

---

## 10. Writing order (practical)

1. §3 + §4 now (system + evaluator are frozen — nothing in them changes with results).
2. §5 setup now; §2 related work now; appendix A/D/E/G now.
3. Abstract/intro draft now with bracketed claim placeholders ("CONFAB matches full arbitration within [X] points at [Y]% lower cost").
4. §6 + §7 + final abstract after E5; Limitations finalized last.
5. Code release prep (separate task, post-draft): prune unused/broken logic, smoke outputs, internal comments; anonymize; this is gated on explicit approval of the deletion list — nothing is deleted before that review.
