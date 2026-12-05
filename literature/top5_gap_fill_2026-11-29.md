# Top 5 papers for CONFAB, with the gaps each one fills

Compiled 2026-11-29. Gap IDs (GAP-1 to GAP-12) and experiment IDs (E-A to E-H) refer to `archive/docs/2026-09_main_track/CONFAB_GAP_ANALYSIS_AND_EXPERIMENT_GUIDE.md` and `CONFAB_GAP_SOLUTIONS_AND_FINAL_DESIGN.md`. Limitations are paraphrased from the full texts (see `limitations_sections_2026-11-28.md`). Nothing here has been run; the "fill" steps are proposals.

## Selection

Picked for how directly each one (a) is prior art the paper must address, or (b) closes a gap the main-track plan lists as open. Ranked by the plan's own priority order.

| Rank | Paper | arXiv | Main use for CONFAB |
|---|---|---|---|
| 1 | Signed Rescue Routing | 2609.07786 | Closest prior art; must-beat baseline (GAP-1, E-E) |
| 2 | Partially Correlated Verifier Cascades | 2607.13918 | Theory for non-monotone escalation (GAP-11, C1) |
| 3 | TRIAGE | 2611.01174 | Evidence-aware escalation in RAG (GAP-7, GAP-2) |
| 4 | Statistical Scouting | 2605.09618 | Blind spot of agreement signals (GAP-7, GAP-12) |
| 5 | Evaluating Escalation Signals | 2610.07354 | Evaluation protocol for the gate (E-E, GAP-12) |

Also worth adding, but not top 5: ARMOR-MAD (2606.13197), False Floors (2610.01535), CompCRC (2611.11114), FinBalance (2606.15949). See the last section.

---

## 1. Signed Rescue Routing (2609.07786)

**Why it matters.** It predicts a signed gain per query (rescue minus harm) and escalates only when the expected gain is positive. That is the same objective as CONFAB's gate, P(rescue) − λ·P(harm) > θ. Its introduction also names the harm case: the larger model replaces a correct answer with a wrong one.

**Limitations (from the paper).** Two models from one family. Multiple-choice tasks only (MMLU, HellaSwag, ARC-Challenge; 5,165 examples). Uniform escalation cost. Free-form generation would need task-specific correctness signals. Routing performance can shift with the request distribution.

**What is still open for CONFAB.**
- Its features are confidence statistics only: probabilities, margin, entropy, option identity (13 dimensions). It has no structural or evidence signal (GAP-7).
- It routes small to large. It does not study same-tier arbitration (E-F, GAP-11).
- No finance, no operand grounding.

**Fill.**
1. Train its two-head predictor on CONFAB's counterfactual labels, using the same splits, and report AUROC and AUPRC against the 14 structural features. This is the cleanest test of "structure beats confidence" on the same target. Check first whether its code is released.
2. Use the answer contract to meet its free-form limitation. Operand-level quotes give a checkable correctness signal for generated answers, which is what the paper says free-form generation lacks.
3. In the introduction, state the two differences: confidence-only features, and small-to-large routing.

---

## 2. Partially Correlated Verifier Cascades (2607.13918)

**Why it matters.** It gives the theory the paper lacks. For cascades under correlated errors it proves that the gain from gates can always help, plateau, or actively harm, depending on tail exponents. It also gives a blind-spot ceiling: a shared failure mode caps how much evidence any number of gates can extract. That is the formal version of "escalation is not free" and an explanation for why same-model personas plateau.

**Limitations (from the paper).** Deliberately minimal theory. Mean-field: one scalar correlation latent. All-accept semantics: the model assumes gates that veto, where false rejections cost throughput but not precision. CONFAB's arbitrator replaces answers, so this does not match directly. Closed-form Beta latent. Validation is synthetic only. Heterogeneous verifier families would need a vector latent.

**What is still open for CONFAB.** The theory covers accept-chains, not replace-or-keep selection. Nothing is tested on real answers.

**Fill.**
1. Write a replacement version of the trichotomy in the theory section: harm means the arbitrator overwrites a correct answer.
2. Estimate the same quantities from the 1,800 exhaustive full-arbitration rows in `runs/2026-11-29_e0_target_fragility` (rescue and harm counts per arm). That is an empirical check of the trichotomy, at no API cost.
3. Use the vector-latent extension to define the cross-family experiment (E-A).

---

## 3. TRIAGE (2611.01174)

**Why it matters.** It argues that a router which reads only the question cannot see whether the evidence supports the answer. Its Proposition 1 says that when only the evidence changes, any function of the question alone has AUROC exactly 0.5. That is the strongest formal argument for evidence-level features (GAP-7). It also makes escalation cost depend on load (GAP-2).

**Limitations (from the paper).** The tier gap between models is small, so end-to-end savings are not shown. The main detection result is a repair made after a pre-registered prediction failed. One corpus and one judge version. The RGB answers were closed-book. Price confidence intervals come from two seeds. RouterBench costs are API dollars, not GPU time. The campaign is incomplete: the load and robustness stages were not re-run.

**What is still open for CONFAB.**
- Overlap: TRIAGE also does evidence-aware escalation in RAG. Reviewers will ask for the difference.
- CONFAB's evidence signal is deterministic (verbatim operand quotes). TRIAGE's is a semantic LLM judge. Nobody has compared the two.
- The CONFAB tier gap is also small: Llama 0.644 against Qwen 0.636 on FinQA. TRIAGE's warning applies directly.

**Fill.**
1. Add a semantic-judge baseline: ask an LLM whether the answer is supported by the evidence. This is option (e) in E-E ("would arbitration help here?"). Report it next to the operand-grounding features.
2. Report the tier gap for each arm. Expect a small end-to-end gain unless the arbitrator is stronger. That is the argument for E-F.
3. Keep the gate frozen. Label any feature change made after the dev pilot as exploratory, as TRIAGE does for its repair.

---

## 4. Statistical Scouting (2605.09618)

**Why it matters.** It shows that vote entropy predicts where debate is safe, not where debate is needed. About 66% of the examples where debate helps are cases where every vote is the same and wrong. Agreement-based signals cannot see those cases. CONFAB's both-agree-wrong (BAW) column is the same blind spot.

**Limitations (from the paper).** 8B-class models only. Two QA tasks. N=300 limits power. The "100% flip rate" for the self-critique probe is confounded by format: the response field contains literal "CHANGE" and "KEEP" tokens. Cost is compared under a matched token ceiling.

**What is still open for CONFAB.** The structural features may not see BAW errors unless grounding fails. The JSON contract may create a format artifact of the same kind as the probe.

**Fill.**
1. On the BAW items, report how many get a structural or grounding flag, and how many of those are rescues or harms. This answers the blind-spot critique with data already in the runs.
2. Run a format-only control: the arbitrator re-emits the contract without being asked to re-decide. If the flip rate is the same, the arbitrator is reacting to format. The existing order-randomization and swap controls are a start.
3. Report cost at a matched maximum-token ceiling, as this paper does, not only at realized tokens.

---

## 5. Evaluating Escalation Signals (2610.07354)

**Why it matters.** It gives the evaluation protocol for E-E, which the gap plan says is what turns the gate into a contribution. It defines three escalation targets, a cost model that includes sampling overhead, and a calibrated difficulty baseline. The raw baseline assumes that difficulty is monotone; the calibrated baseline estimates the shape. That is GAP-12. Its "five ways to fool yourself" works as a reviewer checklist.

**Limitations (from the paper).** One dataset (GSM8K-derived) and one model pair. Sampling temperature and the NLI threshold are fixed and not ablated. The knowledge-base AUROC figures have no bootstrap intervals, because per-item scores were not saved. The failure modes listed are only the ones the authors detected.

**What is still open for CONFAB.** The same single-pair problem (E-C, E-F). Single-run numbers with no variance (E-B).

**Fill.**
1. Add the calibrated difficulty baseline as the confidence competitor in E-E. Use isotonic regression fitted on dev. Report AUC and AUPRC for rescue against harm, and ECE.
2. Save per-item scores from the start, so bootstrap intervals exist. This fixes their gap and CONFAB's E-B gap at once.
3. Report all three targets (escalation-worthy, rescue, harm) so the gate is judged as a predictor, not only through accuracy.

---

## Also worth adding (not top 5)

- **ARMOR-MAD (2606.13197).** Heterogeneous debate helps, and agreement-based routing controls cost. This is a direct counterpoint to C2 ("persona diversity beats cross-family"). Fill E-A with a capability-matched heterogeneous pool, and report both results.
- **False Floors (2610.01535).** Routing evaluations break under distribution shift, and a comparator chosen on test labels can make a method look better than it is. Use its protocol for the frozen-gate transfer experiment (E-D). Choose all baselines on dev.
- **CompCRC (2611.11114).** Finite-sample risk control for cascades. It is the natural base for the conformal harm cap (E-G). Caveat: it assumes exchangeability, and same-model personas are correlated. Use the correlation model from paper 2 to handle this.
- **FinBalance (2606.15949).** A multi-document accounting benchmark with 710 core records. It is multi-step and rich in structure (journal entries, balance sheets, grounding). It addresses the n=100 FinanceBench limitation and supports the contract-strength ordering in GAP-8 (E-C).
- **Already in your literature folder:** Parmar (2606.02866), UCCI (2605.18796), CascadeDebate (2604.12262), Wynn (2509.05396). These are the core baselines in the gap plan.
- **Not in the folder:** Hao et al. (2606.00820) is cited in the gap plan for its AUC 0.79 comparison, but it is not in the literature folder or the 26-paper list. Download it before using that number.

## Flags

1. **Novelty.** Signed Rescue Routing (01) is the closest neighbour to the gate, and its ID is from September 2026, so it may postdate the 2 September gap analysis. TRIAGE (14), Evaluating Escalation Signals (03), CompCRC (07) and False Floors (16) also have IDs from October and November 2026. Check each against your gap analysis before claiming novelty. The defensible claim is the combination of structural features, same-tier arbitration and finance grounding (GAP-7 and GAP-11), not per-instance rescue-minus-harm prediction on its own.
2. **Timing.** The roadmap aimed at the October ARR cycle, which has already passed. Check the January 2027 deadline on the dates page you pasted before planning around it.
