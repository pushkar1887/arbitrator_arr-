# CONFAB — Award-Level Paper Architecture (the writing manual)

This is the document you write the paper from, section by section. It integrates the final results, fixes the protagonist as **`confab`/qwen**, and corrects the cross-family thesis now that both models are named: **Llama-3.3-70B-Instruct** and **Qwen3-Next-80B-A3B-Instruct** are comparable frontier-class open models — on FinQA Llama is *ahead* at the single-RAG floor (0.644 vs 0.636), Qwen only leads on FinanceBench. So "cross-family loses because one model is weak" is dead. The real finding is sharper and is now Pillar 3.

It supersedes the framing in `CONFAB_QWEN_FRAMING.md` where they differ, and assumes the rhetorical moves catalogued in `CONFAB_WRITING_PLAN.md` (the nine award-grade moves, the exemplar evidence). Read this for *execution*: how each section starts, flows, and ends, and where the intellectual arc lives.

---

## 0. The one structural idea that wins this paper

Great empirical papers are not "we built X and it works." They are **belief → anomaly → mechanism**: state what the field assumes, show data that contradicts it, explain why. The award winner did this once ("contrary to previous reports, a separate phonetic encoder does not improve performance"). You have it **twice**, and that is rare enough to be the paper's identity.

**Hypothesis 1 (what the field assumes):** more deliberation is better — multi-agent arbitration is a quality ceiling you pay tokens to reach.
**Anomaly 1 (what your data shows):** on multi-step QA, arbitration *harms*. Always-arbitrate (0.780) scores **below** selective CONFAB (0.830); its harm rate is 0.030 vs 0.010. Blanket deliberation flips correct answers often enough to erase its rescues.
**Finding 1:** arbitration's value is conditional and must be *harm-averse*. The ceiling is not a ceiling.

**Hypothesis 2 (what the field assumes):** one model's two outputs are too correlated/biased to arbitrate; you need a second architecture for genuine diversity.
**Anomaly 2 (what your data shows):** two genuinely different frontier models (Llama-3.3-70B + Qwen3-80B) run cross-family do **not** beat one model run as two engineered personas. Cross-family lands *between* the homogeneous arms (FinQA 0.664 < **0.686** < 0.706; FinanceBench 0.770 < **0.780** < 0.830). It decorrelates more (both-agree-wrong halves: 142→70, 17→7) but converts that into more *harm* (0.044/0.050 vs 0.006/0.010), not more accuracy.
**Finding 2:** productive diversity is *engineered* (persona + prompt + rules + shared schema), not architectural. Raw cross-model disagreement is noisier — it produces escalations the arbitrator resolves wrong.

**The mechanism that unifies both** (state it once, in the intro, and pay it off in §6): *the value of arbitration depends on adherence to an engineered answer contract, not on raw capability or architectural difference.* The configuration that best follows the contract — canonical schema, persona role, operand grounding — incurs the least arbitration harm and wins. This is measurable: harm rate ranks `confab`/qwen (0.006) < `confab`/llama (0.036) < cross-family (0.044) on FinQA, and that ranking *predicts* final accuracy. Note this decouples the result from base skill: on FinQA, Llama is the *better* base answerer (0.644 ≥ 0.636) yet the **worse** arbiter (harm 0.036 vs 0.006), and the better-arbiter configuration wins. That single observation is the spine of Pillar 3.

**The calm third finding (your credibility anchor):** on extractive QA, the gate reaches the always-arbitrate ceiling (0.706 vs 0.710, n=500, sub-noise) at **28.9% fewer tokens, a quarter of the escalations, 2.2× lower latency.** You don't pay for arbitration when a single pass suffices.

**Why the evaluator is the foundation, not a competing headline:** you can only *claim* "arbitration harms" if your correctness measure is trustworthy. The certified, operand-grounded supported-correctness evaluator (C4) is what licenses the anomaly claims. Frame §4 as the instrument that makes the two reversals believable — not as a separate contribution competing for the spotlight. This resolves the old "routing paper vs evaluation paper" tension: it is a paper about *when deliberation helps*, made credible by a certified evaluator.

---

## 1. The three pillars (load-bearing results, each → one table)

| Pillar | One-line claim | Table | Statistical status |
|---|---|---|---|
| **P1 — Cost (FinQA)** | Selective gating matches always-arbitrate accuracy (0.706 vs 0.710) at 28.9% fewer tokens, 0.262 vs 1.0 escalation, 2.21× lower latency, 28.5% lower cost/correct. | T1, T2 | **Solid** (n=500, sub-noise gap). Your credibility anchor. |
| **P2 — Arbitration harms (FinanceBench)** | Always-arbitrate (0.780) scores *below* CONFAB (0.830) and is Pareto-dominated on cost/correct; mechanism is harm rate 0.030 vs 0.010. | T1, T2, T3 | **Directional** (n=100; replicates on llama +0.010; auto-screen — hold for manual audit). Your novelty hook. |
| **P3 — Engineered diversity > architectural diversity** | Persona-differentiated single-model CONFAB beats cross-family of two strong models; harm rate, not base skill, predicts accuracy. | T1, T3, T4 | **Scoped & clean** now that both models are frontier-class. Your most counterintuitive claim. |
| **C4 — Supported ≠ numeric (the instrument)** | Operand-grounded supported correctness diverges from numeric by ~7–10 pt on FinanceBench; certified against blinded audit. | T1, §4 cert numbers | **Solid + certified.** The foundation that licenses P1–P3. |

---

## 2. Section-by-section manual

Each entry: **ROLE · START (first sentence) · FLOW (¶-by-¶) · END (last sentence) · ANCHORS (figs/tables) · ARC (where hypothesis/anomaly/finding/technicality sits) · TRAP.**

### Abstract (~180 words)
**ROLE:** sell the two reversals + the cost anchor in one breath; close on the transferable lesson.
**START:** *"Multi-agent arbitration is treated as a reliability ceiling that deployed systems pay two-to-three times the tokens to reach. We show, on financial document QA, that it is often neither necessary nor a ceiling."*
**FLOW:** tension (correct + auditable + cheap, one sentence) → the system in one sentence → P1 (FinQA cost, exact numbers) → P2 (FinanceBench: arbitration *harms*, Pareto-dominated) → P3 (engineered persona diversity beats two-model cross-family) → the instrument (certified operand-grounded evaluator) in one clause.
**END (transferable lesson, Move 1):** *"The lever is adherence to an engineered answer contract, not model scale or architectural diversity: the configuration that follows it best arbitrates with the least harm."*
**ANCHORS:** none.
**ARC:** both anomalies named as anomalies ("neither necessary nor a ceiling"); finding compressed into the closer.
**TRAP:** no SOTA claim, no "first multi-agent" claim. Bracket the FinanceBench number as automatic-screen pending audit.

### 1. Introduction (¾–1 p) — *the core lives here*
**ROLE:** set up both beliefs, show both anomalies in miniature, state the unifying mechanism, list contributions.
**START (award-winner scene-setter → concretize, Move 3):** *"A financial analyst who asks a deployed system for the year-over-year change in operating margin needs three things at once: the right number, the exact cells it came from, and an answer that did not cost an expensive multi-model deliberation to produce."*
**FLOW:**
- **¶1** the three deployment needs (correct / auditable / cheap), then the standard answer (multi-agent arbitration) and its cost. Sets up Hypothesis 1.
- **¶2** the worked example (Figure 1): a multi-step question where two personas agree, arbitration is invoked, and it *flips a correct answer to wrong*. This is Anomaly 1 in miniature — the reader sees deliberation hurt before you quantify it.
- **¶3** the second belief: "one model's answers are too correlated to arbitrate; use a second architecture." Then Anomaly 2 in one sentence: two strong different models cross-family do not beat one engineered model. Forward-ref the numbers.
- **¶4** the unifying mechanism: arbitration value tracks contract adherence, not capability/architecture; measurable as harm rate. One sentence.
- **¶5** the system in one sentence ("CONFAB runs two persona-differentiated answerers from one model and escalates only when a finance-aware, harm-averse gate predicts arbitration helps; every answer carries operand-level evidence scored by a certified evaluator").
- **¶6** contributions as a list (the two findings + the instrument + the cost result), and name the baselines here (Move: signal rigor early).
**END (forward-ref, award-winner move):** *"In §6 we show selective gating matches always-arbitrate accuracy on extractive QA at 29% lower cost, exceeds it on multi-step QA where blanket arbitration is net-harmful, and beats a two-model cross-family ensemble — and in §4 we give the certified evaluator that makes these correctness claims auditable."*
**ANCHORS:** Figure 1 (worked example / Anomaly 1).
**ARC:** this section *is* the hypothesis→anomaly statement for both reversals. Findings are previewed; mechanism stated once.
**TRAP:** no project autobiography (no "our earlier pilot"). Beliefs are stated as the field's, not yours.

### 2. Related Work (½ p)
**ROLE:** position against four threads; each ends on the CONFAB contrast (Move 9).
**START (name the subfield, award-winner move):** *"Multi-agent deliberation improves LLM reliability by having models critique or vote on each other's outputs (Du et al., 2023; Liang et al., 2023; Madaan et al., 2023)."*
**FLOW (bold inline thread headers):**
- **Multi-agent debate & verification** → ends: *"These works assume more deliberation helps; we show it can reduce accuracy when arbitration is unconditional."* (sets up P2)
- **LLM cascades & routing** (FrugalGPT, RouteLLM) → ends: *"Unlike cascades that trigger on a confidence scalar, CONFAB triggers on finance-aware evidence conflict — decisive exactly where that scalar is miscalibrated."*
- **Ensemble diversity** (model-diversity assumptions) → ends: *"We find engineered persona diversity on one model outperforms a two-architecture ensemble."* (sets up P3)
- **Judge reliability & faithfulness** (position bias, self-preference, verbalized confidence; FaithJudge, RAGAS) → ends: *"We control position/self-preference bias and report supported correctness as a certified screen with stated instrument error."*
- **Financial QA benchmarks** (FinQA, ConvFinQA, FinanceBench, plus Greenback Bears for finance retrieval) → ends with the evidence-support gap.
**END:** the financial-QA thread close, pointing into §3.
**ANCHORS:** none.
**ARC:** each thread plants the belief that a later anomaly overturns.
**TRAP:** ½ page. 2–4 sentences per thread, each ending in the contrast. No literature dump.

### 3. The CONFAB framework (1½ p) — *technicality core*
**ROLE:** the engineered contract (schema + personas + features + rules + gate + arbitration) that the mechanism claim rests on.
**START (framing in sentence one, award-winner move):** *"We frame financial document QA as a deployment policy: given a fixed evidence pack, decide per query whether two persona-differentiated answers suffice, or whether an arbitrator is worth its tokens."*
**FLOW (subsections):**
- **3.1 Canonical answer contract** — the schema (value, unit, scale, period, formula, operands each with a ≤15-token `source_quote`, evidence_ids); structured decoding ladder. Lead each design justification with the deployment reason (Move 4): *"To make citation checkable rather than promised, each operand carries a verbatim source quote."* This subsection is the backbone of the contract-adherence mechanism — say so.
- **3.2 Persona-differentiated answerers** — forensic vs portfolio personas; why two roles on one model create *productive substantive* disagreement within a *shared* contract (contrast with cross-family, which disagrees on format/period too). This is where P3's mechanism is set up.
- **3.3 Conflict features, hard rules, counterfactual gate** — 14 features + 8 rules; the L2-logistic gate `P(rescue) − 1.5·P(harm) > θ`; counterfactual supervision (why, not hand-set weights). The 1.5 harm penalty is the harm-aversion that P2 pays off — flag it explicitly.
- **3.4 Arbitration protocol** — deterministic S8b selection; A/B order randomization and arbitrator-swap bias controls. **State that order randomization makes arbitration non-deterministic across runs** — this is the honest pre-emption of the T3 rescue-count quirk.
**END:** *"Every answer — from either persona, the self-check, or the arbitrator — is the same canonical object, so the gate, the selector, and the evaluator all operate on identical structure."* (the shared-contract payoff sentence)
**ANCHORS:** Figure 2 (decision-layer architecture); Table 1 (systems × cost formula × calls).
**ARC:** pure technicality, but written so each component visibly serves the mechanism (adherence → low harm).
**TRAP:** the deterministic-recompute path is an *offline ablation, not a component* — say it here so no reviewer thinks you shipped a calculator.

### 4. Supported-correctness evaluation (1 p) — *the instrument that licenses the anomalies*
**ROLE:** make "arbitration harms" and "X beats Y" trustworthy by trusting the correctness measure.
**START (open as a property, not a metric detail):** *"A financial answer can be numerically correct yet unsupported: the value is right, but the cited cell does not contain it, or the operands were never grounded. To claim that one system is more correct than another, we must measure support, not just numbers."*
**FLOW:**
- **4.1** definition (value ∧ unit ∧ period ∧ evidence_supported ∧ ¬calc-inconsistent); the formula engine tiers; operand support tiers; the computed-vs-stated split.
- **4.2** human certification: the blinded protocol, agreement / FN / FP as the instrument's *measurement error*, and the screen-vs-truth rule (auto = certified screen; manual audit = final for headline numbers). Report κ.
- **4.3** the C4 finding: numeric accuracy overcounts supported correctness by ~7–10 pt on FinanceBench, ~2 pt on FinQA — naive provenance scoring under-reports support. This is the methodology result; it belongs in the body, not an appendix.
**END:** *"Because every correctness claim in §6 is a supported-correctness claim under this certified screen, the reversals we report are not artifacts of a lenient metric."* (explicitly ties the instrument to the anomalies)
**ANCHORS:** small certification table (agreement/FN/FP/κ); the numeric-vs-supported gap shows up in T1.
**ARC:** the credibility foundation. Technicality + the C4 finding.
**TRAP:** don't oversell as "near-human" — report it as measurement error and defer to manual audit for headlines.

### 5. Experimental setup (½ p)
**ROLE:** make every comparison paired and every number reproducible.
**START (assert paired discipline, RAGHalu move):** *"All systems share an identical evidence pack, canonical schema, decoding configuration, and certified evaluator; only the routing policy differs, so every comparison is paired."*
**FLOW:** datasets/regimes/splits (FinQA `retrieved_bm25`, n=500 test, leakage-verified; FinanceBench `oracle_gold`, 50 dev / 100 test) → models + decoding + snapshots (name Llama-3.3-70B-Instruct and Qwen3-Next-80B-A3B-Instruct; both frontier-class — pre-empts P3's "weak model" objection) → retrieval adjudication (one paragraph, table to appendix) → metrics + statistics (McNemar + Holm + bootstrap; **state the n=500 vs n=100 power asymmetry explicitly**).
**END:** the statistics sentence, naming the power asymmetry.
**ANCHORS:** none (retrieval table → appendix).
**ARC:** none; pure setup. But the model-tier sentence is load-bearing for P3.
**TRAP:** be explicit that P1 (non-inferiority) is powered at n=500 and P2 (accuracy win) lives at n=100; do not let a reader conflate them.

### 6. Results (1½–2 p) — *the anomalies and findings*
**ROLE:** deliver both reversals + the cost anchor, each with mechanism prose (Move 6), not just magnitudes.
**START (point at the main table, award-winner move):** *"Table 1 reports supported and numeric accuracy, evidence support, cost, escalation, and latency for every system on each dataset and model family."*
**FLOW (subsections = the pillars):**
- **6.1 The cost result (P1, FinQA).** confab/qwen 0.706 vs full-arb 0.710 at −28.9% tokens, 0.262 escalation, 2.21× faster. Mechanism: extractive answers are one-pass-derivable; arbitration is marginal; the gate escalates the 26% highest-conflict rows and captures the ceiling. Note confidence-only never fires (0.016) and stalls at single-RAG — the evidence features are what route correctly.
- **6.2 Arbitration harms (P2, FinanceBench).** confab/qwen 0.830 > full-arb 0.780; Pareto-dominated on cost/correct (7,896 vs 10,439). Mechanism prose: full arbitration escalates all rows; the ~50 the gate declined yielded net harm (harm rate 0.030 vs 0.010) — re-deliberating correct multi-step answers flips them. **Lead with accuracy + harm rate; mention rescue/harm only via rates** (cite T3's order-randomization caption). Robustness: replicates on llama (+0.010). Honesty: n=100, auto-screen, audit pending.
- **6.3 Engineered vs architectural diversity (P3).** confab/qwen beats cross-family +0.020 (FinQA), +0.050 (FinanceBench), and cross-family sits *between* the homogeneous arms. Mechanism: cross-family decorrelates more (both-agree-wrong 142→70, 17→7) but harms more (0.044/0.050 vs 0.006/0.010) and shows a period/format-mismatch blowup (T4: 0.184/0.350 vs ~0.06/0.08) — unproductive disagreement. The decoupling sentence: on FinQA Llama is the better base (0.644 ≥ 0.636) yet the worse arbiter (harm 0.036 vs 0.006), and the better-arbiter config wins — so adherence, not capability, drives the result. The qwen-judges-qwen harm rate (0.006/0.010) is the direct rebuttal to "same-model arbitration is biased."
- **6.4 The instrument in action (C4).** numeric-vs-supported gap (~7–10 pt FinanceBench, ~2 pt FinQA); evaluator ablation (numeric-only vs naive-provenance vs certified vs manual); audit agreement on test rows.
**END:** *"Across both reversals the same quantity moves with accuracy: arbitration harm rate, which the gate's harm-aversion and the personas' shared contract jointly minimize."* (re-state the unifying mechanism, now earned by data)
**ANCHORS:** Table 1 (main), Table 2 (efficiency/Pareto), Table 3 (rescue/harm), Table 4 (failure taxonomy); Figure 2 (Pareto), Figure 3 (two-anomaly panel), Figure 4 (oracle-capture vs budget).
**ARC:** findings + mechanism, each pillar a subsection. Hypotheses were stated in §1; here they're overturned with numbers.
**TRAP:** keep numbers honest; the abstract verb for P2 ("exceeds" vs "matches") is fixed *here* only after McNemar + audit. Don't pre-write a conclusion the stats can't carry.

### 7. Discussion / deployment lessons (¼ p)
**ROLE:** convert findings into a practitioner decision rule.
**START:** *"For practitioners the result is a decision rule, not a universal recommendation:"* then three lessons max — (i) gate, don't blanket-arbitrate, on multi-step QA; (ii) on extractive QA a cheap gate already captures the ceiling; (iii) engineer persona diversity on your most contract-adherent model before reaching for a second architecture.
**END:** the auditability note — operand grounding survives even where accuracy ties, which is the property a regulated deployment actually needs.
**ANCHORS:** none.
**TRAP:** no new results here.

### 8. Limitations (¼ p — desk-reject without it)
**ROLE:** specific, design-tied limitations only.
**START (lead with the most material, framed so it doesn't sink the claim, award-winner move):** *"FinQA predates both models' training cutoffs, so absolute accuracy may be inflated by memorization — but uniformly, and our claims are paired policy comparisons that a uniform shift leaves intact."*
**FLOW:** then — FinanceBench n=100 and oracle_gold scope; single-document FinQA corpora (retrieval near-ceiling at k=8, so claims are about policy not retrieval); verbalized-confidence caveat; evaluator-as-screen with stated error; one/two annotators; two families one provider; dense-vs-MoE cost-unit caveat (Qwen3-80B-A3B is MoE with ~3B active — token counts are comparable but FLOPs differ; say so).
**END:** a one-line pointer to what would settle the open questions (a second multi-step benchmark; concurrent-latency at scale).
**TRAP:** nothing generic ("more data would help"). Every item ties to a design choice.

### Conclusion (3–4 sentences)
**START:** restate the two reversals in one sentence each.
**END:** the lever sentence (contract adherence), and one forward pointer (ConvFinQA / multi-provider as future work).

---

## 3. Figure & table manifest (mapped to sections, pillars, and the arc)

*Figure order follows the award winner: problem/anomaly first, architecture second, results curves after.*

| ID | Type | Section | Carries | Must show |
|---|---|---|---|---|
| **F1** | Worked example | §1 | Anomaly 1, in miniature | A multi-step question where arbitration flips a correct answer; the gate declines to escalate. The reader *sees* deliberation hurt. Thread into §6.2. |
| **F2** | Cost–quality Pareto | §6.1 | P1 + P2 | Supported accuracy vs cost/correct, both datasets; annotate "full arbitration Pareto-dominated" on FinanceBench; mark confab/qwen at the knee. |
| **F3** | Two-anomaly panel | §6.2–6.3 | Anomaly 1 + 2 | Left: accuracy vs escalation — full-arb (100%) *below* confab on FinanceBench. Right: cross vs same-family bars — both-agree-wrong DOWN, harm UP, accuracy DOWN for cross. One figure, both reversals. |
| **F4** | Oracle-capture vs budget | §6.2 | P2 vs random | confab / confidence-only / random vs oracle ceiling — proves curve-domination that operating points alone don't. |
| **T1** | Main results | §6.1 | P1–P3, C4 | Full per-system × family: supported, numeric, evidence-support, schema-valid, tokens, latency, escalation. |
| **T2** | Efficiency | §6.1 | P1, P2 | cost-per-supported-correct; the Pareto-domination rows. |
| **T3** | Rescue / harm | §6.2 | P2, P3 mechanism | both-agree-wrong, rescue, harm, rates. **Caption: "arbitration A/B order is randomized per call; rescue/harm counts are not nested across escalation rates."** Pre-empts the 13-vs-11 question. |
| **T4** | Failure taxonomy | §6.3–6.4 | P3 mechanism | operation-mismatch dominates everywhere (0.32–0.48) → "bottleneck is operation planning, not arithmetic." Cross-family period-mismatch blowup (0.184/0.350) → unproductive disagreement. |
| **Cert table** | small, §4 | §4 | C4 | agreement / FN / FP / κ for the evaluator. |

Lean target for 6 pages: **F1, F2, F3 + T1, T2, T3** in the body; F4, T4, cert table can go body-or-appendix by space.

---

## 4. Internal-flow cheatsheet (how award papers start/end each section — distilled)

- **Sections open by naming the thing in sentence one**, never with throat-clearing. ("We frame the problem as entity retrieval." / "Query Rewriting … is a popular way to …")
- **Intro opens on the user's reality, then concretizes to a taxonomy within three sentences**, then shows a worked example *inside a paragraph* (not only in a figure).
- **Related-work threads end on "Our approach overcomes this by…" / "Unlike these, we…"** — every paragraph earns its place by positioning.
- **Results paragraphs state the number, then immediately "We hypothesize this is due to…" / "This highlights an advantage of…"** — magnitude then mechanism.
- **The deployment/cost section names concrete numbers and the honest trade-off** (before→after, the ceiling).
- **Sections end by pointing forward or paying off the section's own claim** — never trail off.
- **The negative/anomaly result is stated flatly and early-ish**, framed as "contrary to what one would expect," not buried or apologized for.

---

## 5. Paste-ready opening + closing sentences (qwen-framed, anomaly-framed)

- **Abstract open:** "Multi-agent arbitration is treated as a reliability ceiling that deployed systems pay two-to-three times the tokens to reach. We show, on financial document QA, that it is often neither necessary nor a ceiling."
- **Abstract close:** "The lever is adherence to an engineered answer contract, not model scale or architectural diversity."
- **Intro open:** "A financial analyst who asks a deployed system for the year-over-year change in operating margin needs three things at once: the right number, the exact cells it came from, and an answer that did not cost an expensive multi-model deliberation to produce."
- **Intro close:** "In §6 we show selective gating matches always-arbitrate accuracy on extractive QA at 29% lower cost, exceeds it where blanket arbitration is net-harmful, and beats a two-model cross-family ensemble — made auditable by the certified evaluator of §4."
- **Related Work open:** "Multi-agent deliberation improves LLM reliability by having models critique or vote on each other's outputs."
- **§3 open:** "We frame financial document QA as a deployment policy: given a fixed evidence pack, decide per query whether two persona-differentiated answers suffice, or whether an arbitrator is worth its tokens."
- **§3 close:** "Every answer — from either persona, the self-check, or the arbitrator — is the same canonical object, so the gate, the selector, and the evaluator all operate on identical structure."
- **§4 open:** "A financial answer can be numerically correct yet unsupported: the value is right, but the cited cell does not contain it, or the operands were never grounded."
- **§4 close:** "Because every correctness claim in §6 is a supported-correctness claim under this certified screen, the reversals we report are not artifacts of a lenient metric."
- **§5 open:** "All systems share an identical evidence pack, canonical schema, decoding configuration, and certified evaluator; only the routing policy differs, so every comparison is paired."
- **§6 open:** "Table 1 reports supported and numeric accuracy, evidence support, cost, escalation, and latency for every system on each dataset and model family."
- **§6 close:** "Across both reversals the same quantity moves with accuracy — arbitration harm rate — which the gate's harm-aversion and the personas' shared contract jointly minimize."
- **§8 open:** "FinQA predates both models' training cutoffs, so absolute accuracy may be inflated by memorization — but uniformly, and our claims are paired policy comparisons that a uniform shift leaves intact."

---

## 6. The P3 subsection — how to argue "engineering beats architecture" without overclaiming

**Claim to make:** architectural diversity is neither necessary nor sufficient for productive arbitration; engineered persona diversity on one strong model is the best configuration here, and *contract adherence (harm rate), not base capability, predicts accuracy*.

**Evidence chain (state in this order):**
1. Final accuracy: confab/qwen > cross-family on both datasets; cross-family sits *between* the homogeneous arms (not above) → architecture diversity didn't help.
2. Cross-family *did* decorrelate (both-agree-wrong 142→70, 17→7) → the diversity is real, so the loss isn't "they were secretly correlated."
3. Cross-family harmed more (0.044/0.050 vs 0.006/0.010) and mis-matched period/format more (T4) → its diversity is *unproductive* — disagreement on the contract, not on substance.
4. The decoupling fact: on FinQA Llama is the better base answerer yet the worse arbiter; the better-arbiter config wins → capability isn't the driver, adherence is.
5. Direct rebuttal of the bias assumption: qwen-judges-qwen harm rate 0.006/0.010 → same-model arbitration with role separation is not harmfully biased.

**Honest caveat to include (one sentence):** Qwen is the stronger base on FinanceBench, so part of the same-family advantage there is base skill; but the cross-family arm *contains* Qwen and still loses, so adding Llama's divergent answers did not help and the harm tax dominated. This is the defensible scope — assert it, don't hide it.

**Do NOT:** claim "same-family always beats cross-family" (you tested one cross pair), or use the rescue/harm decomposition to explain the accuracy gap (different baselines — use final accuracy + harm rate).

---

## 7. What to do now (order)

1. **Lock Figure 1** — the multi-step question where arbitration flips a correct answer and the gate declines. It carries Anomaly 1 and threads through §6. Nothing else is as load-bearing.
2. **Write §3 + §4 in full** — frozen, and §4 is the instrument that licenses everything. Then §5, §2.
3. **Run McNemar + Holm + bootstrap** on per-instance labels — decides the P2 verb ("exceeds" vs "matches") and tells you which n=100 gaps you may claim.
4. **Complete the blinded manual audit** — FinanceBench headline numbers come from it, not the screen.
5. **Draft abstract + intro** on the two-anomaly arc with bracketed numbers; finalize the P2 verb only after 3–4.
6. **Write §6** subsection-by-subsection (one per pillar), magnitude-then-mechanism, closing on the unifying harm-rate sentence.
7. **Title:** lead with the most novel direction — *When Arbitration Hurts* — and keep CONFAB only if backronymed (the word means "confabulation," the opposite of your pitch).

**The single highest-leverage sentence in the whole paper** is the §1 mechanism claim — *arbitration value tracks contract adherence, not capability or architecture* — because it is what turns three separate results into one idea. Write that sentence first; everything else is in service of it.
