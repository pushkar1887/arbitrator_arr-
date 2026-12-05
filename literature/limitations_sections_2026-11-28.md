# Limitations sections: routing, cascades and financial-reasoning papers

Compiled 2026-11-28 from the full text of each paper (arXiv HTML or PDF, or the ACL Anthology PDF). Everything below is paraphrased, not quoted. Check the linked paper for exact wording before citing it.

Four links in the list are not papers (the ACL 2027 deadline post, the NAACL 2027 call, the ARR dates page and ARR's dates.md) and were skipped. That leaves 26 papers.

## At a glance

| # | Paper | Dedicated limitations section? |
|---|---|---|
| 1 | Signed Rescue Routing | Yes |
| 2 | Statistical Scouting Finds Debate-Safe but Not Debate-Useful Cases | Yes |
| 3 | Evaluating Escalation Signals for LLM Routing | Yes |
| 4 | ARMOR-MAD | Yes |
| 5 | Mixture of Debaters | No (caveats absent) |
| 6 | Do We Need Complex Topology Control? Distinct-Peer Random Routing | No (caveats in conclusion) |
| 7 | Compositional Conformal Risk Control for Multi-Stage LLM Cascades | No (future work in conclusion) |
| 8 | Partially Correlated Verifier Cascades in LLM Harnesses | Yes ("Limitations and outlook") |
| 9 | Cluster, Route, Escalate (CRE-Router) | Yes (run-in "Limitations." paragraph) |
| 10 | Predictable performance is suboptimal and what it means for model routing | Yes (inside Conclusion) |
| 11 | Knowing When to Ask for Help: Bayesian Self-Escalation | Yes |
| 12 | RouterWorld | Yes |
| 13 | The Replay Gap | Yes |
| 14 | TRIAGE | Yes |
| 15 | Drift-Aware LLM Routing with Sparse Contexts and Shared Budgets | No |
| 16 | False Floors | Yes |
| 17 | TACIT-Switch | Yes ("Conclusion and Limitations") |
| 18 | Learning Which Evidence-Seeking Decisions Matter | Yes |
| 19 | Causal Methods for LLM Development and Evaluation | No (vision paper; closest caveat is a disclaimer) |
| 20 | Dynamic Model Routing and Cascading: A Survey | No (survey; open challenges in conclusion) |
| 21 | FIND: Toward Multimodal Financial Reasoning and QA for Indic Languages | Yes |
| 22 | Are the Financial Reasoning from LLMs Credible? | Yes |
| 23 | Evaluating LLMs' Mathematical Reasoning in Financial Document QA | Yes |
| 24 | FinBalance | Yes |
| 25 | FinMMR | No (error analysis covers models, not the benchmark) |
| 26 | FINTRUST | Yes (short) |

---

## Routing and cascades

### 1. Signed Rescue Routing: Harm-Aware Cascades for Efficient LLM Inference
[arXiv 2609.07786](https://arxiv.org/html/2609.07786v1)

- Only two models from one family and multiple-choice tasks. That setup gives exact correctness labels and cheap probability features.
- Free-form generation would need task-specific correctness signals for calibration, and may need richer representations of responses.
- Assumes a uniform escalation cost. Heterogeneous models or varying sequence lengths turn this into a cost-sensitive selection problem.
- Routing performance can shift with the request distribution, so deployed thresholds need monitoring and recalibration.

### 2. Statistical Scouting Finds Debate-Safe but Not Debate-Useful Cases
[arXiv 2605.09618](https://arxiv.org/html/2605.09618)

- Both models are about 8B parameters, there are only two QA tasks, four simple features, and no logprobs.
- K=3 gives discrete entropy; larger K needs threshold tuning. N=300 limits subgroup power.
- The design caps the maximum token budget, not the realized consumption (cost decomposition in Appendix A).
- The sycophancy probe is one one-shot prompt at temperature 0, with no chain-of-thought, self-consistency, paraphrase sweep or contrastive framing. The 100% flip rate is a lower bound for that probe, not a general claim about 8B models.

### 3. Evaluating Escalation Signals for LLM Routing
[arXiv 2610.07354](https://arxiv.org/html/2610.07354)

- One dataset (GSM8K-derived) and one model pair. The two disjoint samples replicate the result, but they are not two independent datasets.
- Sampling temperature was fixed at 0.7 and never ablated, even though it sets the diversity the signal measures. The NLI entailment threshold (0.5) was also fixed; only the sample budget k was ablated.
- The knowledge-base result depends on profiling and evaluation sets being disjoint. That was checked by string comparison, which is weaker than sampling them independently.
- The knowledge-base AUROC figures, including the collapse from 0.908 to 0.518, have no bootstrap intervals because per-item scores were not saved. Re-running with scores kept is the named next step.
- The failure modes catalogued are the ones the authors happened to detect.

### 4. ARMOR-MAD: Adaptive Routing for Heterogeneous Multi-Agent Debate
[arXiv 2606.13197](https://arxiv.org/html/2606.13197)

- The main experiments use a fixed pool of three agents (gpt-4o-mini, deepseek-v3, qwen-plus). Conclusions may change with stronger or more specialized models, larger pools, or other model families.
- Routing and stopping rely on answer agreement. That works for short-answer and multiple-choice tasks but is less reliable for open-ended generation or dialogue.
- The SOD assumption (semantically isolated answers are less reliable) fails in "lone expert" cases, where one minority agent has knowledge the others lack.
- Experiments use sampled subsets of four benchmarks, so small accuracy differences need statistical caution.
- Round 0 still needs several model calls, so cost-sensitive deployments have to weigh accuracy gains against API cost.

### 5. Mixture of Debaters: Learn to Debate at Architectural Level
[arXiv 2606.29425](https://arxiv.org/html/2606.29425v1)

No limitations section. "Limitations" appears only in the introduction, where prior multi-agent debate is criticized. The conclusion states no caveats and restates the gains: 3.7x lower latency, 87% fewer tokens, and 12M extra parameters.

### 6. Do We Need Complex Topology Control? Distinct-Peer Random Routing
[arXiv 2609.27150](https://arxiv.org/pdf/2609.27150)

No limitations section. The conclusion carries the caveats: extra routing control showed no detected accuracy advantage over Random-NoDup in the tested comparisons, and the accuracy effect of stopping depends on model and task. The authors ask that topology-control methods be benchmarked against this baseline first.

### 7. Compositional Conformal Risk Control for Multi-Stage LLM Cascades
[arXiv 2611.11114](https://arxiv.org/pdf/2611.11114)

No limitations section. "Conclusion and Future Work" lists what is not covered yet: data-efficient budget allocation, longer cascades and more task types, distribution shift and temporally dependent queries (these need new calibration procedures and guarantees), measured latency and token-dependent costs, and joint control of errors in fallback answers.

### 8. Partially Correlated Verifier Cascades in LLM Harnesses
[arXiv 2607.13918](https://arxiv.org/pdf/2607.13918)

"Limitations and outlook" section:
- The theory is deliberately minimal. Assumption 2.1 squeezes all inter-gate correlation into one scalar exchangeable latent, which is a mean-field idealization. Heterogeneous verifier families would need a vector latent.
- All-accept semantics: false rejections cost throughput rather than precision. The model is the right one for precision only when regeneration is impossible or gates are terminal.
- The Beta form is a convenience for closed-form results. The asymptotics need only regularly varying tails, and the M3 estimator drops the parametric assumption.
- Validation is synthetic recovery. Measurement on real generator-verifier pairs is in progress.

### 9. Cluster, Route, Escalate: Cascaded Framework for Cost-Aware LLM Serving
[arXiv 2606.27457](https://arxiv.org/pdf/2606.27457)

Limitations are in a run-in "Limitations." paragraph:
- The method needs task-correctness labels, so it targets verifiable answers. Producing labels for open-ended tasks, for example with an LLM judge, is out of scope.
- Clusters and routings are fitted offline and do not adapt to shifts in the query distribution.
- The budget bounds Stage 1 cost on training data, so test-set cost can exceed it. This happened on TeleMath under E2EL.
- All measurements are on A100 GPUs; other accelerators change model costs in ways not measured.
- The estimator predicts whether the efficient model's answer is correct, not whether the strong model could correct it. Some escalations therefore add the strong model's cost without fixing the answer.

### 10. Predictable performance is suboptimal and what it means for model routing
[arXiv 2610.31428](https://arxiv.org/pdf/2610.31428)

"Limitations and further directions," inside the Conclusion:
- The theory gives an upper bound. It does not imply that every reduction in answer loss reduces a predictor's advantage.
- The cascade bound covers the extra weak-model errors caught. Bounding the full routing advantage also needs a condition on strong-model errors.
- Open: characterize the strong model's contribution, and predict the benefit of escalation without running the strong model.

### 11. Knowing When to Ask for Help: Bayesian Self-Escalation in Hierarchical LLM Agents
[arXiv 2608.24087](https://arxiv.org/pdf/2608.24087)

- The conditionally i.i.d. signal assumption is false for real token streams, which are correlated and non-stationary. A sequence model of the signal would be the proper fix.
- The method inherits the calibration of its signal. When the junior is confidently wrong, no threshold policy on that signal helps. Combining with cross-model agreement is one suggested remedy.
- Needs logprobs, which many managed APIs do not expose.
- Treats the senior's success rate as constant. A difficulty-conditioned version would tighten the decision.
- Real-model evidence is thin: one code-generation cascade, one model pair, greedy decoding, a single seed. The policy tested is a constant threshold, not the optimal stopping schedule, and the belief is a running-mean proxy. Prediction (c) is untested on real models. The authors say Version 1.1 partly closes the earlier "no real-model results" gap.

### 12. RouterWorld: Scaling Conversational AI with Latency-Aware LLM Routing
[arXiv 2610.26511](https://arxiv.org/html/2610.26511)

- Multimodal tasks: only text-only LLMs are evaluated. Multimodal pools need new datasets and protocols that capture cross-modality latency and cost.
- Closed-source models are excluded, because the latency measurements need open weights on known hardware. The released raw responses and metadata would allow API-measured latencies or per-token prices to be substituted.

### 13. The Replay Gap: Static Evaluation of Model Switching in LLM Agents
[arXiv 2608.08239](https://arxiv.org/pdf/2608.08239)

- A deliberately controlled pilot: one scaffold, one benchmark family, one model family (two quantized members), n=30 instances per run pair at temperature 0, and a 24 GB serving budget (28k context) that keeps resolution rates at 0-3%.
- Action divergence and one-sided flip evidence do not need competent agents. But they show the replay inputs are invalid rather than measuring end-to-end router mis-ranking. Measuring that in competent regimes (unquantized pools, a third fork position) and adding OPE-corrected estimators is the stated next step.
- FP8 vs AWQ comparisons confound model capability with the serving stack, so they compare deployment configurations rather than pure model scale.
- Prefix replay assumes command-level determinism. This was checked (99.99% return-code agreement over 11,702 replayed actions). The branch model also inherits the base model's in-context style.

### 14. TRIAGE: Reliability- and Load-Conditioned Escalation for Two-Tier LLM Serving
[arXiv 2611.01174](https://arxiv.org/pdf/2611.01174)

- Small effective tier gap: the 7B-vs-32B difference is not distinguishable from zero when pooled, so end-to-end savings on the primary mix are not demonstrated.
- Post-hoc signal: the Jev results came after a falsified prediction. The held-out RGB split and unchanged abstention weights reduce, but do not remove, the risk of fitting to the result. Only one corpus and one judge version were used.
- Closed-book answers: RGB answers did not read the evidence. The detection results stand, but repair is untested.
- Measurement noise: price confidence intervals use two seeds and understate variability by about 1.8x. The contention fit has four points and the simulator is coarse.
- Cost units: RouterBench costs are API dollars, not GPU-seconds. The vendor judge adds a network call (about 0.4 s p50), which must be reported alongside any P95 it touches.
- Incomplete campaign: the load and robustness stages were not re-run after the pod hit its deadline. 5,033 rows were recovered, including the complete 2,504-row headline. A second device class was not run.
- The scenario table notes that none of the listed deployment scenarios was evaluated end to end on production data.

### 15. Drift-Aware LLM Routing with Sparse Contexts and Shared Budgets
[arXiv 2609.00662](https://arxiv.org/pdf/2609.00662)

No limitations section, and the word "limitation" does not appear in the text. The conclusion names the open empirical work: measuring the forgetting-vs-stability tradeoff on versioned multi-model panels, how much shadow evaluation to buy after a model update, and whether sparse representations hold up at production scale.

### 16. False Floors: LLM Safety Routing Evaluations Break Under Distribution Shift
[arXiv 2610.01535](https://arxiv.org/pdf/2610.01535)

Caveats are spread over "Where the results apply," "How harm and recognition are measured," "What the attackers can do" and "The next measurements."
- Coverage: four primary corpora (two chat, one agentic, one skill-injection), mostly English and single-turn. The shift studied is a held-out request category. Only one of seven safety corpora (HELM harm_bench) is large enough to show the effect, and the size depends on which groups share a fold.
- Judging: harm is scored by an automated judge, which also writes the recognition flag, so the flag and the success label share one annotator. When the grader scores its own outputs, it looks safest (attack success 0.263 vs 0.575 for the other four models), which cannot separate "safest" from "lenient on itself". Grader recall is unmeasured, and any misses would deflate attack-success rates. Which chat model is safest depends on the judge, but the collapse onto a fixed choice held under each judge.
- Attackers: the forcing attacker routes cheap-model use onto a random subset, so only its two extreme settings are trustworthy. The template-choosing attacker picks among six templates. The two adversaries are linked by argument rather than a joint experiment. Controller results assume a fallback's rerun is a fresh draw.
- Next steps: mid-trajectory model switching needs resumable episodes and branching rollouts, which these corpora do not store. Structural constraints were costed on harm only. Whether policy settings are enforced rather than merely recognized was not tested. Recall is limited to what web and arXiv search surfaced, and two cited references were not read in full.

### 17. TACIT-Switch: Cost-Aware Model Escalation for LLM Agents from Censored Supervision
[arXiv 2608.27911](https://arxiv.org/html/2608.27911)

"6 Conclusion and Limitations":
- A permanent one-way handoff can be suboptimal, for example when brief Strong assistance followed by a return to Cheap would be enough, or when different task phases favour different models.
- The operating point depends on an application-specified cost function. The paper uses parameter-weighted call count as a proxy.
- It relies on paired offline rollouts and teacher-provided intervals, so annotation bias or distribution shift can affect the learned policy.
- A caveat from the results section: the paired gain over SWE-Router has a bootstrap interval that includes zero, so that result is suggestive rather than conclusive.

### 18. Learning Which Evidence-Seeking Decisions Matter: Calibrated Counterfactual Replay for Language Agents
[arXiv 2606.05263](https://arxiv.org/pdf/2606.05263)

- Replay needs exact restoration of tool state. Live services and irreversible actions need isolation or a reproducible emulator. The restoration audit (Appendix B.4) covers only the fields the authors enumerated.
- The gradient identity holds in expectation at the collection policy, so it says nothing about any single update. The single-update contrast is therefore reported separately.
- Inaccurate cost or residual predictions misallocate the budget. Small inclusion probabilities can make occasional corrections large enough to dominate a batch.
- Evidence tasks are mostly English, and annotated support sets may omit valid chains. The JEM score is therefore a lower bound. Multilingual evidence seeking, and support discovery beyond the passages supplied, need separate evaluation. Quantifier scope, coverage of multiple answer facts and verifier errors remain open.
- Compute comparisons depend on the model, serving setup and budget, and the ordering does not hold across all three.

---

## Position and survey papers

### 19. Causal Methods for LLM Development and Evaluation
[arXiv 2605.25998](https://arxiv.org/pdf/2605.25998)

No limitations section. This is a vision ("Blue Sky") paper. The closest caveat is the Disclaimer in its scope section: adding causal methods to training objectives will not automatically produce causal reasoning unless the identification assumptions hold. The authors also present the boundaries of their assumptions as a strength rather than a limitation.

### 20. Dynamic Model Routing and Cascading: A Survey
[arXiv 2603.04445](https://arxiv.org/pdf/2603.04445)

No limitations section (it is a survey). "Conclusion and Future Directions" lists open challenges:
- Standardized evaluation: methods that share a benchmark rarely share a metric, model pool or cost basis, which makes cross-comparison hard.
- Generalization: many methods are tied to a fixed set of LLMs and struggle with new models, domains or distributions. Retraining-free approaches are needed.
- Multi-stage cascades: most work covers one-stage routing.
- Multimodality: fusing inputs for routing decisions, multi-modal queries and modality-specific costs are still open.

---

## Financial reasoning and benchmarks

### 21. FIND: Toward Multimodal Financial Reasoning and Question Answering for Indic Languages
[ACL Findings 2026](https://aclanthology.org/2026.findings-acl.1639.pdf)

- Output quality: repetitive or verbose generations, unstable reasoning, reasoning that does not match the final chosen answer, and inconsistent formatting that yields ambiguous answers. Constrained decoding and supervised fine-tuning fix only some of this.
- Unresolved: multi-step reasoning consistency, extracting and using visual information, and financial-domain understanding in complex or multimodal cases.
- Coverage: 18,900 multilingual instances come from about 3,150 source questions, so true diversity is narrower than the count suggests. The authors plan more natively authored questions.
- Closed-source baselines and deeper chain-of-thought analysis are missing because of compute and API limits. The study had no external funding.

### 22. Are the Financial Reasoning from LLMs Credible? A Real World Test over Long-Horizon Statements
[arXiv 2607.28661](https://arxiv.org/pdf/2607.28661)

- Scope is limited to core statements (balance sheets, income statements, cash-flow statements). There is no high-frequency market data, no macroeconomic time series and no internal operational data.
- Focus is on fundamental accounting analysis and metric derivation. Tasks such as sentiment analysis of earnings calls or cross-asset modeling are not tested.
- Widening the data modalities is hard, because ultra-long textual and tabular contexts are costly to extract, align and verify.

### 23. Evaluating LLMs' Mathematical Reasoning in Financial Document Question Answering
[arXiv 2402.11194](https://arxiv.org/pdf/2402.11194)

- Dataset scarcity: few numerical-reasoning datasets exist for semi-structured data outside finance. Extending the analysis to e-commerce, healthcare, sports and scientific tables is future work.
- Factor isolation: many variables affect performance, and real data cannot hold the others fixed. The authors suggest simulated and counterfactual datasets.
- Model choice: the analysis focuses on GPT-4, GPT-3.5-Turbo and PaLM 2-540B. Open models (LLaMA 2-13B, MAmmoTH-13B, Mistral-7B-Instruct) did not perform well, so cheaper open models that work remain needed. Larger open models are planned.

### 24. FinBalance: A Multi-Document Accounting Reconciliation Benchmark
[arXiv 2606.15949](https://arxiv.org/pdf/2606.15949)

- Document fidelity: rendered documents only approximate real bundles, which have OCR errors, missing pages, handwriting and institution-specific layouts. Results therefore measure reasoning over clean OCR text, not end-to-end document understanding.
- Accounting coverage: labels are deterministic once the chart of accounts, policy, tax and FX assumptions are fixed. The benchmark covers a large slice of reconciliation work but not full GAAP or IFRS, local tax regimes, materiality judgments, industry-specific policy or audit procedures.
- Analysis depth: the findings are behavioural. The mechanisms are not established, and whether the same failures occur in legal reconciliation, insurance claims or lab records is untested.
- Evaluation scope: headline numbers come from a single temperature-0 run, except best-of-3. Six models are evaluated on the 710-record core split, and ablations on a 143-record split.
- Longevity: the public split may become contaminated as models train on released benchmarks. The generator is released so fresh bundles can be sampled.

### 25. FinMMR: Make Financial Numerical Reasoning More Multimodal, Comprehensive, and Challenging
[arXiv 2508.04625](https://arxiv.org/pdf/2508.04625)

No benchmark-limitations section. The limitation language in the paper describes the evaluated models: the error analysis of 100 failure cases finds, among other categories, visual perception errors (30 of 100). The conclusion names no benchmark caveats.

### 26. FINTRUST: A Comprehensive Benchmark of Trustworthiness Evaluation in Finance Domain
[arXiv 2510.15232](https://arxiv.org/pdf/2510.15232)

- No instruction tuning or alignment of open-source models on the benchmark. The paper therefore cannot show whether targeted alignment improves transparency or trustworthiness. The authors flag this as future work.
- No real-world deployment. The authors acknowledge that hallucinations, overconfidence and bias could cause real harm in a high-stakes domain such as finance.
