# Papers 5, 6, 7 and 15: reading notes, limitations and gaps

Compiled 2026-11-29 from the extracted full texts of the four papers (text copies in the session scratchpad). Everything is paraphrased. Check tables against the PDF before citing a specific number, because some table columns were recovered from text extraction.

Correction to the earlier limitations file: it said these four have no limitations section. That is true of explicit headings, but each paper has caveats in its body or conclusion. Those caveats are listed below.

| # | Paper | arXiv | Setting | Main evidence |
|---|---|---|---|---|
| 5 | Mixture of Debaters | 2606.29425 | Vision-language model, internal self-debate | Six multimodal benchmarks, trained adapters |
| 6 | Do We Need Complex Topology Control? (Random-NoDup) | 2609.27150 | Multi-agent debate, homogeneous agents | Five benchmarks, GPT-family models, 5 seeds |
| 7 | Compositional Conformal Risk Control (CompCRC) | 2611.11114 | Three-stage LLM cascade with risk guarantee | MMLU, GSM8K, HellaSwag, 300 test queries each |
| 15 | Drift-Aware LLM Routing (DR-Sparse) | 2609.00662 | Online routing under shared budgets | Simulator only, 10 repetitions |

---

## 5. Mixture of Debaters (2606.29425)

**What it does.** Trains one vision-language model to debate itself. Two routers and two expert pools (interpretation and synthesis) are added to a frozen backbone (LLaVA-v1.6-13B or Qwen2.5-VL-3B). About 12M parameters are trained, on viewpoint-shift data built from the model's own correct and incorrect samples. It is compared with zero-shot inference, multi-agent debate (MAD), self-correction and MoE-LoRA on MMLU, ScienceQA, MMMU, MMStar, POPE and MME.

**Limitations**
- **No training-free control.** The obvious baseline is prompting the same model to debate itself, with no training. Without it, the paper cannot separate the gain from the architecture from the gain from training on debate-style data.
- **Training data source is not stated.** The appendix does not say which questions and images built the viewpoint-shift data. Overlap with the evaluation benchmarks cannot be ruled out from the text.
- **The efficiency headline is not in a table.** The abstract and conclusion claim roughly 3.7 times lower latency and 87% fewer tokens than debate. The only evidence is Figure 4, a bubble plot.
- **Small gains, unclear variance.** Most gains are under 2 points (the largest is 2.2 on MMMU against MAD). The appendix says results are averaged over three seeds, but the tables show no spreads. MMMU-VAL has 900 questions, so one accuracy figure has a standard error of about 1.6 points. Most headline gaps sit inside that.
- **Regressions the paper does not discuss.** On Qwen2.5-VL-3B the zero-shot base scores 53.1 on MMMU-VAL, which is higher than every method in the table (46.4 to 49.5). MoD-Multi also falls on POPE (84.2, against 85.9 for the base and 86.1 for MAD). The adaptation methods may be affected by output parsing, but the paper does not check this.
- **Internal inconsistencies.** Section 4.3.3 reports 38.44 for the sliding-window configuration, while Section 4.3.4 and Figure 6 report 37.88 for the same configuration. The ablation figures match the single-round mode, yet the text calls them the full model. The claimed 3.2% advantage of sliding-window routing over token-level routing is about 3.8% in relative terms (1.56 points absolute). Appendix B.3 says "four benchmarks" and then lists six.
- **Scope.** Multimodal multiple-choice only. No open-ended generation. The text-only MMLU result is a sanity check, not a debate test.

**Gaps**
- Whether internal diversity beats external debate has not been tested under a matched budget with a training-free control.
- Scaling past 13B and 3B, and past one model family, is untested.
- No analysis of why the router helps. The ablations each use one configuration.

**Link to CONFAB.** This is the same hypothesis as your persona result, that one model's internal diversity can beat multi-agent copies, but reached by training. Cite it as evidence the idea is live. Its weak controls are the reason a training-free persona baseline matters for you.

---

## 6. Do We Need Complex Topology Control? Distinct-Peer Random Routing (2609.27150)

**What it does.** In sparse multi-agent debate (eight agents, each reading two peers per round), it proposes Random-NoDup: each agent samples two distinct peers every round, and earlier peers stay eligible. It separates routing (who talks to whom) from stopping (when to stop). It compares several learned and adaptive controllers with this simple baseline. The main experiments use GPT-4o-mini on ARC-Challenge, ScienceQA-text, GSM8K, MMLU-Pro and GPQA-Diamond. Cross-model checks use three further OpenAI models on three tasks.

**Limitations**
- **Homogeneous agents only.** All eight agents run the same model. Heterogeneous pools are never tested.
- **One provider.** Every model tested is from OpenAI. No open-weight model appears in the main results.
- **Mostly multiple-choice.** Four of five benchmarks are multiple-choice. Answers are compared by exact match after extraction, so the dynamics depend on answers being comparable.
- **No harm accounting.** The paper reports mean accuracy and token totals. It does not count correct-to-wrong flips or rescues, which is what matters if debate can hurt.
- **No latency or money.** Cost is total input plus output tokens. Latency and API spend are not measured, even though debate rounds run in sequence.
- **Small gaps, no equivalence test.** On ARC-Challenge, Ring scores 90.67 ± 1.15 and Random-NoDup 91.33 ± 1.15 over five seeds. That is a 0.67-point gap, below one standard error of the difference. The claim is "competitive" or "not worse", but no equivalence margin is tested.
- **Tuning and cutoff choice.** The round-3 cutoff is justified with accuracy-by-round curves on the same trajectories (Figure 3). The paper does not say whether round 3 was chosen before those runs, and it calls round 3 an early reference rather than an optimal cutoff. The paper also says the controller thresholds were selected on held-out calibration sets, but the search procedure and ranges are not described. A "complex control does not help" conclusion can therefore still depend on how well those controllers were tuned.

**Gaps**
- The paper notes that distinct peers may not supply independent information, but it does not measure information diversity, so the mechanism is unexplained.
- Agent count (8) and peers per round (2) are fixed. Scaling is not studied.
- Open-ended and long-form tasks, and tasks without comparable answers, are not covered.

**Link to CONFAB.** A usable baseline design: fixed topologies with token-matched budgets. Its strongest result is on cost, not accuracy. Its warning about under-tuned controllers applies to any "complex method does not help" claim you make.

---

## 7. Compositional Conformal Risk Control for Multi-Stage LLM Cascades (2611.11114)

**What it does.** A three-stage cascade (Llama-3.2-3B, then GLM-4-9B, then Qwen3-14B). A stage accepts an answer if its confidence clears a threshold. CompCRC splits accepted-error risk into stage contributions that sum exactly to the system risk, assigns per-stage budgets, and certifies each stage on held-out data using a conformal correction. It reports a finite-sample guarantee on expected accepted-error risk under conditional exchangeability.

**Limitations**
- **The guarantee excludes fallback answers.** If every stage rejects a query, the cascade returns the highest-confidence earlier answer. By definition that error does not count toward the risk. The conclusion lists joint control of these answers as future work.
- **Expected risk, not high probability.** The bound holds in expectation over calibration draws. It does not bound the chance that a deployed calibration set misses the budget.
- **The bound is loose.** The headline budget is 0.45. On MMLU, observed accepted-error risk across budgets from 0.45 to 0.80 is about 0.15 to 0.17. The guarantee is far above what is observed.
- **Headline budget chosen after the fact.** The paper picks 0.45 as the common grid point where both methods pass certification. It admits the guarantee does not cover post hoc budget choice, and does not say 0.45 was fixed in advance.
- **Small test sets, single runs, no tests.** Each test set has 300 queries. The accuracy gains (0.67 to 2.00 points) are two to six queries. There are no seeds, intervals or significance tests.
- **A single model beats the cascade.** GLM-4-9B alone has higher accuracy and lower cost than CompCRC on all three datasets. The paper concedes that its advantages depend on the comparator, but it does not reconcile this with the claimed advantage.
- **The guaranteed method is not the best empirically.** Route-Gated CompCRC, which has no guarantee, has lower risk and higher accuracy.
- **Costs are price weights, not measurements.** Costs use input price plus three times output price. Measured latency is listed as future work.
- **Needs token probabilities.** Confidence is the geometric mean of generated-token probabilities, which many APIs do not expose.
- **Not compute-matched.** CC-3 draws 16 samples per stage at temperature 0.7, while CompCRC uses one generation per stage at temperature 0.1.

**Gaps**
- Distribution shift and temporally dependent queries. Exchangeability fails under drift, and the paper lists this as future work.
- Open-ended tasks. Correctness is exact match on multiple-choice and a numeric answer on GSM8K.
- A joint guarantee over stage-accepted and fallback answers.

**Link to CONFAB.** The per-stage decomposition is a good diagnostic for which stage causes harm. But the guarantee covers accepted errors, not harm (an arbitrator overwriting a correct answer). Exchangeability also fails where you need it most, in the frozen-gate transfer across datasets (E-D). A conformal harm cap (E-G) would need the drift extension first.

---

## 15. Drift-Aware LLM Routing with Sparse Contexts and Shared Budgets (2609.00662)

**What it does.** A theory paper on online routing under shared budgets (compute, latency, cost). DR-Sparse fits a rolling sparse regression on audited requests, scores each action with a pessimistic reward and an optimistic cost, updates shadow prices online, and enforces a hard meter. The regret bound adds a drift term. The only experiments are a designed simulator: 4,800 requests, 28-dimensional contexts, two abrupt model updates, ten repetitions.

**Limitations**
- **No real-LLM experiment.** Section 6.4 says plainly that the simulation does not show how large the gains would be for real LLMs. The real-data protocol in Section 7 is a proposal.
- **The simulator is built to fit the theory.** Outcomes are linear after clipping, audits are unbiased, changes are abrupt and known, and the estimator's sparsity is set to the simulator's true number of relevant coordinates (seven).
- **Audit cost is left out.** The simulator audits 28% of requests on every approved model. The paper acknowledges that audits cost real engineering effort, then leaves that cost out of the comparisons.
- **Small gains over learned alternatives.** Rolling sparse 3437.5 ± 3.9, full-history sparse 3436.6 ± 3.2, rolling dense 3430.4 ± 2.6. Differences among learned policies are at most about 0.2%. The clear gain is over a frozen (static) router, about 0.75%. The headline "97 to 98% of clairvoyant" mostly measures the gap to an oracle.
- **Window tuning needs unknown drift.** The optimal window depends on total drift, which is unknown in practice. Adaptive windows are only sketched (Section 8.1).
- **Radii are assumed, not calibrated.** The theory needs confidence radii that hold uniformly over all contexts and actions on a high-probability event. Calibrating them is left to the implementer.
- **The free fallback is an artifact.** It earns zero reward and costs nothing, so the policy can always retreat to it.

**Gaps**
- Real panels with quality and resource measurements across several models (Section 7.1), with audit rates of 1 to 30%.
- Baselines the paper proposes but does not run: best single model, cost-threshold cascade, periodic retraining.
- Non-linear outcome models, gradual drift, strategic traffic, correlated evaluator error, and queue-dependent latency.

**Link to CONFAB.** The most useful of the four for GAP-2 and GAP-6. Shadow prices and a hard meter give a principled way to set an escalation budget that matches arbitrator capacity (GAP-2, S3). The audit rate is an explicit budget for counterfactual labels (GAP-6). CONFAB's exhaustive full-arbitration logs are close to the multi-model audited panel that Section 7 asks for. They are not time-indexed, though, so drift cannot be studied with them yet. Adding timestamps would make CONFAB a real-data test of this protocol.

---

## Across the four papers

- **Thin evidence for the headline claims.** Papers 5 and 6 report small differences with weak statistics. Paper 7 uses single runs on 300 queries. Paper 15 uses only a simulator.
- **None covers finance, evidence-grounded QA, or harm decomposition.** Paper 7 measures accepted-wrong answers, which is related to harm but not the same.
- **Baselines are weak in one direction.** Paper 5 has no training-free control. Paper 6's complex controllers may be under-tuned. Paper 7 does not present its strongest single model as a headline comparator. Paper 15's only baseline is a frozen router.
- **Cost is measured three different ways.** Paper 6 counts tokens, paper 7 uses price weights, paper 15 uses simulated resource units. None measures wall-clock latency under load.
