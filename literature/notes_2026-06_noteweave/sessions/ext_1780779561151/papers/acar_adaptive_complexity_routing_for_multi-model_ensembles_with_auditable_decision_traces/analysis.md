# Analysis: ACAR: Adaptive Complexity Routing for Multi-Model Ensembles with Auditable Decision Traces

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