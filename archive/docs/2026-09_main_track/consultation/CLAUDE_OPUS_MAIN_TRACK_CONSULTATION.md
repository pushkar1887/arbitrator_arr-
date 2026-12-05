# CONFAB — Independent ACL/NAACL Main-Track Consultation Report

**Role:** adversarial Senior Area Chair. **Mode:** read-only; no files edited except this report.
**Cutoff caveat:** web access was not granted, and the 2026 arXiv preprints cited in the
project docs post-date my knowledge cutoff. All such external items are tagged `UNVERIFIED`.
Peer-reviewed anchors I can confirm from knowledge are tagged accordingly.

Evidence tags: `VERIFIED` (checked against artifact/code/manuscript), `LIKELY` (strong
indirect support), `UNVERIFIED` (cannot confirm here).

---

## Context (why this consultation exists)

The manuscript *"Pay the Arbitrator Only When It Pays"* (CONFAB) is being repositioned from an
Industry-track paper to ARR → ACL/NAACL **main track**. A prior evidence ledger and audit already
flagged number-integrity and method problems. This report independently re-adjudicates whether a
sound, identifiable, sufficiently-novel **main-track** paper can be built from the present system
and evidence, verifies each prior claim against code and artifacts, and recommends a path.

Canonical source of truth: `New folder/confab_runs_final/eval_finqa/summary.csv` and
`eval_financebench/summary.csv` (the only n=500 FinQA and n=100 FinanceBench evals in the tree).

---

## 1. Executive verdict

**Not currently main-track viable. Do not submit the current manuscript to any main track.**

**Strongest single rejection reason (integrity):** the FinQA headline numbers are internally
inconsistent with the canonical artifacts, and the flagship contribution — "engineered persona
diversity beats architectural diversity" — is **inverted on the well-powered dataset**. Canonically
cross-family CONFAB scores **0.702** vs same-family CONFAB/qwen **0.686** on FinQA (n=500), i.e.
the architectural-diversity system *wins*; the paper reports the reverse (0.706 vs 0.686) via an
apparent row swap. `VERIFIED` (`eval_finqa/summary.csv` rows 3,6 vs PDF p.1 abstract, p.6 Table 3,
p.7 §5.3).

**Strongest scientific rejection reason (even if every number were fixed):** the paper's causal
mechanism — a *learned, counterfactual-trained, harm-averse gate driven by structural signals* —
is **not shown to beat the cheap alternatives at matched cost.** Hard rules trigger the large
majority of escalations, the learned rescue head leans on a duplicated composite feature, and no
matched-budget comparison against calibrated confidence exists. The contribution is therefore
unestablished, not merely underpowered.

Compounding: the "human-certified evaluator" (a headline contribution) has **zero completed audit
labels**, and the only significant-looking multi-step result **fails Holm correction**.

---

## 2. Manuscript audit (fatal / major / minor)

### Fatal

- **F1 — FinQA headline is inflated and self-inconsistent.** Abstract/Table 3/§5.1 report
  CONFAB/qwen supported **0.706** and full-arbitration/qwen **0.710**; canonical values are
  **0.686** and **0.690** (`eval_finqa/summary.csv` rows 3, 9). Both inflated +0.020. `VERIFIED`.
  (PDF p.1, p.6 Table 3, p.6 §5.1.)
- **F2 — Contribution (ii) is inverted on the powered split.** §5.3 claims CONFAB/qwen 0.706 >
  cross-family 0.686. Canonically cross-family = **0.702** > same-family **0.686**
  (`summary.csv` rows 6, 3). The value 0.686 is assigned to *two different systems* in the paper —
  the signature of a row swap. C2 survives only on FinanceBench (n=100), and **fails** on FinQA
  (n=500). `VERIFIED`. (PDF p.1–2 contributions, p.6–7 §5.3.)
- **F3 — "Human-certified supported-correctness evaluator" is uncertified.** Abstract, §3.2 (p.5:
  "0.975 agreement on the numeric verdict… 0.867 on qualitative support… Cohen's κ"), and
  contribution (iv) rest on a manual audit that does **not exist in completed form**:
  `audit/final_audit_200_blind.csv` is **0/200 labelled** (all human columns empty), and
  `eval_finqa/manual_auto_agreement.csv` and the FinanceBench equivalent are **empty files**.
  `VERIFIED`. The only 0.975 in the canonical JSON is `calculation_consistency_rate` — an
  *automatic* metric, not human–auto agreement (`eval_finqa/summary.json:301`). So the specific
  certification numbers have **no artifact provenance** in the canonical tree. The paper's own
  go/no-go bar required `manual_audit_min_n = 100`, `cohen_kappa ≥ 0.6`
  (`configs/confab_pilot_config.json:143–149`) — unmet.

### Major

- **M1 — The sole "superiority" result is not significant.** Abstract/§5.2 say CONFAB "exceeds
  always-arbitrate accuracy (0.83 vs 0.78)" on FinanceBench. Canonically this is McNemar
  **p=0.0625** (5 discordant pairs, all favoring CONFAB), **Holm-adjusted 0.344, holm_reject =
  False**; *every* FinanceBench comparison fails Holm, including vs single-RAG
  (`eval_financebench/paired_comparisons.csv` rows 2–9). "Exceeds" should be "dominates"
  (Pareto), not superiority. `VERIFIED`. (PDF p.1, p.6 §5.2.)
- **M2 — Table 1 (14 features) misdescribes the implemented gate.** The paper lists value-gap
  indicator, log-ratio (φ3), **scale** mismatch (φ5), continuous **operand-grounding** g(a)
  (φ8/φ9), schema-valid mismatch (φ10), and **min-confidence** (φ14). The actual vector
  (`gating.py:271–286`, `gate_v7_frozen.json`) has none of these; instead it has
  `entity_mismatch`, `polarity_mismatch`, a `numeric_diff_missing` mask, `agree_but_both_unsupported`,
  and a duplicated composite `conflict_score`. `VERIFIED`. (PDF p.4 Table 1.)
- **M3 — §3 deterministic triggers misdescribe the code.** Paper: relative gap past **τv=0.5**,
  order-of-magnitude, minimum operand grounding **τg=0.5**, scale mismatch. Code: the numeric hard
  rule fires at `numeric_relative_diff_max = 0.01` (>1% disagreement) with no scale or
  operand-grounding rule (`confab_pilot_config.json:67`, `gating.py:221–233`). The aggressive 1%
  threshold is *why* hard rules dominate escalation. `VERIFIED`. (PDF p.3 §3.)
- **M4 — The learned gate's value is confounded and unquantified at matched cost.** The rescue head
  assigns its **largest positive weight (1.66) to the composite `conflict_score`**, which is itself
  built from the hard-rule features (`gate_v7_frozen.json`; `gating.py:204–217,285`), while several
  individual contract features carry *negative* weights (entity −0.49, evidence-support −0.47).
  Hard rules trigger ~83–85% of deployed escalations (ledger §8.6, `LIKELY`). No matched-budget
  learned-vs-hard-vs-confidence comparison is reported. The paper's causal claim ("adherence to the
  contract, not capability, drives the result") is therefore unsupported by a clean attribution.
- **M5 — CONFAB is not distinguishable from random budget-matched routing on FinQA.** Delta +0.0143,
  McNemar p=0.065, **Holm-adjusted 0.393, not rejected** (`eval_finqa/paired_comparisons.csv`
  row 4). This undercuts "the gate recovers the ceiling" (§5.1) — a coin-flip at the same budget
  is statistically as good on the primary split. `VERIFIED`.
- **M6 — Harm rate is per-query, not per-escalation.** Table 4 reports CONFAB/qwen harm 0.006 vs
  full-arb 0.012 (3/500 vs 6/500). CONFAB escalates ~131 rows, full-arb 500. **Per escalation**,
  CONFAB harms 3/131 ≈ 0.023 vs full-arb 6/500 = 0.012 — i.e. CONFAB's advantage is largely that it
  escalates *less*, not that it escalates *more safely*. The "harm as the unifying lever" narrative
  (§5.4) needs a matched-budget statement. `VERIFIED` (arithmetic on `rescue_harm.csv` + `summary.csv`).

### Minor

- **m1** — Abstract token count 6968 vs canonical 7133 (`summary.csv` row 3). `VERIFIED`.
- **m2** — Token savings 28.9% / cost saving 28.5% vs canonical 27.2% / 26.8%. `VERIFIED`.
- **m3** — Released code names the raw logistic output `calibrated_escalation_probability`
  (`gating.py:256,398`) though no calibration is fitted — a reproducibility smell if code is released.

### What is genuinely sound (credit where due)

- Harm/rescue taxonomy (Table 4) matches `rescue_harm.csv` **exactly** (confab/qwen 142/35/3/.006).
  `VERIFIED`.
- Cost, escalation, and latency reconcile with artifacts. `VERIFIED`.
- The evaluator *instrument* exists and matches Eq. 3: `supported_correct = value ∧ unit ∧ period ∧
  evidence_supported ∧ ¬calculation_blocking` (`evaluators.py:478–484`). `VERIFIED`.
- The **training** counterfactual pipeline is correct: `label_row` uses the frozen
  `choose_non_arbitrated_answer` selector and re-scores both outcomes
  (`build_gate_counterfactuals.py:88–108`). The frozen gate is trained soundly even though the
  *downstream evaluation artifacts* are not. `VERIFIED`.

---

## 3. Evidence-ledger audit

`CONFAB_MAIN_TRACK_EVIDENCE_LEDGER.md` is **unusually rigorous and largely correct.** I independently
reproduced its central code/artifact claims:

- Baseline list omits confidence-only/self-consistency/cross-family — `evaluate_confab_outputs.py:1036`.
  `VERIFIED`.
- Gate ablation uses `answer_a_eval` as baseline and each row's existing `final`
  (`evaluate_confab_outputs.py:398,406`). `VERIFIED`.
- `_gate_label` = `(a != b) or (final != a)` — a disagreement/change label, not rescue/harm
  (`evaluate_confab_outputs.py:444–450`). `VERIFIED`.
- `oracle_capture_rows` pairs separately-generated full-arb rows and uses `A or B` as proxy baseline
  (`evaluate_confab_outputs.py:1256–1270`). `VERIFIED`.
- 28 RESCUE / 8 HARM / 464 NEUTRAL; conflict_score largest rescue weight; θ=0.0601; κ=1.5
  (`gate_v7_frozen.json`). `VERIFIED`.
- Confidence-only escalates 1.6%–4% vs gate 50–64% — not matched budget (`summary.csv`). `VERIFIED`.

**Where the ledger is right and the companion AUDIT is wrong.** `CONFAB_AUDIT_2026-09-02.md` §4
calls `gate_ablation.csv` "genuinely strong… clean, monotone… 23 rescues / 0 harms… the paper's best
result." That artifact is **invalid** (answer-A baseline + existing-final outcomes,
`evaluate_confab_outputs.py:388–429`); the ledger §6.5 correctly labels it a blocker. When rebuilt
correctly from exhaustive rows (ledger §8.6) the "0 harms" becomes 2 and hard-rules-only nearly
matches. **The audit's headline "strong result" should not be relied upon.** `VERIFIED` (code) /
`LIKELY` (ledger replay figures).

**Where the ledger is incomplete (I add):**

1. It notes the audit is unlabelled but does **not** flag that the certification numbers themselves
   (0.975 / 0.867 / κ) have no backing artifact (empty `manual_auto_agreement.csv`; only an
   automatic `calculation_consistency_rate=0.975` exists). This makes F3 *fatal*, not merely
   "incomplete." `VERIFIED`.
2. It flags the feature-class issues but not the **manuscript-level** Table 1 / §3 misdescription
   (scale/operand-grounding/min-confidence features and τv=0.5 that are not in the code). This is a
   reproducibility defect a reviewer will catch. `VERIFIED`.
3. It correctly defers framing but does not state the decisive risk plainly: **even the narrowed
   core (contract signals > calibrated confidence at matched budget) is currently unproven and may
   fail**, in which case there is *no* main-track paper — only a negative-results/evaluation paper.

**Ledger literature claims:** the peer-reviewed anchors it relies on (Mozannar & Sontag 2020;
MultiHiertt ACL 2022; TAT-QA ACL 2021) are real (`VERIFIED` from knowledge). Its many 2026 arXiv
preprint citations (Parmar 2606.02866, Hao 2606.00820, Bouchard 2605.06350, UCCI, CascadeDebate,
IDPR, TACIT-Switch, FinGround, VeriFin, etc.) are **`UNVERIFIED`** here (post-cutoff, no web access).
The ledger's *conclusions* do not depend on them, because the novelty analysis stands on the
peer-reviewed L2D/cascade foundations alone.

---

## 4. Prior-art map (peer-reviewed vs preprint; overlap vs remaining novelty)

Per brief instruction, citation counts are ignored as evidence of validity.

**Peer-reviewed foundations that already subsume large parts of the claim (`VERIFIED` from knowledge):**

- **Learning to defer.** Mozannar & Sontag, *Consistent Estimators for Learning to Defer to an
  Expert*, ICML 2020 — a rejector that routes to a (fallible) second decision-maker under
  cost-sensitive consistent surrogates. This is the formal home CONFAB omits; asymmetric error cost
  and "the expert can be wrong" are *native* to L2D, not new. **Fatal omission from Related Work.**
- **Deliberation / self-refinement / debate.** Du et al. 2024 (ICML); Madaan et al. 2023
  (Self-Refine, NeurIPS); Liang et al. 2024 (EMNLP); Smit et al. (MAD skepticism). Self-refinement
  and debate degrading accuracy is established terrain.
- **Cascades / routing.** FrugalGPT (Chen et al. 2023); RouteLLM (Ong et al. 2024). Cost-gated
  escalation on a scalar is the standard frame.
- **Evaluation.** RAGAS (Es et al., EACL 2024); LLM-as-judge bias (Zheng et al. 2023;
  Panickssery et al. 2024).
- **Finance benchmarks.** FinQA (EMNLP 2021), ConvFinQA (EMNLP 2022), TAT-QA (ACL 2021),
  MultiHiertt (ACL 2022).

**2026 preprints reported by project docs (`UNVERIFIED` here):** Parmar "When Helping Hurts"
(debate-benefit condition `(1−p_g)p_c p_r > p_g(1−p_c)`); Hao "Not All Flips Are Conformity"
(Round-0 harmful-change predictor, AUC≈0.79); Wynn "Talk Isn't Always Cheap"; Bouchard (negative
expected escalation benefit under budget); UCCI / conformal LLM routing; SELENE (semantic-
disagreement selective debate); FinGround / VeriFin / FinAgent-RAG (finance verification);
DeCCaF, Top-k L2D (cost/capacity-constrained deferral).

**Overlap vs remaining novelty:**

- Rescue/harm decomposition, asymmetric loss, "debate can hurt," cost-gated escalation, conformal
  routing, and finance-aware operand verification are **each individually covered** (peer-reviewed
  foundations + reported preprints).
- **Remaining defensible slot (narrow, plausibly open):** *incremental predictive value of
  structural answer-contract + evidence-consistency signals, over calibrated confidence and generic
  disagreement, for counterfactual arbitration utility, at matched budget, learned from
  counterfactual supervision.* This is an *incremental empirical* contribution, not a new framework.
  Whether it is truly unclaimed cannot be certified without verifying the 2026 preprints.

---

## 5. Three candidate paper directions

| | **A. Contract-signal predictor (recommended core)** | **B. Harm-averse selective arbitration (phenomenon+policy)** | **C. Operand-grounded supported-correctness evaluation** |
|---|---|---|---|
| One-line claim | Structured answer-contract/evidence signals add predictive value for arbitration utility beyond calibrated confidence, at matched budget, on financial numerical QA | A harm-averse policy suppresses the escalations that flip correct→wrong; scoped to same-tier arbitration | An operand-level, evidence-grounded correctness metric, human-certified, that reveals a numeric-vs-supported gap |
| Novelty | Moderate (incremental, signal-class) | Low–moderate (phenomenon is prior art; policy + scoping is the contribution) | Moderate (vs string-match / RAGAS faithfulness; finance-verification preprints may overlap) |
| Identifiability | **High** — direct observable rescue/harm from exhaustive logs | High — harm is observable | High |
| Impl cost | Low–moderate (mostly zero-call rebuild + calibrated baselines + 1 new benchmark) | Low (existing) + tier study | Moderate (must actually run the human audit) |
| Empirical burden | Predictor ladder, AUPRC, matched-budget utility, 1 confirmatory dataset, labelled audit | Same-tier vs weak→strong tier, multi-dataset, matched budget | Certification study (≥2 annotators, κ) + cross-system numeric-vs-supported gap |
| Rejection risk | Moderate: dies if calibrated confidence matches (pre-registered gate) | Moderate–high: "debate hurts" increasingly known | Moderate: needs strong human validation + differentiation from finance-verification work |

**Recommendation:** build **A** as the primary contribution, fold **B**'s harm framing in as the
decision-theoretic motivation, and use **C** as the *licensing instrument* (the evaluator must be
certified for A/B to be trustworthy). Scope explicitly to **financial numerical reasoning**; do not
promise domain-generality.

---

## 6. Recommended scientific contract

- **Primary question.** Under fixed answerers, evidence, and arbitrator, do pre-arbitration
  answer-contract and evidence-consistency features provide **incremental** predictive value for
  counterfactual arbitration **utility** beyond calibrated confidence and generic disagreement, at
  **matched arbitration budget**, on financial numerical-reasoning QA?
- **Hypotheses.** H1: contract features add held-out rescue/harm AUPRC over calibrated confidence.
  H2: the resulting policy yields higher net utility at matched escalation/token budget.
- **Observable variables.** `R_i = 1[¬SC(y_N) ∧ SC(y_A)]`, `H_i = 1[SC(y_N) ∧ ¬SC(y_A)]`,
  `U_i(κ) = R_i − κ·H_i`, using only pre-arbitration information as predictors.
- **Action space.** {accept, escalate} as core; abstain deferred to an appendix, not a headline.
- **Utility.** Net utility with **reported κ-sensitivity/Pareto surface**; κ is a stated preference,
  not a discovery.
- **Non-claims (write these down).** No "Non-Monotone L2D" as a new formal framework; no latent
  three-head `p_g/p_c/p_r` estimator; no conformal harm guarantee; no causal "contract-strength
  dose-response"; no domain-general claim; no cost-savings-as-contribution; no ACAR rebuttal; no
  "internal-signal unidentifiability" theorem; no persona-beats-architecture causal claim.

---

## 7. Recommended architecture (keep the three stages separable for attribution)

**Offline (training/evaluation), zero new calls where possible:**

1. From the **exhaustive full-arbitration dev logs**, reconstruct for every row: the frozen
   `choose_non_arbitrated_answer` selection `y_N`, the arbitrated `y_A`, and `SC(·)` for both →
   labels R/H/NEUTRAL (reuse `build_gate_counterfactuals.label_row`, which is already correct).
2. Fit the **predictor ladder** (M1–M7 below) on dev; evaluate once on held-out.
3. Compute all downstream policy analyses (rescue capture, harm, net utility, oracle capture)
   **exclusively from shared exhaustive rows** — replacing the broken `gate_ablation` / `_gate_label`
   / `oracle_capture` paths.

**Online (inference), three attributable stages:**

- **Stage 1 — Routing.** Escalate iff (hard rule) OR (learned utility > θ). Report hard-rules-only,
  learned-only, and union **separately** so the learned contribution is attributable.
- **Stage 2 — Arbitration.** Generative, evidence-aware arbitrator; A/B order randomized; arbitrator
  swappable; failed arbitration falls back to selection.
- **Stage 3 — Post-arbitration selection.** The deterministic selector over {A, B, arbitrated};
  ablate it as an **independent** harm lever ("do not accept") distinct from routing ("do not
  escalate"). Currently it only runs when *not* escalating; a {A,B,arb} selector is a new method and
  must be labelled as such (ledger §6.5).

---

## 8. Baseline matrix (all run through the *same* evaluator on the *same* rows)

- **Generation:** single RAG; self-check; self-consistency (k=3).
- **Routing at matched budget:** random budget-matched; raw confidence; **isotonic/temperature-
  scaled calibrated confidence** (report ECE); split-conformal confidence; generic
  semantic/numeric disagreement (SELENE-style); **hard-rules-only**; **learned-score-only**; union
  gate; pre-arbitration **LLM-judge** ("would arbitration help?").
- **Ceiling:** full arbitration (exhaustive).
- **External same-protocol comparators (operationalized on the same split):** Parmar-style global
  benefit rule; Hao-style Round-0 confidence/agreement features. `UNVERIFIED` provenance, but the
  operationalizations are self-contained.
- **Reporting rule:** every policy compared at matched escalation rate **and** matched marginal
  token cost — not at each method's native operating point.

---

## 9. Dataset / split plan (prevent test-driven redesign and gold-evidence leakage)

- **Burned / exploratory.** The current FinQA (n=500) and FinanceBench (n=100) **test** outputs have
  been repeatedly inspected to generate hypotheses (brief fact 12; borne out by the ledger's many
  same-row replays). They can seed hypotheses but **cannot serve as confirmatory evidence** for a
  redesigned claim. `LIKELY`.
- **FinanceBench is exhausted.** All 150 public questions are used (50 dev / 100 test); it cannot be
  re-split for fresh confirmation and is underpowered for accuracy (M1).
- **Confirmatory data.** Pre-register the hypothesis and predictor ladder, then evaluate **once** on
  a genuinely held-out split of a **new** contract-bearing finance benchmark — **TAT-QA** (larger
  test set → fixes the power problem) and/or **MultiHiertt** (multi-table, supporting-fact
  annotations). ConvFinQA is cheapest but same-schema (weak generalization signal).
- **Leakage guard.** Do **not** build a BM25/oracle 2×2 over FinanceBench: normalized rows carry
  preselected gold-derived context (some contexts equal gold evidence), so BM25 would retrieve over
  gold (ledger §8.9). A real retrieval arm needs an authentic filing corpus + candidate universe +
  no-gold path. `LIKELY`.

---

## 10. Statistical plan

- **Rare-event metrics.** Rescue-AUPRC and harm-AUPRC as primary (harm base rate 0.006–0.056 → ROC
  AUC flatters); ROC-AUC secondary only.
- **Calibration.** Brier + reliability plots for rescue and harm; report ECE for the confidence
  baselines. Stop naming any raw score "calibrated."
- **Matched-budget tests.** Rescue capture and triggered harm at equal escalation and equal marginal
  token cost; net-utility curves.
- **Paired uncertainty.** McNemar exact + paired bootstrap CIs on the difference.
- **Multiplicity.** Holm across the full family of comparisons (the current FinanceBench claims do
  not survive it).
- **Minimum events.** Do **not** make a standalone harm-prediction or conformal claim until
  ≥20–30 held-out harms exist (currently 8). `VERIFIED` (`gate_v7_frozen.json`).
- **Manual certification.** ≥2 annotators on a labelled overlap for Cohen's κ; report agreement and
  **false-positive/false-negative** rates; keep manual audit final for headline cells.

---

## 11. Staged execution plan (dependencies, not invented dates)

**Stage A — zero-call scientific repair (blocking; no API cost).**
1. Regenerate every manuscript table cell from `summary.csv` via a script; diff against the `.tex`
   in CI. Fixes F1/F2/m1/m2.
2. Complete the 200-row (or larger) blinded audit with human–human overlap. Fixes F3.
3. Add the missing paired comparisons (confidence-only, self-consistency, cross-family) —
   `evaluate_confab_outputs.py:1036`.
4. Rebuild rescue/harm, gate-ablation, calibration, and oracle-capture analyses **exclusively from
   exhaustive full-arbitration rows** using the frozen selector; remove `conflict_score` from
   learned feature groups; report hard-rules-only vs learned-only vs union separately.
5. Correct Table 1 / §3 to the *implemented* features and thresholds (or implement the described
   features and refit).

**Falsification gate G1 (decision point).** On held-out exhaustive rows at matched budget: do
contract/evidence features beat **calibrated confidence** *and* **hard-rules-only** on rescue/harm
AUPRC and net utility? If **no**, the main-track core fails — pivot to a negative-results /
evaluation paper or industry track. If **yes**, proceed.

**Stage B — minimum new API run (only if G1 passes).**
6. One confirmatory contract-bearing benchmark (TAT-QA and/or MultiHiertt), pre-registered,
   evaluated once.
7. Add calibrated-confidence and LLM-judge baselines; optional frozen-gate transfer curve.

**Deferred (do not gate the paper on these):** weak→strong tier study; conformal risk control;
learned abstention; cross-domain non-finance; capability-matched persona/architecture factorial.

---

## 12. What to cut

- The **NM-L2D framing**, the **latent three-head `p_g/p_c/p_r`** estimator (not identifiable from
  current labels; `VERIFIED` via `build_gate_counterfactuals.py` — only baseline/final correctness
  are observed), the **conformal harm guarantee** (8 harms; wrong estimand), and the **contract-
  strength dose-response** as causal — all from the design docs. Reject/defer.
- The **cost-savings-as-contribution** headline (routing/cascade cost framing is background now).
- Contribution (ii) as a **causal** claim ("engineered > architectural diversity"): retire or demote
  to a **negative result** (it is falsified on FinQA).
- "Human-certified" language until F3 is fixed.
- The duplicated `conflict_score` inside learned feature ablations.
- The BM25/oracle FinanceBench 2×2; the ACAR "rebuttal"; the "internal-signal unidentifiability"
  claim.

---

## 13. Final recommendation

**NARROW + PIVOT — do not proceed with the current paper; do not stop the project.**

The current manuscript cannot go to a main track: it has a fatal integrity defect (inflated,
row-swapped FinQA headline; inverted flagship claim), an uncertified "certified" evaluator, and its
one superiority result fails Holm. Repairing the numbers is necessary but *not sufficient*, because
the scientific core (a learned structural gate that beats hard rules and calibrated confidence at
matched cost) is presently unproven.

Path: execute **Stage A** (zero-call repairs + real audit), then test **falsification gate G1**. Only
if G1 passes is there a main-track paper — the narrowed contract-signal contribution, scoped to
financial numerical reasoning, confirmed once on a fresh benchmark.

**What would reverse this recommendation (either direction):**
- **Toward "proceed":** after correct same-row, matched-budget analysis with ≥20–30 held-out harms
  and a completed κ-certified audit, contract/evidence features **clearly** beat both
  hard-rules-only and calibrated confidence on held-out rescue/harm AUPRC and net utility, and the
  effect **replicates** on a fresh benchmark evaluated once.
- **Toward "stop / repurpose":** if at G1 calibrated confidence or hard-rules-only match the learned
  contract gate, the main-track novelty collapses; the honest output is a negative-results or
  evaluation-only paper (or the number-corrected industry-track version), not a main-track submission.

---

## ADDENDUM (correction to F3, after user-supplied certification artifacts)

**Retraction:** my original F3 claim — "the 0.975/0.867 certification has no artifact provenance" —
was **partly wrong**. I searched only `confab_runs_final`; certification artifacts exist elsewhere
in the tree. Corrected finding below, separated into (a) evaluator-development certification,
(b) final-system-output audit, (c) the 0.975 numeric figure specifically.

**(a) Evaluator-development certification — EXISTS, but LLM-adjudicated, tiny, and selectively
reported.**
- The qualitative figure **is backed**: `check_b_15_qualitative_certification_summary.json:11`
  reports `evidence_agreement_rate = 0.8667` (n=15) — this matches the manuscript's "0.867
  qualitative support-path agreement." I retract "no provenance" for 0.867. `VERIFIED`.
- **But the same summary reports `final_agreement_rate = 0.7333` and `manual_correct_rate = 0.60`,
  with `pass_final_agreement_ge_0_85 = false`** (`:6–8,34`). The paper reports the passing
  sub-metric (0.867 evidence) and omits the failing final-verdict agreement (0.733) from the *same*
  15-row set. Selective reporting. `VERIFIED`.
- **The numeric/strict held-out certification (40 rows) was annotated by ChatGPT, not a human.**
  Every one of the 40 labelled rows carries `auditor_id = chatgpt_manual_audit_round3`
  (`connfab_down/heldout_40_round3_strict_blind_labeled.csv`; 40/40, no human auditor), and the
  audit_notes read as LLM-generated adjudications. `VERIFIED`. This **contradicts the manuscript's
  explicit wording** — "blinded human judgment," "auditors see question, evidence, and output," and
  a "human-certified supported-correctness evaluator" (PDF p.1 abstract, p.5 §3.2, contribution iv).
- The certification sets are **tiny and stratified** toward hard/flagged cases (n=40 numeric +
  n=15 qualitative; strata `escalated`/`formula_warning`). On the 40-row set the dominant category
  is `EVAL_FALSE_NEGATIVE` (evaluator too strict on the **evidence/grounding** clause) — i.e.
  disagreement concentrates precisely on the operand-grounding path that is the evaluator's headline
  contribution. `VERIFIED` (category tally 18 FN / 7 formula-bug / 7 op-error / 3 numeric / 3
  year-period / 2 retrieval-miss).

**(b) Final-system-output manual audit — STILL absent.** `audit/final_audit_200_blind.csv` remains
**0/200 labelled**. The paper's "manual audit stays final for headline numbers" has no completed
audit of the actual reported test outputs, human *or* LLM. Unchanged from the main report. `VERIFIED`.

**(c) Is 0.975 numeric agreement reproducibly backed by a current scored summary?** **Partially/no.**
Unlike 0.867 (which has an explicit summary JSON), I found **no summary file reporting 0.975** in the
round-3 certification folder (`e1_round3_certification/` contains only blind CSVs, an 8-row
auto-vs-manual disagreements file, and a rescored JSONL — no agreement summary). 0.975 is *derivable*
from the 40-row ChatGPT-annotated set (≈39/40 on the value clause; the 8 total verdict disagreements
are mostly on the evidence clause, few on the numeric clause), but it is **not stored as a certified
summary** and rests on **LLM annotation of a stratified n=40**. `VERIFIED` (absence of summary) /
`LIKELY` (derivable value).

**Corrected severity/verdict for F3.** Downgrade the *reason* ("no provenance" was wrong); the
*severity stays MAJOR→FATAL* for a main-track "human-certified evaluator" contribution, now on firmer
and more specific grounds:
1. the numeric certification annotator is **ChatGPT, not a human**, so "human-certified/blinded human
   judgment" is **inaccurate as written** — and an LLM certifying an LLM-based evaluator is circular,
   carrying the self-preference/position biases the paper's own Related Work cites;
2. the reported agreement figures are the **favorable sub-metrics** (0.867 evidence) while the same
   set's final-verdict agreement (0.733) and manual-correct rate (0.60) — which fail the project's own
   0.85/0.6 go/no-go bars — are omitted;
3. the **final-output audit is still absent** (0/200), so the *headline test numbers* remain
   uncertified by any audit.

**Does this change the Stage A / G1 path?** The zero-call repair path is unchanged in structure but
F3's fix is now more specific:
- Stage A (b)/(F3): it is **not enough to "finish labelling the 200-row audit."** Replace the
  ChatGPT round-3 pass with a **genuine human certification** — ≥2 independent human annotators on a
  blinded overlap for Cohen's κ, reporting agreement plus **false-positive and false-negative rates
  separately for the numeric clause and the evidence/grounding clause** (the FN concentration on the
  grounding clause is the risk). Then either (i) restate the abstract/§3.2 as "LLM-adjudicated" and
  demote the "human-certified" contribution, or (ii) obtain real human labels and keep the claim.
- **G1 is unaffected** — it concerns the gate signal, not the evaluator. But note a *parallel* gate
  for paper Direction C (the evaluation contribution): it cannot be a main-track evaluation paper
  until human certification exists and the numeric-vs-supported gap is shown across systems with the
  evaluator's grounding clause validated by humans.
- **Overall recommendation (NARROW + PIVOT; do not submit the current manuscript) is unchanged and
  mildly reinforced:** the certification artifacts that exist *contradict* the paper's "human"
  wording, which is an integrity issue layered on top of the number defects (F1/F2).

Credit: this correction was prompted by the user surfacing
`check_b_15_qualitative_certification_summary.json`,
`connfab_down/heldout_40_round3_strict_blind_labeled.csv`, and the round-3 certification files.

---

### Appendix B — Adjudication of the ten disputed scientific decisions

1. **Direct `P(RESCUE|z)`/`P(HARM|z)` vs latent three-head `p_g/p_c/p_r`?** → **Direct.** The logs
   observe only baseline-selection correctness and arbitrated correctness
   (`build_gate_counterfactuals.py:88–108`); critic-detection and repair-success are not separately
   observed, so the three heads are **not identifiable**. The manuscript already uses direct rescue/
   harm heads; the design-doc three-head is the unidentifiable regression → reject. `VERIFIED`.
2. **"Non-Monotone L2D" a defensible new formulation?** → **Largely subsumed.** Classical L2D
   (Mozannar & Sontag 2020) already learns deferral to a fallible expert; cost-sensitive costs are
   standard. The one under-explored wrinkle — the arbitrator is a *peer conditioned on the answers
   it may overturn*, so `P(expert|x)` can fall below `P(model|x)` — is real but needs a theorem or a
   decision boundary that differs from existing L2D/cascade results before it earns a new name. Not
   yet. `LIKELY`.
3. **Asymmetric κ a contribution?** → **No — a utility preference / sensitivity parameter.** κ=1.5 is
   hardcoded (`build_gate_counterfactuals.py:64`; `gate_v7_frozen.json`), not learned. Report a
   Pareto/κ-sensitivity surface. `VERIFIED`.
4. **Conformal risk control with 8 dev harms?** → **Not feasible.** Estimand `P(harm | escalate) ≤ α`
   is conditional; quantiling predicted harm scores does not deliver it; CRC needs a monotone loss,
   exchangeability, and adequate events. 8 harms cannot support a low-α guarantee. Reject as core.
   `VERIFIED` (8 harms).
5. **Does the learned gate beat hard rules at matched cost?** → **Not established (currently ~no).**
   Hard rules dominate escalation; the rescue head leans on the composite `conflict_score`
   (weight 1.66) built from those same rules; no matched-budget comparison exists. `VERIFIED`
   (weights/code) / `LIKELY` (ledger replay: hard-rules-only ≈ union at lower escalation).
6. **Agreement-and-both-wrong recovery a real contribution?** → **No — tiny, post-hoc.** ~3 gate
   rescues of 36 escalations over 138 eligible FinQA/Qwen rows; needs replication + matched baseline.
   `VERIFIED` sparse / `LIKELY` exact counts (ledger §8.7).
7. **"Internal-signal unidentifiability" claimable now?** → **No.** Requires matched
   calibration/budget and a formal signal model; confidence-only runs at 2–4% escalation vs gate
   50–64% (`summary.csv`). Reject as an established claim. `VERIFIED` (budget mismatch).
8. **Is ACAR genuinely contradicted?** → **No — action spaces differ.** A generative, evidence-aware
   arbitrator is not an aggregator over fixed self-consistency probes; recovering a few agree-but-
   wrong cases does not rebut ACAR's scoped claim without aligned definitions. `LIKELY`.
9. **One more contract-bearing finance benchmark sufficient?** → **Yes, for a scoped finance
   main-track paper** — if the core signal test passes. Prefer **TAT-QA** (larger test set → fixes
   power) and/or **MultiHiertt** (multi-table + supporting facts); ConvFinQA is cheapest but
   same-schema. Domain-generality would need non-finance data but is *not mandatory*. `VERIFIED`
   (benchmarks real, from knowledge).
10. **BM25/oracle evidence-regime factorial on FinanceBench?** → **No.** Normalized rows carry
    preselected gold-derived context (some equal gold evidence); BM25 would retrieve over gold. Needs
    an authentic filing corpus + candidate universe + no-gold path. Reject as written. `LIKELY`
    (ledger §8.9).

### Appendix — verification index (local, this session)

- FinQA headline vs canonical: `eval_finqa/summary.csv` rows 3 (confab/qwen 0.686, tok 7132.9,
  cost 10397.8), 6 (cross_family 0.702), 9 (full_arb/qwen 0.690, cost 14204.6).
- Non-inferiority + random-match: `eval_finqa/paired_comparisons.csv` rows 4, 5 (no
  confidence-only/cross-family rows present).
- FinanceBench significance: `eval_financebench/paired_comparisons.csv` rows 2–9 (all
  holm_reject=False; qwen-vs-full-arb p=0.0625).
- Harm table: `eval_finqa/rescue_harm.csv` row 3 (142/35/3/.006).
- Invalid ablation: `eval_finqa/gate_ablation.csv` row 7; `evaluate_confab_outputs.py:388–429`.
- Disagreement label: `evaluate_confab_outputs.py:444–450`.
- Oracle-capture pairing: `evaluate_confab_outputs.py:1218–1290`.
- Baseline list: `evaluate_confab_outputs.py:1036`.
- Frozen gate: `configs/gate_v7_frozen.json` (28/8/464; θ=0.0601; κ=1.5; conflict_score rescue
  weight 1.6596; 8 hard rules; 14 features).
- Gate code: `confab/gating.py:204–217` (composite), `:221–233` (hard rules), `:256,398`
  (misnamed calibrated field), `:271–286` (feature names).
- Correct training labels: `scripts/build_gate_counterfactuals.py:64,88–108`.
- Evaluator logic: `confab/evaluators.py:478–484`.
- Decoding + thresholds + go/no-go: `configs/confab_pilot_config.json:33–54,63–70,141–160`.
- Unlabelled audit: `New folder/confab_runs_final/audit/final_audit_200_blind.csv` (0/200);
  empty `manual_auto_agreement.csv` (both datasets).
