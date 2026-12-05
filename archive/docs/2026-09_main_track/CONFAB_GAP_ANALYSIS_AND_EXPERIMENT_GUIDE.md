# CONFAB → ARR main track: gap analysis of the competing 2026 papers + executable experiment guide
Date 2026-09-02. Companion to `CONFAB_AUDIT_2026-09-02.md` (number integrity) and
`CONFAB_MAIN_TRACK_ROADMAP.md` (strategy). This file is the technical execution plan.

---

# PART 1 — What the competing papers actually left open

Read this part before you run anything. Every experiment in Part 2 is aimed at a
specific numbered gap here. If an experiment does not close a gap, do not run it.

## 1.1 Parmar et al. 2026 — *When Helping Hurts and How to Fix It* (arXiv 2606.02866)
The paper closest to your gate objective. Verified from the full text.

**What they own.** The **debate benefit condition**, Eq. 1:

    (1 − p_g) · p_c · p_r  >  p_g · (1 − p_c)

equivalently `p_c/(1−p_c) · p_r > p_g/(1−p_g)`, where
`p_g` = generator baseline accuracy, `p_c` = critic verification accuracy,
`p_r` = repair probability given the critic flags an error.
Validated on 3 benchmarks (AutoDCWorkflow 142 tasks, MMTU 200 sampled, MaTElDa 100 tables),
4 model families (Claude 4 Sonnet, Gemini 3.1 Pro, Qwen3-235B, DeepSeek R1), >6,000
task-condition pairs, and it predicts all 9 task types plus 19 published comparisons with
zero false positives. Token overhead measured: 4.3–6.3× for debate.

**GAP-1 (the biggest one in this whole literature). The condition is AGGREGATE and POST-HOC.**
`p_g`, `p_c`, `p_r` are population rates estimated *after* a completed run — for AutoDCWorkflow
they estimate `p_c ≈ 0.481` by hand-analysing transcripts ("48.1% of Critic suggestions
grounded"). The practitioner rule they ship is a coarse global heuristic ("is single-agent
accuracy already high, p_g > 0.9? then debate has little room"). **They state explicitly that
they do not learn an escalation policy.** So to know whether debate helps on your workload,
you must first run debate on the whole workload — which destroys the economic argument.
→ *A per-instance, prospective estimator of the same quantity is unclaimed territory. That is
exactly what your counterfactual-trained gate is.*

**GAP-2. No escalation rate, no latency, no cost-constrained operating point.** They report
token overhead but define no metric for *when to escalate*, no escalation fraction, no
wall-clock, and no frontier. There is no notion of "spend x% of the budget optimally."

**GAP-3. Domain and topology are narrow.** Tabular data cleaning only. Two-agent
Generator–Critic topology only ("Multi-agent topologies with three or more agents may exhibit
different dynamics"). No free-form numeric answers, no cited evidence, no units/scales/periods,
no two-answerers-plus-arbitrator topology.

**GAP-4. Scale + power.** Main experiments are 5–100 row tables; at 10K rows the debate
advantage drops 63% ("attention dilution"). They admit "with n=50 for AutoDCWorkflow, several
effects show consistent direction but lack significance after Holm–Bonferroni correction."
*(Useful to you: your n=100 FinanceBench power problem is endemic to this literature. It is
not a defence, but it is not disqualifying either — the fix is more datasets, not more excuses.)*

**GAP-5. `p_r` (fixability) is never modelled per instance.** They treat it as a constant.
Fixability plausibly depends on *what kind* of error it is — a unit error is trivially fixable,
an operation-planning error is not. Your failure taxonomy already has that decomposition and
nobody has connected the two.

## 1.2 Hao et al. 2026 — *Not All Flips Are Conformity* (arXiv 2606.00820)
The paper closest to your gate as a *predictor*.

**What they own.** A three-source decomposition of answer flips (spontaneous instability /
stance conformity / reasoning persuasion), strict conformity 29% and predominantly harmful
(57–77% correct→wrong), and a Round-0 harmful-conformity predictor at **ROC-AUC ≈ 0.79**
(logistic regression and random forest both), with risk-targeted intervention cutting harmful
conformity 13.6pp (p<0.001).

**GAP-6 — their own stated dead end, and it is your entire method.** Verbatim:
> "Without correctness labels or self-reflection controls, reducing peer adoption does not
> improve accuracy, because harmful and beneficial influence cannot be distinguished."

They cannot separate rescue from harm because they have no counterfactual signal.
**You do.** `scripts/build_gate_counterfactuals.py` harvests rescue/harm labels from an
exhaustive `full_arbitration` run, so your gate is trained on exactly the distinction they
declare unavailable. This is the single strongest sentence you can put in your intro.

**GAP-7. Their 8 Round-0 features contain zero structural or evidence signal.**
The full list: wrong-majority size, peers-same-answer, answer entropy, reasoning length,
target-is-alone, implicit confidence, relative confidence, confidence rank. Every one is a
confidence/agreement/verbosity statistic. No units, no scales, no periods, no operand grounding,
no citation overlap. **Your φ1–φ14 are a disjoint feature class.** A head-to-head at equal
budget — their 8 vs your 14, same task, same split, AUC/AUPRC — is a clean, cheap, publishable
experiment that nobody has run.

**GAP-8. Multiple-choice only.** MMLU-Pro primary, GPQA-Diamond robustness. Conformity dynamics
have never been measured where the answer carries a *checkable contract* (a value with a unit,
a scale, a period, and cited operands). They flag it themselves: "conformity dynamics on
open-ended or subjective tasks may differ."

**GAP-9. Single-round, homogeneous GPT-4o, no cost-awareness.** No budget constraint anywhere,
no multi-round dynamics, no cross-family heterogeneity in the primary pipeline.

## 1.3 Wynn et al. 2025 — *Talk Isn't Always Cheap* (54 cit.)
Owns the phenomenon: debate can lower accuracy; models shift correct→incorrect under peer
reasoning; capability heterogeneity shapes the dynamics.
**GAP-10. Diagnosis without a policy.** They characterise harm and its correlates (sycophancy,
conformity, task type). They propose no mechanism for *not paying for* the harmful debates.

## 1.4 The routing/cascade line — Dekoninck et al. 2024; UCCI 2026; CascadeDebate 2026
Dekoninck proves optimality for cascade routing and names quality estimators as the critical
factor. UCCI is calibration-first (isotonic on token-margin uncertainty, constrained cost
minimisation, beats a FrugalGPT-style learned threshold, ECE 0.12→0.03). CascadeDebate puts
deliberation only at the escalation boundary.

**GAP-11 — structural, and it is your opening.** Every one of these routes **weak → strong**.
Escalation is therefore assumed monotone-improving: the worst case is wasted money, never a
worse answer. Their objective functions have no negative-utility term. **Same-tier arbitration
— two peers plus a peer arbitrator — breaks that assumption**, and your rescue/harm table is
direct evidence (FinQA/qwen: 35 rescues, 3 harms; cross-family: 72 rescues, 22 harms).
Nobody has formalised routing under *non-monotone* escalation utility.

**GAP-12. Calibrated confidence has never been compared against structural conflict** on the
same escalation decision. UCCI's isotonic-calibrated confidence is the strongest cascade
baseline in existence and it has never met a schema-violation feature set.

## 1.5 The synthesis — the one sentence nobody can claim
> A **per-instance, prospective, cost-constrained** escalation policy, **learned from
> counterfactual rescue/harm labels**, driven by **structural contract violations rather than
> confidence**, under **non-monotone (same-tier) escalation utility**, validated **across domains**.

Each modifier kills one competitor: *per-instance/prospective* → GAP-1; *cost-constrained* →
GAP-2, GAP-9; *counterfactual labels* → GAP-6; *structural not confidence* → GAP-7, GAP-12;
*non-monotone* → GAP-11; *cross-domain* → GAP-3, GAP-8. **Cross-domain is the only one you
currently fail.** That is why E-C is not optional.

---

# PART 2 — Executable experiment guide

## 2.0 Your measured compute unit (derived from `confab_runs_final`, not guessed)

| Quantity | Value |
|---|---|
| Full main run (FinQA-500 + FB-100, 8 systems × 2 families) | **142 model-hours**, **69.0 M tokens**, 9,600 system-instance evals |
| Per system-instance eval | **≈ 53 model-seconds, ≈ 7.2 k tokens** |
| Wall-clock @ `--workers 16`, 70% endpoint utilisation | **≈ 12.7 h** |
| Wall-clock @ `--workers 32`, 70% utilisation | **≈ 6.3 h** |

Use `53 s × (instances × systems × families)` for every estimate below. `--resume` and the
response cache mean a crashed run costs you the remainder, not the run. NIM rate limits, not
GPUs, are your bottleneck — key pool is in `confab/keypool.py`, 24 keys in `nvidia_keys.txt`
(**rotate these, they are plaintext in the project root**).

**Decoding is T=0.0** for answerer, arbitrator and self-check (`configs/confab_pilot_config.json`).
Only `self_consistency` uses T=0.7. This changes what "variance" means — see E-B.

---

## E-0 — Prerequisites (blocking, ~1 day, no GPU)

**E-0.1 Fix the eval baseline list.**
`scripts/evaluate_confab_outputs.py:1036`:
```python
for baseline in ["single_rag", "self_check", "random_budget_matched", "full_arbitration"]:
```
Add `"confidence_only_routing"`, `"self_consistency_k3"`, `"cross_family_confab"`,
`"cross_family_full_arbitration"`. Note `cross_family_*` has family key
`llama+qwen|arb=llama`, so the `scores` lookup at line 1040 needs the cross-family key
resolved separately from `family`. Re-run eval on the existing `confab_runs_final` results —
no new model calls, this is a pure re-score off `rescored_results.jsonl`. **Until this is
done, claim C4 has no statistics anywhere in your repository.**

**E-0.2 Script the paper tables.**
Extend `scripts/make_paper_artifacts.py` to emit the `\begin{tabular}` body of Table 1
directly from `summary.csv`, and add a CI check that diffs the emitted block against the
`.tex`. You lost claim C2 to hand-transcription. Do not hand-transcribe again.

**E-0.3 Label the 200-row audit.** `final_audit_200_blind.csv` is 0/200 labelled. Two
annotators on a 60-row overlap for Cohen's κ, one on the remainder. ~6–10 h of human time at
the rubric in `docs/MANUAL_AUDIT_GUIDE.md`. Without this, delete "human-certified" from the
abstract.

---

## E-A — Kill the capability confound (2 days total, ~5 h compute)

**Why.** Same-family = `qwen3-next-80b-a3b` twice; cross-family = that model diluted with
`llama-3.3-70b`. That is a capability contrast, and it is also a 70B-dense vs 80B-A3B-MoE
architecture contrast. C2 as written cannot survive review.

**[FLAG] Your own baseline table already falsifies the dilution explanation on FinQA.**
`single_rag` supported accuracy: llama **0.644**, qwen **0.636** — a 0.8pt gap, i.e. the two
models are matched on FinQA. Dilution cannot explain a cross-family loss when there is nothing
to dilute. And cross-family still *wins* there (0.702 vs 0.686). The dilution story only has a
capability gap to point at on FinanceBench (0.69 vs 0.74). Say this in the paper before a
reviewer says it to you.

**How.**
1. Pick a capability-matched third model on the same NIM endpoint. Screen candidates with a
   `single_rag`-only run on FinQA-200: `mistralai/mistral-large-2-instruct`,
   `nvidia/llama-3.3-nemotron-super-49b-v1`, `deepseek-ai/deepseek-r1-distill-llama-70b`.
   Accept a pair whose `single_rag` supported accuracy differs by ≤1.5pt on **both** datasets.
   *Screen cost: 3 candidates × 200 instances × 53 s ≈ 8.8 model-h ≈ 45 min @16 workers.*
2. Add the winning pair as a new `--families` entry and run the 2×2:
   `{A-personas, B-personas}` × `{A+B cross, arb=A}` × `{A+B cross, arb=B}`.
   Systems: `confab`, `full_arbitration`, `cross_family_confab`,
   `cross_family_full_arbitration`, `single_rag`.
   *Cost: 600 instances × 5 systems × 3 arms ≈ 9,000 system-instances ≈ 132 model-h ≈ 12 h @16w.*
3. Report the arbitrator-swap delta as a first-class bias control, not an appendix line.

**Report.** A 2×2 table: {matched-capability, mismatched-capability} × {same-family,
cross-family}, with both-agree-wrong and supported accuracy in the same cell. **Expected
outcome: C2 dies.** Write it as a negative result — "engineered persona diversity does not beat
family diversity once capability is matched; both are dominated by harm-aversion." That is a
better paper than the one you have, and it is the honest one.

---

## E-B — Variance, done correctly (1 day, ~8 h compute)

**[FLAG] Do not run "3 random seeds."** Your answerer and arbitrator are at `temperature=0.0`.
Seeds buy you almost nothing except NIM batching nondeterminism. A reviewer asking for
variance on a *persona-engineering* claim wants variance over the thing you engineered.

**Run instead, in priority order:**
1. **Persona paraphrase variance (the one that matters).** Write 3 semantically equivalent
   rewrites of each persona prompt (forensic / portfolio) — same instruction content, different
   surface form. Run `confab` + `full_arbitration` under each. If your accuracy moves more
   across paraphrases than across systems, the paper's mechanism claim is dead and you need to
   know that now, not in a rebuttal.
   *Cost: 600 × 2 systems × 2 families × 3 paraphrases ≈ 7,200 system-instances ≈ 106 model-h ≈ 9.5 h @16w.*
2. **A/B order × arbitrator swap** — already implemented (`--cross_arbitrator_family`,
   ab_order randomisation). Report as std across the 4 cells, not one number.
3. **Bootstrap over instances** — already in `paired_bootstrap_delta` (n_boot=2000). Report
   everywhere.
4. **T>0 seeds** only for `self_consistency_k3` (already T=0.7) — 3 seeds there, cheap.

**Report.** Every headline cell as `mean ± std` over the paraphrase set. If the std swamps your
effects, that is the finding.

---

## E-C — Cross-domain (the main-track gate; 2 weeks engineering + ~4 days compute)

**Why.** GAP-3 and GAP-8. Two financial datasets, one at n=100, is an industry-track evidence
base. The claim "structural contract violation predicts arbitration harm" must hold where the
contract is *not* financial, or it is a finance engineering paper.

**Dataset order — cheapest schema-distance first:**

| # | Dataset | Source | Why this one | What the "contract" becomes | Adapter effort |
|---|---|---|---|---|---|
| 1 | **ConvFinQA** | `github.com/czyssrs/ConvFinQA` (Chen et al., EMNLP 2022, arXiv 2210.03849 — PDF already in `New folder/papers/`) | Same schema family as FinQA; already scoped as future work in `confab_main_config.json`. Use the public dev split as test (test is leaderboard-held). | unchanged: value/unit/scale/period/operands | ~0.5 day |
| 2 | **TAT-QA** | `github.com/NExTplusplus/TAT-QA` (Zhu et al., ACL 2021) | Hybrid table+text, multi-step, **and it fixes your n=100 power problem** — the public dev split is an order of magnitude larger than FinanceBench-100. Has arithmetic + span + counting answer types → tests operation-mismatch features properly. | unchanged | ~1 day |
| 3 | **HotpotQA (distractor) or 2WikiMultihopQA** | `hotpotqa.github.io` / `github.com/Alab-NII/2wikimultihop` | **The generality proof.** Gold *supporting-sentence* annotations map one-to-one onto your `evidence_ids` / operand-grounding metric with no new labelling. Non-numeric, non-financial. | value→span; operands→supporting facts; unit/scale/period drop out | ~2 days |
| 4 | **PubMedQA (`pqa_labeled`, 1k expert-annotated)** | HF `qiaojin/PubMedQA` | Second high-stakes domain, has contexts + long answers, yes/no/maybe + rationale. | value→verdict; operands→cited context sentences | ~2 days |

*Verify split sizes yourself before committing — I am quoting from memory on counts, and the
sizes drive your power calculation.*

**How to build each adapter (this is the real work, not the compute):**
1. Add a normaliser under `scripts/prepare_public_data.py` emitting your canonical JSONL:
   `instance_id, question, gold_answer, evidence[] (id + text), gold_evidence_ids[], answer_type`.
2. Add the dataset's **contract projection** to `confab/schemas.py`. This is the intellectually
   important step: for HotpotQA there is no unit or period, so φ4/φ5/φ6 are undefined. **Do not
   impute them to zero** — that silently tells the gate "no conflict." Add an explicit
   `feature_available` mask and refit with the mask as an interaction term. A reviewer who
   notices imputed-zero features on a transfer experiment will reject.
3. Add gold-evidence recall to `evaluate_retrieval_only.py` for the new datasets so you can
   show retrieval is not the bottleneck (as you did at k=8 on FinQA).
4. Extend `tests/test_schema_validation.py` with one case per new dataset. You have 158 green
   tests; keep that discipline.

**Cost per dataset at n=500, 8 systems × 2 families:** 8,000 system-instances ≈ **118 model-h ≈
10.5 h @16 workers**. Four datasets ≈ **470 model-h ≈ 42 h wall-clock**. Budget 4–5 days of
compute and 2 weeks of adapter engineering. Run them one at a time; validate the adapter on a
50-row mock (`--mock --limit 50`) before spending tokens.

---

## E-D — Frozen-gate transfer (the money figure; 2 days, near-zero compute)

**Why.** GAP-1. Parmar's condition needs the full debate run to estimate its terms. If your
gate transfers *frozen*, you have the prospective per-instance estimator they explicitly lack.

**How.**
1. Fit the gate on FinQA dev only (`build_gate_counterfactuals.py --fit`). Freeze.
2. Apply that frozen gate to every dataset from E-C. **No refit.** Report escalation rate,
   supported accuracy, oracle capture, rescue/harm.
3. Where it degrades, plot the **adaptation curve**: refit on k ∈ {10, 25, 50, 100, 250, 500}
   labelled counterfactual rows from the target domain, 5 bootstrap resamples per k, and show
   accuracy vs k. The x-intercept where the frozen gate is matched is your headline number —
   "N labelled counterfactuals to port CONFAB to a new domain."
4. Compute is nearly free: you already have the arbitrated outputs from E-C, so refitting a
   14-feature L2 logistic is seconds. The only new calls are none.

**Report.** One figure: transfer curve across 5 domains. Either outcome publishes — transfer
is generality, no-transfer is a quantified porting cost, which is a real deployment finding
with a number attached.

---

## E-E — Evaluate the gate as a predictor, not through downstream accuracy (3 days, ~1 h compute)

**Why.** GAP-7 and GAP-12. Right now the gate is an implementation detail justified by end
accuracy. Make it the contribution.

**Task definition.** Per instance, binary label from the counterfactual run:
`rescue` (arbitration fixes a wrong answer) vs `harm` (arbitration breaks a right one) vs
`neutral`. Predict `P(rescue)` and `P(harm)` separately; you already do this.

**Baselines to beat — all of them, or a reviewer supplies the missing one:**

| Baseline | How to build it | Cost |
|---|---|---|
| raw self-reported confidence | already logged | 0 |
| **isotonic-calibrated confidence** (UCCI-style) | `sklearn.isotonic.IsotonicRegression` on dev confidence → correctness; escalate on calibrated P(error). Report ECE before/after. | 0 |
| **split-conformal escalation** | conformal p-value on the dev counterfactuals, escalate above 1−α | 0 |
| **Parmar's benefit condition** (GAP-1 head-to-head) | estimate `p_g`, `p_c`, `p_r` on your dev split, apply the global rule, measure realised accuracy/cost | 0 |
| **Hao's Round-0 predictor** (GAP-7 head-to-head) | reimplement their 8 features — wrong-majority size, peers-same-answer, answer entropy, reasoning length, target-is-alone, implicit confidence, relative confidence, confidence rank — fit the same L2 logistic on the same split | ~0.5 day, 0 compute |
| **LLM-judge escalation** | one extra call: "given A, B and the evidence, would a third-party arbitrator improve this answer?" | 600 + 2,000 calls ≈ 6 model-h |

**Metrics.** ROC-AUC and **AUPRC** (harm is rare — 0.006–0.056 in your data, so AUC will look
flatteringly high and AUPRC is the honest number), ECE, Brier, and **risk–coverage curves** at
matched escalation budgets. **Hao's number to beat is AUC 0.79** on their task; report yours on
your task and, if you can afford it, run your φ features on MMLU-Pro to meet them on their turf.

**Feature-group ablation.** {confidence-only} / {numeric-only} / {finance-schema:
unit+scale+period+operation} / {evidence-grounding: operand-evidence overlap, citation validity}
/ {full 14}. You already have a `gate_ablation.csv` skeleton with three policies — extend it to
five groups and report AUPRC per group. **This ablation is the paper's core evidence that the
signal class is what matters, not the model.**

---

## E-F — Break the same-tier assumption (highest value per GPU-hour; 3 days, ~2 h compute)

**Why.** GAP-11. Every cascade paper routes weak→strong, where escalation cannot hurt. Yours is
peer→peer, which is *why* harm exists. Nobody has separated "arbitration is harmful" from
"same-tier arbitration is harmful," and that distinction reframes the whole cascade literature.

**How.** Three tiers on the same NIM endpoint, same evidence, same schema:

| Arm | Answerers | Arbitrator | Question it answers |
|---|---|---|---|
| T1 (current) | qwen3-next-80b × 2 personas | qwen3-next-80b | peer→peer: harm present (35 rescue / 3 harm) |
| T2 | llama-3.1-8b × 2 personas | llama-3.3-70b | genuine weak→strong |
| T3 | llama-3.1-8b × 2 personas | llama-3.1-8b | weak peer→peer control |

*Cost: 600 instances × 3 systems (`single_rag`, `confab`, `full_arbitration`) × 2 new arms ≈
3,600 system-instances; 8B latency is far below the 53 s average, so budget ≈ 25 model-h ≈ 2 h @16w.*

**Report.** Harm rate as a function of the answerer→arbitrator capability delta. If harm
persists at T2, you have extended Wynn and Parmar with a result neither has. If harm vanishes
at T2, you get a clean scoped claim — "harm lives in same-tier arbitration; the cascade
literature's monotonicity assumption holds only weak→strong" — which is *still* a contribution
because it tells the field exactly when their optimality proofs apply.

---

## E-G — Conformal harm control (system addition; 3–4 days, no compute)

**Why.** GAP-2 and GAP-12. Converts θ from a tuned constant into a guarantee, and is the direct
answer to UCCI.

**How.** Split-conformal on the dev counterfactuals. Calibration set of held-out dev rows with
harm labels; nonconformity score = predicted `P(harm)`; choose the quantile so realised harm
rate ≤ α with finite-sample validity. Ship the policy as
**"escalate only where P(harm) ≤ α"**, sweep α ∈ {0.01, 0.02, 0.05, 0.10}, and report realised
harm vs nominal α per dataset — a calibration plot, which is also your cross-domain validity
check for free. Note the exchangeability assumption explicitly and test it across the E-C
domains; where it breaks, say so. Reviewers reward that.

---

## E-H — Abstention as a third action (system addition; 2 days, ~2 h compute)

**Why.** Your policy is `{accept, escalate}`. In a regulated domain `{accept, escalate, abstain}`
is the natural action set, and it buys you selective-prediction framing and risk–coverage curves
that reviewers already know how to read. You log `abstain_rate` already.

**How.** Third head on the gate predicting `P(both wrong)` — you already have
`both_candidates_invalid_rate` (0.012–0.036) and `both_agree_wrong` counts, so the labels exist.
Route to abstain when `P(both wrong) > τ` and `P(rescue) < θ`. Sweep (θ, τ) jointly, report the
3-D frontier as a 2-D risk–coverage plot at fixed budget.
*Cost: `confab` arm only, 600 × 2 families ≈ 1,200 system-instances ≈ 18 model-h ≈ 1.6 h @16w.*

---

# PART 3 — Schedule

| Week | Work | Compute |
|---|---|---|
| 1 | E-0 (all three), E-A step 1 (capability screen) | ~9 model-h |
| 2 | E-A full 2×2, E-B paraphrase variance | ~240 model-h |
| 3–4 | E-C adapters: ConvFinQA + TAT-QA, runs | ~240 model-h |
| 5–6 | E-C adapters: HotpotQA + PubMedQA, runs; E-D transfer analysis | ~240 model-h |
| 7 | E-E predictor evaluation + all baselines; E-F tier study | ~30 model-h |
| 8 | E-G conformal, E-H abstention, writing | ~20 model-h |

**≈ 780 model-hours total ≈ 5.5× your entire existing main run.** At 16 workers and 70%
utilisation that is ~70 h of wall-clock spread over 8 weeks — comfortable. The binding
constraint is adapter engineering and your own time, not GPUs.

**Venue.** NAACL 2027 commits from the October ARR cycle (deadline ~Oct 12 AoE — verify at
aclrollingreview.org/dates). Weeks 1–2 fit; weeks 3–8 do not. Target the following cycle for
ACL 2027 and use October only if you decide to send the *current, number-corrected* paper to an
industry track in parallel.

# PART 4 — What to cut
- "Human-certified evaluator" until E-0.3 is done.
- Any framing that reads as deployment lessons — that is industry-track voice.
- FrugalGPT/RouteLLM as competitors. They are background. Your related work is Parmar 2606.02866,
  Hao 2606.00820, Wynn 2025, Dekoninck 2024, UCCI 2026, CascadeDebate 2026.
- The sentence in `PAPER_TECH_DOC.md` line 26 calling the capability confound "part of the
  mechanism, not a flaw." Delete it. Run E-A instead.
