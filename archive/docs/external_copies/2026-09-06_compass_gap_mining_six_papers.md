# Gap-Mining Analysis for CONFAB: Six-Paper Deep Dive + Novelty/Scoop Assessment

## TL;DR
- **CONFAB's four-way combination — a gate trained on counterfactual rescue/harm labels, an asymmetric harm-discounted rule (Pr − λ·Ph > θ, λ=1.5), financial RAG (FinQA/FinanceBench), and operand-level verbatim evidence grounding — is UNOCCUPIED as of September 2026.** None of the six mined papers, nor any post-publication follow-up found (including the two highest-risk 2026 preprints), closes it.
- **The strongest shared, still-open gaps across all six papers are:** (i) no counterfactual improved-vs-degraded (rescue/harm) decomposition used as a *training signal* for a gate; (ii) no asymmetric cost weighting; (iii) no evidence/attribution grounding of correctness; (iv) no numerical/financial-table domain; (v) near-total absence of per-escalation (conditional) harm-rate reporting.
- **Three named works are genuine prior-art risks the paper MUST cite and distinguish** — Yang et al. ACL 2025 (confidence/critique decomposition-as-metric), "Self-Improving RAG" (confidence-threshold escalation retry on FinanceBench with a 36.4% "Lazarus Rate"), and FinGround (operand-level financial grounding) — but each differs on the trained-counterfactual-gate + asymmetric-λ axis, so novelty survives.

## Key Findings
1. All six target papers are confirmed real; limitations/future-work verified from primary sources except where explicitly flagged "could not verify."
2. Both high-scoop-risk 2026 papers (TACIT-Switch, IDPR) are confirmed and operate in DIFFERENT settings (agent-trajectory handoff; math fast/slow reasoning). Neither uses a rescue/harm counterfactual binary with an asymmetric harm penalty.
3. Huang et al.'s "cannot self-correct" result HAS been extended by predictors of when self-correction helps/hurts (Yang et al. ACL 2025; feedback-control ASC) but NOT into an asymmetric-cost gate for RAG.
4. Chen et al.'s "non-monotone scaling" result has NOT been extended to a trained per-instance (per-query) escalation policy — a genuine open gap.

---

# PAPER 1 — Huang, Chen, Mishra, Zheng, Yu, Song, Zhou, "Large Language Models Cannot Self-Correct Reasoning Yet" (ICLR 2024, arXiv:2310.01798, https://arxiv.org/abs/2310.01798)

### A. Verbatim stated Limitations
No dedicated "Limitations" header in the conference format; limitations stated inline. Verbatim: "without the use of oracle labels, self-correction consistently results in a decrease in performance" (Results). On oracle feedback: "the use of oracle labels is impractical in real-world scenarios, as it presupposes access to the correct answers" (discussion of prior work). Conclusion: "our research shows that LLMs are not yet capable of self-correcting their reasoning."

### B. Verbatim stated Future Work
Inline in conclusion: "The community is encouraged to continue exploring innovative ways to enhance the self-correction capabilities of LLMs, keeping in mind the current limitations and practical considerations." No dedicated future-work section.

### C. Unexamined methodological assumptions (analyst inference)
- **[INFERENCE]** Assumes a binary correct/incorrect answer-equality oracle is well-defined — appropriate for GSM8K/CommonSenseQA but silently excludes evidence-grounded/multi-field correctness like CONFAB's supported-correctness (value+unit+period+operand grounding).
- **[INFERENCE]** Assumes the second pass (self-correction) is drawn from the SAME model with the same prompt family; does not consider a DIFFERENT arbitrator or persona-differentiated proposers (CONFAB's design).
- **[INFERENCE]** Treats self-correction as an unconditional policy (correct everything or nothing); does not model a learned GATE that fires self-correction selectively — precisely CONFAB's gap.
- **[INFERENCE]** Treats error directions symmetrically — reports net accuracy change, implicitly weighting a harmful flip and a missed rescue equally.

### D. Results-level gaps
- **Datasets:** GSM8K, CommonSenseQA, HotpotQA. **Models:** GPT-3.5, GPT-4 (GPT-4-Turbo, Llama-2 in figures). **Metrics:** accuracy, number of model calls. **Variance:** limited CI/significance reporting.
- (i) Rescue/harm decomposition: **PARTIAL** — a figure breaks self-correction outcomes into the four cells (correct→correct, correct→wrong, wrong→correct, wrong→wrong), conceptually a rescue/harm split, but DIAGNOSTIC and aggregate, not a gate training signal. Most important precedent to cite.
- (ii) Per-escalation conditional rates: **ABSENT** (no learned gate).
- (iii) Cost in tokens AND latency AND dollars: **ABSENT** (number of model calls only).
- (iv) Asymmetric cost weighting: **ABSENT.**
- (v) Evidence/attribution grounding: **ABSENT.**
- (vi) Numerical/tabular/financial domain: **ABSENT** (GSM8K is arithmetic word problems).
- (vii) Instance-level routing decisions: **ABSENT.**
- (viii) Statistical power / MDE: **ABSENT.**

### E. Scope boundaries
Closed-source frontier models (GPT-3.5/4) plus Llama-2; reasoning/QA tasks. NO financial document QA, NO numerical table reasoning, NO evidence-grounded RAG.

### "Gap already closed?" verdicts
- Rescue/harm decomposition → **PARTIALLY closed as a metric** by Yang, Zhang, Wang, Xu, Lin, Sui, "Confidence v.s. Critique: A Decomposition of Self-Correction Capability for LLMs" (ACL 2025, arXiv:2412.19513) and "A Probabilistic Inference Scaling Theory for LLM Self-Correction" (EMNLP 2025, arXiv:2508.16456). Still **OPEN** as a trained gate / asymmetric decision rule.
- Predictor of when self-correction helps → **PARTIALLY closed** by "Self-Correction as Feedback Control" (arXiv:2604.22273; adaptive self-correction that halts when refinement would hurt) and internal-confidence predictors. Still **OPEN** for asymmetric-cost RAG escalation.
- Financial/evidence-grounded self-correction → **OPEN.**

---

# PAPER 2 — Chen, Davis, Hanin, Bailis, Stoica, Zaharia, Zou, "Are More LLM Calls All You Need? Towards the Scaling Properties of Compound AI Systems" (NeurIPS 2024, arXiv:2403.02419, https://arxiv.org/abs/2403.02419)

### A. Verbatim stated Limitations
No dedicated Limitations header (NeurIPS main text). Inline: "Our work focuses on tasks with a fairly small number of possible responses (e.g., multiple-choice questions) that support a majority vote, but tasks with many valid outputs, such as chat, remain under-explored."

### B. Verbatim stated Future Work
Inline: "We will release the code and datasets used in this paper, and hope to excite more research regarding the scaling properties of compound AI systems." No explicit future-work section beyond this.

### C. Unexamined methodological assumptions (analyst inference)
- **[INFERENCE]** Assumes a single scalar "query difficulty" captures the relevant heterogeneity — the theory is built on an easy/hard difficulty mixture, which CONFAB's 14 conflict features implicitly reject as insufficient.
- **[INFERENCE]** Assumes answer aggregation by majority vote, i.e., answer-equality is well-defined and votes are exchangeable — no evidence grounding, no operand-level structure.
- **[INFERENCE]** Optimizes number of calls at the DATASET/budget level, silently assuming a single global call count per task rather than per-instance allocation.
- **[INFERENCE]** Assumes i.i.d./identical-difficulty repeated calls from one model, not persona-differentiated proposers.

### D. Results-level gaps
- **Datasets:** MMLU (including MMLU PHYSICS) and other multiple-choice tasks. **Systems:** Vote and Filter-Vote. **Metrics:** accuracy vs. number of LM calls; analytical scaling model. **Variance/CI:** analytical model + empirical curves; limited significance testing. Verbatim non-monotonicity finding: "Vote's performance initially increases but then decreases, while Filter-Vote's performance initially decreases but then increases on the MMLU PHYSICS dataset" (Fig. 1); mechanism: "more LM calls lead to higher performance on 'easy' queries, but lower performance on 'hard' queries."
- (i) Rescue/harm decomposition: **ABSENT** (decomposes by easy/hard query, not by second-pass improved/degraded outcome).
- (ii) Per-escalation conditional rates: **ABSENT** (aggregate scaling; no gate).
- (iii) Cost in tokens/latency/dollars: **PARTIAL** — cost measured in number of LM calls only.
- (iv) Asymmetric cost weighting: **ABSENT.**
- (v) Evidence/attribution grounding: **ABSENT.**
- (vi) Numerical/tabular/financial domain: **ABSENT.**
- (vii) Instance-level routing decisions: **ABSENT** — the defining limitation; decisions are budget-level.
- (viii) Statistical power / MDE: **ABSENT.**

### E. Scope boundaries
Multiple-choice / small-answer-space tasks amenable to majority vote. NO financial QA, NO evidence grounding, NO instance-level policy, NO open-ended generation.

### "Gap already closed?" verdicts
- Instance-level (per-query) extension of non-monotone scaling → **OPEN.** No paper builds a trained per-query escalation policy from the improved/degraded decomposition; existing input-adaptive-compute follow-ups (e.g., Damani et al. 2024, "Learning how hard to think," arXiv:2410.04707) allocate compute by difficulty estimate, not by counterfactual rescue/harm labels. Genuine, defensible CONFAB contribution.
- Cost in tokens+latency+dollars → closed by later routing papers, but NOT in this paper's own frame.

---

# PAPER 3 — Qu, Fu, Hu, "Easier to Mislead Than to Correct: Harmful and Beneficial Revision in LLM Conformity" (arXiv:2606.01637, v2 6 Jun 2026, https://arxiv.org/abs/2606.01637)

### A. Verbatim stated Limitations
**Could not verify a dedicated "Limitations" section.** The retrieved v2 HTML ToC (CC BY 4.0) shows sections 1–6 (Intro, Related Work, Methods, Results, Discussion, Conclusion) plus appendices — no "Limitations" heading. Limitations appear inline in Discussion §5. Verbatim implication: "these findings suggest that multi-agent LLM systems should verify peer answers rather than simply aggregate them" (Abstract/Discussion).

### B. Verbatim stated Future Work
**Could not verify** explicit future-work statements from the retrieved text (ToC/abstract); none surfaced.

### C. Unexamined methodological assumptions (analyst inference)
- **[INFERENCE]** The core construct — "harmful revision" (correct→wrong) vs "beneficial revision" (wrong→correct) — is EXACTLY CONFAB's harm/rescue decomposition, but used descriptively (measuring conformity), NOT as a training signal for a gate.
- **[INFERENCE]** Assumes simulated peers rather than genuine independent model proposers; assumes answer-equality is well-defined (multiple-choice/short-answer QA).
- **[INFERENCE]** Does not model asymmetric decision cost; measures rates, not an optimized λ-weighted policy.

### D. Results-level gaps
- **Models:** four open-weight LLMs. **Datasets:** seven QA datasets. **Metrics:** revision rate, harmful revision rate, beneficial revision rate, confidence change; mixed-effects statistical modeling (Appendix C) — this paper DOES report statistical rigor.
- (i) Rescue/harm (beneficial/harmful) decomposition: **PRESENT** — but as measurement of peer influence, not a trained gate.
- (ii) Per-escalation conditional rates: **ABSENT** (no escalation gate).
- (iii) Cost tokens/latency/dollars: **ABSENT.**
- (iv) Asymmetric cost weighting: **ABSENT** (documents the asymmetry empirically — "easier to mislead than to correct" — but builds no asymmetric decision rule).
- (v) Evidence/attribution grounding: **ABSENT.**
- (vi) Numerical/tabular/financial domain: **ABSENT** (general QA).
- (vii) Instance-level routing: **ABSENT.**
- (viii) Statistical power/MDE: **PARTIAL** — reports mixed-effects models and significance (unusual rigor for this set).

### E. Scope boundaries
Multi-agent conformity in general QA with open-weight LLMs; simulated peers. NO financial QA, NO evidence grounding, NO learned gate.

### "Gap already closed?" verdict
Best framed as MOTIVATING EVIDENCE for CONFAB (the harm>rescue asymmetry justifies λ>1), not a competitor. Turning this asymmetry into a trained gate remains **OPEN.** A speaker-free follow-up exists (Hu & Qu, "Most LLM Conformity Needs No Speaker," arXiv:2607.05545) but also builds no gate.

---

# PAPER 4 — Aggarwal, Madaan et al., "AutoMix: Automatically Mixing Language Models" (NeurIPS 2024, arXiv:2310.12963, https://arxiv.org/abs/2310.12963)

### A. Verbatim stated Limitations
**Could not verify a dedicated "Limitations" section** from retrieved text. Inline result-level limitation (Table 1 caption / §5.1): "on QUALITY no variant of AutoMix or baseline works, a result we analyze in detail in Section 5.1." Self-verification acknowledged as noisy: "given that self-verification can be noisy, it employs a POMDP based router."

### B. Verbatim stated Future Work
**Could not verify** explicit future-work statements from retrieved text.

### C. Unexamined methodological assumptions (analyst inference)
- **[INFERENCE]** Models routing as a POMDP whose hidden state is a scalar "question difficulty" — assumes a single scalar captures difficulty (the assumption CONFAB rejects with 14 features).
- **[INFERENCE]** Self-verification framed as an entailment/consistency check against context — assumes the verifier/judge is approximately unbiased; the meta-verifier corrects noise but there is no counterfactual (rescue/harm) ground truth.
- **[INFERENCE]** Trains from as few as 50 examples on self-verification confidence, NOT from counterfactual selector-wrong/arbitrated-right labels.
- **[INFERENCE]** Cost modeled symmetrically as compute; no asymmetric penalty for escalations that DEGRADE the answer.

### D. Results-level gaps
- **Models:** LLAMA2-13B/70B (five LMs referenced). **Datasets:** five context-grounded reasoning datasets — CNLI, CoQA, NarrativeQA, QASPER, QuALITY. **Metrics:** Incremental Benefit per Cost (IBC), ΔIBC, cost reduction; meta-verifier accuracy. Per the abstract, AutoMix "consistently surpasses strong baselines, reducing computational cost by over 50% for comparable performance" (arXiv version reports IBC improvement up to 89%). Router "trained with as few as 50 samples, outperforms specialized models." **Variance:** limited CI/significance reporting.
- (i) Rescue/harm decomposition: **ABSENT** (self-verification confidence + POMDP belief, not counterfactual outcome labels).
- (ii) Per-escalation conditional rates: **PARTIAL** — reports meta-verifier accuracy, not conditional harm rate of escalation.
- (iii) Cost tokens/latency/dollars: **PARTIAL** — cost central (IBC) but an abstract ratio, not tokens+latency+dollars jointly.
- (iv) Asymmetric cost weighting: **ABSENT.**
- (v) Evidence/attribution grounding: **PARTIAL** — self-verification uses context consistency, adjacent to grounding, but no operand-level verbatim evidence requirement.
- (vi) Numerical/tabular/financial domain: **ABSENT** (context-grounded reading comprehension).
- (vii) Instance-level routing: **PRESENT** — routes per-instance via the POMDP meta-verifier (a genuine strength CONFAB shares).
- (viii) Statistical power/MDE: **ABSENT.**

### E. Scope boundaries
Two-model (13B/70B) same-family cascade; context-grounded reading comprehension. NO financial QA, NO cross-family ensemble, NO counterfactual gate, NO asymmetric cost.

### "Gap already closed?" verdict
AutoMix is the closest ARCHITECTURAL precedent (per-instance escalation via a learned meta-verifier). The gaps of (a) counterfactual rescue/harm supervision, (b) asymmetric λ, (c) operand-level evidence grounding, (d) financial tables remain **OPEN.** CONFAB must contrast its counterfactual-label training against AutoMix's self-verification-confidence + POMDP.

---

# PAPER 5 — Ong, Almahairi, Wu, Chiang, Wu, Gonzalez, Kadous, Stoica, "RouteLLM: Learning to Route LLMs with Preference Data" (ICLR 2025, arXiv:2406.18665, https://arxiv.org/abs/2406.18665)

### A. Verbatim stated Limitations
Verbatim: "While our work demonstrates strong results, there are a few limitations. First, although we evaluate on a diverse set of benchmarks, real-world applications may have distributions that differ substantially from these benchmarks. To this end, we show that users can collect a small amount of in-domain data to improve performance for their specific use cases via dataset augmentation."

### B. Verbatim stated Future Work
No separate future-work section; the path forward is framed as data augmentation: "users can collect a small amount of in-domain data to improve performance for their specific use cases via dataset augmentation."

### C. Unexamined methodological assumptions (analyst inference)
- **[INFERENCE]** Trains routers on PREFERENCE data (Chatbot Arena win/loss) — assumes pairwise human preference proxies task correctness; breaks for financial supported-correctness where a "preferred" answer may be numerically wrong.
- **[INFERENCE]** PRE-generation routing: decides BEFORE seeing any candidate answer, so it cannot use inter-candidate conflict features (CONFAB's core signal).
- **[INFERENCE]** Assumes a strong/weak model pair with a fixed quality ordering; assumes i.i.d. queries from the benchmark distribution (acknowledged).
- **[INFERENCE]** Cost modeled symmetrically as GPT-4 call fraction; no penalty asymmetry for harmful routing.

### D. Results-level gaps
- **Models:** GPT-4-1106-preview (strong) / Mixtral 8x7B (weak) primary pair; four routers (BERT, causal LLM, matrix factorization, SW ranking). **Datasets:** MT-Bench, MMLU, GSM8K. **Metrics:** CPT, APGR, % cost reduction; 95% CI on random baseline. Verbatim results: routers achieve "cost reductions of over 85% on MT Bench, 45% on MMLU, and 35% on GSM8K as compared to using only GPT-4, while still achieving 95% of GPT-4's performance"; the matrix-factorization router reaches 95% of GPT-4 performance using ~26% of GPT-4 calls. Cost basis (Appendix D): "average cost of using GPT-4 and Mixtral 8x7B to be $24.7 per million tokens and $0.24 per million tokens respectively," yielding "cost savings of up to 3.66x."
- (i) Rescue/harm decomposition: **ABSENT.**
- (ii) Per-escalation conditional rates: **ABSENT** (pre-generation routing; no escalation channel).
- (iii) Cost tokens/latency/dollars: **PARTIAL** — reports cost as fraction of GPT-4 calls and dollar-per-million-token estimates, but not latency.
- (iv) Asymmetric cost weighting: **ABSENT.**
- (v) Evidence/attribution grounding: **ABSENT.**
- (vi) Numerical/tabular/financial domain: **ABSENT** (GSM8K is math word problems).
- (vii) Instance-level routing: **PRESENT** (per-query) — but pre-generation, not post-candidate.
- (viii) Statistical power/MDE: **PARTIAL** (CIs reported for baseline).

### E. Scope boundaries
Binary strong/weak routing from preference data; general chat/knowledge/math benchmarks. NO financial QA, NO evidence grounding, NO counterfactual labels, NO post-generation conflict features, NO asymmetric cost.

### "Gap already closed?" verdict
RouteLLM defines the PARADIGM CONFAB departs from (preference-data, pre-generation, symmetric cost). All CONFAB differentiators remain **OPEN** relative to RouteLLM. The fast-moving 2025-2026 routing literature — bandit-feedback routing (BaRP, arXiv:2510.07429), BEST-Route (arXiv:2506.22716), learning-to-defer for extractive QA (arXiv:2410.15761) — uses neither counterfactual rescue/harm supervision nor asymmetric harm penalties, and none targets financial evidence-grounded RAG.

---

# PAPER 6 — Wang, Mao, Wu, Ge, Wei, Ji, "Unleashing the Emergent Cognitive Synergy in Large Language Models: Multi-Persona Self-Collaboration (Solo Performance Prompting, SPP)" (NAACL 2024, arXiv:2307.05300, https://arxiv.org/abs/2307.05300)

### A. Verbatim stated Limitations
A "Limitations" section DOES exist. Verbatim: "Although Solo Performance Prompting exhibits promising improvements in acquiring factually correct knowledge compared to Standard prompting, it has some limitations. For instance, even when a fine-grained persona is assigned, the answer may still be incorrect. It remains unclear to what extent assigning a persona can help enhance domain knowledge in a specific area."

### B. Verbatim stated Future Work
No dedicated future-work section; conclusion notes "we have made an initial attempt to mimic the cognitive synergy in human intelligence" and the emergence finding "draws interesting analogy to human development." **Could not verify** an explicit future-work statement beyond these framing remarks.

### C. Unexamined methodological assumptions (analyst inference)
- **[INFERENCE]** Assumes a SINGLE powerful backbone can host multiple personas productively — but the paper shows this only holds for GPT-4. Fig. 6 caption verbatim: "SPP achieves superior performance only with the most powerful LLM (GPT-4), but not with GPT-3.5 and Llama2-13b. This indicates that cognitive synergy abilities only emerge in LLMs with GPT-4 level capabilities." This is a critical scope limit for CONFAB, which relies on persona-differentiated proposers from Llama-3.3-70B and Qwen3-Next-80B.
- **[INFERENCE]** Assumes persona diversity substitutes for genuine model diversity — never compares single-model personas against a cross-family multi-model ensemble on the same task.
- **[INFERENCE]** No conflict-detection or escalation mechanism; assumes iterative self-collaboration converges without a gate.

### D. Results-level gaps
- **Model:** GPT-4-32k (all main experiments); GPT-3.5-turbo and Llama2-13b-chat only for the emergence analysis. **Tasks:** Trivia Creative Writing, Codenames Collaborative, Logic Grid Puzzle. **Metrics:** task-specific accuracy/scores. **Variance:** limited CI/significance reporting.
- (i) Rescue/harm decomposition: **ABSENT.**
- (ii) Per-escalation conditional rates: **ABSENT** (no escalation).
- (iii) Cost tokens/latency/dollars: **ABSENT.**
- (iv) Asymmetric cost weighting: **ABSENT.**
- (v) Evidence/attribution grounding: **ABSENT** (reduces hallucination but no operand-level citation).
- (vi) Numerical/tabular/financial domain: **ABSENT** (Logic Grid Puzzle is symbolic reasoning).
- (vii) Instance-level routing: **ABSENT.**
- (viii) Statistical power/MDE: **ABSENT.**

### E. Scope boundaries
Single-model (mainly GPT-4) multi-persona prompting on creative/knowledge/logic tasks. NO financial QA, NO evidence grounding, NO gate, NO cross-family comparison. The emergence-only-in-GPT-4 finding directly bears on CONFAB's persona-differentiated proposers on 70–80B open models.

### "Gap already closed?" verdict
SPP is the persona-diversity precedent. The gap of "single-model persona diversity vs cross-family multi-model ensemble on the same evidence-grounded task" is **OPEN** — no direct head-to-head comparison found. CONFAB should cite SPP and treat the GPT-4-only emergence caveat as a risk to address empirically.

---

# HIGH-SCOOP-RISK 2026 PAPER VERIFICATION

## TACIT-Switch (Lei & Huang, arXiv:2608.27911, submitted 28 Aug 2026, https://arxiv.org/abs/2608.27911)
**Confirmed real.** Full title: "TACIT-Switch: Cost-Aware Model Escalation for LLM Agents from Censored Supervision" (cs.LG; 17 pages, 6 figures, 3 tables). Authors: Ji'an Lei (Beijing Normal University), Jian Huang (Hong Kong Polytechnic University).
- **Setting:** AGENT-TRAJECTORY handoff (ALFWorld, DABench), NOT single-turn LLM answer arbitration. Decides when to permanently hand off a multi-step episode from a Cheap to a Strong backbone — "a recoverability-aware stopping-time problem: deciding whether and when to hand control to the larger model."
- **Supervision:** "Teacher-Annotated Censored Intervention Times (TACIT)" — "interval-censored observation on a cumulative-risk scale," fit with a "mixture-cure threshold model" that estimates "the probability that the paired Strong rollout succeeds and, conditional on success, the handoff threshold." Counterfactual-FLAVORED (paired Strong rollouts) but survival-analysis censored supervision, NOT a binary rescue/harm decomposition.
- **Cost:** "cost-sensitive online handoff" (§3.3) — cost-aware, but NO asymmetric harm>rescue penalty of CONFAB's Pr − λ·Ph form.
- **Claimed contributions:** permanent one-way handoff control structure (vs task-/step-/fixed-prefix routing); TACIT censored supervision; mixture-cure incidence–threshold model; +7.4–11.1 pp success over baselines in a mechanism-based simulation; held-out best among learned policies on ALFWorld (48.5% with 4B Cheap; 45.5% with 9B Cheap) and DABench (73.1%).
- **Scoop verdict: NOT a scoop.** Different setting (agent trajectories vs answer arbitration), different supervision (censored times vs rescue/harm binary), no asymmetric harm penalty, no finance/RAG/evidence grounding. Cite as concurrent cost-aware escalation with counterfactual-style paired supervision.

## IDPR — "When to Think Deeply: Inhibitory Deliberation for LLM Reasoning" (He & Feng, University of Birmingham, arXiv:2606.06745, 2026, https://arxiv.org/abs/2606.06745)
**Confirmed real.** Authors: Zhixuan He, Yue Feng.
- **Setting:** response-conditioned fast/slow deliberation on MATHEMATICAL reasoning (held-out 5,000-example math test set). A fast policy emits an intuitive answer; an "inhibition controller" decides to release it or invoke slow reasoning.
- **Training:** "We train the controller from paired fast-slow outcomes." Three heads: expected quality gain ΔQ = α(A_s − A_f) − ρ(F_s − F_f), slow cost Ĉ_s, and an auxiliary corrective probability p̂_corr. This IS paired-outcome (counterfactual-style) supervision and DOES include a corrective/harm-adjacent signal (ΔQ can be negative when slow reasoning degrades).
- **Harm channel:** implicitly present (ΔQ can be negative), but folded into a regression target, NOT a separate discounted harm probability with an asymmetric λ.
- **Cost:** switch score S_λ = ΔQ̂ − λ_inf·Ĉ_s — this λ trades quality gain against COST, NOT harm against rescue. Confirmed NOT the harm-asymmetric CONFAB rule.
- **Results:** invokes slow reasoning on 8.20% of examples; accuracy 47.90%→48.92%; beats same-budget random (46.76%) and best confidence baseline (48.22%); highest corrective precision (27.07%).
- **Scoop verdict: CLOSEST on the "train a gate from paired fast-slow outcomes" idea, but NOT a scoop.** Different domain (math, not financial RAG), no rescue/harm binary decomposition, no asymmetric harm penalty (its λ is a cost knob), no evidence grounding. This is the paper to distinguish MOST carefully in related work. CONFAB's novelty survives on the counterfactual rescue/harm binary + asymmetric harm-discount + operand-grounded financial RAG.

---

# CROSS-PAPER SYNTHESIS

## (i) Gaps SHARED across multiple papers (strongest opportunities)
1. **No counterfactual rescue/harm decomposition used as a TRAINING signal for a gate** — shared by ALL SIX. Huang et al. and Qu et al. measure the four-cell outcome table diagnostically; none train a gate on it. This is CONFAB's central, most defensible contribution.
2. **No asymmetric cost weighting** — shared by ALL SIX. Qu et al. even document the harm>rescue asymmetry empirically ("easier to mislead than to correct") without an asymmetric rule. CONFAB's λ=1.5 harm-discount directly operationalizes this.
3. **No evidence/attribution grounding of correctness** — shared by ALL SIX (AutoMix's context-consistency check is closest but not operand-level verbatim grounding). CONFAB's supported-correctness metric is unoccupied.
4. **No numerical/tabular/financial-document domain** — shared by ALL SIX.
5. **No per-escalation CONDITIONAL harm-rate reporting** — shared by all; only AutoMix reports meta-verifier accuracy, adjacent but not conditional harm.
6. **Weak variance/CI/significance and no statistical-power/MDE analysis** — shared by five of six (Qu et al. is the exception, with mixed-effects models). CONFAB's small test sets (FinanceBench 100 test) make an MDE/power analysis both a differentiator AND a necessary defense.

## (ii) Gaps ALREADY CLOSED (must avoid claiming as novel)
- **Per-instance escalation via a learned post-generation signal** — CLOSED by AutoMix (POMDP meta-verifier) and IDPR (inhibition controller). Do NOT claim per-instance escalation itself as novel; novelty is the SUPERVISION (counterfactual rescue/harm) and the ASYMMETRIC rule.
- **Rescue/harm as a diagnostic metric** — CLOSED by Yang et al. ACL 2025 (arXiv:2412.19513, confidence/critique) and Qu et al. Claim novelty only for USING the decomposition as counterfactual training labels.
- **Confidence-threshold escalation retry on FinanceBench** — CLOSED by "Towards Expert Financial QA via Self-Improving RAG" (arXiv:2608.26706), which reports "86% oracle-guided accuracy... with a 36.4% Lazarus Rate, recovering nearly 4 in 10 initially incorrect answers through targeted retry," triggered "When the Judge Agent scores an answer below a dynamic threshold" (36.4% measured in blind deployment mode at 31% acceptance). CONFAB must distinguish: a threshold on judge confidence ≠ a trained counterfactual gate with a harm discount.
- **Operand-level financial evidence grounding** — CLOSED as a verification task by FinGround (arXiv:2604.23588; formula reconstruction with 47 templates + table-cell operand retrieval) and VeriFin (arXiv:2608.10213; neurosymbolic/Z3). Position grounding as a metric FEEDING the gate, not a novel grounding method.
- **Cost-quality Pareto-frontier reporting for cascades** — CLOSED by Bouchard, "Is Escalation Worth It? A Decision-Theoretic Characterization of LLM Cascades" (arXiv:2605.06350) and general norms. ADOPT Pareto reporting as table stakes.
- **Decision-theoretic/online cascade formulation** — CLOSED by Bouchard (arXiv:2605.06350; piecewise-concave frontier, reciprocal shadow prices, confidence-threshold deferral) and "Online Pandora's Box for Contextual LLM Cascading" (Belloni, Chen, Wei, arXiv:2606.07392; online query+selection with output-mediated reward). Both are confidence/cost-scalar based with symmetric cost — NOT scoops.

## (iii) Raw-material research on solution-design techniques 1–8

1. **Cost-sensitive learning to defer / Mozannar–Sontag surrogates.** Foundational: Mozannar & Sontag, "Consistent Estimators for Learning to Defer to an Expert," ICML 2020 (arXiv:2006.01862) — a consistent convex surrogate L_CE^α via reduction to cost-sensitive learning. Extended by Verma & Nalisnick (2022, one-vs-all consistent surrogate), Charusaie et al. (2022, family of convex surrogates), Mozannar et al. (2023, realizable H-consistent L_RS, arXiv:2301.06197). APPLIED to LLM extractive QA: "Optimal Query Allocation in Extractive QA with LLMs: A Learning-to-Defer Framework" (arXiv:2410.15761). NOT yet applied with counterfactual rescue/harm labels or asymmetric harm>rescue for financial RAG — CONFAB's L2D surrogate on counterfactual labels would be novel and is the best-fit theoretical framing for the Pr/Ph heads.

2. **Neyman–Pearson classification (constrain one error, minimize the other).** Classic NP text classification (Tong et al.; NP umbrella algorithm; arXiv:1802.02558). Recent: "Neyman-Pearson Classification under Both Null and Alternative Distributions Shift" (arXiv:2511.06641); distribution-free NP rates (Kalan & Kpotufe, arXiv:2402.09560); transfer NP for outlier detection (arXiv:2501.01525). APPLIED to LLMs: an agent-guard paper framing oversight as "selective classification under asymmetric cost" with a "Neyman–Pearson point" (arXiv:2606.08919); CR2 edge-routing (arXiv:2605.12001). NP-style routing for LLM answer escalation with a harm CONSTRAINT is NOT done — CONFAB could frame its rule as "bound harmful-escalation rate, maximize rescue," a strong reviewer-facing framing.

3. **Conformal risk control & cost-sensitive conformal prediction.** Foundational: Angelopoulos, Bates et al., "Conformal Risk Control" (arXiv:2208.02814; ICLR 2024) — controls expected value of any monotone loss. Cost-sensitive/asymmetric: "Fast Online Value-Maximizing Prediction Sets with Conformal Cost Control" (arXiv:2302.00839); "Cost-Sensitive Conformal Prediction and Human-in-the-Loop Abstention for Imbalanced High-Stakes Decision Support" (arXiv:2607.27143; asymmetric cost matrices; credit/fraud domains). NOT yet applied to gate a second LLM pass — CONFAB could add a conformal guarantee on the harm rate as a rigor upgrade.

4. **Uplift / treatment-effect modeling (S/T/X-learner, doubly robust, causal forests).** No paper found applying uplift/CATE estimation to LLM routing or test-time compute allocation. The rescue/harm decomposition IS a treatment-effect problem (treatment = escalate; outcome = correctness), so an X-learner or doubly-robust estimator of the conditional escalation effect is an OPEN, novel framing. This is arguably the single most compelling theoretical upgrade for main-track review.

5. **Contextual bandits & off-policy evaluation for LLM inference decisions.** APPLIED: BaRP, "Learning to Route LLMs from Bandit Feedback" (arXiv:2510.07429); MetaLLM (multi-armed bandit routing); MixLLM (contextual bandit + policy gradient); PILOT/LinUCB; "Online Multi-LLM Selection via Contextual Bandits" (AAAI); "Online Pandora's Box for Contextual LLM Cascading" (arXiv:2606.07392). These solve the ONLINE/partial-feedback problem; CONFAB's counterfactual dev labels are an OFFLINE full-information alternative — position as complementary, and off-policy evaluation could strengthen deployment claims.

6. **Selective prediction with a reject option under asymmetric risk.** Rich literature (Geifman & El-Yaniv; Gangrade et al. one-sided prediction). LLM abstention: AbstentionBench (arXiv:2506.09038); Abstain-QA (COLING 2025). CONFAB's escalation is a three-way selective-prediction variant (accept / escalate) under asymmetric risk; the reject-option framing is well established and should be cited.

7. **Verifier-gated / PRM-gated deliberation — do any gate a SECOND pass vs rerank?** PRMs/generative verifiers overwhelmingly RERANK samples (best-of-N), not gate a second pass. Key: Lightman et al. (Let's Verify); "Generative Verifiers" (Zhang et al., ICLR 2025); ThinkPRM / "Process Reward Models That Think" (arXiv:2504.16828); Fin-PRM — a domain-specialized PRM for financial reasoning (arXiv:2508.15202). The IDPR inhibition controller (arXiv:2606.06745) is the closest to GATING a second pass rather than reranking. A PRM/ORM that GATES escalation (not reranks) trained on counterfactual outcomes is largely OPEN; Fin-PRM shows financial PRMs exist but for reasoning reward, not escalation gating.

8. **Multi-objective / Pareto-frontier reporting norms.** Now standard for cost-quality: "Economic Evaluation of LLMs" (arXiv:2507.03834) formalizes the Pareto frontier over (error rate, cost); Bouchard (arXiv:2605.06350) characterizes cascade frontier geometry (piecewise concavity, shadow prices). CONFAB should report a cost-quality (and ideally cost-harm) Pareto frontier as table stakes for main-track, plotting supported-correctness vs tokens/latency/dollars and vs harm rate.

# Recommendations
1. **Lead the novelty claim with the four-way combination**, and pre-empt the three prior-art risks in related work: Yang et al. ACL 2025 (decomposition-as-metric), Self-Improving RAG (confidence-threshold finance retry), FinGround (operand grounding). Give one sentence each on why CONFAB differs (counterfactual training labels; asymmetric λ; gate not verifier). Also explicitly distinguish IDPR (arXiv:2606.06745) as the nearest "gate-from-paired-outcomes" method and TACIT-Switch (arXiv:2608.27911) as concurrent censored-supervision escalation.
2. **Reframe Pr/Ph as a treatment-effect / learning-to-defer problem.** Cite Mozannar–Sontag (2020, arXiv:2006.01862) for the surrogate-loss grounding and adopt an uplift/CATE framing (X-learner or doubly-robust) for rescue/harm estimation — the highest-leverage theoretical upgrade, currently unoccupied for LLM routing.
3. **Add a Neyman–Pearson or conformal harm-rate guarantee.** Reviewers will ask "how do you know harm is bounded?" — bound the harmful-escalation rate (NP framing, or conformal risk control on the harm loss per Angelopoulos et al. 2024, arXiv:2208.02814) and report the operating point.
4. **Report per-escalation CONDITIONAL harm and rescue rates**, not just per-dataset supported-correctness. Directly fills the gap shared by all six papers and pre-empts the "did escalation ever hurt?" question.
5. **Report a cost-quality Pareto frontier in tokens AND latency AND dollars**, plus a cost-HARM frontier — now table stakes (Bouchard 2026, arXiv:2605.06350; Economic Evaluation of LLMs, arXiv:2507.03834).
6. **Run and report a statistical-power / minimum-detectable-effect analysis** for FinanceBench's 100-item test split; five of six mined papers omit this, and small-n is CONFAB's biggest reviewer-facing vulnerability.
7. **Add a single head-to-head experiment: two same-backbone personas vs a cross-family two-model ensemble** on the same evidence-grounded task, to close the SPP-derived gap and justify the single-backbone design (and address SPP's GPT-4-only emergence caveat).
8. **Benchmarks that would change these recommendations:** if a preprint appears combining counterfactual escalation labels + asymmetric cost on evidence-grounded QA, downgrade Recommendation 1 to a differentiation-only claim. Monitor arXiv cs.CL/cs.LG for the terms "improvement predictor," "gain gate," "rescue/harm routing," and "counterfactual escalation" through submission.

# Caveats
- Several 2026 arXiv IDs (26xx.xxxxx) are very recent preprints verified via abstract/HTML text and search snippets; full-PDF verification was not always possible. Treat exact numbers as reported-by-source.
- For Qu et al. (arXiv:2606.01637) and AutoMix (arXiv:2310.12963) I could not verify a dedicated Limitations section, and for Qu et al., AutoMix, and (partially) SPP I could not verify explicit Future Work; inline statements are quoted and flagged. SPP's Limitations section was verified verbatim.
- The "no exact match" novelty conclusion rests on targeted searching (author's own loop plus a focused subagent that ran ~12 queries); a paper using different terminology could exist. The conclusion is "not found," not "provably nonexistent."
- Analyst-inferred assumptions (Section C of each paper) are explicitly labeled [INFERENCE] and are NOT claims about what the authors wrote.
- CONFAB's own design details (λ=1.5, θ=0.06, 14 features, n=500 FinQA, 50 dev / 100 test FinanceBench, Llama-3.3-70B, Qwen3-Next-80B) are taken from the user's brief and not independently verified.
- Some peripheral techniques (uplift modeling absence; NP-for-LLM-answer-escalation absence) are "not found in searches" claims; they support opportunity identification but should be re-verified at submission time.