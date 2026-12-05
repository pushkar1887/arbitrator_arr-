# Analysis: Self-Routing: Parameter-Free Expert Routing from Hidden States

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