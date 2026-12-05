# CONFAB — Rhetorical Architecture & Section-by-Section Writing Plan

**Companion to `PAPER_BLUEPRINT.md`.** The blueprint fixes *what* goes where and *which claim binds to which artifact*. This document fixes *how to write each section* so the paper competes for the EMNLP Industry award rather than just clearing the bar. Everything here is extracted from three exemplars and specialized to CONFAB:

- **Award winner** — *Personalized Dense Retrieval on Global Index* (EMNLP 2023 Industry, Best Industry Paper). The target.
- **Closest twin** — *Two-tiered Encoder-based Hallucination Detection for RAG in the Wild* (EMNLP 2024 Industry). Enterprise RAG, evaluation-methodology-forward — structurally the nearest neighbor to CONFAB's evaluator contribution.
- **Finance register** — *Greenback Bears and Fiscal Hawks* (EMNLP 2024 Industry). How a finance paper makes domain-specificity concrete, and the FinanceBench anchor.

---

## Part 1 — The nine award-grade moves (with evidence) and how CONFAB deploys each

These are the moves all three exemplars share. They are *not* generic paper advice; they are what separates an accepted industry paper from an award one. Each is paired with where it appears in the exemplars and the CONFAB-specific deployment.

| # | The move | Evidence in exemplars | CONFAB deployment |
|---|---|---|---|
| 1 | **Abstract closes on a transferable lesson / deployment constraint, not on "we win."** | Award winner closes on *fitting within online latency constraints*; RAGHalu closes on *the value of combining a small amount of in-domain data with public datasets*; Greenback closes on *the importance of hard-negative mining and dataset scale*. | Close on the conditional finding: *evidence-aware gating pays off precisely when single-pass confidence is miscalibrated on correlated multi-step errors; on calibrated extractive QA a confidence cascade already suffices.* That is stronger than "matches arbitration at lower cost." |
| 2 | **Three concrete deployment requirements/gaps stated in ONE sentence in the abstract.** | RAGHalu: prior work *"[does] not consider latency, train or evaluate on production data, nor … handle non-verifiable statements."* | You already have it: correctness, auditability, cost. Compress to one sentence; do not let it sprawl across three. |
| 3 | **The intro makes the abstract problem CONCRETE and memorable inside the first paragraph — a worked example or vivid specifics.** | Award winner: Fig 1 "play low / play love"; "play go" disambiguation. Greenback: *"Is a CDO similar to a CFO? And what is a Greenback bear?"* plus the jargon list. | Open with one financial question where two analyst personas confidently agree on the *same wrong number*, or a right number that cites the wrong table cell (the auditability liability). This becomes the worked example threaded through the whole paper. **See Part 4 — this should be Figure 1.** |
| 4 | **Every design choice is justified, deployment reason FIRST.** | RAGHalu: *"We chose … DeBERTa … First, from an industry practicality standpoint — they are much smaller and faster."* | Your §3.1 "Why each choice" already does this. Reorder each justification so the deployment/cost reason leads, the methodological reason follows. |
| 5 | **Report where baselines BEAT you, and report a pre-registered hypothesis that FAILED — plainly.** | Award winner §6.2: *"contrary to previous reports … a separate phonetic encoder does not improve performance."* RAGHalu: *"Surprisingly, [a baseline] outperforms all other models on the Bank test set."* | Your cross-family demotion (§4.9) and the FinQA "all routers tie" finding are exactly this. Frame them as deliberate, pre-registered, in-print honesty. This is a credibility multiplier — reviewers trust a paper that lets its own hypothesis fail. |
| 6 | **Results explain WHY, with an explicit hypothesis — not just magnitudes.** | Award winner: *"This result highlights a major advantage of our model whose predictions are not limited to a fixed-size catalog."* RAGHalu: *"We hypothesize this is due to the long grounding context lengths."* | Explain the FinanceBench gate win mechanistically in the results prose: confident + correlated errors → confidence cascade never fires → evidence features catch exactly those rows. Don't leave the mechanism in Limitations. |
| 7 | **The deployment/cost section names concrete numbers and shows the trade-off honestly (before→after, and the ceiling).** | Award winner names the hardware (*r4.8xlarge*), the deltas (*44→14 ms; 239→6 ms*), and the retained quality (*71% maintained; marginal recall trade-off*). | Print the closed-form cost equation, the e×r table, measured + modeled-parallel latency, p95. State the honest ceiling: ~25% savings at realistic r, not 35%. You already commit to this — keep it. |
| 8 | **Human-eval methodology reported as instrument measurement error, with κ.** | RAGHalu: *Fleiss' κ = 0.79, "substantial agreement."* | Your certified-evaluator-as-screen with stated agreement/FN/FP + audit κ is **more rigorous than the exemplars** and directly answers the Industry track's explicit call for evaluation-methodology attention. This is plausibly your award hook — treat §4 accordingly (see Part 6, Flag 4). |
| 9 | **Related work = bold inline thread headers, each thread ending in ONE positioning sentence.** | RAGHalu threads ("Hallucination Detection", "Fact Verification", "Public Data") each end in *"However, unlike … we …"*; Greenback ("Financial LLMs", "Domain-Specific Embeddings") each end in a gap statement. | Your §2 plan (four threads, one positioning sentence each) is correct. Bold the thread label; end each with the CONFAB contrast. |

---

## Part 2 — The spine and the one framing decision you must make now

**The spine** (the sentence the whole paper hangs on, locked by the dev pilot): *the value of an evidence-aware gate is conditional on whether single-pass confidence is calibrated for the task.* Every section should serve this. It is a sharper, more honest, more award-worthy claim than "our gate wins everywhere," because it tells a practitioner *when* to deploy evidence-aware gating and *when a confidence cascade already suffices*.

**The framing decision (highest-leverage choice in the paper):** Is this a *routing/cascade* paper or an *evaluation-methodology* paper?

- As a routing paper it sits squarely in the FrugalGPT / RouteLLM lineage. Reviewers have seen many cascades. The contribution reads as *incremental specialization* (finance-aware features on a known idea). Crowded lane, incremental grounds.
- As an evaluation-methodology paper, the backbone is *operand-level supported correctness with a certified screen and stated instrument error, demonstrating that naive provenance scoring under-reports support (C4).* That is more singular, and it is exactly what the Industry track explicitly asks authors to foreground (human vs automated evaluation).

**Recommendation:** frame it as *a cost-gated routing policy whose backbone is a new, certified, operand-grounded evaluation methodology for financial RAG.* Give the evaluator co-headline status in the abstract and intro, and expand §4. Reason: the routing result alone is contestable (see Flag 2); the evaluation contribution is harder to dismiss and aligns with the track's stated priorities. You want to be judged on your strongest, most singular axis.

---

## Part 3 — Section-by-section plan

For each body section: page budget (from your §8), what it must contain, an opening-sentence template written *for CONFAB* (modeled on the named exemplar move), the tables/figures that live there, and the trap to avoid. *Reason for giving you written opening sentences rather than describing them: the first sentence of each section is where reviewers form their impression, and it is the single most copy-pasteable, least-generic thing I can hand you.*

### Abstract (~150–200 words)
**Must contain, in order:** (1) the three-way deployment tension in one vivid sentence; (2) what generic multi-agent QA does and why it is insufficient here; (3) the system in one sentence; (4) the **conditional** result (spine), with bracketed numbers; (5) the certified evaluator as a co-contribution; (6) close on the transferable lesson.
**Opening template (Move 2 + 3):** *"Production financial question answering must be correct, auditable, and cheap at once: a right number with the wrong source is a liability, and paying an arbitration model on every query is indefensible at scale."*
**Closing template (Move 1):** *"We find evidence-aware gating earns an accuracy gain only where single-pass confidence is miscalibrated on correlated multi-step errors; on calibrated extractive QA, a confidence cascade already suffices and the gate's value is purely cost."*
**Trap:** do not state a SOTA or first-multi-agent claim. You explicitly disclaim both — keep the abstract consistent with §3 non-claims.

### 1. Introduction (¾ p)
**Must contain:** the worked example (Fig 1); the three deployment constraints as a numbered taxonomy; the routing question reframed (*not "does arbitration help" but "when is it worth paying for"*); the thesis sentence verbatim from the blueprint; the contribution list (policy + schema/provenance + certified evaluator + accounting); the pre-registered claim set named as pre-registered; baselines named here (Move: RAGHalu lists baselines in the intro to signal rigor early).
**Opening template (award-winner "As conversational AI agents assert a ubiquitous presence…" move — open on the user's reality, then concretize):** *"A financial analyst who asks a deployed RAG system for the year-over-year change in operating margin needs three things at once: the right number, the exact table cells it was computed from, and an answer that did not require an expensive multi-model deliberation to produce."* Then immediately: the worked example where two personas agree on a wrong value neither can ground.
**Thesis (verbatim, from blueprint):** *"Financial RAG should not pay for full arbitration on every query; escalation must be evidence-aware, finance-aware, and budget-aware."*
**Trap:** do not narrate project history (earlier pilots/evaluator iterations). Design lessons appear as rationale, never as autobiography. Your blueprint's scope rule already forbids this — enforce it sentence by sentence.

### 2. Related Work (½ p)
**Must contain (four threads, Move 9):** (a) financial QA benchmarks — FinQA, ConvFinQA, FinanceBench; (b) multi-agent debate/verification — Du et al., MAD (Liang et al.), Self-Refine, and the Smit et al. negative result that motivates the self-consistency baseline; (c) LLM cascades/routing — FrugalGPT, RouteLLM (position CONFAB as a cascade trigger specialized with evidence signals); (d) judge reliability — position bias (Zheng, Wang), self-preference (Panickssery), verbalized-confidence calibration (Tian, Xiong) — grounding the bias controls and the S8b ordering. Plus selective prediction (Kamath) for abstention.
**Per-thread closing template (Move 9):** *"Unlike these cascades, which trigger on a single confidence scalar, CONFAB triggers on finance-aware evidence conflict — and we show this distinction is what matters precisely when that scalar is miscalibrated."*
**Trap:** do not let related work become a literature dump. Each thread is ~2–4 sentences ending in the contrast. ½ page is the budget — respect it.

### 3. The CONFAB framework (1½ p)
**Sub-structure (from blueprint):** 3.1 task + canonical schema + `source_quote` + structured decoding ladder; 3.2 pipeline + systems (Table 1); 3.3 conflict features, hard rules, counterfactual gate; 3.4 arbitration protocol + S8b + bias controls.
**Opening template (award-winner "We frame the problem as entity retrieval" move — name the framing in the first sentence):** *"We frame financial document QA as a deployment policy: given a fixed evidence pack, decide per query whether two cheap structured answers suffice, or whether an expensive arbitrator is worth its tokens."*
**3.1 opening (Move 4 — lead each design justification with the deployment reason):** introduce the canonical JSON schema; for `source_quote`, lead with *"To make citation correctness checkable rather than promised, each operand carries a ≤15-token verbatim quote from its cited chunk"* — i.e., the deployment property first, the mechanism second.
**Figures/tables here:** **Figure 2** = the decision-layer architecture (your current Fig 1 diagram). **Table 1** = systems × cost formula × calls.
**Trap:** the deterministic-recompute path is an *offline ablation, not a component*. State this in §3 so a reviewer doesn't think you shipped a calculator. (It lives in §4/§5 as an ablation.)

### 4. Supported-correctness evaluation (1 p — argue for more; see Flag 4)
**Sub-structure:** 4.1 definition + formula engine (three tiers) + operand support tiers + scoring split; 4.2 human certification protocol + instrument error + the screen-vs-truth rule.
**Opening template (open it as a CONTRIBUTION, not a measurement detail — this is the move that promotes the evaluator to co-headline):** *"A financial answer can be numerically correct and still unsupported: the value is right, but the cited cell does not contain it, or the operands were never grounded. Numeric accuracy is blind to this; supported correctness is not."*
**Certification framing (Move 8):** report agreement/FN/FP as the instrument's *measurement error*, never "near-human." State the screen-vs-truth rule plainly: the automatic evaluator is a certified screen; manual audit is final for headline numbers.
**Tables/figures here:** the evaluator ablation result (numeric-only vs naive-provenance vs certified vs manual) belongs here or in §6.4 — decide based on page flow; the *decomposition triplet* appears everywhere downstream.
**Trap:** do not bury the C4 finding (naive provenance under-reports support) in an appendix. It is a headline methodology claim — it earns prose in the body.

### 5. Experimental setup (½ p)
**Must contain:** datasets/regimes/splits (FinQA `retrieved_bm25` n=500 test, leakage-verified; FinanceBench `oracle_gold` 50/100); models/decoding/snapshots; retrieval-adjudication summary (one paragraph, table to appendix); metrics + statistics.
**Opening template (RAGHalu data-section move — assert the paired-comparison discipline up front):** *"All systems share an identical evidence pack, canonical schema, decoding configuration, and evaluator; only the routing policy differs. Every comparison is therefore paired."*
**Trap (critical — see Flag 2):** state explicitly that the **non-inferiority claim (C1) is powered at n=500 (FinQA)** while the **accuracy-dominance claim (C2) lives on FinanceBench n=100**. Different datasets, different n. If you blur this, a reviewer will conflate them and discount the accuracy claim. Put the n=100 power honestly in the power table.

### 6. Results (1½ p — PLACEHOLDER until the test run lands)
**Sub-structure (from blueprint):** 6.1 cost–quality (C1/C2); 6.2 gate analysis (what 14 features buy over 2 thresholds; feature weights); 6.3 same- vs cross-family + bias tables (C3); 6.4 evaluator ablation + audit (C4).
**Opening template (award-winner "Table 2 compares our results against baselines" move — point at the main table in sentence one):** *"Table 1 reports the decomposition triplet, abstention, token cost, escalation rate, and latency for every system on each dataset × family."*
**Mechanism prose (Move 6):** in 6.1, after the numbers, explain *why*: *"On FinanceBench the two personas produce the same wrong answer in [X]% of cases while reporting high confidence, so confidence-only routing escalates almost nothing; the evidence-aware gate escalates exactly these correlated-error rows."*
**Tables/figures here:** **Table 1** main results (triplet/abstain/tokens/escalation/latency per dataset×family). **Table 2** rescue/harm/net + oracle-capture at the operating point. **Table 3** audit error taxonomy + auto–manual agreement on test. **Figure 3** Pareto: supported accuracy vs tokens (all systems). **Figure 4** oracle-capture vs escalation budget for CONFAB / confidence-only / random, with the oracle ceiling.
**Trap:** keep tables bracketed, not fabricated. Do not pre-write directional conclusions you can't yet support — your pre-committed negative framing decides the abstract verb *after* the numbers.

### 7. Deployment lessons / discussion (¼ p)
**Must contain:** three bullets max, written after results. Candidates: (i) when to deploy evidence-aware gating vs a confidence cascade (the spine, as a practitioner rule); (ii) the cost ceiling at realistic r; (iii) the auditability property (operand grounding) as the thing that survives even when accuracy ties.
**Opening template:** *"For practitioners, the result is a decision rule, not a universal recommendation: …"*

### 8. Limitations (mandatory, ~¼ p — desk-reject without it)
**Must contain (from blueprint):** contamination; oracle_gold scope on FinanceBench; single-document FinQA corpora (retrieval near-ceiling at k=8 — claims are about the policy, not retrieval); verbalized-confidence caveat; evaluator-as-screen with stated instrument error; single/dual annotator; two model families, one provider; dense-vs-MoE cost units.
**Opening template (award-winner concrete-domain-limitation move — lead with the most material limitation, framed so it doesn't sink the claim):** *"FinQA predates both models' training cutoffs, so memorization may inflate absolute accuracy — but it does so uniformly, and our claims are paired policy comparisons that a uniform shift leaves intact."*
**Trap:** do not write generic limitations ("more data would help"). Every limitation here is specific and tied to a design choice. Keep it that way.

---

## Part 4 — Table & figure manifest (mapped to sections)

*Reasoning for the figure reordering below: the award winner put the PROBLEM example first (Fig 1 = error examples), the positioning second (Fig 2 = approaches), the architecture third (Fig 3). Problem-example-first sells the stakes before the machinery. Your current blueprint makes the architecture Figure 1; I recommend demoting it to Figure 2 and promoting a worked failure example to Figure 1.*

| ID | Type | Lives in | Must show |
|---|---|---|---|
| **Figure 1** *(new — recommended)* | Worked example | §1 Intro | One financial question; the two persona answers agreeing on a wrong value; the operand evidence showing it is ungrounded. The thing that makes "auditability" and "correlated confident error" concrete. Thread it into §6. |
| **Figure 2** | Architecture | §3 | The decision layer: answerers A/B → 14 conflict features + 8 hard rules → logistic gate `P(rescue) − 1.5·P(harm) > θ` → deterministic selection vs arbitrator → canonical answer → certified screen. (Your current Fig 1.) |
| **Figure 3** | Pareto curve | §6.1 | Supported accuracy vs total tokens, all systems, per dataset. The C1/C2 picture. |
| **Figure 4** | Oracle-capture vs budget | §6.2 | CONFAB / confidence-only / random vs the oracle ceiling. The dataset-dependent separation (negligible on FinQA, real on FinanceBench) — the spine, in one figure. |
| **Table 1** | Systems spec | §3.2 | Each system × cost formula (`T_A`, `2T_A`, `3T_A`, `(2+e·r)T_A`, `(2+r)T_A`) × number of model calls. |
| **Table 2 (main)** | Results | §6.1 | systems × {numeric_accuracy, evidence_supported_rate, P(supported\|correct), abstain, tokens, escalation, latency} per dataset × family. *(Blueprint's T1.)* |
| **Table 3** | Arbitration outcomes | §6.1/6.2 | rescue / harm / net + oracle-capture at the operating budget. *(Blueprint's T2.)* |
| **Table 4** | Audit | §6.4 | error taxonomy + auto–manual agreement on test rows + κ. *(Blueprint's T3.)* |

*(Renumber to taste; the point is the mapping and the problem-first figure order.)*

---

## Part 5 — Opening-sentence bank (paste-ready, then edit)

- **Abstract:** "Production financial question answering must be correct, auditable, and cheap at once: a right number with the wrong source is a liability, and paying an arbitration model on every query is indefensible at scale."
- **Intro:** "A financial analyst who asks a deployed RAG system for the year-over-year change in operating margin needs three things at once: the right number, the exact table cells it was computed from, and an answer that did not require an expensive multi-model deliberation to produce."
- **Related Work (thread close, reuse the pattern):** "Unlike these cascades, which trigger on a single confidence scalar, CONFAB triggers on finance-aware evidence conflict."
- **§3 Framework:** "We frame financial document QA as a deployment policy: given a fixed evidence pack, decide per query whether two cheap structured answers suffice, or whether an expensive arbitrator is worth its tokens."
- **§4 Evaluator:** "A financial answer can be numerically correct and still unsupported: the value is right, but the cited cell does not contain it, or the operands were never grounded."
- **§5 Setup:** "All systems share an identical evidence pack, canonical schema, decoding configuration, and evaluator; only the routing policy differs."
- **§6 Results:** "Table 2 reports the decomposition triplet, abstention, token cost, escalation rate, and latency for every system on each dataset × family."
- **§8 Limitations:** "FinQA predates both models' training cutoffs, so memorization may inflate absolute accuracy — but it does so uniformly, and our claims are paired policy comparisons that a uniform shift leaves intact."

---

## Part 6 — Flags to resolve BEFORE you write (cheap now, expensive later)

**[FLAG 1] The name means "confabulation."** CONFAB literally denotes *fabricating plausible falsehoods* — the exact failure your grounded, audited system exists to prevent. A reviewer will register the irony, and not charitably. Fix: either (a) adopt a Greenback-style hook title — first half memorable, second half the thesis — and keep CONFAB only as a backronym that signals grounding (e.g., **CON**flict-aware, **F**inance-aware, **A**rbitration **B**udgeting), addressed in a one-line footnote that shows you're in on the joke; or (b) rename. Decide now; the name propagates into every figure, the repo, and the title.

**[FLAG 2] The accuracy claim (C2) rests on FinanceBench n=100, oracle_gold, one dataset.** Your primary benchmark (FinQA) shows all routers tie — by your own honest framing the gate there is only a cost win. So the *accuracy* dominance lives entirely on FinanceBench (n=100, no retrieval). That is a thin plank, and McNemar at p≈0.3, n=100 detects only fairly large paired deltas. Consequences: a skeptical reviewer discounts C2. Fixes: (i) lead with the *conditional* finding, not accuracy-everywhere (you already commit to this — hold the line); (ii) put the n=100 power honestly in the power table, separate from the n=500 FinQA non-inferiority power; (iii) consider whether a second multi-step benchmark could de-risk the single-dataset accuracy claim — this is scope creep against a frozen plan, so treat it as reviewer-anticipation, not a demand, but know the question is coming.

**[FLAG 3] Verify the EMNLP 2026 Industry-track page limit and appendix policy from the official CFP.** Your blueprint assumes 6 pages + references + appendix. Industry-track limits differ from the main track and change year to year. Building the entire layout against a wrong number means re-cutting later. I did not assert a number because I won't guess a current conference policy from memory — confirm it from the 2026 call. (I can look it up for you if you want.)

**[FLAG 4] If the evaluator is the award hook, the page budget doesn't reflect it.** §8 gives §4 one page and Results 1.5. Per Part 2, the certified operand-grounded evaluation methodology is your most singular, most track-aligned contribution. Consider expanding §4 and giving the evaluator co-headline status in the abstract/intro. A "yet another cascade router" framing competes on incremental grounds; an "evaluation-methodology paper with a routing application" framing competes on novel grounds. Choose the latter.

**[FLAG 5] Validate the parallel-latency model with at least one real concurrent measurement.** You plan to report measured-sequential + modeled-parallel latency. The award winner reported real measured latency on named hardware. A reviewer may push on the model. Running the two answerers concurrently even on a subset, and reporting that measured concurrent number, de-risks the claim. You already plan to label modeled vs measured — good; add one real concurrent datapoint.

---

## Part 7 — Writing order (refined from your §10) and a pre-submission checklist

**Order:**
1. Resolve Flags 1, 3, 4 (title/name, page limit, framing decision) — these reshape structure, so settle them before drafting prose.
2. Lock the worked example (Figure 1). Pick the one question that demonstrates confident correlated error + operand grounding. Everything threads from it.
3. Draft §3 + §4 now (frozen — nothing changes with results). Appendices A/D/E/G now.
4. Draft §5 setup, §2 related work now.
5. Draft abstract + intro with bracketed numbers and the conditional spine.
6. After the test run: §6 + §7, finalize the abstract verb (positive or the pre-committed negative framing), finalize Limitations last.

**Pre-submission checklist:**
- [ ] Every claim in the body maps to a named artifact (your C1–C4 table — verify each appears).
- [ ] No claim without its artifact; no artifact orphaned from a claim.
- [ ] Non-claims (no SOTA, not first MAS, retrieval not the bottleneck, evaluator-as-screen, cross-family diagnostic) stated explicitly in §3 or Limitations.
- [ ] Limitations section present (desk-reject without it) and specific, not generic.
- [ ] Double-blind: repo anonymized; no Kaggle handles, internal naming, or Drive links.
- [ ] Every arXiv ID in the citation map resolves.
- [ ] n=500 (FinQA, C1) vs n=100 (FinanceBench, C2) distinction explicit in §5 and the power table.
- [ ] κ reported for the audit; evaluator agreement/FN/FP reported as instrument error.
- [ ] Figure 1 (worked example) threads into §6 results prose.
- [ ] The conditional spine appears in: abstract close, intro, §6.1 mechanism prose, §7 discussion.
