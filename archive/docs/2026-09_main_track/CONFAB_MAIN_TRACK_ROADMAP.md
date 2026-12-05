# CONFAB: industry-track → ARR main track (NAACL/ACL 2027)
Assessment date 2026-09-02. Read `CONFAB_AUDIT_2026-09-02.md` first — the number
integrity issues there are prerequisites, not part of this roadmap.

## Verdict
The current paper is a well-executed **industry-track** paper. Its two headline anomalies
have both been published between Jun 2026 and now. Main-track acceptance requires a
different contribution, not a bigger version of this one.

### Prior art that now covers your anomalies
| Your claim | Published prior art | What it does that you do |
|---|---|---|
| Anomaly 2: "always-arbitrate is net-harmful" | Wynn et al. 2025, *Talk Isn't Always Cheap* (54 cit.) | Debate decreases accuracy; correct→incorrect shifts characterised across capability gaps |
| Gate objective P(rescue) − λ·P(harm) > θ | Parmar et al. 2026, *When Helping Hurts and How to Fix It* | Derives the **debate benefit condition** analytically: debate helps iff P(rescue wrong) > P(destroy correct). 6,000 task-condition pairs, 4 model families, zero false positives across 19 published comparisons |
| Learned escalation gate from conflict features | Hao et al. 2026, *Not All Flips Are Conformity* | Predicts harmful conformity from Round-0 features, AUC 0.79; targeted intervention −13.6pp harm |
| Cost-gated escalation generally | Dekoninck et al. 2024 (cascade routing, optimality proof); UCCI 2026 (calibrated cascade, beats FrugalGPT-style learned thresholds); CascadeDebate 2026 (deliberation only at the escalation boundary) | The routing/cascade frame with formal treatment |

**Consequence:** FrugalGPT / RouteLLM are no longer your related work — they are background.
Your baselines are now Parmar's benefit condition, Hao's Round-0 predictor, and a
calibrated/conformal confidence router. If you submit against confidence-only routing as
the strongest cascade baseline, a 2027 reviewer rejects on inadequate baselines alone.

## What is still yours
1. **Signal class.** Everyone else escalates on confidence, entropy, or LLM-judge scores.
   Your φ1–φ14 are *structural contract violations* — unit/scale/period disagreement,
   operand-evidence Jaccard, formula-operation mismatch. That is a different and cheaper
   signal, and nobody has shown it predicts harm.
2. **Counterfactual supervision.** Training the escalation policy on rescue/harm labels
   harvested from an exhaustive-arbitration run is a concrete method; Parmar derives the
   condition, Hao predicts conformity, neither *learns the policy from counterfactuals*.
3. **Operand-level supported correctness.** Grounding correctness in cited operands rather
   than string match is a real evaluation contribution — once the audit is actually labelled.

## The reframe
Stop selling "cheaper arbitration." Sell:
> **Escalation is a decision under asymmetric loss, and what predicts harm is structural
> contract violation, not model confidence.**
Finance is the instrument (it has units, scales, periods, and operands — a contract you can
check), not the subject. Title direction: *"Escalation Is Not Free: Structural Conflict
Predicts When Verification Destroys Correct Answers."*

## Experiment plan, ranked by reviewer value per GPU-hour

**[E-A] Kill the capability confound. (blocking, cheap)**
C2 as written is unsalvageable: same-family = Qwen twice, cross-family = Qwen diluted with
Llama. That is a capability contrast, not a diversity contrast. The tech doc calls the
confound "part of the mechanism" — a main-track reviewer will read that as an admission.
Run the 2×2 with a **capability-matched** cross-family pair (two models within ~1pt on the
same benchmark, e.g. Qwen-32B + Mistral-Large). Expect C2 to die; publish it as a negative
result. "Persona diversity does not beat family diversity once capability is matched, but
both are dominated by harm-aversion" is a stronger, more honest paper.

**[E-B] Multi-seed. (blocking, cheap)**
Every number in `confab_runs_final` is a single run. No variance anywhere in the tree.
≥3 seeds with std on all headline cells; the A/B-order and arbitrator-swap controls need it
most. Non-negotiable for main track.

**[E-C] Cross-domain generalization. (the actual main-track gate)**
Two financial datasets, one at n=100, is an industry-track evidence base. Minimum viable set:
- ConvFinQA (same schema, already scoped as future work — cheapest add)
- TAT-QA (hybrid table+text, multi-step, larger test set → fixes your n=100 power problem)
- **HotpotQA or 2WikiMultihopQA** — gold supporting facts map directly onto your
  evidence-supported metric; proves the contract idea is not finance-specific
- one high-stakes non-finance domain: PubMedQA or a LegalBench extraction subset
The claim must survive outside finance or the paper stays industry-track.

**[E-D] Frozen-gate transfer. (the money figure)**
Fit the gate on FinQA only. Apply it **frozen** to every other dataset. Report the transfer
curve, and where it fails, the number of labelled counterfactual rows needed to recover
(10/50/100/500). Either outcome publishes: transfer = generality; no transfer = a
quantified adaptation cost, which is a deployment finding with a real number attached.

**[E-E] Harm-prediction as its own evaluation.**
Report the gate as a *predictor*, not only through downstream accuracy: AUC / AUPRC for
rescue-vs-harm, calibration (ECE), risk–coverage curves. Compare against
(a) raw confidence, (b) **isotonic/conformal-calibrated** confidence, (c) Parmar's benefit
condition operationalised, (d) Hao's Round-0 predictor, (e) an LLM-judge asked "would
arbitration help here?". Feature-group ablation: numeric-only vs finance-schema vs evidence
vs full. This is what turns the gate from an implementation detail into the contribution.

**[E-F] Break the same-tier assumption.**
Your arbitrator is the same tier as the answerers, which is exactly why harm exists. Add a
genuine weak→strong tier (small answerers, frontier arbitrator). If harm persists when
escalating to a strictly stronger model, that extends Wynn/Parmar and is a headline. If it
vanishes, you get a clean scoped claim: harm lives in same-tier arbitration.

**[E-G] System addition: conformal harm control.**
Split-conformal on the dev counterfactuals → "escalate only where P(harm) ≤ α" with a
distribution-free finite-sample guarantee. This is the direct answer to UCCI-style
calibrated routers and converts θ from a tuned constant into a guarantee.

**[E-H] System addition: abstention as a third action.**
Policy is currently {accept, escalate}. In a high-stakes domain, {accept, escalate, abstain}
gives you selective prediction and risk–coverage curves for free, and reviewers respect the
framing. Cheap: you already compute abstain_rate.

## Sequencing against ARR
NAACL 2027 commits from the **October ARR cycle (deadline ~Oct 12 AoE — verify on
aclrollingreview.org/dates)**. That is ~6 weeks from now. E-A + E-B + ConvFinQA fit in six
weeks. E-C through E-F do not.

Recommendation: **do not burn the October cycle.** A main-track submission carrying two
financial datasets, single-seed numbers, a known capability confound and an unlabelled audit
will score 2.5–3 and leave a review record you then argue against. Use Oct–Dec for
E-A/E-B/E-C/E-D, submit to the following cycle, commit to ACL 2027. If you need a submission
in October regardless, send the *current* paper to an industry track with the numbers fixed —
it is genuinely good at that bar — and keep the main-track rebuild separate.

## Order of work
1. Fix the FinQA numbers + label the 200-row audit (see audit doc). Nothing below counts until this is done.
2. `scripts/evaluate_confab_outputs.py:1036` — baseline list omits `confidence_only_routing`,
   `self_consistency_k3`, and both cross-family systems. C4's cited p-values (0.002/0.022/0.008)
   exist in no artifact in the tree. One-line fix, then re-run eval.
3. E-A, E-B.
4. E-C (ConvFinQA + TAT-QA + HotpotQA), then E-D.
5. E-E as the new §5. E-F/E-G/E-H as reach.
