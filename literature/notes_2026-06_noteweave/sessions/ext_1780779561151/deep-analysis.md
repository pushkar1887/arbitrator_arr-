<!-- Updated: 2026-06-07T03:26:37.159381 -->
# Deep Analysis — Synthesis

3 paper(s) analyzed.

- [DiSRouter: Distributed Self-Routing for LLM Selections](papers/disrouter_distributed_self-routing_for_llm_selections/analysis.md)
- [Self-Routing: Parameter-Free Expert Routing from Hidden States](papers/self-routing_parameter-free_expert_routing_from_hidden_states/analysis.md)
- [ACAR: Adaptive Complexity Routing for Multi-Model Ensembles with Auditable Decision Traces](papers/acar_adaptive_complexity_routing_for_multi-model_ensembles_with_auditable_decision_traces/analysis.md)

### DiSRouter: Distributed Self-Routing for LLM Selections
**Source:** [`.noteweave/papers/disrouter_distributed_self-routing_for_llm_selections/analysis.md`](papers/disrouter_distributed_self-routing_for_llm_selections/analysis.md)

## TECHNICAL SUMMARY

The paper proposes **DiSRouter (arxiv:2510.19208)**, a distributed routing framework for selecting among multiple LLMs without a centralized router. Formally, Section **2.1** defines a routing policy \( \pi : X \to M \), per-query binary correctness score \(A(m_i, x_j)\in\{0,1\}\), fixed per-model cost \(c_i\in[0,1]\), and a combined **Utility** metric (Section **2.1**, Eq. (2)) controlled by a preference factor \(\alpha\), where smaller \(\alpha\) prioritizes accuracy and larger \(\alpha\) prioritizes cost. In the distributed version, the system uses local policies \(\Pi=\{\pi_1,\dots,\pi_K\}\) over agents (Section **2.2.2**), with evaluation restricted to monotone routing “to agents of a higher index,” and in practice instantiated as a **cascade** where each agent either answers or rejects to the next larger model (Section **3.1**, Figure **2**).

The key training contribution is the two-stage **Self-Awareness Training** pipeline (Section **3.2**). In **SFT** (Section **3.2.2**), each target LLM performs \(N\) CoT trials per training query; the frequency of correct answers estimates capability. Queries with correctness frequency below threshold \(\delta\) are relabeled with the rejection response **“I don’t know”**, while others are converted into an answer template using an extraction LLM (Appendix **A.12.2**, Tables **23–24**). The threshold is scenario-dependent: \(\delta = 1-\alpha\) (Section **3.2.2**). In **RL** (Section **3.2.3**), the model is trained with a scenario-conditioned reward depending on \(\alpha\) and a reliability factor \(\gamma\); the paper’s “Reward Rationality Analysis” states the induced answering threshold is \(f(\alpha)=(1-\alpha)^\gamma\) and uses \(\gamma=0.5\) (Section **3.2.3**, Figure **3**).

Datasets: Section **4.1** uses seven “in-domain” QA/reasoning benchmarks—**GSM8K, ARC, MMLU, RACE-HIGH, OpenbookQA, DROP, CosmosQA**—for both training/evaluation, and three “out-of-domain” benchmarks—**SQuAD, HellaSwag, HeadQA**—for generalization. Appendix **A.2**, Table **11** lists train/test sizes; e.g., MMLU has **4,993 train / 14,042 test**, DROP **15,480 / 9,535**, SQuAD **86,821 / 5,928**. All evaluation is **zero-shot CoT** with **accuracy** as the metric (Section **4.1**).

The LLM pool is the **Qwen2.5-Instruct** family at **0.5B, 1.5B, 3B, 7B, 14B** with normalized costs **0.1, 0.2, 0.4, 0.7, 0.9** (Section **4.1**, Table **1**). Baselines include **Smallest/Largest/Random**, plus **RouteLLM, FrugalGPT, Automix, FORC, GraphRouter**, and an **Oracle** (Section **4.1**). Training uses **10,000** in-domain samples for SFT (1 epoch, LR \(10^{-5}\), **4 A800 GPUs**) and **10,000** for RL (Reinforce++, 1 epoch, LR \(10^{-6}\), **8 A800 GPUs**) (Section **4.1**).

Key reported results: on in-domain tasks, DiSRouter+RL attains utility **0.73 / 0.61 / 0.52** for \(\alpha=0.2/0.5/0.8\), versus best router-baseline utilities **0.68 / 0.53 / 0.45** (Table **2**). On OOD Balance, DiSRouter+RL reaches **0.48** utility versus **0.39** for GraphRouter (Table **3**). In the self-assessment comparison, intrinsic DiSRouter classification on 7B yields **0.80 accuracy / 0.81 F1**, versus **0.71 / 0.77** for an 8B external LLM classifier (Table **5**).

## CORE CLAIM

“**Extensive experiments demonstrate that DiSRouter significantly outperforms existing routing methods in utility across various scenarios, effectively distinguishes between easy and hard queries, and shows strong generalization to out-of-domain tasks**” (Abstract).

## MAIN RISKS

1. **The central “distributed” claim is only evaluated on a fixed linear cascade, not on general distributed routing networks.**  
   Evidence: the introduction says “**our evaluation focuses on the cascade architecture**” and alternative topologies are only a “prospect” explored in discussion (Section **1**); Section **3.1** further says “**we adopt a simple cascade structure for DiSRouter in this work**”; Section **6** says more complex topologies would require “**system-level information during the inference phase**.”  
   Threat: this weakens the claim in the abstract/introduction that the paper shows a broadly “distributed” and “scalable” routing paradigm, because only one acyclic nearest-neighbor cascade is actually validated.  
   Why decision-relevant: a practitioner considering tree/mesh or heterogeneous production routing cannot infer the method will work beyond this narrow cascade setting.

2. **Training and evaluation are confounded by using the same in-domain datasets for both self-awareness training and final evaluation.**  
   Evidence: Section **4.1** states “**These datasets serve as in-domain data for model training and evaluation**,” and the SFT/RL data are “**10,000 training samples from all in-domain datasets**” / “**10,000 training samples**.”  
   Threat: the core claim that the method improves routing utility may partly reflect benchmark-specific alignment to these seven datasets rather than a generally better routing mechanism.  
   Why decision-relevant: if routing gains depend on dataset-specific training exposure, deployment to new tasks may underperform despite the reported in-domain gains.

3. **The main gains are reported without variance estimates, confidence intervals, or multi-seed runs.**  
   Evidence: Table **2** and Table **3** report single aggregate values only; Section **4.1** gives training hyperparameters but no number of seeds; the reproducibility statement claims details are “thoroughly documented” but does not mention random seeds or uncertainty estimation.  
   Threat: the superiority claim in Table **2**—e.g., utility **0.61** vs **0.53** in Balance—cannot be judged for statistical stability.  
   Why decision-relevant: routing systems are often sensitive to prompt, dataset mix, and RL randomness; without variance, adopters cannot know if the observed margins are robust.

4. **Baseline fairness is weakened by paper-specific substitutions and scenario-specific retraining asymmetry.**  
   Evidence: Appendix **A.4** says for **FrugalGPT** and **FORC** the authors replaced the original DistilBERT score models with “**a higher-performing trained Qwen2.5-0.5B-Instruct as a substitute**”; Section **4.2** argues “**unlike baselines like GraphRouter that are scenario-dependent and require re-training for each scenario, DiSRouter is a single, unified system**,” while Appendix **A.4** indeed tunes GraphRouter separately per scenario.  
   Threat: comparisons mix original methods with modified implementations and training regimes, making it unclear whether DiSRouter’s advantage is due to method or implementation choices.  
   Why decision-relevant: practitioners comparing against established routers need confidence that reported advantages survive fair, compute-matched, faithful baseline setups.

5. **The “intrinsic self-awareness is more effective than external assessment” claim is tested on one model/task framing and may be label-circular.**  
   Evidence: Section **4.3** says the binary label is “**the correctness of its greedy-search response on each query**” for the **7B** model; Appendix **A.7** says the training labels for external classifiers are generated by “**the Qwen2.5-7B-Instruct model**” itself.  
   Threat: the comparison in Table **5** may favor the aligned model because the task is defined around predicting that same model’s own correctness under a specific decoding setup.  
   Why decision-relevant: if the superiority only holds for self-prediction under self-generated labels, it does not establish that intrinsic routing generally beats external routers in real mixed-model systems.

## DOMAIN-SPECIFIC CONCERNS

1. **Routing cost is omitted from the optimization despite being method-dependent and nonzero.**  
   Evidence: Section **2.1** says routing overhead is “**typically negligible ... and is therefore not considered in this work**”; yet Appendix **A.1**, Table **8** shows DiSRouter average latency **0.081s** vs GraphRouter **0.024s** and RouteLLM **0.048s**, with worst-case **0.241s** vs **0.028s** / **0.063s**.  
   Concern: in LLM routing, latency is often part of deployment utility; omitting it structurally favors generative reject-based methods that incur extra token generation.  
   Why subfield-specific: production LLM routing is usually constrained by latency/throughput, not just per-call model cost.

2. **The method depends on explicit abstention behavior, which is brittle under prompt style and model family differences.**  
   Evidence: the system implements routing through a literal rejection action “**I don’t know**” (Section **3.1**; Appendix **A.12.2**, Table **23**), and scenario behavior is controlled by prompt instructions such as “**Only choose to answer if you are completely certain**” (Appendix **A.12.1**, Table **22**). Appendix **A.9.1**, Table **16** shows raw open-source models have poor intrinsic self-awareness, including 0.5B where **Acc_ans 32.07 < Acc_rej 38.07**.  
   Concern: abstention prompting is known to be unstable across prompts/models, and the paper shows it is poor pre-alignment; deployment robustness under prompt drift is untested.  
   Why subfield-specific: abstention-based routing can silently fail when models stop following refusal format.

3. **The evaluation regime is narrow for routing research: all main tasks are single-turn zero-shot QA/reasoning with accuracy, not realistic conversational or tool-using workloads.**  
   Evidence: Section **4.1** states evaluation is “**zero-shot Chain-of-Thought**” and “**accuracy**” on seven benchmark datasets; Section **6** only discusses future extensions to richer distributed systems.  
   Concern: many routing systems are deployed for multi-turn assistant tasks, long-context tasks, tool use, or open-ended generation, none of which appear in the main benchmark.  
   Why subfield-specific: routing behavior often changes substantially when context length, interaction state, or tool availability matter.

4. **The modularity claim ignores that adding new model families still requires self-awareness alignment for those new agents.**  
   Evidence: Section **4.2** claims “**plug-and-play modularity**” and validates dropping agents without retraining; but Appendix **A.10** says when adding Gemma/Phi models, the authors “**applied the Self-Awareness Training pipeline to these two newly introduced models**.”  
   Concern: removal may be plug-and-play, but addition is not unless the new model already has suitable abstention behavior.  
   Why subfield-specific: in model-routing systems, operational modularity depends on whether new backends can be integrated without extra alignment/training.

## STRENGTHS

- The method is specified clearly as a local-policy cascade with answer/reject actions, including a formal utility objective in Section **2.1** and distributed policy decomposition in Section **2.2.2**.  
- The training pipeline is concrete: SFT thresholding by \(\delta=1-\alpha\) (Section **3.2.2**) and scenario-conditioned RL with reliability factor \(\gamma\) (Section **3.2.3**, Figure **3**).  
- The paper reports stronger utility than all listed baselines on in-domain tasks across all three scenarios; e.g., in Table **2**, DiSRouter+RL gives **0.73 / 0.61 / 0.52** utility versus best baseline **0.68 / 0.53 / 0.45**.  
- The paper includes an OOD evaluation rather than only in-domain benchmarks; in Table **3** (Balance), DiSRouter+RL achieves **0.48** utility versus GraphRouter **0.39** and FORC **0.36**.  
- The authors attempt a targeted analysis of self-assessment versus external classifiers; Table **5** reports intrinsic self-assessment at **0.80 accuracy / 0.81 F1** versus **0.71 / 0.77** for the 8B external classifier.  
- The appendix provides implementation detail for baselines, including hyperparameters for RouteLLM, FORC, and GraphRouter (Appendix **A.4**).  
- The paper audits time overhead explicitly rather than ignoring it entirely; Appendix **A.1**, Tables **6–8** quantify rejection cost and latency.

## WEAKNESSES

- The abstract and introduction claim broad distributed flexibility, but all actual experiments use only a nearest-neighbor cascade; Section **3.1**: “**we adopt a simple cascade structure ... in this work**,” and Section **6** relegates richer topologies to future work.  
- Theoretical distributed optimization is asserted without demonstrating that independently maximizing local utilities yields the global utility optimum; Section **2.2.2** says the systemic problem “**can be decomposed**” and each agent optimized “**independently**,” but no proof or assumptions are provided in the main text.  
- In-domain training/evaluation are not cleanly separated; Section **4.1** explicitly says the seven datasets “**serve as in-domain data for model training and evaluation**.”  
- No error bars, seed counts, or significance tests are reported for the main comparisons in Tables **2–5**.  
- Baseline implementations are modified away from their original formulations; Appendix **A.4** replaces DistilBERT with Qwen2.5-0.5B for **FrugalGPT** and **FORC**.  
- The utility metric excludes routing overhead despite Appendix **A.1** showing DiSRouter latency is materially higher than predictive routers in Table **8**.  
- The modularity claim is overstated: Section **4.2** highlights no-retraining removal, but adding new families in Appendix **A.10** required running the full Self-Awareness Training pipeline on the new agents.  
- The “intrinsic beats external” evidence is narrow and somewhat circular because the labels are the target model’s own greedy correctness; Section **4.3** and Appendix **A.7**.  
- The main evaluation uses only aggregate averages across datasets; Table **2** says “**average values across multiple datasets**,” masking per-dataset failures or instability.  
- The ethics statement is vacuous: “**there are no ethical issues to be disclosed**” (Ethics Statement), despite use of healthcare data (**HeadQA**, Section **4.1**) and closed-source APIs in Appendix **A.9.2**.

## FORENSIC DEEP-DIVE

### Confounds: in-domain gains may reflect benchmark-specific alignment

**Issue.** The paper trains self-awareness on the same benchmark suite used for its main in-domain evaluation.

**Evidence.** Section **4.1**: “**These datasets serve as in-domain data for model training and evaluation.**” The same section also states SFT uses “**10,000 training samples from all in-domain datasets**” and RL uses “**10,000 training samples**.”

**Why it matters.** The core claim is that DiSRouter improves routing by leveraging intrinsic self-awareness. But if the model is explicitly aligned on samples drawn from those benchmark distributions, then the gains in Table **2** may partly measure benchmark adaptation rather than general routing quality. This is especially relevant because the learned behavior is scenario-conditioned abstention, which can be highly dataset-specific.

**What it breaks.** It weakens the interpretation of Table **2** as evidence of a generally superior routing principle.

---

### Scope: “distributed routing” is mostly untested rhetoric

**Issue.** The paper’s broad claims about distributed routing, flexibility, and scalability are not matched by evaluation beyond a simple linear cascade.

**Evidence.**
- Section **1**: “**our evaluation focuses on the cascade architecture**.”
- Section **3.1**: “**we adopt a simple cascade structure for DiSRouter in this work**.”
- Section **6**: more complex topologies “**would need ... system-level information during the inference phase**.”

**Why it matters.** The abstract claims “**This distributed design offers superior flexibility, scalability, and generalizability**.” But the actual tested system is a monotone sequence of models ordered by cost, where each agent only forwards to the next larger agent. That is far weaker than demonstrating a distributed router over arbitrary agent networks.

**What it breaks.** It undermines the “distributed paradigm shift” framing; the evidence supports a trained abstention cascade, not a validated general distributed routing architecture.

---

### Eval Gaps: absence of statistical rigor

**Issue.** Main reported gains lack variance, confidence intervals, or multi-seed replication.

**Evidence.** Tables **2**, **3**, and **5** provide only point estimates. Section **4.1** lists learning rates, batch sizes, and GPUs, but nowhere states multiple seeds or uncertainty reporting.

**Why it matters.** RL and prompt-conditioned LLM training can be unstable. Reported margins like Balance utility **0.61** (DiSRouter+RL) vs **0.53** (GraphRouter) in Table **2** may or may not be robust. Without variance, it is impossible to know.

**What it breaks.** It weakens confidence in the ranking that underpins the acceptance-worthy contribution.

---

### Fairness of comparison: modified baselines and asymmetrical retraining

**Issue.** Several baseline implementations are altered, and scenario-specific training burdens differ across methods.

**Evidence.**
- Appendix **A.4**, FrugalGPT: “**we opted for a higher-performing trained Qwen2.5-0.5B-Instruct as a substitute**” for the original DistilBERT score model.
- Appendix **A.4**, FORC: “**We replaced this with a more capable trained Qwen2.5-0.5B-Instruct**.”
- Section **4.2** emphasizes DiSRouter is “**a single, unified system**” while “**GraphRouter ... require[s] re-training for each scenario**”; Appendix **A.4** indeed tunes separate GraphRouter hyperparameters for each scenario.

**Why it matters.** A comparison is strongest when implementations are faithful and compute-matched. Here, some baselines are upgraded in architecture but also inherit the paper’s tuning choices, while DiSRouter benefits from a unified multi-scenario training design. The comparison may still be informative, but it is not clean enough to support strong “outperforms existing routing methods” rhetoric.

**What it breaks.** It makes the size of the claimed advantage less trustworthy.

---

### Math & logic: local-to-global optimization claim is asserted, not established

**Issue.** The paper claims global optimization can be decomposed into independent local optimization, but the main text gives no theorem or conditions.

**Evidence.** Section **2.2.2** states: “**the complex systemic optimization problem can be decomposed, allowing each agent’s routing policy \(\pi_i\) to be optimized independently**,” and each agent learns by maximizing “**its own expected local utility \(U_i\)**.”

**Why it matters.** In cascaded routing, one agent’s reject policy changes the query distribution seen by later agents. Independent optimization is therefore generally coupled unless the local objective is specially derived. The paper says “**the design of \(U_i\) can be tailored**,” but the main text does not prove that the chosen RL reward actually yields a globally utility-optimal system.

**What it breaks.** It weakens a central conceptual justification for the framework’s scalability and modularity.

---

### Latency/cost mismatch between claimed utility and deployment reality

**Issue.** Utility ignores routing overhead even though DiSRouter incurs higher latency than lightweight routers.

**Evidence.**
- Section **2.1** excludes routing overhead as “**typically negligible**.”
- Appendix **A.1**, Table **8**: DiSRouter average system latency **0.081s**, versus GraphRouter **0.024s** and RouteLLM **0.048s**; worst case **0.241s** vs **0.028s** and **0.063s**.
- Appendix **A.1** concludes “**the introduced overhead remains minimal**.”

**Why it matters.** For online routing, latency is often part of cost. Even if token-generation overhead is small relative to long answers, the paper’s own Table **8** shows a 1.7–3.4× latency increase over predictive routers for time-to-first-token.

**What it breaks.** It limits the relevance of the reported utility numbers for real serving environments.

---

### Scope of “intrinsic beats external” evidence is too narrow

**Issue.** The self-assessment comparison uses a single target model and a self-defined label.

**Evidence.**
- Section **4.3**: “**We targeted the 7B model, using the correctness of its greedy-search response on each query as ground truth.**”
- Appendix **A.7**: “**We used the Qwen2.5-7B-Instruct model to generate ground truth labels for classification.**”

**Why it matters.** Predicting one model’s own greedy correctness is not the same as predicting the best model in a pool, nor the same as routing utility. Table **5** therefore supports a narrower statement—self-prediction on this setup—than the broader conclusion that “external evaluation” is inferior in general.

**What it breaks.** It overextends a diagnostic result into a general argument against centralized routing.

## MISSING EVALUATIONS

1. **Multi-seed results with confidence intervals for Tables 2–5.**  
   Claim tested: that DiSRouter “significantly outperforms” baselines (Abstract; Table **2**).  
   Why missing matters: without variance, the reported utility gaps may not be stable enough for adoption.

2. **Held-out-domain training/evaluation split where self-awareness is trained on some in-domain datasets and tested on disjoint unseen in-domain tasks.**  
   Claim tested: that gains reflect better routing rather than adaptation to the same benchmark family (Section **4.1**).  
   Why decision-relevant: practitioners need to know if the approach transfers beyond the exact datasets used for training.

3. **Per-dataset rather than only averaged results for the main in-domain comparisons.**  
   Claim tested: that DiSRouter is broadly superior, not driven by a subset of tasks (Table **2** reports only averages).  
   Why decision-relevant: adopters care whether the method fails on specific task types such as DROP or MMLU.

4. **A compute/latency-aware utility metric including routing overhead.**  
   Claim tested: that DiSRouter balances performance and cost better than predictive routers (Section **2.1**, Appendix **A.1**).  
   Why decision-relevant: deployment selection often depends on latency budgets, not just normalized model cost.

5. **Ablation isolating SFT-only, RL-only, and reward-design choices across all scenarios and datasets.**  
   Claim tested: that the “localized reward” and two-stage pipeline are both necessary contributions (Abstract; Section **3.2**).  
   Why decision-relevant: without disentangling contributions, practitioners cannot know which training stage is actually needed.

6. **Evaluation on non-cascade topologies or, at minimum, a simulated branching variant.**  
   Claim tested: the paper’s broad distributed-network claims (Section **1**, Section **6**).  
   Why decision-relevant: many real systems do not operate as strict cost-ordered cascades.

7. **Robustness to prompt variation and refusal-format drift.**  
   Claim tested: that self-awareness can be operationalized reliably through reject behavior (Section **3.1**, Appendix **A.12.1–A.12.2**).  
   Why decision-relevant: production prompts evolve; brittle abstention behavior would break routing.

8. **Comparison to stronger centralized routers matched in parameter budget and/or using the same backbone family as the routed models.**  
   Claim tested: that intrinsic assessment is more effective than external assessment (Section **4.3**, Table **5**).  
   Why decision-relevant: the current evidence does not rule out stronger centralized assessors.

## SHARPEST FLAW

The sharpest flaw is the **training/evaluation confound in the main benchmark suite**: Section **4.1** explicitly states that the seven in-domain datasets “**serve as in-domain data for model training and evaluation**,” while SFT and RL both use **10,000** samples drawn from these in-domain datasets. Since the paper’s main utility claim rests on Table **2**, this setup makes it unclear whether DiSRouter is demonstrating a generally better routing mechanism or simply learning benchmark-specific abstention behavior on the same task families it is later evaluated on. That directly weakens the paper’s core claim of a superior routing paradigm rather than a dataset-conditioned alignment recipe.

## ACCEPTANCE RECOMMENDATION

**Weak Reject**

**Reasoning:** strong empirical tables are offset by the in-domain train/eval confound (Section **4.1**), lack of statistical rigor (Tables **2–5**), and overclaimed generality beyond the only tested cascade architecture (Sections **1**, **3.1**, **6**).

## DATASET & DEPLOYMENT AUDIT

### DATASETS

- **Construction bias via model-generated training labels and responses.**  
  Section **3.2.2** constructs SFT labels by running the **target LLM** for \(N\) CoT trials and marking low-frequency-correct queries as reject; accepted responses are then standardized. Appendix **A.12.2** further states: “**we use an extraction LLM (Qwen2.5-14B-Instruct) to extract the thinking steps and the final answer from the original Qwen model’s response**.” This means the training data are partially synthetic/model-generated, and selection artifacts from the base model’s own uncertainty may shape the learned routing behavior.

- **Synthetic/LLM-annotated data with circularity risk.**  
  The same Appendix **A.12.2** shows a second LLM is used to extract reasoning and final answers for the SFT “Answer” template. This creates circularity risk: the model is trained to imitate structured outputs derived from model generations rather than human annotations.

- **Scale/distribution mismatch between benchmark evaluation and deployment claims.**  
  Section **4.1** uses mostly academic QA/reasoning datasets, all evaluated in “**zero-shot Chain-of-Thought**” with “**accuracy**.” This is a narrow benchmark distribution relative to the paper’s broad claims about “multi-agent systems” and “various scenarios” in the abstract.

- **Label quality depends on model-sampled correctness frequency, not human annotation, for self-awareness training.**  
  Section **3.2.2** says “**the frequency of correct answers measuring its capability for each query**” and queries below threshold are “**deemed unanswerable**.” The noise model of this pseudo-labeling process is not analyzed; low-frequency-correct may reflect sampling variance rather than true incapability.

- **Potential leakage risk from using benchmark training splits directly for alignment and benchmark test/validation for evaluation is not discussed.**  
  Section **4.1** says the same in-domain benchmark families are used for both training and evaluation, and Appendix **A.2**, Table **11** lists official train/test sizes. The paper does not discuss contamination safeguards beyond standard split use.

- **License/sourcing details are absent despite reproducibility and openness claims.**  
  The reproducibility statement says “**all components are based on publicly available resources**,” but the paper does not provide dataset licenses, usage constraints, or redistribution conditions.

### DEPLOYMENT / PRODUCTIONIZATION

- **Inference-time behavior depends on extra prompt instructions not present in ordinary base-model use.**  
  Section **3.2.1** says scenario requirements are conveyed through prompt instructions; Appendix **A.12.1**, Table **22** gives explicit scenario prompts. So inference requires prompt-managed scenario control, not just raw query routing.

- **Integration complexity: each agent must be specially aligned for abstention unless it already has strong intrinsic self-awareness.**  
  Section **3.2** says open-source LLMs need the two-stage training pipeline; Appendix **A.10** confirms new Gemma/Phi agents required the same pipeline. This is nontrivial integration work for each added backend.

- **Latency concerns relative to predictive routers.**  
  Appendix **A.1**, Table **8** shows DiSRouter average time-to-first-token **0.081s** vs **0.024s** for GraphRouter and **0.048s** for RouteLLM, and worst-case **0.241s** vs **0.028s** / **0.063s**. This may matter in interactive systems.

- **Infrastructure assumptions: training requires high-end GPU resources.**  
  Section **4.1** reports SFT on **four A800 GPUs** and RL on **eight A800 GPUs**. That is a substantial barrier for many production teams hoping to align multiple agents.

- **Versioning/drift sensitivity for closed-source deployment path.**  
  Appendix **A.9.2** uses **GPT4.1-nano**, **GPT4.1-mini**, and **o4-mini**, with normalized costs tied to “**official pricing**.” Such systems are sensitive to API version changes and pricing drift, but the paper does not discuss this.

- **Failure under prompt drift or noncompliant refusal formatting is unaddressed.**  
  Since routing is implemented through exact reject behavior (“**I don’t know!**” in Table **23**) and prompt templates (Table **22**), production prompt changes could break action parsing. The paper does not evaluate parser robustness.

## PRODUCTIONIZABILITY SCORECARD

| Dimension                   | Score 1-5 | Evidence from paper |
|-----------------------------|-----------|---------------------|
| Reproducibility             | 3 | Section **4.1** gives training hyperparameters and hardware; Appendix **A.4** details baselines; but no seeds/variance are reported in Tables **2–5** |
| Data availability           | 4 | Section **4.1** and Appendix **A.2** use standard public benchmarks; but licenses/constraints are not discussed |
| Compute accessibility       | 2 | Section **4.1** requires **4 A800 GPUs** for SFT and **8 A800 GPUs** for RL |
| Implementation completeness | 3 | Core pipeline is described in Sections **3.1–3.2** and Appendix **A.12**, but key equations are omitted from the extracted text and no code link is provided |
| Generalization evidence     | 3 | OOD results in Table **3**, heterogeneous families in Appendix **A.10**, and generative tasks in Appendix **A.11**; but main evidence remains narrow |
| Claim-to-evidence ratio     | 2 | Broad claims about distributed flexibility/scalability (Abstract, Section **1**) are supported only by cascade experiments (Section **3.1**) |
| Statistical rigour          | 1 | No confidence intervals, standard deviations, or seed counts in Tables **2–5** |

**Overall productionizability: 2.6/5**

## POINTERS

- Section **4.1** states the seven in-domain datasets “**serve as in-domain data for model training and evaluation**,” confounding the main gains in Table **2** with benchmark-specific alignment.
- Section **3.1** says “**we adopt a simple cascade structure for DiSRouter in this work**,” so the paper does not actually validate general distributed routing networks.
- Section **6** admits richer topologies “**would need to introduce system-level information during the inference phase**,” showing the generalized distributed setting is unresolved.
- Section **2.2.2** asserts the global problem “**can be decomposed**” into independent local optimization, but the main text provides no proof or conditions for this claim.
- Tables **2** and **3** report only averaged metrics over datasets, hiding whether gains come from a subset of tasks.
- Tables **2–5** provide no standard deviations, confidence intervals, or seed counts despite RL and prompt-conditioned training variability.
- Appendix **A.4** changes **FrugalGPT** by replacing its original DistilBERT scorer with “**a higher-performing trained Qwen2.5-0.5B-Instruct**,” weakening faithfulness of the baseline.
- Appendix **A.4** likewise changes **FORC** to use “**a more capable trained Qwen2.5-0.5B-Instruct**,” again complicating fair comparison claims.
- Section **2.1** excludes routing overhead from utility as “**not considered in this work**,” but Appendix **A.1**, Table **8** shows DiSRouter latency is materially higher than predictive routers.
- Section **4.3** defines external-vs-intrinsic assessment using the **7B** model’s own greedy correctness as ground truth, narrowing the meaning of Table **5**.
- Appendix **A.7** says the external classifier labels are generated by “**the Qwen2.5-7B-Instruct model**,” creating label circularity in the self-assessment comparison.
- Section **4.2** claims “**plug-and-play modularity**,” but Appendix **A.10** shows adding new model families required running the full Self-Awareness Training pipeline on them.
- Appendix **A.9.1**, Table **16** shows raw open-source self-awareness is poor, including **0.5B Acc_ans 32.07 vs Acc_rej 38.07**, indicating abstention behavior is not inherently reliable.
- Appendix **A.12.2** uses **Qwen2.5-14B-Instruct** as an extraction LLM to build answer templates, introducing synthetic/model-mediated supervision into SFT data.
- The Ethics Statement says “**there are no ethical issues to be disclosed**,” despite use of healthcare benchmark **HeadQA** in Section **4.1** and closed-source GPT APIs in Appendix **A.9.2**.

### Self-Routing: Parameter-Free Expert Routing from Hidden States
**Source:** [`.noteweave/papers/self-routing_parameter-free_expert_routing_from_hidden_states/analysis.md`](papers/self-routing_parameter-free_expert_routing_from_hidden_states/analysis.md)

## TECHNICAL SUMMARY

The paper proposes **Self-Routing (arxiv:2604.00421)**, a parameter-free Mixture-of-Experts (MoE) routing mechanism that replaces the standard learned router projection with a direct readout from the hidden state. In the standard MoE formulation, the router maps token hidden state \( \mathbf{h} \in \mathbb{R}^H \) to expert logits through a learned linear map \( \mathbf{z} = \mathbf{h} W_r \) (Eq. 3, Sec. 2.1), after which top-\(k\) experts are selected and softmax-normalized over the selected experts (Sec. 2.1). Self-Routing instead “reserve[s] the last \(N\) dimensions of the token representation as routing logits” (Sec. 2.2), i.e., the routing logits are taken directly from a designated \(N\)-dimensional hidden-state subspace rather than from a learned matrix. Figure 1 provides implementation pseudocode: the learned gate uses `nn.Linear(model_dim, num_experts, bias=False)`, while Self-Routing returns `x[..., -self.num_experts:]`.

For language modeling, the dataset is **OpenWebText** (Sec. 3), but the paper gives no sample count, filtering pipeline, deduplication, or preprocessing details beyond naming the corpus. The language model backbone is GPT-2 Small scale: “12 layers, hidden size of 768, 12 attention heads, and a sequence length of 1024” (Sec. 3). All MoE variants replace every feed-forward block with MoE layers using “8 experts and top-2 routing” (Sec. 3). The evaluated models are: dense baseline, learned router, Self-Routing, fixed random projection, random routing, plus “HF GPT-2” as a reference (Table 1, Sec. 3). Evaluation uses **lm-evaluation-harness** on HellaSwag, LAMBADA, PIQA, WikiText, and WinoGrande (Sec. 3). Metrics are accuracy for HellaSwag/PIQA/WinoGrande and perplexity for LAMBADA/WikiText (Table 1).

For expert-usage analysis, the paper computes per-layer expert fractions \(f_i\) over “4.43M routed tokens” and Shannon entropy, then normalizes by \(\log N\) so 1 corresponds to uniform usage (Sec. 4.2). It also reports the dominant expert’s token share by layer (Figure 4).

For vision, the dataset is **ImageNet-1K** with a **DeiT-S/16** backbone (Sec. 3). MoE layers are inserted using the “Every 2” strategy from prior work, with “4 experts with top-2 routing” (Sec. 3). The paper compares dense DeiT-S, learned-router MoE, and Self-Routing MoE using top-1 accuracy (Table 2).

Key reported results: in Table 1, Self-Routing achieves 39.0 HellaSwag, 18.9 LAMBADA perplexity, 67.4 PIQA, 27.4 WikiText perplexity, and 53.8 WinoGrande, versus learned router’s 38.5 / 19.3 / 65.6 / 26.7 / 53.8. In Table 2, Self-Routing reaches 79.92% top-1 on ImageNet-1K versus 79.42% for learned router and 79.62% for dense DeiT-S. The paper also states Self-Routing increases average normalized routing entropy from 0.617 (learned router) to 0.724 and reduces average dominant expert share from 45.3% to 37.7% (Sec. 4.2).

## CORE CLAIM

“**Self-Routing remains competitive with the learned-router baseline while removing all dedicated routing parameters, and yields more balanced expert utilization... and no explicit load-balancing loss**” (Abstract).

## MAIN RISKS

1. **The central competitiveness claim is supported only at a single scale and essentially single-run comparisons, with no variance estimates.**  
   - Evidence: Table 1 and Table 2 report single numbers only; there are no confidence intervals, standard deviations, or multiple-seed summaries anywhere in Secs. 3–4. The paper explicitly phrases the findings as “in the current runs” (Sec. 4.1) and “in this run” for ImageNet (Sec. 4.3).  
   - Threat to claim: if the observed deltas are within run-to-run noise, the claim that Self-Routing is competitive or slightly better may not hold.  
   - Why decision-relevant: a practitioner choosing a routing design needs to know whether the gains are robust or just seed artifacts; otherwise adoption risks replacing a known baseline with an unstable alternative.

2. **The method is confounded with an architectural constraint on the hidden representation that is not isolated by ablation.**  
   - Evidence: Sec. 2.2 states “we reserve the last \(N\) dimensions of the token representation as routing logits,” and the conclusion admits “Further investigation is also needed to understand whether the benefits of Self-Router come primarily from aligning the routing logits to the coordinates, or from using the same coordinates across all layers” (Sec. 6).  
   - Threat to claim: the reported behavior may arise from this specific coordinate reservation / shared subspace choice rather than from “parameter-free routing” in general.  
   - Why decision-relevant: if performance depends on a very particular hidden-state layout, practitioners cannot infer that the approach will transfer to other architectures or hidden-state parameterizations.

3. **The evaluation does not establish generalization beyond narrow benchmark settings.**  
   - Evidence: the limitations section says “Our study considers two settings: GPT-2-scale language modeling as our primary focus, and ImageNet-1K with DeiT-S/16 as a secondary domain” and “What remains to be seen is whether our observations will hold for different numbers of experts, larger scales, and more challenging domains” (Sec. 6).  
   - Threat to claim: the paper’s broader framing about whether a dedicated learned router is necessary may fail at larger scale, different expert counts, or more realistic modern MoE regimes.  
   - Why decision-relevant: production MoE systems are rarely GPT-2-scale; adopting a routing method without evidence at relevant scales is risky.

4. **The baseline fairness is incomplete because compute and optimization effects of removing the router are not disentangled from routing quality.**  
   - Evidence: the paper says all variants share “the same backbone, expert architecture, optimization recipe, and training budget; only the routing mechanism changes” (Sec. 3), but it does not provide FLOPs, throughput, convergence curves, or matched-capacity controls beyond total parameter counts in Sec. 4.1 (“520.81M” vs “520.74M”).  
   - Threat to claim: if training dynamics differ because Self-Routing changes optimization geometry, not because it is a better or equally good router, the causal interpretation is unclear.  
   - Why decision-relevant: practitioners need to know whether benefits survive compute-matched or optimization-matched comparisons.

5. **Claims about balanced expert utilization are descriptive but not connected to capacity constraints or practical MoE routing quality.**  
   - Evidence: Sec. 4.2 reports entropy and dominant expert share, but there is no reporting of token dropping, capacity factor behavior, overflow, latency, or expert load under actual dispatch constraints. The paper only states that Self-Routing has “higher routing entropy” and lower concentration (Sec. 4.2, Figures 2–4).  
   - Threat to claim: more uniform expert usage may not translate into better or even feasible MoE behavior under realistic capacity-limited implementations.  
   - Why decision-relevant: deployment-grade MoE systems care about queueing, imbalance, and dropped tokens; entropy alone is not enough to trust the routing behavior.

## DOMAIN-SPECIFIC CONCERNS

1. **The paper evaluates MoE quality without the capacity-management details that are central in real sparse MoE deployments.**  
   - Evidence: Sec. 2.1 describes top-\(k\) dispatch and a load-balancing loss, and Sec. 3 specifies “8 experts and top-2 routing” for language and “4 experts with top-2 routing” for vision, but nowhere specifies capacity factor, token dropping, expert overflow handling, or all-to-all dispatch constraints.  
   - Why this matters in-domain: in practical MoE systems, routing quality is inseparable from capacity constraints and communication bottlenecks; a router that looks balanced by entropy may still fail under capped expert capacity.

2. **The claimed “drop-in replacement” status is not demonstrated for architectures where hidden dimensions are heavily reused or normalized.**  
   - Evidence: Sec. 2.2 says “This makes Self-Routing a drop-in replacement for the router in a conventional top-\(k\) MoE layer” and that it uses “the last \(N\) coordinates” of hidden states.  
   - Why this matters in-domain: specialists would question whether dedicating fixed coordinates to routing is harmless across architectures with different normalization, residual scaling, or representation packing. The paper does not test alternate coordinate choices or architectures beyond GPT-2 Small and DeiT-S/16.

3. **The vision evaluation is too narrow for claims about modality transfer.**  
   - Evidence: Sec. 4.3 explicitly says “While this comparison is limited to a single DeiT-S/16 setting, it suggests that the central idea is not restricted to language modeling.”  
   - Why this matters in-domain: vision MoE behavior is highly sensitive to insertion frequency, token granularity, and training recipe; one “Every 2” DeiT-S result is not enough to establish that routing-by-hidden-coordinates works broadly in ViTs.

4. **The paper omits standard MoE stability analyses despite arguing against learned routers.**  
   - Evidence: the paper motivates router-specific complexity and load balancing in Sec. 1 and Sec. 2.1, then disables load balancing in its main experiments: “Unless otherwise stated, auxiliary load-balancing loss is disabled in the experiments reported here” (Sec. 3).  
   - Why this matters in-domain: learned routers are often justified by stability and transfer properties under training stress; comparing methods only in a no-load-balancing regime leaves open whether Self-Routing remains stable in realistic large-scale sparse training.

5. **The hidden-state-routing mechanism may be brittle to hidden basis changes, but the paper never probes this invariance issue.**  
   - Evidence: Self-Routing specifically uses “the last \(N\) coordinates” (Sec. 2.2), and the paper itself notes uncertainty about whether gains come from “aligning the routing logits to the coordinates” (Sec. 6).  
   - Why this matters in-domain: experts know hidden representations are not canonically aligned; methods that depend on specific coordinates can fail under architecture or initialization changes even when functionally equivalent representations exist.

## STRENGTHS

- **The method is precisely defined and implementation-simple.** Figure 1 shows the exact code-level replacement from a learned linear router to `return x[..., -self.num_experts:]`, and Sec. 2.2 clearly specifies use of the last \(N\) hidden dimensions as logits.
- **The paper includes multiple routing baselines beyond just a dense model.** Sec. 3 and Table 1 compare learned router, random routing, fixed random projection, Self-Routing, and dense baselines, which helps separate content-aware from arbitrary routing.
- **The expert utilization analysis is more detailed than just downstream accuracy.** Sec. 4.2 reports normalized entropy over “4.43M routed tokens,” Figure 3 shows layer-by-expert allocation matrices, and Figure 4 reports maximum expert fraction by layer.
- **The paper is appropriately explicit about scope limitations.** Sec. 6 states that the study is limited to GPT-2-scale language modeling and a single DeiT-S/16 ImageNet setting, and does not claim universal replacement of learned routers.
- **The language-model comparison shows competitiveness on several listed tasks.** In Table 1, Self-Routing exceeds the learned router on HellaSwag (39.0 vs 38.5), LAMBADA perplexity (18.9 vs 19.3), and PIQA (67.4 vs 65.6), while matching WinoGrande (53.8 vs 53.8).

## WEAKNESSES

- **No statistical uncertainty is reported for any main result.** Table 1 and Table 2 contain only point estimates; Secs. 3–4 provide no seeds, confidence intervals, or significance analysis.
- **The paper repeatedly signals that findings are based on isolated runs.** Sec. 4.1 says “In the current runs,” and Sec. 4.3 says “in this run,” which weakens confidence in the reported deltas.
- **The central design choice is under-ablated.** Sec. 2.2 says the method uses “the last \(N\) coordinates,” but Sec. 6 concedes uncertainty about whether effects come from “aligning the routing logits to the coordinates, or from using the same coordinates across all layers.”
- **The “drop-in replacement” claim is stronger than the evidence.** Sec. 2.2 calls Self-Routing “a drop-in replacement for the router in a conventional top-\(k\) MoE layer,” but experiments cover only GPT-2 Small and DeiT-S/16 (Sec. 3; Sec. 6).
- **The parameter-removal argument is practically minor at the tested scale.** Sec. 4.1 states the learned-router MoE has 520.81M parameters versus 520.74M for Self-Routing, “a difference of 0.07M parameters,” which is too small to justify strong practical claims on parameter efficiency alone.
- **The paper does not test modern scale regimes where router behavior is most consequential.** Sec. 6 explicitly says it remains unknown whether observations hold for “larger scales” and “different numbers of experts.”
- **The OpenWebText training data setup is under-specified.** Sec. 3 names OpenWebText but provides no dataset size, deduplication, filtering, tokenization specifics, or train/validation split details.
- **The image evaluation is too narrow to support cross-domain generality.** Sec. 4.3 admits the comparison is “limited to a single DeiT-S/16 setting.”
- **The load-balancing story is incomplete because experiments disable the standard balancing loss rather than comparing with/without it systematically.** Sec. 3 says “auxiliary load-balancing loss is disabled in the experiments reported here,” while Sec. 2.1 frames load balancing as a central MoE issue.
- **The expert-balance metrics are disconnected from deployment-relevant MoE constraints.** Sec. 4.2 reports entropy and dominant expert share only; there is no evidence on capacity overflow, token dropping, or communication efficiency.

## FORENSIC DEEP-DIVE

### Eval Gaps

#### 1. The empirical claim rests on single-number tables without variance, and the text itself suggests these are one-off runs.
- **Evidence:** Table 1 and Table 2 report only point estimates. Sec. 4.1: “**In the current runs**, Self-Routing improves over the learned-router baseline...” Sec. 4.3: “Self-Routing remains competitive... and **in this run** attains a modestly higher top-1 accuracy.”
- **Why it matters:** the core claim is competitiveness with learned routing. But the headline differences are small in several places: HellaSwag 39.0 vs 38.5, LAMBADA 18.9 vs 19.3, ImageNet 79.92 vs 79.42 (Table 1, Table 2). Without seed variance, these could easily be training noise rather than method effects.
- **What it breaks:** it weakens the falsifiability of “remains competitive” because the paper does not show robustness of the observed rankings.

#### 2. The image-domain extension is presented as evidence of modality generality from a single narrow setting.
- **Evidence:** Sec. 4.3 says, “**While this comparison is limited to a single DeiT-S/16 setting**, it suggests that the central idea is not restricted to language modeling.”
- **Why it matters:** a single top-1 accuracy number on one DeiT-S configuration does not establish transferability across vision models, insertion schedules, or expert counts.
- **What it breaks:** the broader implication from the abstract—“We evaluate Self-Routing on GPT-2-scale language modeling and ImageNet-1K classification”—sounds broader than what is actually shown.

### Confounds

#### 3. The method changes the representation geometry, not just the router, and this is not disentangled.
- **Evidence:** Sec. 2.2: “we reserve the last \(N\) dimensions of the token representation as routing logits.” Sec. 6: “Further investigation is also needed to understand whether the benefits of Self-Router come primarily from aligning the routing logits to the coordinates, or from using the same coordinates across all layers.”
- **Why it matters:** Self-Routing is framed as replacing a learned router with a parameter-free readout. But reserving fixed coordinates imposes a representational bottleneck/inductive bias on the backbone. The performance difference may therefore be due to hidden-state organization pressure rather than the absence of router parameters.
- **What it breaks:** it undermines the interpretation that the paper has shown a dedicated learned router is unnecessary. It may instead show that a specific coordinate-aligned co-design between backbone and routing is competitive.

#### 4. The paper claims “drop-in replacement,” but its own discussion admits unresolved dependence on subspace choice.
- **Evidence:** Sec. 2.2: “This makes Self-Routing a **drop-in replacement** for the router in a conventional top-\(k\) MoE layer.” Yet the same section says “in principle, any designated \(N\)-dimensional subset of the hidden state could be used,” and Sec. 6 says the mechanism underlying the observed benefit “warrant[s] further investigation.”
- **Why it matters:** a true drop-in replacement should not depend heavily on undocumented coordinate conventions. The paper never tests alternate subsets, permutations, learned basis rotations, or per-layer varying subspaces.
- **What it breaks:** this overstates deployment portability and architectural generality.

### Scope

#### 5. The paper’s strongest practical argument—parameter elimination—is numerically negligible at the tested scale.
- **Evidence:** Sec. 4.1: “the learned-router MoE has 520.81M parameters in total, compared with 520.74M for Self-Routing, a difference of **0.07M parameters**.”
- **Why it matters:** the abstract emphasizes “removing all dedicated routing parameters,” but at this scale the actual parameter savings are tiny relative to total model size.
- **What it breaks:** it weakens the practical significance of the contribution unless the authors can show complementary savings in memory bandwidth, speed, simplicity, or training stability—which they do not quantify.

#### 6. The paper does not evaluate the regimes where router learning is known to become difficult and important.
- **Evidence:** Sec. 6 explicitly states uncertainty about “different numbers of experts, larger scales, and more challenging domains.”
- **Why it matters:** the motivation in Sec. 1 references modern large-scale MoE systems like Switch Transformer and Mixtral, but the experiments stay at GPT-2 Small and one small ViT setting.
- **What it breaks:** the paper cannot support a stronger interpretation about the necessity of learned routers in modern MoE practice.

### Domain-specific MoE gaps

#### 7. The expert-balancing analysis omits capacity-limited routing behavior.
- **Evidence:** Sec. 4.2 reports only entropy and dominant expert share; Figures 2–4 visualize allocation, but there is no mention of capacity factor, token dropping, overflow, or dispatch saturation.
- **Why it matters:** balanced entropy is not sufficient in sparse MoE systems. Real systems need to know whether routing avoids overload under finite per-expert capacity.
- **What it breaks:** it limits the operational meaning of “more balanced expert utilization” in the abstract.

#### 8. The no-load-balancing setting may favor the paper’s narrative without showing what happens under standard MoE training practice.
- **Evidence:** Sec. 3: “Unless otherwise stated, auxiliary load-balancing loss is disabled in the experiments reported here.” Sec. 2.1 notes that “Standard MoE training therefore often adds an auxiliary load-balancing objective.”
- **Why it matters:** if learned routers typically use balancing losses in practice, then comparing methods mainly in a no-balancing regime may understate the standard approach’s effective behavior.
- **What it breaks:** the claim that Self-Routing yields better balanced utilization than learned routing is only shown against an intentionally unregularized learned router.

## MISSING EVALUATIONS

1. **Multi-seed training with confidence intervals for Table 1 and Table 2.**  
   - Claim tested: that Self-Routing “remains competitive with the learned-router baseline” (Abstract).  
   - Why omission matters: the main performance gaps are small and reported as single runs (Secs. 4.1, 4.3), so reproducibility of the ranking is unknown.

2. **Ablation over routing subspace choice: last \(N\) coordinates vs random fixed coordinates vs layer-specific coordinates vs permuted hidden basis.**  
   - Claim tested: that the contribution is parameter-free routing via hidden states rather than a special coordinate-aligned architecture trick (Sec. 2.2, Sec. 6).  
   - Why omission matters: the authors themselves admit uncertainty about whether gains come from coordinate alignment or shared coordinates across layers (Sec. 6).

3. **Comparison to learned router with standard load-balancing loss enabled, and Self-Routing with/without the same loss.**  
   - Claim tested: that Self-Routing yields more balanced expert utilization “with no explicit load-balancing loss” (Abstract, Sec. 4.2).  
   - Why omission matters: without comparing to the standard regularized learned-router setup described in Sec. 2.1, practitioners cannot judge whether Self-Routing still has a balancing advantage in normal MoE training.

4. **Capacity-constrained MoE evaluation including token dropping / overflow statistics.**  
   - Claim tested: practical value of “more balanced expert utilization” (Abstract, Sec. 4.2).  
   - Why omission matters: entropy improvements may not translate to usable routing under finite expert capacity.

5. **Scaling experiments across number of experts and model sizes.**  
   - Claim tested: whether the observed router replacement effect is robust beyond one “8 experts” GPT-2 Small setup and one “4 experts” DeiT-S setup (Sec. 3, Sec. 6).  
   - Why omission matters: adoption decisions for MoE systems usually concern larger scales and different expert counts.

6. **Training dynamics / convergence curves and compute metrics.**  
   - Claim tested: that Self-Routing simplifies the MoE layer in a practically meaningful way (Sec. 2.2, Sec. 4.1).  
   - Why omission matters: the parameter savings are only 0.07M at GPT-2 scale (Sec. 4.1), so practical benefit would need to come from optimization or efficiency, which is not measured.

7. **Out-of-domain or distribution-shift evaluation.**  
   - Claim tested: that routing can “emerge from the hidden representation itself” in a robust way (Abstract).  
   - Why omission matters: hidden-state-coded routing may be brittle under distribution shift, but the benchmarks are all in-distribution standard test sets.

8. **Inference efficiency benchmarking.**  
   - Claim tested: practical simplification from removing router projection (Sec. 2.2, Sec. 4.1).  
   - Why omission matters: without latency, memory, or throughput numbers, users cannot judge whether the simplification matters in deployment.

## SHARPEST FLAW

The sharpest flaw is that the paper’s central empirical claim is not statistically supported: all main comparisons are reported as single point estimates with no seed variance, and the text itself acknowledges this by describing results as “**in the current runs**” (Sec. 4.1) and “**in this run**” (Sec. 4.3). This is especially problematic because the paper’s headline improvements are modest—e.g., HellaSwag 39.0 vs 38.5 and ImageNet top-1 79.92 vs 79.42 in Tables 1–2—so the evidence does not establish that Self-Routing is genuinely competitive with or better than a learned router rather than merely lucky in isolated runs.

## ACCEPTANCE RECOMMENDATION

**Weak Reject**

**Reasoning:** The paper has a clear idea and some promising single-run results, but the core competitiveness claim is undermined by the absence of multi-seed statistics (Tables 1–2; Secs. 4.1, 4.3), under-ablation of the coordinate-based design (Sec. 6), and limited scale/scope (Sec. 6).

## DATASET & DEPLOYMENT AUDIT

### DATASETS

1. **Training-data construction is under-specified for OpenWebText, creating uncertainty about selection artifacts and reproducibility.**  
   - Evidence: Sec. 3 states only that the language model is “trained on OpenWebText (Gokaslan et al., 2019).”  
   - Concern: the paper does not provide sample count, crawl snapshot, filtering, deduplication, tokenization pipeline, or split details. This makes it impossible to assess construction bias or to reproduce the exact training distribution.

2. **Evaluation coverage is narrow relative to the paper’s broad routing claims.**  
   - Evidence: language evaluation is on five lm-eval tasks listed in Table 1; Sec. 4.3 says the vision test is “limited to a single DeiT-S/16 setting.”  
   - Concern: these benchmarks may not represent real deployment distributions for MoE systems, especially larger or instruction-tuned language models.

3. **Potential contamination or overlap is not addressed.**  
   - Evidence: Sec. 3 names OpenWebText training and evaluates on standard benchmarks via lm-evaluation-harness, but nowhere discusses contamination checks.  
   - Concern: for web-trained language models, benchmark overlap is a standard issue; the paper provides no evidence ruling it out.

4. **ImageNet setup lacks dataset-processing details.**  
   - Evidence: Sec. 3 says “we evaluate on ImageNet-1K (Deng et al., 2009) with a DeiT-S/16 backbone” and “follow[] the recipe in (Touvron et al., 2021).”  
   - Concern: the paper does not specify augmentation pipeline, train/val split handling, or whether exact DeiT preprocessing/hyperparameters are matched, limiting reproducibility of Table 2.

### DEPLOYMENT / PRODUCTIONIZATION

1. **The method assumes that designated hidden coordinates are available and stable at inference, which adds an architectural constraint not present in standard learned routers.**  
   - Evidence: Sec. 2.2: “we reserve the last \(N\) dimensions of the token representation as routing logits.”  
   - Concern: this creates an inference-time dependency on specific hidden-state layout; any model modification affecting hidden basis or feature packing could break routing behavior.

2. **The claimed simplification is not accompanied by actual inference or systems metrics.**  
   - Evidence: Sec. 2.2 argues compatibility with “optimized attention implementations, including FlashAttention-style kernels,” because logits are “obtained by a simple slice of the hidden state,” but no latency or throughput measurements are provided.  
   - Concern: deployment benefit remains speculative without measured inference speed, memory bandwidth, or kernel-level profiling.

3. **Real MoE infrastructure assumptions are glossed over.**  
   - Evidence: the paper discusses top-\(k\) dispatch and sparse aggregation (Secs. 2.1–2.2) but does not discuss capacity factor, cross-device communication, or expert placement.  
   - Concern: practical deployment of MoE depends heavily on these systems issues; the paper does not establish that Self-Routing improves them.

4. **Versioning/drift sensitivity is plausible because routing is tied to representation organization rather than an explicit learned head, but the paper does not test it.**  
   - Evidence: the method depends on hidden-state coordinates directly (Sec. 2.2), and Sec. 6 admits uncertainty about why the chosen coordinate scheme works.  
   - Concern: if representation drift occurs after fine-tuning or architecture changes, routing quality may degrade unpredictably.

## PRODUCTIONIZABILITY SCORECARD

| Dimension                   | Score 1-5 | Evidence from paper |
|-----------------------------|-----------|---------------------|
| Reproducibility             | 2 | Model size and some architectural settings are given in Sec. 3, but no seeds, variance, full hyperparameters, or detailed data preprocessing are provided. |
| Data availability           | 3 | OpenWebText and ImageNet-1K are named in Sec. 3, but exact training data construction and preprocessing are under-specified. |
| Compute accessibility       | 2 | GPT-2-scale and DeiT-S settings are modest compared to frontier models, but the paper gives no hardware, wall-clock, or compute-budget details. |
| Implementation completeness | 3 | Figure 1 and Sec. 2.2 clearly define the routing change, but many training details are omitted. |
| Generalization evidence     | 2 | Evidence is limited to GPT-2 Small on OpenWebText and one DeiT-S/16 ImageNet setting (Sec. 6). |
| Claim-to-evidence ratio     | 2 | Abstract and introduction make broad claims about router necessity, but Sec. 6 concedes limited scope and unresolved mechanism questions. |
| Statistical rigour          | 1 | Tables 1–2 and Secs. 4.1/4.3 provide only single-run results with no uncertainty estimates. |

Overall productionizability: **2.1/5**

## POINTERS

- Table 1 and Table 2 report only single point estimates, with no standard deviations or confidence intervals, so the claimed competitiveness has no statistical support.
- Sec. 4.1 says “In the current runs,” indicating the language-model conclusions are based on isolated runs rather than replicated experiments.
- Sec. 4.3 says “in this run” for ImageNet-1K, so the modality-transfer result is explicitly a single-run observation.
- Sec. 2.2 hard-codes routing to “the last \(N\) dimensions of the token representation,” but no ablation tests whether this specific coordinate choice is necessary.
- Sec. 6 explicitly admits it is unknown whether the effect comes from “aligning the routing logits to the coordinates, or from using the same coordinates across all layers,” showing the main mechanism is unresolved.
- Sec. 2.2 calls Self-Routing “a drop-in replacement,” but the experiments only cover GPT-2 Small and one DeiT-S/16 setting (Sec. 3; Sec. 6).
- Sec. 4.1 states the parameter difference is only “0.07M parameters” (520.81M vs 520.74M), so the practical parameter-efficiency argument is weak at the tested scale.
- Sec. 3 disables “auxiliary load-balancing loss” in the reported experiments, but Sec. 2.1 describes such balancing as standard MoE practice, making the learned-router baseline incomplete.
- Sec. 4.2 reports entropy and dominant expert share, but nowhere measures token dropping, capacity overflow, or dispatch feasibility under realistic MoE constraints.
- Sec. 3 gives no hardware, batch size, optimizer hyperparameters, learning-rate schedule, or total training tokens, limiting reproducibility.
- Sec. 3 names OpenWebText as training data but provides no filtering, deduplication, or contamination analysis, leaving the training distribution under-specified.
- Sec. 3 evaluates language models on only five lm-eval tasks, which is too narrow to support broader conclusions about router necessity.
- Sec. 4.3 itself says the ImageNet result is “limited to a single DeiT-S/16 setting,” so the cross-domain claim is weakly evidenced.
- Figure 2’s entropy analysis is descriptive only; it does not show that higher entropy improves quality or systems efficiency.
- Figure 3’s heatmaps suggest more even usage, but the paper does not quantify whether any experts are truly inactive under capacity constraints or whether this changes throughput.
- Sec. 6 concedes that results may not hold for “different numbers of experts, larger scales, and more challenging domains,” sharply limiting external validity.
- Sec. 2.2 claims compatibility with “FlashAttention-style kernels,” but no systems benchmark or implementation evidence is provided to support this deployment-oriented statement.

### ACAR: Adaptive Complexity Routing for Multi-Model Ensembles with Auditable Decision Traces
**Source:** [`.noteweave/papers/acar_adaptive_complexity_routing_for_multi-model_ensembles_with_auditable_decision_traces/analysis.md`](papers/acar_adaptive_complexity_routing_for_multi-model_ensembles_with_auditable_decision_traces/analysis.md)

## TECHNICAL SUMMARY

The paper presents ACAR, a heuristic routing framework for multi-model orchestration built on the TEAMLLM execution substrate. The core routing signal is “self-consistency variance” computed from exactly three probe calls to a fast model. In Algorithm 1, the system samples the probe model three times (`for i = 1 to 3`), extracts canonical answers `a_i`, and computes \(\sigma = (|{a_1,a_2,a_3}|-1)/2\) (Algorithm 1, line 6; Section 3.2.1 Definition 1). By construction, \(\sigma \in \{0.0, 0.5, 1.0\}\), corresponding to full agreement, partial agreement, and full disagreement (Section 3.2.1). Routing is discrete: if \(\sigma=0.0\), ACAR returns the first probe answer and uses `single_agent`; if \(\sigma=0.5\), it majority-votes the three probe answers and additionally executes two models for verification in `arena_lite`; if \(\sigma=1.0\), it executes all three ensemble models and selects with `JUDGESELECT` in `full_arena` (Algorithm 1, lines 8-18). The paper evaluates two variants: ACAR-U without retrieval and ACAR-UJ with asynchronous retrieval augmentation from an “experience store” using a similarity threshold of 0.0, i.e., any match is admitted (Section 3.2.4).

The execution substrate, TEAMLLM, is claimed to enforce deterministic execution via logged seeds, prompt-template hashes, rubric versions, model identifiers, and environment fingerprints; immutable append-only artifacts; and a forward-only run-state machine (Section 3.1). Artifacts are stored as JSONL decision traces (`runs.jsonl`) and are said to support regeneration of all figures (Section 3.1; Appendix A/B).

Evaluation uses 1,510 tasks from four benchmarks: MathArena (60), Reasoning Gym (250), LiveCodeBench (200), and SuperGPQA (1,000), with SuperGPQA comprising 66% of all tasks (Section 4.1; Section 8). Models are Claude Sonnet 4, GPT-4o, and Gemini 2.0 Flash, all run at temperature 0; Gemini 2.0 Flash is also the probe model (Section 4.2). Reported metrics are accuracy, total API cost in USD, and escalation rate by routing mode (Section 4.4). Baselines are Single-Model (Claude only), Arena-2 (Claude + GPT-4o), Arena-3 (all three models), plus ACAR-U and ACAR-UJ (Section 4.3).

Key quantitative claims are anchored in Table 1 and Table 2. On all 1,510 tasks, Single-Model obtains 45.4% (686/1510, $17.04), Arena-2 54.4% (822/1510, $20.64), ACAR-U 55.6% (839/1510, $20.34), and Arena-3 63.6% (961/1510, $20.64) (Table 1). Thus ACAR-U improves over Arena-2 by 17 correct answers at $0.30 lower cost (Table 1; Section 5.1). Escalation behavior is 32.9% single-agent, 21.3% arena-lite, and 45.8% full-arena (Section 5.3; Figure 1). Retrieval augmentation hurts: ACAR-UJ falls from 55.6% to 52.4% overall, with benchmark drops of -5.0pp on MathArena, -2.0pp on Reasoning Gym, -4.0pp on LiveCodeBench, and -3.2pp on SuperGPQA (Table 2). The paper attributes this to weak retrieval quality, noting an 837-entry experience store and “median similarity was only 0.167” (Section 6.1; Figure 9).

## CORE CLAIM

ACAR claims that a simple, model-agnostic, non-learned routing rule based on self-consistency variance “achieves 55.6% accuracy, exceeding the two-model baseline (54.4%) while avoiding full ensembling on 54.2% of tasks” (Abstract; also Contributions in Section 1.2).

## MAIN RISKS

1. **The claimed benefit over the main baseline is extremely small and unsupported by statistical uncertainty.**  
   The core positive result is ACAR-U 55.6% vs Arena-2 54.4% in Table 1, i.e., a 1.2 percentage point gain on 1,510 tasks. Nowhere in Table 1, Section 5.1, or Appendix A are confidence intervals, hypothesis tests, or repeated runs reported. This is decision-relevant because a practitioner considering additional routing complexity would need to know whether the observed +17/1510 tasks is robust or within normal benchmark/evaluator variance.

2. **The routing benefit is confounded by using an extra model and extra probe calls not matched in the baseline.**  
   ACAR-U uses Gemini 2.0 Flash as a probe model and then may execute multiple models afterward (Algorithm 1; Section 4.2), whereas Arena-2 is defined as only “Claude + GPT-4o” (Section 4.3). Table 1 compares ACAR-U to Arena-2, but these systems differ not just by routing logic: ACAR has access to a third model family and three probe samples. This threatens the claim that “σ-based routing” itself is responsible for the gain. In practice, a team choosing between systems needs a compute- and model-access-matched comparison, otherwise the apparent advantage may come from having more diverse model exposure rather than better routing.

3. **The paper gives no concrete definition of critical adjudication components, so the reported accuracy is not reproducible from the method description alone.**  
   Algorithm 1 depends on `EXTRACT`, `MAJORITYVOTE`, and `JUDGESELECT` (Algorithm 1, lines 4, 12, 17), but the paper never specifies their implementation, prompt format, tie-breaking rules, or benchmark-specific logic. Section 1.1 itself acknowledges that “Output equivalence is non-trivial,” especially for code, and Section 8 admits “LiveCodeBench escalation is inflated by syntactically different but semantically equivalent outputs.” This is decision-relevant because correctness in a routing/ensemble system can change substantially with extraction and judge design; without these details, adoption risk is high.

4. **The benchmark mix is dominated by one dataset, weakening the generality of the paper’s headline claim.**  
   Section 4.1 uses 1,000 SuperGPQA tasks out of 1,510 total, and Section 8 explicitly states “SuperGPQA dominates (66% of tasks).” The paper’s main overall number in Table 1 therefore largely reflects one benchmark type: multiple-choice knowledge QA. This matters because practitioners deploying on reasoning, coding, or math tasks cannot infer that the 55.6% overall result transfers; the aggregate may mainly measure performance on the dominant benchmark.

5. **The “deterministic reproducibility” claim is at tension with the use of external frontier APIs and is not empirically validated in the paper.**  
   Section 3.1 states, “Re-execution with identical inputs produces identical outputs,” and Section 4.2 says models are frontier APIs from Anthropic, OpenAI, and Google. The paper logs seeds and fingerprints (Section 3.1; Appendix A), but provides no experiment showing repeatability across time or API version changes. This is decision-relevant because production systems built on external APIs are vulnerable to silent model updates; if determinism is not actually verified, the promised auditability may degrade.

## DOMAIN-SPECIFIC CONCERNS

1. **Using exact answer agreement as a difficulty proxy is especially brittle on code-generation tasks, and the paper’s own evidence shows this.**  
   ACAR defines difficulty through the number of distinct extracted answers among three samples (Section 3.2.1 Definition 1), but code tasks often admit many semantically equivalent outputs. Section 5.3 states “LiveCodeBench escalates 96% to full-arena due to non-canonical code outputs,” and Section 8 concedes “LiveCodeBench escalation is inflated by syntactically different but semantically equivalent outputs.” In deployment on code tasks, this means \(\sigma\) is partly measuring output formatting diversity rather than task difficulty.

2. **The retrieval conclusion is based on an intentionally permissive and low-quality retrieval regime, so the negative result may not characterize retrieval augmentation in this subfield.**  
   ACAR-UJ uses an experience store with threshold “0.0, i.e., any match” (Section 3.2.4), and Section 6.1 reports “median similarity was only 0.167.” The paper then states “similarity thresholds > 0.7 are required” (Section 6.1), but it never evaluates alternative thresholds. In retrieval-augmented systems, thresholding and store quality are central design variables; concluding that retrieval “hurts” from a deliberately noisy setting is a domain-specific overreach.

3. **The paper treats self-consistency under temperature-0 frontier APIs as a stable epistemic signal, but does not establish that multiple calls are meaningfully independent.**  
   Section 4.2 says all experiments use “temperature 0 for deterministic evaluation,” while Algorithm 1 requires “N=3 independent samples” (Definition 1; Algorithm 1 line 3). For specialists, this is a conceptual mismatch: repeated calls at deterministic decoding may not yield independent samples unless the providers introduce hidden nondeterminism or prompt perturbations, which are not described. If the samples are not meaningfully independent, \(\sigma\) ceases to be a principled uncertainty proxy.

4. **Attribution is framed as a contribution area, but the paper offers no quantitative attribution evaluation despite making a negative claim.**  
   The title includes “Auditable Decision Traces,” and Section 1.1 motivates “credit assignment when multiple models contribute,” yet Section 6.3 only says attribution proxies “showed weak correlation” with leave-one-out ground truth, with no table, scatter, or correlation coefficient. In this subfield, attribution claims require concrete quantitative validation because contribution estimates are highly sensitive to counterfactual design.

5. **Cost accounting is too coarse for real multi-model serving decisions.**  
   Section 4.4 defines cost only as “Total API cost in USD,” and Table 1 reports Arena-2 and Arena-3 both at “$20.64,” with the note that they are identical because “coordination overhead dominating marginal per-model costs.” For specialists in inference systems, equal cost for 2-model and 3-model execution is a strong sign that the accounting is framework-specific rather than generally deployable. Real deployment decisions depend on token usage, latency tails, and provider-specific billing, which are not exposed.

## STRENGTHS

- The paper states a concrete routing algorithm with explicit decision branches and a simple closed-form routing statistic \(\sigma = (|{a_1,a_2,a_3}|-1)/2\), making the proposed mechanism easy to inspect conceptually (Algorithm 1; Section 3.2.1 Definition 1).

- It reports both positive and negative findings rather than only favorable outcomes, including that retrieval augmentation reduced performance from 55.6% to 52.4% overall (Table 2; Section 6.1) and that attribution proxies failed (Section 6.3).

- The evaluation spans four benchmarks with different modalities—math, procedural reasoning, code generation, and multiple-choice QA—rather than a single benchmark (Section 4.1).

- The artifact and audit story is unusually explicit for a systems-style paper: append-only `runs.jsonl`, per-task traces, figure-regeneration scripts, and a public repository are all enumerated in Section 3.1 and Appendix A/B.

- The paper candidly documents scope limitations, including benchmark skew, possible lack of generalization to open-source models, and code-equivalence issues (Section 8).

## WEAKNESSES

- The main claimed improvement is only 55.6% vs 54.4% over Arena-2 (Table 1), but the paper reports no uncertainty estimates, repeated runs, or significance analysis anywhere in Sections 5 or Appendix A.

- The comparison to Arena-2 is not compute/model matched because ACAR-U uses Gemini 2.0 Flash as a probe model in addition to the ensemble models (Section 4.2; Algorithm 1), whereas Arena-2 uses only Claude + GPT-4o (Section 4.3).

- The method depends on undefined procedures `EXTRACT`, `MAJORITYVOTE`, and `JUDGESELECT` (Algorithm 1, lines 4, 12, 17), yet the paper gives no specification of these components in Section 3 or elsewhere.

- Section 3.2.1 defines the probe samples as “independent,” but Section 4.2 says all models are run at “temperature 0 for deterministic evaluation,” and the paper does not explain how repeated probe calls are independent under deterministic decoding.

- The aggregate evaluation is heavily dominated by SuperGPQA: 1,000 of 1,510 tasks (Section 4.1), and Section 8 explicitly acknowledges “SuperGPQA dominates (66% of tasks).”

- The retrieval negative result is evaluated only with a similarity threshold of 0.0, “i.e., any match” (Section 3.2.4), making the setup knowingly permissive before concluding in Section 6.1 that thresholds “> 0.7 are required.”

- The paper claims in Section 5.1 that the 8.0pp gap to Arena-3 “reflects a fundamental limitation,” but this is stronger than the evidence shown, since no oracle-or-hybrid analysis isolates how much of the gap is specifically due to \(\sigma=0\) misrouting rather than other algorithmic choices.

- The attribution claim is under-evidenced: Section 6.3 states proxy signals had “weak correlation with ground-truth leave-one-out values,” but no numerical correlations, plots, or benchmark breakdowns are provided.

- Cost reporting is underspecified: Table 1 gives nearly identical costs for Arena-2 and Arena-3 ($20.64 both), explained by “coordination overhead dominating marginal per-model costs,” but no token counts or provider-specific usage data are included.

- The latency analysis is qualitative only: Section 5.4 references Figure 7, but no table with distributions, variances, p95, or benchmark-wise latency is reported, despite routing systems being highly latency-sensitive.

## FORENSIC DEEP-DIVE

### Confounds

#### 1. The headline gain over Arena-2 is not isolated to routing; it is bundled with access to an additional model and extra calls.
- **Paper evidence:** Algorithm 1 samples a probe model three times before routing (lines 2-6), and Section 4.2 specifies “Gemini 2.0 Flash … also used as probe model \(M_{probe}\).” Section 4.3 defines Arena-2 as “Two-model ensemble (Claude + GPT-4o).”
- **Why this matters:** The paper’s core claim is that “σ-based routing achieves 55.6% accuracy, exceeding the two-model baseline (54.4%)” (Abstract). But ACAR-U is not simply Arena-2 plus a routing decision rule. It has access to a third provider/model family at probe time and can exploit information from three Gemini calls even on tasks that never reach full arena. A practitioner cannot infer whether the improvement comes from adaptive routing, from additional model diversity, or from the probe itself.
- **What it breaks:** It weakens the causal interpretation of the main result. The evidence supports “this full ACAR system marginally beats Arena-2 on this benchmark mix,” not “the σ routing mechanism itself causes the gain.”

#### 2. The baseline comparison is too small to support a strong practical claim without uncertainty.
- **Paper evidence:** Table 1 reports Arena-2 at 54.4% (822/1510) and ACAR-U at 55.6% (839/1510). No confidence intervals or seed variance are reported in Section 5.1, Figure 2, Appendix A, or elsewhere.
- **Why this matters:** A difference of 17 tasks over 1,510 total is small relative to plausible evaluation noise from model nondeterminism, judge/extraction behavior, or benchmark composition. This is especially concerning because the paper makes deployment-oriented claims such as “ACAR-U achieves a favorable position on the Pareto frontier” (Section 5.2).
- **What it breaks:** It makes the practical reliability of the claimed improvement uncertain. For deployment, teams need to know if the gain is stable enough to justify more system complexity.

### Math & Logic Errors

#### 3. The notion of “independent samples” is not supported under temperature-0 evaluation.
- **Paper evidence:** Definition 1 says “Given \(N=3\) independent samples \(r_1,r_2,r_3\) from \(M_{probe}\)” (Section 3.2.1). Section 4.2 says “All experiments use three frontier models at temperature 0 for deterministic evaluation.”
- **Why this matters:** If temperature is 0 and prompt/model state is unchanged, repeated calls are ordinarily deterministic or near-deterministic, depending on the API. The paper never explains any stochastic mechanism, prompt perturbation, or backend nondeterminism that would justify treating the three calls as independent samples.
- **What it breaks:** It undermines the interpretation of \(\sigma\) as a self-consistency or uncertainty estimate. If the “variance” arises from provider-side nondeterminism rather than controlled sampling, the routing signal may be unstable and non-portable.

#### 4. The paper overstates an “irreducible” 8pp limitation without proving that the entire gap is caused by agreement-but-wrong.
- **Paper evidence:** Section 6.2 states, “The 8pp gap between ACAR-U and Arena-3 quantifies this irreducible ceiling.” Section 5.1 similarly says, “The 8.0pp gap to Arena-3 reflects a fundamental limitation.”
- **Why this matters:** The paper provides no decomposition showing how much of the Arena-3 advantage is specifically attributable to cases with \(\sigma=0\) and wrong probe answers, versus errors in `JUDGESELECT`, extraction, the use of only three probe samples, or benchmark-specific issues such as code canonicalization.
- **What it breaks:** It turns an observed gap into a theoretical bound without sufficient evidence. The conclusion that the ceiling is “intrinsic” is stronger than the presented analysis.

### Eval Gaps

#### 5. The negative retrieval result is based on a knowingly weak retrieval configuration and lacks the ablations needed to support the broader lesson.
- **Paper evidence:** Section 3.2.4: “The Jungler component retrieves experiences with similarity above a threshold (we use 0.0, i.e., any match).” Section 6.1: “median similarity was only 0.167.” The section then concludes, “Retrieval augmentation requires task-aligned stores with similarity thresholds > 0.7.”
- **Why this matters:** The paper chose a threshold that admits every match, then observed low-similarity retrievals, then concluded that retrieval hurts without semantic alignment. That conclusion is plausible, but the paper does not test thresholds, store curation, or retrieval quality controls.
- **What it breaks:** It limits the evidential scope of the negative result. The data support “retrieval with threshold 0.0 on this store hurts,” not the stronger implication that retrieval augmentation generally fails unless similarity exceeds 0.7.

#### 6. Attribution is asserted to fail, but the paper provides no quantitative evidence.
- **Paper evidence:** Section 6.3 says “These showed weak correlation with ground-truth leave-one-out values.” The abstract similarly states “Attribution estimates based on proxy signals … showed weak correlation.”
- **Why this matters:** Correlation claims require actual numbers—Pearson/Spearman coefficients, confidence intervals, plots, or at least benchmark-wise tables. None are provided.
- **What it breaks:** It makes the attribution conclusion non-auditable despite the paper’s repeated emphasis on auditability. A core negative claim is not itself supported by auditable quantitative evidence in the text.

### Scope

#### 7. The overall result is largely a SuperGPQA result in disguise.
- **Paper evidence:** Section 4.1 lists SuperGPQA with 1,000 of 1,510 total tasks. Section 8 states “SuperGPQA dominates (66% of tasks).”
- **Why this matters:** Multiple-choice QA has very different answer-space properties from code generation or open-ended math reasoning. Because ACAR’s \(\sigma\) depends on canonical answer agreement, the benchmark composition can directly shape how often routing helps.
- **What it breaks:** It narrows the generalizability of the headline 55.6% result. A practitioner in coding or reasoning-heavy settings should not treat the aggregate number as representative.

#### 8. Reproducibility claims are incomplete relative to the actual dependencies.
- **Paper evidence:** Section 3.1 claims “Re-execution with identical inputs produces identical outputs.” Section 4.2 relies on “Claude Sonnet 4,” “GPT-4o,” and “Gemini 2.0 Flash,” all external provider models.
- **Why this matters:** Logging seeds and environment fingerprints is useful, but reproducibility with closed APIs also depends on model version immutability and provider behavior. The paper does not specify exact API versions/snapshots or demonstrate temporal reproducibility.
- **What it breaks:** It weakens the “deterministic substrate” claim as an operational guarantee. The audit trail may be complete, but exact reruns may still drift if providers update models.

## MISSING EVALUATIONS

1. **Compute- and model-matched control for the Arena-2 comparison.**  
   Missing experiment: compare ACAR-U against a baseline that also gets three Gemini probe calls or equivalent extra budget/model access, but without σ-based routing.  
   Claim tested: the abstract’s claim that “σ-based routing” is what exceeds Arena-2.  
   Decision relevance: without this control, adopters cannot tell whether routing logic or simply extra model diversity produces the gain.

2. **Threshold sweep for retrieval augmentation.**  
   Missing experiment: evaluate ACAR-UJ with similarity thresholds spanning, e.g., 0.0 to 0.9, and possibly store-size/curation ablations.  
   Claim tested: Section 6.1’s statement that “similarity thresholds > 0.7 are required” and the broader conclusion that naive retrieval hurts.  
   Decision relevance: retrieval pipelines are tunable; practitioners need to know whether the negative result is inherent or just a poor threshold choice.

3. **Ablation on the number of probe samples \(N\).**  
   Missing experiment: compare \(N=1,2,3,5\) probe samples, with cost-normalized results.  
   Claim tested: Section 3.2.3’s rationale that \(N=3\) is the right compromise and sufficient to distinguish useful difficulty regimes.  
   Decision relevance: probe cost is central to deployment; if 2 samples suffice or 5 materially help, the current design may be suboptimal.

4. **Quantitative decomposition of the 8pp gap to Arena-3.**  
   Missing experiment: error analysis partitioning losses by routing mode, especially cases where \(\sigma=0\) yet Arena-3 succeeds, versus cases where full-arena still fails.  
   Claim tested: Sections 5.1 and 6.2 that the gap reflects a “fundamental” and “irreducible” agreement-but-wrong ceiling.  
   Decision relevance: if much of the gap comes from judge or extraction failures, the limitation is engineering-fixable rather than intrinsic.

5. **Quantitative attribution evaluation.**  
   Missing experiment: report actual correlations between proxy attributions and leave-one-out values, with benchmark breakdowns and uncertainty.  
   Claim tested: Section 6.3 and the abstract’s claim that attribution proxies “showed weak correlation.”  
   Decision relevance: teams interested in auditability need evidence that the attribution diagnosis is real, not anecdotal.

6. **Repeated-run stability over time or API versions.**  
   Missing experiment: rerun a subset of tasks at multiple times and report exact-match stability under the claimed deterministic setup.  
   Claim tested: Section 3.1’s statement that “Re-execution with identical inputs produces identical outputs.”  
   Decision relevance: deployment on closed APIs depends on whether the audit trail remains reproducible when providers drift.

7. **Per-benchmark tables rather than only figures for main results.**  
   Missing experiment/reporting: provide exact numeric performance by benchmark for all configurations, not only summarized plots in Figure 3.  
   Claim tested: Section 5.1’s statement that “ACAR-U matches or exceeds Arena-2 on all benchmarks.”  
   Decision relevance: practitioners need exact domain-specific numbers to decide whether the method helps their workload.

## SHARPEST FLAW

The sharpest flaw is that the paper’s headline result does not isolate the effect of routing from the effect of extra model access and extra calls. ACAR-U is compared against Arena-2 in Table 1 (55.6% vs 54.4%), but ACAR-U uses Gemini 2.0 Flash as a dedicated probe model (Section 4.2) and samples it three times before routing (Algorithm 1, lines 2-6), while Arena-2 is only “Claude + GPT-4o” (Section 4.3). Because the systems are not model- or compute-matched, the evidence does not establish that “σ-based routing” itself causes the improvement claimed in the abstract; it only shows that this larger composite system slightly outperforms a smaller two-model baseline on this benchmark mix.

## ACCEPTANCE RECOMMENDATION

**Weak Reject**

**Reasoning:** The central gain is only 55.6% vs 54.4% in Table 1, but the comparison is confounded by ACAR-U’s use of an extra probe model and three extra calls (Algorithm 1; Section 4.2/4.3) and is unsupported by statistical uncertainty.

## DATASET & DEPLOYMENT AUDIT

### DATASETS

1. **Scale/distribution mismatch due to benchmark imbalance.**  
   Section 4.1 states the evaluation uses MathArena (60), Reasoning Gym (250), LiveCodeBench (200), and SuperGPQA (1,000), and Section 8 explicitly notes “SuperGPQA dominates (66% of tasks).” This means the overall accuracy in Table 1 is disproportionately driven by one benchmark, which is a multiple-choice knowledge QA setting. Coverage of coding and mathematics workloads is much smaller, so the aggregate result may not reflect real-world heterogeneous deployment distributions.

2. **Construction bias from benchmark/task selection is not described beyond names and counts.**  
   Section 4.1 gives only benchmark names and task counts; it does not specify which splits, dates, or subsets were used, despite LiveCodeBench being time-sensitive and SuperGPQA being broad-domain. Because the exact construction pipeline is omitted, selection artifacts could influence the reported distribution of \(\sigma\) in Figure 1 and the overall 55.6% in Table 1.

3. **Label/evaluation heterogeneity is substantial and incompletely specified.**  
   Section 1.1 states “Output equivalence is non-trivial … especially for code,” and Section 4.1 says LiveCodeBench uses “execution-based verification.” However, for other datasets the paper does not describe the exact grading rubrics, extraction rules, or answer normalization. Since Algorithm 1 relies on `EXTRACT` to canonicalize outputs before computing \(\sigma\), label quality and normalization are central but underdescribed.

4. **Possible contamination/leakage is not discussed.**  
   The paper uses frontier closed models across public benchmarks (Section 4.2), but nowhere discusses whether these models may have seen benchmark items during pretraining or whether temporal filtering was applied outside the mention that “LiveCodeBench provides execution-verified code tasks with temporal splits” (Section 2.3). This is especially relevant for SuperGPQA and broad public QA datasets, where contamination can inflate accuracy.

5. **Synthetic / retrieval-derived data dependence for ACAR-UJ introduces circularity risk.**  
   Section 3.2.4 says ACAR-UJ “adds asynchronous retrieval from an experience store, injecting similar past examples into prompts before model dispatch,” and Section 6.1 reports the store has “837 entries.” The source and construction of this store are not described. If the store was built from prior model runs or benchmark-adjacent data, retrieval could introduce circularity or hidden train-test overlap, but the paper provides no provenance.

### DEPLOYMENT / PRODUCTIONIZATION

1. **Inference-time requirements are substantially more complex than the baseline and include extra probe calls.**  
   Algorithm 1 always performs three probe calls before routing, even for easy tasks (lines 2-6), and Figure 7 explicitly notes “ACAR-U latency includes sampling overhead (3 calls).” This means inference-time behavior differs materially from a standard single-pass model system. In latency-sensitive deployments, this fixed front-end cost may erase the value of avoiding some full ensembling.

2. **The method depends on multiple external proprietary APIs.**  
   Section 4.2 requires Claude Sonnet 4, GPT-4o, and Gemini 2.0 Flash from three providers. This introduces integration complexity, provider-specific rate limits, billing, failure handling, and version drift. The paper does not discuss these operational dependencies despite claiming a deployable measurement framework.

3. **The claimed deterministic behavior may be fragile under provider version drift.**  
   Section 3.1 claims “Re-execution with identical inputs produces identical outputs,” but the system relies on external frontier models (Section 4.2). Since no version pinning protocol or temporal reproducibility study is described, production auditability may degrade as APIs change.

4. **Latency concerns are acknowledged but not quantified in production-relevant detail.**  
   Section 5.4 says ACAR-U has “intermediate latency,” and Figure 7 shows a latency comparison, but the paper provides no p95/p99, concurrency assumptions, or provider-specific waiting-time decomposition. Multi-provider orchestration often suffers from tail latency, which is not analyzed.

5. **Failure under distribution shift is already visible on coding tasks.**  
   Section 5.3 reports “LiveCodeBench escalates 96% to full-arena due to non-canonical code outputs,” and Section 8 notes this escalation is inflated by semantically equivalent code variants. This suggests the routing signal is sensitive to representation mismatch rather than underlying correctness, a likely production failure mode in any domain with many equivalent outputs.

## PRODUCTIONIZABILITY SCORECARD

| Dimension                   | Score 1-5 | Evidence from paper                  |
|-----------------------------|-----------|--------------------------------------|
| Reproducibility             | 3 | Strong artifact logging in Section 3.1 and Appendix A, but exact reproducibility is undermined by reliance on frontier APIs in Section 4.2 without temporal stability evidence. |
| Data availability           | 3 | Benchmarks are named in Section 4.1 and artifacts are released in Appendix B, but exact task construction/splits and the 837-entry experience store provenance are not fully specified. |
| Compute accessibility       | 2 | Requires three proprietary frontier models from Anthropic, OpenAI, and Google (Section 4.2), plus multi-call orchestration in Algorithm 1. |
| Implementation completeness | 2 | Core operators `EXTRACT`, `MAJORITYVOTE`, and `JUDGESELECT` are used in Algorithm 1 but not specified in the paper. |
| Generalization evidence     | 2 | Results span four benchmarks (Section 4.1), but one benchmark dominates 66% of tasks (Section 8) and the paper admits model-set limitations. |
| Claim-to-evidence ratio     | 2 | The abstract and Sections 5-7 make strong claims about routing, retrieval, and attribution, but the main gain is small (Table 1) and attribution evidence is qualitative only (Section 6.3). |
| Statistical rigour          | 1 | No confidence intervals, hypothesis tests, seed variance, or repeated-run uncertainty are reported in Tables 1-2 or Section 5. |

Overall productionizability: **2.1/5**

## POINTERS

- Table 1’s main gain is only 55.6% vs 54.4%, but Sections 5 and Appendix A report no confidence intervals or significance analysis.
- ACAR-U uses Gemini 2.0 Flash as a probe model (Section 4.2) while Arena-2 uses only Claude + GPT-4o (Section 4.3), so the comparison in Table 1 is not model-matched.
- Algorithm 1 requires three probe calls before every routing decision (lines 2-6), adding fixed inference overhead even on easy tasks.
- Definition 1 assumes “N=3 independent samples” (Section 3.2.1), yet Section 4.2 states all models run at “temperature 0 for deterministic evaluation.”
- Algorithm 1 depends on `EXTRACT` (line 4), but no extraction rules are specified anywhere in Sections 3-4.
- Algorithm 1 depends on `JUDGESELECT` (line 17), but the paper gives no judge prompt, selection criterion, or tie-breaking logic.
- Section 5.1 claims the 8.0pp gap to Arena-3 is a “fundamental limitation,” but Section 6.2 provides no decomposition proving that the gap is caused specifically by \(\sigma=0\) agreement-but-wrong cases.
- Section 3.2.4 sets retrieval threshold to “0.0, i.e., any match,” so Table 2’s negative retrieval result is based on an intentionally permissive configuration.
- Section 6.1 concludes “similarity thresholds > 0.7 are required,” but no threshold sweep is reported.
- Section 6.3 claims attribution proxies had “weak correlation” with leave-one-out ground truth, but no actual correlation coefficients or plots are provided.
- Section 4.1 allocates 1,000/1,510 tasks to SuperGPQA, and Section 8 acknowledges this benchmark “dominates (66% of tasks),” limiting interpretation of overall numbers.
- Section 5.3 reports LiveCodeBench escalates 96% to full-arena due to non-canonical outputs, showing the routing signal is entangled with answer representation rather than just difficulty.
- Table 1 reports identical cost for Arena-2 and Arena-3 ($20.64), justified by “coordination overhead dominating marginal per-model costs,” but no token-usage accounting is provided.
- Section 3.1 claims “Re-execution with identical inputs produces identical outputs,” but the method depends on external APIs from Anthropic, OpenAI, and Google (Section 4.2) without a rerun stability study.
- Section 4.4 defines cost only as “Total API cost in USD,” which is too coarse for deployment decisions involving latency, token usage, and provider-specific billing.
- Section 8 admits “may not generalize to open-source models,” so the claimed “modelagnostic” property in the abstract is not actually established beyond three proprietary frontier models.
