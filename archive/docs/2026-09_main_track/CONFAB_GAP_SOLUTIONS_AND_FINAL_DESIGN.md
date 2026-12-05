# CONFAB — three solutions per gap, one recommendation each, and the final system + paper
Date 2026-09-02. Third in the series: `CONFAB_AUDIT_2026-09-02.md` (integrity) →
`CONFAB_MAIN_TRACK_ROADMAP.md` (strategy) → `CONFAB_GAP_ANALYSIS_AND_EXPERIMENT_GUIDE.md`
(gaps + execution) → **this file** (solution space + final design).

---

## 0. READ THIS FIRST — the related-work hole that outranks all twelve gaps

Your paper has **no connection to Learning-to-Defer (L2D)**. That is a fatal omission for a
main-track submission, larger than anything in the cascade literature.

L2D is the formally correct home for what you built: a *rejector* that routes an instance to a
second decision-maker under cost, trained on outcome labels. Mozannar & Sontag (2020, 333 cit.)
give consistent surrogate losses via reduction to cost-sensitive learning. Montreuil et al.
(2025) state that Top-*k* L2D "unifies and strictly generalizes prior approaches, **including
the one-stage and two-stage regimes, selective prediction, and classical cascades**." Alves et
al. (2024, DeCCaF) add cost-sensitivity and capacity constraints. Kwon et al. (2026) already
combine conformal prediction with cost-aware deferral for clinical triage — which means your
E-G conformal idea is *infrastructure, not a contribution*, and you must cite them rather than
present it as novel.

**Two consequences, both large.**
1. **Risk:** a reviewer who knows L2D reads your gate as a rediscovered rejector and rejects
   for missing foundations.
2. **Opportunity:** claim the frame and you inherit surrogate losses, Bayes-consistency,
   generalization bounds and cost-sensitive machinery for free, and your novelty sharpens to
   one sentence — **L2D where the "expert" is a peer that sees the candidates, so deferral can
   destroy a correct answer.** Standard L2D models expert error but the expert is an
   *independent* decision-maker; here the arbitrator is conditioned on the very answers it may
   overturn, which is what generates your harm term. Nobody has studied that case.

Everything below assumes you take the frame.

---

## PART 1 — Twelve gaps, three solutions each

Format per gap: **S1 / S2 / S3** (deliberately different mechanisms, not three flavours of one),
then **→ RECOMMEND** with the reason.

---

### GAP-1 — Parmar's condition is aggregate and post-hoc; no learned policy

**S1 — Factored per-instance estimator (regression angle).**
Train three heads on counterfactual labels: `ĥ_g(x)` = P(current answer correct),
`ĥ_c(x)` = P(arbitrator judges correctly), `ĥ_r(x)` = P(repair succeeds | error detected).
Plug into Parmar Eq. 1 per instance:
`ΔÛ(x) = (1−ĥ_g)·ĥ_c·ĥ_r − ĥ_g·(1−ĥ_c)`. Dominates their rule *by construction* — their global
heuristic is the degenerate case where all three heads are constants.
Cost: ~0 new model calls. Gives you the GAP-5 decomposition for free.

**S2 — Direct policy learning (end-to-end angle).**
Skip the factorisation. Learn `ΔÛ(x)` as a single cost-sensitive rejector with Mozannar's
consistent surrogate. Statistically more efficient (one head, not three), Bayes-consistent,
but opaque — you lose the "why" that makes the paper interesting.

**S3 — Online contextual bandit (deployment angle).**
Learn the policy at serving time from realised outcomes under a budget (Reid et al. 2024, online
decision deferral under budget constraints). No offline counterfactual harvest at all. Most
deployment-realistic; needs a simulator or live traffic to evaluate; a different paper.

→ **RECOMMEND S1 as the method, S2 as a reported ablation.** S1 *is* the contribution — it is
literally "Parmar's condition, per instance, prospectively." Run S2 alongside: if S2 wins on
AUPRC while S1 wins on interpretability, that contrast is itself a result worth a paragraph.
S3 → Future Work, one sentence.

---

### GAP-2 — no escalation rate, no latency, no cost-constrained operating point

**S1 — Lagrangian / fractional-knapsack threshold.**
Escalate iff `ΔÛ(x)/ĉ(x) ≥ λ(B)`, with λ swept to trace the frontier. Optimal for the
fractional-knapsack relaxation; one parameter; produces the Pareto figure directly.

**S2 — Two-constraint program (safety angle).**
Maximise supported accuracy subject to `E[cost] ≤ B` **and** `harm rate ≤ α`. Solve on dev.
Yields an operating *region*, not a curve — the right object for a regulated deployment where
harm is capped by policy, not by preference.

**S3 — Batch assignment under arbitrator capacity (DeCCaF angle).**
Treat arbitrator throughput as a hard workload constraint and solve a global assignment over a
batch with constraint programming. This is what a real financial-QA pipeline actually does
(nightly filings queue, fixed verification capacity), and it beats per-instance greedy when the
budget binds.

→ **RECOMMEND S1 as the shipped policy, S2 reported alongside as the safety variant, S3 as a
one-dataset deployment ablation.** S3 is your differentiator: everyone else routes greedily
per query. Showing that batch-optimal assignment beats greedy at the same budget is a small
experiment with an outsized "this person has actually deployed something" signal.

---

### GAP-3 — narrow domain (tabular cleaning) and topology (Generator–Critic only)

**S1 — Breadth.** More datasets, more domains (E-C). Necessary, expected, not sufficient on its own.

**S2 — Topology sweep.** Hold the data fixed, vary the structure: {2 answerers + arbitrator}
vs {generator + critic} vs {3 answerers + majority + arbitrator} vs {2 rounds}. Show the
utility decomposition holds across all of them. Directly closes Parmar's stated limitation.

**S3 — Synthetic controlled benchmark (identification angle).**
Build a synthetic set where you *set* `p_g`, `p_c`, `p_r` by construction: inject errors of
known class and known fixability (a unit error is trivially repairable; a wrong operation is
not), and control critic accuracy by prompt. Then verify your estimator recovers the planted
values. Cheap, fully controlled, and it proves the estimator measures what you claim rather
than fitting a correlate.

→ **RECOMMEND S1 for the main table (non-negotiable) + S3 as mechanism validation.**
S3 costs almost nothing — synthetic perturbations of instances you already have — and it is the
experiment that moves a reviewer from "plausible" to "identified." S2 is a strong appendix or
the follow-up paper; do not let it delay the submission.

---

### GAP-4 — statistical power (yours and theirs)

**S1 — More data.** TAT-QA's public dev split is an order of magnitude beyond FinanceBench-100.

**S2 — Hierarchical pooling (statistics angle).**
Replace five underpowered per-dataset McNemar tests + Holm with **one mixed-effects model**:
outcome ~ system + (1 | dataset) + (1 | instance), or a stratified permutation test with
dataset as stratum. Borrows strength across domains and gives a single well-powered global
test of "CONFAB > calibrated-confidence routing."

**S3 — Sequential design with alpha spending.** Pre-register, test as data accumulates, stop
on significance. Statistically elegant; unfamiliar to NLP reviewers; invites confusion.

→ **RECOMMEND S1 + S2.** S2 is the one that saves you: your FinanceBench effect dies under
Holm at n=100 but a hierarchical model across 5 datasets can carry the same claim legitimately.
Report *both* the pooled test and the per-dataset table so nobody accuses you of hiding the
weak cells. Skip S3.

---

### GAP-5 — `p_r` (fixability) never modelled per instance ★ *most novel gap*

**S1 — Taxonomy-conditioned repair rates.**
Estimate `p_r` per failure class from your existing taxonomy: unit / scale / period /
operation-planning / evidence-support. You already produce `failure_taxonomy.csv`. Learn a
per-class repair rate from the counterfactual run. Interpretable, essentially free.

**S2 — Feature-learned repair head.** Learn `p̂_r(x)` from φ(x) end-to-end, then attribute with
SHAP or coefficient signs. More predictive power, less quotable.

**S3 — Causal mediation.** Treat error class as a mediator; decompose the escalation effect into
a detection path and a repair path.

→ **RECOMMEND S1 as the headline figure, S2 as the model that ships, skip S3.**
Mediation on n=500 across 5 classes will be underpowered and NLP reviewers distrust it.
S1 gives you the single most quotable sentence available in this entire project:
> *"Unit errors are ~0.9 repairable; operation-planning errors are ~0.3. That asymmetry — not
> confidence — is why escalating operation-mismatch instances is net-harmful."*
Nobody has connected error taxonomy to escalation utility. Own it.

---

### GAP-6 — Hao's dead end: no correctness labels to separate rescue from harm

**S1 — Exhaustive counterfactual harvest (current).** Run `full_arbitration` on all dev rows,
harvest rescue/harm. Complete labels, but the training cost is exactly the exhaustive
arbitration you claim to avoid — **a reviewer will attack this and you have no answer today.**

**S2 — Budgeted harvest (active-selection angle).**
Selectively arbitrate only a subset of dev instances during training, à la budgeted
multiple-expert deferral (DeSalvo et al., 2025), which comes with generalization and
label-complexity guarantees. Report the **label-efficiency curve**: gate quality vs number of
arbitrated training instances (k = 25/50/100/250/500, 5 resamples each).

**S3 — Proxy labels.** Use the certified evaluator's supported-correctness or self-consistency
disagreement as a rescue proxy without running arbitration. Cheapest; noisy; and it guts the
word "counterfactual" in your own method description.

→ **RECOMMEND S1 for main results, S2 as a dedicated section.** S2 is not optional — it is the
answer to the single strongest attack on your method ("your gate costs a full arbitration run
to train, so where are the savings?"). One figure defuses it and buys you a citation into an
active-learning-adjacent literature reviewers respect. Skip S3.

---

### GAP-7 — Hao's 8 features carry zero structural or evidence signal

**S1 — Head-to-head.** Reimplement their 8 (wrong-majority size, peers-same-answer, answer
entropy, reasoning length, target-is-alone, implicit confidence, relative confidence,
confidence rank), same model class, same split, compare AUPRC.

**S2 — Union + incremental value.** Fit on 8 ∪ 14, report ΔAUPRC of structural over
confidence-only and a likelihood-ratio test. Shows **complementarity**, which is harder to
dismiss than a win.

**S3 — Cross-task transplant.** Run *your* φ features on *their* benchmark (MMLU-Pro) by
defining a degenerate contract (option identity + cited passage). Win or lose informatively on
their home turf.

→ **RECOMMEND S2 primary (with S1 nested inside it), S3 if a week is available.**
"Structural features add X AUPRC over the strongest confidence feature set" cannot be waved
away; a bare head-to-head win invites "your features are tuned to your task."

---

### GAP-8 — multiple-choice only; conformity never measured where the answer has a contract

**S1 — Add contract-bearing datasets.** HotpotQA / 2Wiki supporting facts as the contract (E-C).

**S2 — Contract-strength dose–response ★.**
Order your datasets by *how much contract exists*, and show the gate's advantage decays
monotonically as the contract weakens:

| Contract strength | Dataset | What φ can see |
|---|---|---|
| Full | FinQA, ConvFinQA, TAT-QA, FinanceBench | value + unit + scale + period + operands + citations |
| Partial | HotpotQA / 2WikiMultihopQA | span + supporting facts (no unit/scale/period) |
| Minimal | PubMedQA | verdict + cited context sentences |
| None | MMLU-Pro | option letter only |

**S3 — Contract injection (causal angle).**
Take an MC dataset and *add* a contract — force cited-evidence output with an operand schema —
then measure whether the gate advantage appears where it previously did not.

→ **RECOMMEND S2 as the framing for E-C, S3 as the follow-up that makes it causal.**
S2 costs **nothing** beyond E-C — it is only how you order the table — and it converts five
dataset rows from "we added data" (expected, boring) into "the effect scales with the property
we claim causes it" (a mechanism result). This is the highest leverage single decision in the
whole plan. S3 is one extra run and turns correlation into intervention.

---

### GAP-9 — single round, homogeneous agents, no cost-awareness

**S1 — Multi-round.** k escalation rounds with re-gating after each. Sequential decision
problem, meaningful compute, modest payoff.

**S2 — Heterogeneous arbitrator pool.** Several arbitrators of different cost and skill
(8B verifier / 70B arbitrator / frontier); the router chooses *which*, not just *whether* —
Top-*k* L2D territory, and it composes with your E-F tier study.

**S3 — Cost-awareness only** (subsumed by GAP-2).

→ **RECOMMEND S2.** Same compute as S1 with a better question ("which arbitrator is worth
paying for on this instance") and a direct line into the L2D literature you are now claiming.
S1 → Future Work.

---

### GAP-10 — Wynn diagnoses harm but proposes no policy

**S1 — Route around it.** Your gate. Subsumed by GAP-1.

**S2 — Fix the arbitrator (prevention angle).**
Harden the arbitrator prompt with an evidence-anchored non-overturn rule ("do not overturn an
answer whose operands are grounded and whose calculation is consistent unless you can cite the
contradicting operand"). Measure harm reduction at *fixed* escalation rate.

**S3 — Never blindly accept (selection angle).**
You already run deterministic selection S8b over {A, B, arbitrated}. Promote it from plumbing
to a first-class harm lever and ablate it: harm rate with and without contract-based selection.

→ **RECOMMEND S3 first, then S2.** S3 is already built — the ablation is a re-score, zero new
calls — and it lets you write the paper's cleanest structural claim: **harm can be attacked at
two independent points, "do not escalate" (the router) and "do not accept" (the selector), and
we quantify both.** Two orthogonal levers is a materially stronger paper than one. S2 is a
prompt result: report it, do not lead with it.

---

### GAP-11 — the cascade literature assumes escalation is monotone-improving

**S1 — Empirical.** The three-tier study (E-F): harm rate as a function of the
answerer→arbitrator capability delta.

**S2 — Formal.** State the objective with the negative term; prove the threshold policy on
`ΔU(x)/c(x)` is optimal under a budget constraint (fractional-knapsack / Neyman–Pearson);
show precisely where the cascade optimality results stop applying once `ΔU` can be negative.

**S3 — Reduction to L2D.** Cast same-tier arbitration as L2D in which the expert is a *peer*,
conditioned on the candidate answers it may overturn, so `P(expert correct | x)` can fall below
`P(model correct | x)` on an identifiable region of input space — and inherit the consistency
results.

→ **RECOMMEND all three, in the order S3 → S2 → S1.** S3 is the framing (and, per §0, is not
optional), S2 is the theorem that earns you a Problem Formulation section, S1 is the evidence
that it matters empirically. Together they are the difference between an applied paper and a
main-track one.

---

### GAP-12 — calibrated confidence has never met structural conflict on the same decision

**S1 — Isotonic baseline.** UCCI-style calibrated confidence router (in E-E).

**S2 — Fair-fight protocol.** Give the confidence baseline every advantage: same feature
budget, same model class, temperature scaling + isotonic + split-conformal, tuned on the same
dev split, best-of reported. Then compare. Pre-register this in the paper so it reads as
adversarial self-testing rather than a rigged comparison.

**S3 — Subsumption test.** Put calibrated confidence *inside* the structural gate as one more
feature and test whether it adds anything on top.

→ **RECOMMEND S2 + S3.** S3's outcome is the interesting one: if calibrated confidence adds
≈0 AUPRC on top of the structural features, you can claim structural signal **subsumes**
confidence for this decision — a far stronger and more surprising statement than "beats."

---

## PART 2 — The final system

**Name.** Keep the codename `CONFAB` (history, tests, artifacts). Name the formal object
**Non-Monotone Learning-to-Defer (NM-L2D)** — that is what goes in the title and the theorem.

```
question + document corpus
        │
        ▼
  evidence selection  (regime-controlled: BM25 top-k | oracle_gold | dataset gold)
        │
        ├──────────────► ANSWERER A   (persona: forensic)   ┐
        └──────────────► ANSWERER B   (persona: portfolio)  ┘
                              both emit the SAME canonical answer contract:
                              { value, unit, scale, period, formula,
                                operands[ {value, source_quote, evidence_id} ] }
        │
        ▼
  CONTRACT-VIOLATION EXTRACTOR
        φ(x) ∈ R^14   (numeric/unit/scale/period/operation/evidence-overlap/…)
        m(x) ∈ {0,1}^14  ← availability mask: which contract fields EXIST in this domain
                            (never impute a missing field to 0 — that reads as "no conflict")
        │
        ▼
  UTILITY ESTIMATOR — three heads, trained on counterfactual rescue/harm labels
        ĥ_g(x)  P(current selected answer is correct)
        ĥ_c(x)  P(arbitrator judges correctly)
        ĥ_r(x)  P(repair succeeds | error detected)   ← conditioned on error class  [GAP-5]
        ΔÛ(x) = (1−ĥ_g)·ĥ_c·ĥ_r − ĥ_g·(1−ĥ_c)        ← Parmar Eq.1, per instance   [GAP-1]
        ĉ(x)   predicted marginal token cost of arbitrating x
        │
        ▼
  ROUTER — budget-constrained, conformal-controlled, three actions
        ESCALATE  iff  ΔÛ(x)/ĉ(x) ≥ λ(B)   and   P̂(harm | x) ≤ α        [GAP-2, GAP-11]
        ABSTAIN   iff  ĥ_g(x) < τ_g  and  ΔÛ(x) < 0    (both-wrong region)
        ACCEPT    otherwise
        λ(B) from the dev frontier; α by split-conformal on dev counterfactuals
        │
        ├── escalated ──► ARBITRATOR (re-verifies operands; A/B order randomised)
        │                 [optionally: heterogeneous pool — which arbitrator, not just whether]
        ▼
  CONTRACT SELECTOR (S8b) over { A, B, arbitrated }        ← second harm lever  [GAP-10]
        non-abstain > schema-valid > evidence-supported > calibrated confidence
        │
        ▼
  answer + operand-level evidence
        │
        ▼
  EVALUATION: supported correctness (certified evaluator v3.2) + blinded manual audit
```

**What changed from the current system, and why each change exists**

| Change | Closes | Cost to build |
|---|---|---|
| Three-head factored utility estimator replacing the single logistic gate | GAP-1, GAP-5 | 2 days, no new model calls |
| Feature-availability mask `m(x)` | GAP-3, GAP-8 | 1 day |
| `ΔÛ/ĉ ≥ λ(B)` budget policy replacing fixed θ | GAP-2 | 1 day |
| Conformal harm cap α | GAP-2 (infrastructure, not a contribution — cite Kwon et al. 2026) | 3 days |
| Abstain action | GAP-2, deployment realism | 2 days |
| Selector promoted to an ablated harm lever | GAP-10 | 0 (re-score only) |
| Budgeted counterfactual harvest | GAP-6 | 3 days |
| Heterogeneous arbitrator pool | GAP-9 | folds into E-F |

---

## PART 3 — The final paper

**Title.** *Escalation Is Not Free: Non-Monotone Learning-to-Defer for Evidence-Grounded QA*
(alt: *Pay the Arbitrator Only When It Pays* survives only as an industry-track title — it sells
cost, and cost is no longer your contribution.)

**Contributions — four, and note that "we save tokens" is not among them.**
- **C1 (formal).** Non-Monotone L2D: a deferral objective in which the expert is a peer
  conditioned on the candidate answers, so escalation utility can be negative; with the optimal
  budget-constrained threshold policy on `ΔU/c` and the precise condition under which existing
  cascade optimality results fail. [GAP-11]
- **C2 (method).** A per-instance, prospective estimator of Parmar's debate benefit condition,
  factored into detection and repair and learned from counterfactual rescue/harm labels — with
  a label-efficiency curve showing how much counterfactual supervision is actually required.
  [GAP-1, GAP-5, GAP-6]
- **C3 (empirical).** Contract-strength dose–response across 5 datasets and 3 domains:
  structural contract violation predicts escalation harm, and its advantage over
  calibrated confidence scales with how much contract the task exposes. Structural signal
  subsumes calibrated confidence for this decision. [GAP-7, GAP-8, GAP-12]
- **C4 (mechanism).** Repairability is class-dependent — unit errors are cheap to fix,
  operation-planning errors are not — and that asymmetry, not confidence, determines when
  arbitration is net-harmful. [GAP-5]

**Section plan (8 pages, ACL format)**

| § | Content | Pages | Feeds from |
|---|---|---|---|
| 1 | Introduction — open on Hao's dead-end sentence; Parmar is post-hoc; cascades assume monotonicity. Four contributions. | 1.0 | — |
| 2 | **Problem: selective arbitration as non-monotone L2D.** Objective, budget constraint, threshold-optimality proposition, where cascade proofs break. | 1.0 | GAP-11 S2/S3 |
| 3 | Method — answer contract; φ + availability mask; counterfactual harvesting (+ budgeted variant); three-head estimator; conformal λ; contract selector. | 1.5 | GAP-1 S1, GAP-6 S2, GAP-10 S3 |
| 4 | Evaluation protocol — operand-level supported correctness, evaluator certification, leakage protocol. | 0.75 | existing |
| 5 | Setup — 5 datasets **ordered by contract strength**; models; baselines: Parmar's rule, Hao-8, raw confidence, isotonic, split-conformal, LLM-judge, random budget-matched, full arbitration. | 0.5 | GAP-8 S2 |
| 6 | Results — T1 main panel; **T2** predictor evaluation (AUPRC); **F1** contract-strength dose–response; **F2** fixability by error class; **F3** frozen-gate transfer + adaptation curve; **F4** harm vs capability delta; **F5** label-efficiency; **T3** cost–quality frontier + conformal calibration; hierarchical pooled test. | 2.5 | all |
| 7 | **Negative results** — cross-family loses on FinQA; the capability confound; what the matched-capability 2×2 killed. | 0.5 | E-A |
| 8 | Limitations, ethics, AI-use disclosure. | 0.25 | — |

**Figure that must exist and does not yet: F1, the contract-strength dose–response.**
X-axis: contract strength (full → partial → minimal → none). Y-axis: AUPRC advantage of
structural features over calibrated confidence. If that line slopes down monotonically, the
paper is accepted on the mechanism, not on the accuracy delta. Design the rest of the
experiments to make F1 possible.

**What to delete on sight**
- Every framing that sells token savings as the contribution.
- FrugalGPT / RouteLLM as competitors — background only.
- "Human-certified evaluator" until the 200 audit rows carry labels.
- `PAPER_TECH_DOC.md` line 26's "the capability confound is part of the mechanism, not a flaw."
- The current C2 ("engineered diversity > model diversity") — it is falsified by your own
  `single_rag` row on FinQA (llama 0.644 vs qwen 0.636: the models are matched, so there is
  nothing to dilute, and cross-family still wins 0.702 vs 0.686). It reappears in §7 as a
  negative result, not as a claim.

**Priority if you only get half of this done:**
GAP-11 S3 (L2D framing) → GAP-1 S1 (factored estimator) → GAP-8 S2 (dose–response ordering) →
GAP-5 S1 (fixability figure) → GAP-6 S2 (label efficiency). Those five, done well, are a
main-track paper even without the full five-dataset sweep.
