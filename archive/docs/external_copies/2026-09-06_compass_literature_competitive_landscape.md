# Literature Review & Competitive Landscape for CONFAB: Upgrading to ACL/NAACL Main Track via ARR

## TL;DR
- **Two of your three headline claims are already partly published and need sharp repositioning; the third is your most defensible novelty.** The "test-time deliberation can hurt" result is well established (Huang et al. ICLR 2024; Stechly et al. ICLR 2025; Smit et al. ICML 2024; Chen et al. NeurIPS 2024), and — critically — the *rescue-vs-harm decomposition with an explicit "harmful revision rate"* already exists (Qu et al. 2026, arXiv:2606.01637; Yang et al. ACL 2025). Your genuinely open contribution is the **combination** of counterfactual escalation-outcome labels + an *asymmetric* harm-discounted margin (λ·Ph) applied to a learned gate; no confirmed paper couples all three.
- **On SOTA defensibility, your ~0.64–0.72 numbers are below headline FinQA/FinanceBench accuracy but not disqualifying** — provided you reframe the metric. Note that FinanceBench's *own* realistic (non-oracle) ceiling in Islam et al. (2023) was only ~50% (Single Vector Store GPT-4-Turbo, 75/150), and the ~89–92% agentic figures come from 2026 preprints not yet peer-reviewed. Because almost no system enforces operand-level verbatim grounding, "supported correctness" (SC) is a strictly harder metric and must be defended as such, not as raw accuracy.
- **The n=100 / b=5, c=0 problem is real and reviewers will flag overclaiming.** Frame FinanceBench as Pareto/efficiency dominance or non-inferiority with a pre-specified margin, add bootstrap CIs and a minimum-detectable-effect statement (Card et al. EMNLP 2020; Dror et al. ACL 2018), and move the primary multi-step significance claim to a larger benchmark (MultiHiertt test n=1,566; TAT-QA test n=1,669).

## Key Findings
1. **"Deliberation can hurt" is established prior art, not a novel finding** — cite it as motivation.
2. **The rescue/harm decomposition already exists in two forms** — the single most important scoop risk; you must cite and differentiate.
3. **Counterfactual escalation supervision exists** (TACIT-Switch; inhibitory deliberation) in different settings, but **no confirmed paper uses an asymmetric cost penalizing harmful escalation more than missed rescue** — your defensible core.
4. **"Single-model persona diversity beats cross-family ensemble"** is NOT published as a head-to-head claim; genuinely open, but adjacent work constrains framing.
5. Current strong FinQA execution accuracy: GPT-4 CoT ~78%, FinAgent-RAG 76.81% (retrieval); human expert 91.16%. FinanceBench: naive/realistic RAG ~19–50%, best (unverified) agentic ~89–92%, oracle ceiling ~85–94%.
6. Better-powered multi-step grounded benchmarks: MultiHiertt (10,440 QA; test 1,566), TAT-QA (16,552 QA; test 1,669), DocFinQA, ConvFinQA.
7. You must position "supported correctness" against ALCE, RAGChecker, RAGAS, ARES, MiniCheck, Trust-Score, and address LLM-judge biases.
8. ARR page limits: 8 content pages (long), +1 on acceptance; unlimited references/appendix; mandatory Limitations; Responsible NLP checklist; AI-assistance disclosure.
9. Standard 2026 backbones and truly cross-family choices identified.

---

## Details

### AREA 1 — Scoop risk and direct competition

#### 1(a) When test-time deliberation HURTS — established prior art (treat as motivation, not novelty)
- **Huang et al., "Large Language Models Cannot Self-Correct Reasoning Yet," ICLR 2024** (arXiv:2310.01798). Abstract, verbatim: "LLMs struggle to self-correct their responses without external feedback, and at times, their performance even degrades after self-correction"; the body states "in most instances, the performance after self-correction... even deteriorates." The canonical citation for your claim (1).
- **Stechly, Valmeekam, Kambhampati, "On the Self-Verification Limitations of LLMs on Reasoning and Planning Tasks," ICLR 2025** (arXiv:2402.08115). GPT-4 on Game of 24, Graph Coloring, STRIPS: "significant performance collapse with self-critique and significant performance gains with sound external verification." Directly supports that a second self-pass converts into harm absent a sound verifier — exactly your arbitration-harm story.
- **Smit et al., "Should We Be Going MAD? A Look at Multi-Agent Debate Strategies for LLMs," ICML 2024** (PMLR v235; arXiv:2311.17371). Multi-agent debate "in their current form, do not reliably outperform other proposed prompting strategies, such as self-consistency"; Multi-Persona was among the worst protocols before hyperparameter tuning. Supports claim (2) that engineered diversity can convert into harm.
- **Chen et al., "Are More LLM Calls All You Need?", NeurIPS 2024** (arXiv:2403.02419). "Performance of both Vote and Filter-Vote can first increase but then decrease as a function of the number of LM calls." The formal backbone for claims (1) and (1d).
- **Free-MAD (arXiv:2509.11035, 2025):** "existing MAD approaches may obtain final answers that are even less accurate than the initial ones."

**CRITICAL SCOOP — rescue/harm decomposition already published:**
- **Qu, Fu, Hu, "Easier to Mislead Than to Correct: Harmful and Beneficial Revision in LLM Conformity," arXiv:2606.01637 (June 2026).** Defines verbatim a **"Harmful revision rate. The percentage of cases where an initially correct answer becomes wrong, P(a_f ≠ t | a_0 = t)"** and a **"Beneficial revision rate"** (initially wrong→correct). This is exactly your rescue/harm channel + harm rate — but in a *multi-agent conformity* setting, not self-refinement/escalation. Finding: all-wrong peers raise harmful revision (15.6%→51.5%) far more than all-correct peers raise beneficial revision (32.7%→62.9%); CoT and reflect-then-revise do not reliably fix this. **You must cite this and argue your contribution is the counterfactual-trained gate acting on the decomposition, not the decomposition metric itself.**
- **Yang et al., "A Decomposition of Self-Correction Capability for LLMs," ACL 2025** (2025.acl-long.203). Enumerates the 2×2 of correctness before/after self-correction, including the correct→wrong (harm) and wrong→correct (rescue) channels for a single model's second pass. Second precedent for the decomposition.

**Nobody builds a gate specifically to avoid harmful revisions using counterfactual labels + asymmetric cost** — confirmed as your closest defensible novelty (see 1c).

#### 1(b) Persona/role diversity vs. multi-model ensembles
- **Wang et al., "Unleashing the Emergent Cognitive Synergy…" (Solo Performance Prompting), NAACL 2024** (arXiv:2307.05300). Single LLM simulates multiple personas; "cognitive synergy only emerges in GPT-4 and does not appear in less capable models such as GPT-3.5-turbo and Llama2-13b-chat." Supports your claim (3) that persona diversity is capability-dependent.
- **Mixture-of-Agents (Wang et al. 2024), LLM-Blender, ChatEval, Multi-Persona debate (Liang et al., EMNLP 2024)** are the multi-model-ensemble comparators.
- **Gap:** No confirmed paper runs a *direct head-to-head* of single-model engineered persona diversity vs. a cross-family two-model ensemble *on the same task*, concluding the former wins because the latter "converts diversity into harm, not accuracy." **This is your most genuinely open claim.** The MAD result (Smit et al.) is the closest supporting evidence that diversity ≠ accuracy.

#### 1(c) Counterfactual-trained routers/cascades — your closest novelty
- **FrugalGPT (Chen, Zaharia, Zou, TMLR 2024; arXiv:2305.05176):** learned cascade on *confidence thresholds*.
- **Hybrid LLM (Ding et al., ICLR 2024; arXiv:2404.14618):** binary router jointly optimizing cost/quality via predicted query difficulty.
- **RouteLLM (Ong et al., ICLR 2025; arXiv:2406.18665):** routers learned from *preference data* (Chatbot Arena).
- **AutoMix (Aggarwal, Madaan et al., NeurIPS 2024; arXiv:2310.12963):** few-shot *self-verification* (confidence scalar) + POMDP meta-verifier; not counterfactual labels, no asymmetric cost.
- **TACIT-Switch (Lei & Huang, arXiv:2608.27911, Aug 2026):** explicitly notes "the desired supervision is counterfactual"; uses interval-censored teacher annotations + a mixture-cure threshold model for agent-trajectory handoff. Partially pre-empts the counterfactual-label idea but in a different (agent trajectory, one-way handoff) setting; an asymmetric harm-weighted cost could not be confirmed.
- **"When to Think Deeply: Inhibitory Deliberation for LLM Reasoning" (He & Feng, arXiv:2606.06745, June 2026):** controller trained from "paired fast-slow outcomes"; reports "corrective precision" (adjacent to the rescue channel) but no two-channel decomposition and no asymmetric cost. Single-model fast/slow, not cross-model escalation.
- **"Is Escalation Worth It? A Decision-Theoretic Characterization of LLM Cascades" (Bouchard, arXiv:2605.06350, May 2026):** duality/shadow-price framework for deferral thresholds on confidence; no counterfactual labels, no asymmetric cost.
- **"Cluster, Route, Escalate" (arXiv:2606.27457):** trains a classifier on task-correctness labels; reports false-positive escalations (correct answers escalated) — a cost-side notion adjacent to the harm channel.

**Bottom line 1(c): counterfactual escalation supervision exists, but the asymmetric cost that penalizes harmful escalation more than missed rescue (your λ·Ph term) is unconfirmed anywhere — this is the sharpest, most defensible novelty.**

#### 1(d) Test-time compute scaling limits
- **Snell et al., "Scaling LLM Test-Time Compute Optimally…" (arXiv:2408.03314, ICLR 2025).**
- **Brown et al., "Large Language Monkeys: Scaling Inference Compute with Repeated Sampling" (arXiv:2407.21787).**
- **Wu et al., "Inference Scaling Laws…" (arXiv:2408.00724).**
- **"When More Sampling Hurts: The Modal Ceiling and Correlation Ceiling of Test-Time Scaling" (arXiv:2606.28661, 2026)** — 2026 evidence that additional sampling reverses.
Together with Chen et al. (NeurIPS 2024), these support your efficiency-dominance framing (more compute stops paying or reverses).

#### 1(e) Learning to defer / selective prediction / conformal abstention
- Classical: **Geifman & El-Yaniv (selective classification); Mozannar & Sontag (learning to defer).**
- **"Learning Conformal Abstention Policies…" (arXiv:2502.06884, 2025):** RL over conformal thresholds with a scalar cost balancing predict/set/abstain.
- **ReDAct: Uncertainty-Aware Deferral for LLM Agents (arXiv:2604.07036, 2026):** step-local deferral to a stronger model under high predictive uncertainty.
- **Cost-sensitive conformal with asymmetric cost matrix (C_FN, C_FP, C_rev)** appears in clinical/high-stakes settings (arXiv:2607.27143; Nature Sci. Rep. 2026) — precedent that asymmetric-cost deferral is principled, but not in the LLM-arbitration setting. Cite to establish the principle, then claim novelty in applying it to LLM arbitration with counterfactual rescue/harm labels.

### AREA 2 — SOTA in financial document QA
- **FinQA (Chen et al., EMNLP 2021; arXiv:2109.00122):** 8,281 QA pairs; split 6,251/883/1,147 (train/dev/test); metric = execution accuracy (1% tolerance) + program accuracy. **Human expert ceiling 91.16%** — from two UpWork financial professionals scoring 92.25% and 90.06% execution accuracy (mean 91.16%; program accuracy 89.44%/85.53%, mean 87.49%); non-expert MTurk workers reached only 50.68%. Per the official repo (czyssrs/FinQA, 05/2022 correction), **FinQANet-RoBERTa-large is 61.24% execution / 58.86% program accuracy** (earlier higher numbers reflected a label-leak bug), and multi-step (≥3-step) accuracy collapses to 22.78%.
- **GPT-4 CoT ~78.03% exec** on FinQA test (Li et al., arXiv:2305.05862).
- **FinAgent-RAG (arXiv:2605.05409, 2026):** 76.81% FinQA exec, 78.46% ConvFinQA, 74.96% TAT-QA (retrieval setting); +5.62–9.32 pp over IterRAG; −41.3% API cost.
- **FinanceBench (Islam et al., Patronus AI; arXiv:2311.11944, 2023):** 150 public questions over SEC filings. Primary figures (Table 2): **Shared Vector Store GPT-4-Turbo = 29/150 = 19% correct** (68% incorrect), and GPT-4-Turbo with retrieval "incorrectly answered or refused to answer 81% of questions." The best *realistic* config was **Single Vector Store GPT-4-Turbo = 75/150 ≈ 50%**; the **Oracle GPT-4-Turbo setting reached 128/150 = 85%** (0% refusals) — the paper's own realistic ceiling. The paper also shows that moving evidence before the question swings GPT-4-Turbo "from 25% to 78%," underscoring context-management sensitivity.
  - 2026 preprint agentic results (**not yet peer-reviewed** — flag before citing): AgenticRAG (arXiv:2605.05538) GPT-5-mini agentic 92.00%, oracle 94.00%; MimirRAG (arXiv:2605.25030) 89.3% retrieval / 93.3% oracle; Self-Improving RAG (arXiv:2608.26706) 86% LLM-judge, 36.4% "Lazarus Rate" (recovering initially-incorrect answers — itself a rescue-channel metric worth citing in Area 1).
- **FinanceRAG / FinDER (ACM-ICAIF '24 competition):** FinDER (10-K jargon/abbreviation), FinQABench (hallucination detection); winners used multi-stage reranking + query expansion (Lee & Roh, arXiv:2411.16732, 2nd place).
- **FinSage (arXiv:2504.14493, CIKM 2025) and FinSAgent (arXiv:2607.18102, 2026):** multi-aspect / multi-agent financial RAG.
- **What a 2026 reviewer considers competitive:** headline accuracy is claimed ~76–92% on FinQA/FinanceBench, but the *reproducible, peer-reviewed* realistic baselines are far lower (~50% on FinanceBench). **Your ~0.64–0.72 supported correctness measures a strictly harder property (operand-level verbatim grounding + unit/period match + calculation consistency).** You MUST report a raw-accuracy number alongside SC so reviewers can calibrate, and show that SOTA systems' raw accuracy collapses under SC.

### AREA 3 — Benchmarks to fix the n=100 power problem
| Benchmark | Total | Test split | Gold evidence | Multi-step arithmetic | Operand/program supervision | Venue/Year |
|---|---|---|---|---|---|---|
| FinQA | 8,281 | 1,147 | Yes (gold facts+program) | Yes | Program-level | EMNLP 2021 |
| ConvFinQA | ~3,892 convos | 434 | Yes | Yes (conversational) | Program-level | EMNLP 2022 |
| TAT-QA | 16,552 | 1,669 | Yes (table+para) | Yes (40%+) | Answer+derivation | ACL 2021 |
| MultiHiertt | 10,440 | 1,566 | Yes (avg 7.02 supporting facts; text+table evidence indices) | Yes (avg 2.47 steps) | Program + supporting facts | ACL 2022 |
| DocFinQA | extends FinQA (150+ page docs) | — | Document-level | Yes | Program | 2024 |
| FinanceBench | 150 public | 100 (your split) | Yes (oracle) | Some | Answer+evidence | 2023 |

- **MultiHiertt statistics confirmed to Zhao et al. ACL 2022 (arXiv:2206.01347, Table 3; aclanthology.org/2022.acl-long.454, pp. 6588–6600):** 10,440 examples, split 7,830/1,044/1,566 (75/10/15%), avg 7.02 annotated supporting facts, 48.74% of questions require both text and table evidence.
- **Strong recommendation:** Promote **MultiHiertt** (test n=1,566, program + supporting-fact annotations, hierarchical multi-table multi-step) to the primary multi-step, evidence-grounded benchmark. It fixes the power problem and has operand-level supervision compatible with your answer contract. TAT-QA (test 1,669) is a second option. Non-financial generalization: DROP, TabMWP, HybridQA, OTT-QA, FeTaQA, QASPER.

### AREA 4 — Automatic-metric certification norms
- **Position "supported correctness" against:** AIS (Rashkin et al.), ALCE (Gao et al.) — statement-wise citation recall + per-citation precision (Grounded Citation F1); RAGChecker; RAGAS; ARES (reports 25.9% accuracy improvement over RAGAS via prediction-powered inference for CIs); MiniCheck; Trust-Score/TrustRAG (arXiv:2409.11242) — grounded attribution + learning to refuse; FActScore.
- **Known limits reviewers cite:** an audit of eight automatic scorers finds none transfers across attribution datasets (rankings invert, Kendall τ = −0.64; an NLI scorer's AUROC drops 0.90→0.53 on long-form). Use this to justify your human certification.
- **LLM-judge biases you must address:** position bias (Zheng et al. 2023), self-preference/self-enhancement (Panickssery et al., NeurIPS 2024, arXiv:2404.13076 — links self-preference to self-recognition; Wataoka et al., arXiv:2410.21819), verbosity bias. Best practice: randomize answer order, avoid a judge from the answerer's family, report human–human agreement. **Your deterministic, verbatim-containment SC metric is an advantage** — it sidesteps most LLM-judge biases; foreground this.
- **Certification norms reviewers expect:** report inter-annotator agreement BETWEEN humans (your Cohen's κ=0.84 in a separate audit is good), disclose audit sample size, release annotation guidelines, and report false-positive vs false-negative rates of the metric vs human labels, not just aggregate agreement. Your 0.975 numeric / 0.867 qualitative agreement should carry CIs and an FP/FN breakdown.

### AREA 5 — Statistical reporting for small-n paired comparisons
- **Card et al., "With Little Power Comes Great Responsibility," EMNLP 2020** (arXiv:2010.06595): the paper reviewers will cite against your n=100. Verbatim findings: "for several tasks in the popular GLUE benchmark, small test sets mean that most attempted comparisons to state of the art models will not be adequately powered," and "typical test sets of 2000 sentences have approximately 75% power to detect differences of 1 BLEU point." Pre-empt with a minimum-detectable-effect (MDE) / power statement.
- **Dror et al., "The Hitchhiker's Guide to Testing Statistical Significance in NLP," ACL 2018.** Ulmer et al., "deep-significance."
- **With b=5, c=0 discordant pairs at n=100:** two-sided exact McNemar p=0.0625 is not significant — reviewers will reject a bare "significantly better" claim. **Acceptable framings:** (i) **Pareto/efficiency dominance** — equal-or-better SC at 20–29% lower token cost, shown with a cost-accuracy frontier; (ii) **non-inferiority** with a pre-specified margin δ (justify δ from practical significance, e.g., ≤1 SC point; report the one-sided non-inferiority test + bootstrap CI on the paired difference); (iii) report exact discordant counts openly. **Flagged as overclaiming:** calling FinanceBench multi-step "significant," or implying superiority when c=0 means you never observed the arbitrated system lose to the selector. Add bootstrap CIs, Holm correction across the baseline family, and multiple-seed variance (even greedy decoding has NIM/batching nondeterminism).

### AREA 6 — Venue mechanics
- **ARR cycles (post-May 2025): 10-week cycles, ~5/year.** Example dates from the ARR calendar: EMNLP 2026 submission May 25, 2026 / commitment Aug 2, 2026; EACL 2027 submission Aug 3, 2026 / commitment Oct 11, 2026. Verify exact 2026–2027 cycle dates at aclrollingreview.org/dates at submission time.
- **Two-step process:** submit to ARR → receive reviews/meta-review → commit to a venue (ACL/NAACL/EMNLP/EACL 2027). A paper under active ARR review cannot be committed simultaneously; between commitment and decision it cannot be resubmitted to ARR.
- **Page limits (main-track long):** 8 content pages + unlimited references and appendices; +1 content page (to 9) on acceptance. **Mandatory Limitations section** (uncounted; papers without it are desk-rejected). Optional Ethics/Broader Impact (uncounted). **Responsible NLP checklist** mandatory; improper completion (blanket "yes," missing section references) can trigger desk rejection. **AI-assistance disclosure** required (acknowledgements or checklist).
- **Review form scores:** Soundness, Excitement, Overall Assessment, plus confidence and reproducibility/ethics components. **Main-track vs industry-track:** main track demands substantial, original, completed work with strong soundness AND excitement; industry track weights real-world deployment/practical impact. Your upgrade needs to raise the *excitement/novelty* framing (asymmetric-cost counterfactual gate + the diversity-becomes-harm finding), not just soundness.

### AREA 7 — Experimental matrix upgrade (late 2026)
- **(a) Small answerer 7–14B:** Llama-3.1-8B, Qwen3-8B, Gemma-3-12B, Phi-4, OLMo-2.
- **(b) Mid-scale 30–80B:** Llama-3.3-70B (your current), Qwen3-32B/A22B, Gemma-3-27B, DeepSeek-R1-Distill-70B.
- **(c) Frontier closed model:** GPT-5-class, Claude Sonnet/Opus-class, Gemini-class — but flag reproducibility concerns (versioning, deprecation) per ACL norms; report exact snapshot dates and treat as supplementary.
- **(d) Genuinely different architecture family from Llama/Qwen:** **DeepSeek-V3/R1** (MoE + Multi-head Latent Attention + Multi-Token Prediction), **Gemma 3** (interleaved local/global sliding-window attention), **OLMo 2** (fully open, best for reproducibility), **Phi-4** (distinct synthetic-data lineage), **Mistral/Mixtral** (sliding-window / MoE). Note: **Qwen and Llama are often treated as the same broad dense-transformer family for ensemble-diversity arguments** — your current Llama-3.3 + Qwen3 pairing is a weak "architectural diversity" claim. **This directly strengthens claim (2): use a truly cross-architecture ensemble (e.g., Llama+DeepSeek or Llama+Gemma/OLMo) as the decorrelated-errors comparator.**
- **NVIDIA NIM:** Llama-3.3-70B and Qwen3 families are on NIM; DeepSeek-R1, Gemma, Mistral commonly available. Verify per-model NIM catalog at submission. Reproducibility: pin model versions, log NIM container tags, report decoding params.

## Gap analysis: your three headline claims vs. the literature

**Claim (1): Unconditional arbitration reduces accuracy; harm-averse gate matches/beats it at 20–29% lower cost.**
- *Status:* The premise is **already established** (Huang 2024; Stechly 2025; Smit 2024; Chen NeurIPS 2024). Your *specific* contribution — a learned gate that recovers accuracy while cutting cost via harm-averse escalation — is **novel in the financial-RAG operand-grounded setting**, but cascade/deferral work (FrugalGPT, AutoMix, Hybrid LLM) covers the generic cost-cutting mechanism.
- *What a reviewer will demand:* a cost-accuracy frontier vs. FrugalGPT-style and AutoMix-style baselines (add a FrugalGPT-threshold baseline to your budget-matched random + confidence-only set); the efficiency-dominance framing with CIs; and evidence the gate generalizes beyond one dataset.

**Claim (2): Engineered persona diversity within one model beats a cross-family two-model ensemble.**
- *Status:* **Genuinely open** — no confirmed head-to-head publication. Adjacent evidence (MAD underperforms; SPP synergy is capability-gated) is supportive but not equivalent.
- *What a reviewer will demand:* a *true* cross-architecture ensemble (not Llama+Qwen — use Llama+DeepSeek/Gemma), explicit error-decorrelation measurement, and a decomposition showing the ensemble's extra diversity flows into the harm channel. Because c=0 on FinanceBench, prove this on MultiHiertt.

**Claim (3): The unifying variable is "arbitration harm rate," driven by answer-contract adherence, not capability or diversity.**
- *Status:* **The "harm rate" metric itself is now pre-empted** (Qu et al. 2606.01637 "harmful revision rate"; Yang et al. ACL 2025). Your novelty is the **causal attribution to contract adherence** and use of the harm rate as a *control variable across models/architectures*, plus the counterfactual-trained asymmetric gate.
- *What a reviewer will demand:* an ablation isolating contract adherence (toggle the ≤15-token verbatim operand quote requirement) showing harm rate moves with it independent of capability; correlation of harm rate with SC across all model pairs.

## Recommendations
1. **Reposition, don't retract, claims (1) and (3).** In Related Work, explicitly cite Qu et al. (arXiv:2606.01637) and Yang et al. (ACL 2025) for the rescue/harm decomposition, and TACIT-Switch + inhibitory-deliberation for counterfactual supervision. State your delta in one sentence: *"Unlike prior rescue/harm analyses, we train an escalation gate on counterfactual rescue/harm labels under an asymmetric cost that penalizes harm above missed rescue, and use the resulting harm rate as the unifying explanatory variable."*
2. **Make the asymmetric cost the headline novelty** — the one element not found anywhere. Give it a clean formal treatment and an ablation over λ (you use λ=1.5) showing the harm-averse regime dominates the symmetric (λ=1) and confidence-only regimes.
3. **Fix statistical power before resubmission.** Add MultiHiertt (test n=1,566) as the primary multi-step benchmark; keep FinanceBench as a secondary case study framed as Pareto/efficiency dominance + non-inferiority with a pre-specified δ; report exact discordant counts, bootstrap CIs, Holm correction, and an MDE statement citing Card et al. (2020).
4. **Report raw accuracy next to SC.** Show that headline systems (FinAgent-RAG 76.81%, GPT-4 CoT ~78% on FinQA; realistic FinanceBench ~50%) drop sharply under operand-level SC; this justifies your lower absolute numbers and makes SC the contribution.
5. **Upgrade the cross-family ensemble** to a truly different architecture (Llama+DeepSeek or Llama+Gemma/OLMo), because Llama+Qwen is a weak "architectural diversity" pairing; measure error decorrelation explicitly.
6. **Add a FrugalGPT/AutoMix-style baseline** to the cascade family so reviewers see you beat learned confidence cascades, not just random/confidence-only routes.
7. **Defend the evaluator.** Report human–human agreement, audit size, FP/FN breakdown, release guidelines, and note your deterministic verbatim-containment metric avoids LLM-judge biases (Panickssery 2024; Zheng 2023). Position SC against ALCE/RAGChecker/Trust-Score as an operand-level, numeric extension.
8. **Venue path:** target ACL 2027 or NAACL 2027 main track via ARR; budget for at least one revise-and-resubmit cycle. Ensure Limitations + Responsible NLP checklist + AI-disclosure are complete to avoid desk rejection.

**Thresholds that change the recommendation:** If MultiHiertt reproduces the FinanceBench efficiency-dominance with a significant McNemar result (p<0.05), upgrade to a superiority claim. If the truly cross-architecture ensemble does NOT convert diversity into harm, claim (2) weakens and should be reframed as conditional. If an asymmetric-cost counterfactual escalation paper appears before submission, pivot the novelty to the financial operand-grounded SC metric + the mechanistic contract-adherence finding.

## Caveats
- Several closely competing papers carry 2026 arXiv IDs (2605–2608 range) and may not yet be peer-reviewed (TACIT-Switch, inhibitory deliberation, FinAgent-RAG, AgenticRAG, MimirRAG, Self-Improving RAG, Qu et al.); verify their status and final numbers before citing as established. The ~89–92% agentic FinanceBench figures in particular come from these unrefereed preprints.
- FinQA "~89% task-specific SOTA" circulating in secondary blog summaries could not be tied to a named primary system and is omitted here; the defensible peer-reviewed reference points are FinQANet 61.24% exec, GPT-4 CoT ~78%, human expert 91.16%.
- Exact ARR 2026–2027 cycle dates and NIM model availability shift; confirm both at submission time from aclrollingreview.org/dates and the NVIDIA NIM catalog.
- The claim that no paper uses an asymmetric harm-weighted escalation cost is an absence-of-evidence finding from a bounded search, not proof of absence; frame your novelty as "to our knowledge."
- Frontier closed-model numbers (GPT-5/Claude/Gemini on finance benchmarks) come partly from vendor/aggregator sources, are not reproducible, and should be treated as directional.