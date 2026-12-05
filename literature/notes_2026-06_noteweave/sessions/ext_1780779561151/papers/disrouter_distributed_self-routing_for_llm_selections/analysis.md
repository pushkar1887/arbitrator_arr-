# Analysis: DiSRouter: Distributed Self-Routing for LLM Selections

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