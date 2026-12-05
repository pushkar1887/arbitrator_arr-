# CONFAB — Canonical Framing (qwen protagonist, final test results)

**Supersedes the dev-pilot framing in `PAPER_BLUEPRINT.md` §1.** This is the locked narrative built on the final FinQA (n=500) and FinanceBench (n=100) test tables. Protagonist system: **`confab` / qwen**. Both model families and the cross-family arm remain fully reported — qwen is the headline; llama is the robustness replication; cross-family is the diversity comparison. Featuring the stronger configuration is standard; hiding the weaker is not. Keep every row in the tables.

---

## 1. The spine (one paragraph, everything hangs here)

> Multi-agent arbitration is treated as a reliability ceiling you pay 2–3× tokens to reach. We show two things at once. On extractive financial QA, you do not need to pay it — a single model run as two personas, gated by a finance-aware cost trigger, reaches always-arbitrate accuracy at a quarter of the escalations. On multi-step financial QA, always-arbitrate is not a ceiling at all: forcing arbitration on every query flips correct answers often enough that its final accuracy *drops below* a selective, harm-averse gate. And the diversity that powers the gate comes from persona conditioning of one strong model, not from a second architecture — cross-family pairing decorrelates more but pays a capability and arbitration-harm tax that erases the gain.

Three claims fall out, each on a different axis (cost / accuracy / diversity), each its own pillar below.

---

## 2. Abstract (written; bracketed only where manual audit is pending)

> Deployed financial question answering must be correct, auditable, and cheap at once. Multi-agent arbitration improves reliability but spends 2–3× tokens on every query — and we show it can also *reduce* accuracy: on multi-step questions, forcing arbitration on every row flips correct answers often enough to erase its rescues. We present **CONFAB**, a deployment policy that runs two persona-differentiated answerers from a single model and escalates to an arbitrator only when a finance-aware, harm-averse gate predicts arbitration will help; every answer is returned with operand-level evidence and scored by a human-certified evaluator. On extractive QA (FinQA, n=500), CONFAB matches always-arbitrate supported accuracy (0.706 vs 0.710) at 29% fewer tokens, a quarter of the escalations, and 2.2× lower latency. On multi-step QA (FinanceBench, n=100), CONFAB exceeds always-arbitrate accuracy [0.83 vs 0.78, automatic screen; manual-audit-backed numbers in §6] while costing less per correct answer — always-arbitrate is Pareto-dominated — because the gate's harm-aversion avoids the harmful escalations blanket arbitration incurs (harm rate 0.010 vs 0.030). Against the common assumption that one model's answers are too correlated to arbitrate, we find persona conditioning of a single strong model outperforms literal cross-architecture pairing: the cross-family pair decorrelates more but pays a capability and arbitration-harm tax its diversity does not recover. CONFAB needs no second model and no labeled routing data, and reports supported correctness as a certified screen with stated measurement error against blinded human audit.

*Trim target ~180 words for submission. The order is deliberate: tension → the novel "arbitration harms" hook → system → FinQA cost (solid) → FinanceBench accuracy + Pareto → cross-family flip → auditability/no-second-model closer.*

---

## 3. The three claims, bound to tables and exact numbers

| Claim | Statement | Proven by | Statistical status |
|---|---|---|---|
| **C1 — Cost (FinQA)** | CONFAB matches always-arbitrate supported accuracy on FinQA (0.706 vs 0.710, n=500) at **28.9% fewer tokens**, escalation 0.262 vs 1.000, **2.21× lower latency**, **28.5% lower cost per supported-correct** (9,870 vs 13,804). | T1, T2 | **Solid.** 0.4-pt gap on n=500 is sub-noise; "indistinguishable" is honest pending McNemar. |
| **C2 — Accuracy via harm-avoidance (FinanceBench)** | CONFAB **exceeds** always-arbitrate supported accuracy on FinanceBench (0.830 vs 0.780, automatic screen) and **Pareto-dominates** it (higher accuracy, 24.4% lower cost/correct: 7,896 vs 10,439). Mechanism: blanket arbitration is net-harmful — **harm rate 0.030 vs 0.010**. | T1, T2, T4 | **Directional.** n=100; 5-pt gap ≈ 5 instances, likely not significant under McNemar. Replicates on llama (+0.010). Auto-screen overcounts ~10 pt — hold for manual audit. |
| **C3 — Persona diversity > architecture diversity** | Same-model persona-differentiated CONFAB beats cross-family (llama+qwen): **+0.020 FinQA, +0.050 FinanceBench**. Cross-family decorrelates more (both-agree-wrong 142→70 FinQA, 17→7 FB) but **harms more** (0.044 vs 0.006 FinQA; 0.050 vs 0.010 FB); net favors same-family. The qwen-judging-qwen **harm rate 0.006/0.010** is direct evidence same-family arbitration with role separation is not harmfully biased. | T1, T4 | **Scoped.** Claim is "persona conditioning avoids the weak-second-model tax," NOT "cross-family inherently inferior" (cross pair contains weaker llama). |
| **C4 — Supported ≠ numeric (methodology)** | Operand-grounded supported correctness diverges from numeric accuracy by **~7–10 pt on FinanceBench, ~2 pt on FinQA**; naive numeric scoring overcounts support, dataset-dependently. | T1 (numeric vs supported columns), evaluator ablation, certification numbers | **Solid + certified.** Instrument error reported as agreement/FN/FP. |

---

## 4. Pillar-by-pillar: the number, the mechanism, the risk

### Pillar 1 — FinQA: you don't pay for arbitration on extractive QA
**The number:** confab/qwen 0.706 vs full-arb/qwen 0.710; tokens 6,968 vs 9,801 (−28.9%); latency 25.4s vs 56.1s (2.21×); escalation 0.262 vs 1.000; cost/correct 9,870 vs 13,804 (−28.5%).
**The mechanism:** extractive answers are derivable in one pass; arbitration is monotonically but marginally helpful, so a gate that escalates the 26% highest-conflict rows captures the ceiling. confidence-only routing (escalation 0.016) never fires and stalls at single_rag (0.662); the gate's evidence features are what make escalation land on the right rows.
**The risk + line:** this is the safe claim — lean on it for credibility. State it as "matches at <30% lower cost," not "beats." On llama, confab is 0.664 vs full-arb 0.676 (−0.012), so parity-at-lower-cost is qwen-strong; report llama honestly as "slightly below the ceiling at lower cost."

### Pillar 2 — FinanceBench: always-arbitrate is not a ceiling, it's a net loss
**The number:** confab/qwen 0.830 vs full-arb/qwen 0.780 (+0.050); cost/correct 7,896 vs 10,439 (−24.4%) → **Pareto domination**. Harm rate 0.010 (confab) vs 0.030 (full-arb).
**The mechanism (defensible version):** full arbitration escalates all 100 rows; the ~50 the gate declined produced net harm — re-deliberating already-correct multi-step answers flips them. Final accuracy (0.830 > 0.780) and harm rate (0.010 < 0.030) are the load-bearing, directly-measured facts.
**The risk + line:**
- **Do NOT headline rescue count.** T4 shows confab rescue 13 > full-arb rescue 11, which is mechanically impossible to assert literally (a 50%-escalation system cannot out-rescue a 100% one). Cause: per-call A/B order randomization makes arbitration order-dependent across runs. Lead with accuracy + harm rate; mention rescue/harm only as "selective gating incurs fewer harms (0.010 vs 0.030)."
- **n=100 underpowered.** Get per-instance labels, run paired McNemar + Holm + bootstrap CIs. Until then, "exceeds" is directional. Robustness anchor: replicates on llama (+0.010).
- **Auto-screen inflation ~10 pt.** Report 0.830 as the screen; headline number is manual-audit-backed.

### Pillar 3 — diversity is a prompting property, not an architecture property
**The number:** confab/qwen vs cross-family: +0.020 (FinQA), +0.050 (FinanceBench). Decorrelation confirmed (both-agree-wrong 142→70, 17→7) but cross-family harm 0.044/0.050 vs same-family 0.006/0.010.
**The mechanism:** cross-family (llama+qwen) genuinely disagrees more, generating more escalation and more rescue opportunities — but it pairs in a weaker answerer (llama) and its arbitration harms more, and on net the persona-differentiated strong-model pair wins on final accuracy.
**The risk + line:**
- **Confound:** the cross pair contains the weaker model, so the comparison is "strong-same vs mixed-strength-cross," not a clean architecture-vs-persona isolation. Narrow the claim accordingly: *you do not need a second architecture for useful diversity; persona conditioning of your best model suffices and avoids the weak-second-model tax.*
- **Do NOT use the rescue/harm decomposition to explain the accuracy gap** — cross-family has higher net rescue on FinQA (+50 vs +32) yet lower accuracy (different baselines). Use final accuracy + harm rate only.
- **Bias-flip evidence:** the qwen-judges-qwen harm rate (0.006 FinQA, 0.010 FB) is the clean, directly-measured rebuttal to "a model judging its own family is biased." Foreground it.

---

## 5. Figure & table plan for this framing

| ID | Type | Section | Must show |
|---|---|---|---|
| **F1** | Worked example | §1 Intro | One FinanceBench multi-step question where **full arbitration harms** (flips a correct answer) and the gate correctly declines to escalate. Sells the novel Pillar-2 claim in one picture. |
| **F2** | Cost–quality Pareto | §6.1 | Supported accuracy vs cost/correct, both datasets, all systems. Annotate **"full arbitration Pareto-dominated"** on the FinanceBench panel; mark confab/qwen at the knee. |
| **F3** | Oracle-capture vs budget | §6.2 | confab / confidence-only / random vs oracle ceiling. Needed to prove C2-vs-random domination *on the curve* (operating points alone don't, since escalation rates differ). |
| **F4** | Cross-family panel | §6.3 | Grouped bars: both-agree-wrong, harm rate, final accuracy — same-family qwen vs cross-family. Makes "decorrelates more, harms more, loses on net" visible. |
| **T1** | Main results | §6.1 | Full per-system × family table (the two tables you have): supported, numeric, evidence-support, schema-valid, tokens, latency, escalation. |
| **T2** | Efficiency | §6.1 | cost-per-supported-correct per system; the Pareto-domination rows. |
| **T4** | Rescue / harm | §6.2 | both-agree-wrong, rescue, harm, rates. **Caption must note arbitration order-randomization** so rescue 13 vs 11 reads as expected, not as an error. |
| **T5** | Failure taxonomy | §6.4 | operation-mismatch dominates everywhere (0.32–0.48) — supports the "bottleneck is operation planning, not arithmetic" point and the deterministic-recompute ablation. Note cross-family's period-mismatch blowup (0.184 FinQA, 0.350 FB). |

---

## 6. Reviewer risk register (what gets attacked, and the line that holds)

1. **n=100 FinanceBench underpowered for the accuracy headline.** → Replicates on llama (+0.010); direction consistent; harm-rate mechanism coherent. Run McNemar on per-instance labels; complete the blinded manual audit before finalizing the abstract verb.
2. **Automatic screen overcounts FinanceBench ~10 pt.** → Report as screen; headline is manual-audit-backed; the gap *is* contribution C4.
3. **Rescue 13 > full-arb 11 is mechanically odd.** → Caused by A/B order randomization; lead with final accuracy + harm rate, not rescue count; note the randomization in T4's caption.
4. **Cross-family confound (weaker llama in the pair).** → Narrow C3 to "persona diversity avoids the weak-second-model tax"; do not claim cross-family inherently inferior; do not explain the gap via rescue/harm decomposition.
5. **Single-model protagonist → generalization.** → llama is the second-family robustness replication; state the *pattern* (beats full-arb on multi-step; matches at lower cost on extractive), with qwen as the strongest instance and llama as confirmation.
6. **Latency column not physically sequential** (confab/qwen FinQA 25.4s < single_rag 33.5s). → Define the measurement (concurrent wall-clock?) in §5 and label the column, or it undercuts the cost story.
7. **`self_check` is a strong cheap baseline** (FinanceBench qwen 0.780 = full-arb at 4,682 vs 8,143 tokens). → confab/qwen beats it on accuracy (+0.050 FB, +0.054 FinQA) AND evidence-support (0.940 vs 0.890 FB); give it an explicit comparison so it doesn't ambush you.

---

## 7. Title options (reflecting the new frame)

- *When Arbitration Hurts: Cost-Gated, Evidence-Aware Routing for Financial QA* — leads with the novel Pillar-2 finding.
- *You Don't Need a Second Model: Persona-Gated Arbitration for Financial Document QA* — leads with Pillar 3.
- *Pay the Arbitrator Only When It Pays: Harm-Averse Evidence Gating for Financial RAG* — leads with the cost/decision framing.
- Keep **CONFAB** as the system name only if backronymed to signal grounding (e.g., CONflict-aware, Finance-aware Arbitration Budgeting) and addressed in a footnote — the word otherwise means "confabulation," the opposite of the system's pitch.

*Recommendation: lead the title with "when arbitration hurts" — it is the most novel, most defensible-as-a-direction finding, and it differentiates you from the crowded cascade-routing lane.*
