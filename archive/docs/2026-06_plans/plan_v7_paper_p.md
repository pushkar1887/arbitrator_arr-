# CONFAB Technical Plan v7 — Paper P (Full Experiment)

**Decision in force:** EMNLP 2026 Industry (June 16) is skipped. Target: **Paper P — positive cost-quality CONFAB** at FinNLP@EMNLP 2026 or ARR July 2026 (verify both deadlines this week; ARR July is the tighter of the two).
**Lineage:** supersedes PLAN(1)/v5/v6. Phase labels A–D are retired; their *lessons* are codified in §1 and the stages are renamed E0–E6 so no inherited status confuses execution.
**Core idea (unchanged):** evidence-aware, cost-gated arbitration for financial document QA — escalate only risky/contested answers; prove the policy with supported correctness, cost, and audit.

---

## 1. Knowledge Base — every validated fact the plan is built on

*Why this section exists: you asked to drop the old phases but keep what they taught. These are the load-bearing facts; every design choice below cites one of them.*

| ID | Fact (measured) | Source | Consequence in v7 |
|----|-----------------|--------|-------------------|
| K1 | Numeric accuracy 0.333–0.433; supported 0.067–0.100 (FinQA-30, both retrievers, both families) | decomposition_summary.csv | Generation is workable; the supported gap is the problem to attack |
| K2 | Manual audit of 36 numeric-correct-but-unsupported rows: **30/36 actually supported-correct** | manual audit | Automatic evaluator FN rate ≈ 83% on this stratum → **evaluator v2 (E1) is the critical path**; all prior supported-accuracy comparisons were made through a broken instrument and are void |
| K3 | FN causes: FORMULA_OR_OPERAND_PARSE_BUG 16, PERIOD_ONLY 9, EVAL generic 4, UNIT_SCALE 1 (=30); model-side: WRONG_EVIDENCE 2, OPERATION 2; RETRIEVAL_MISS 2 | manual audit | E1 work items map 1:1 onto these counts; formula parser first (16/30) |
| K4 | Hybrid vs old BM25: supported Δ = 0/0/60 (better/worse/same); numeric +3/−1/56 | paired_old_vs_hybrid_table.csv | No evidence hybrid helps **at n=30 through a broken evaluator** — adjudication deferred to E2 with evaluator v2 and n≥300 offline; hybrid is not deleted, it is *unproven* |
| K5 | Normalized FinQA pilot rows carry **no `program` field**; verbatim gold-answer-in-context only 0.133 | gold_inds_in_corpus_rate.csv | Stage-1 normalization dropped `qa.program`/`qa.gold_inds`/`qa.exe_ans` → operand-recall retrieval metrics were blocked by our own data prep, not by FinQA. E0 fixes this; 0.133 verbatim rate is expected (most answers are computed) and is **not** a retrieval verdict |
| K6 | Audited stratum is conditioned on numeric-correct | construction | RETRIEVAL_MISS=2/36 bounds retrieval damage **only for provenance scoring**; it says nothing about the ~60% numeric-wrong mass where retrieval misses concentrate. Unconditional retrieval recall (E2) settles it |
| K7 | Implied true supported accuracy after evaluator fix ≈ numeric_acc × (30/36): **Llama ≈ 0.27, Qwen ≈ 0.33–0.36** | K1×K2 | New planning prior p≈0.3 → power table §10 recomputed; Paper P effect sizes become detectable at n=300–500 |
| K8 | Schema validity / JSON generation healthy on live smokes (old Phase B) | v5 §1 | Keep the generation stack; upgrade contract (E3), don't rebuild |
| K9 | Gold/oracle evidence regime separation, random-budget baseline, dev-only tuning, manual-audit-final-truth | v5 rules | Retained verbatim — these were right |
| K10 | Hand-weighted gate with free Greek weights is indefensible; counterfactual labeling fixes it | v6 §8 | E4 unchanged from v6 |
| K11 | 20 API keys available | you | Infra spec §13: pooled keys + cache + backoff; ToS caveat noted there |

---

## 2. Thesis, Claims, Targets

**Thesis (unchanged):** financial RAG should not pay for full arbitration on every query; escalation must be evidence-aware, finance-aware, budget-aware.

**Paper P primary claim (C1/C2 from v6):** CONFAB attains supported correctness statistically indistinguishable from full arbitration at ≥25% lower token cost, and strictly dominates random budget-matched and confidence-only routing on the escalation–quality curve. Secondary: same-family vs cross-family analysis (C3) with bias controls.

**Target (9/10):** C1/C2 demonstrated on FinQA-test n≥500 + FinanceBench-test (oracle_gold) with paired McNemar+Holm, oracle-capture ≥0.5 at the operating point, blinded audit confirming auto–manual agreement ≥0.85, full cost/latency/escalation accounting.
**Impossible (100/10):** a gate that captures 100% of oracle rescues at zero harms across all datasets, families, and budgets, with an evaluator matching expert audit exactly.
**Solid (non-negotiable):** evaluator v2 validated before any new API spend; no test-set tuning; every claim bound to its artifact (v6 §2 table retained).
**Forbidden:** reporting any supported-accuracy number produced by evaluator v1; re-litigating retrieval through the old evaluator; tuning anything on the 36-row audit set *and* also reporting agreement on it (see E1 hygiene).

---

## 3. End-to-End Pipeline (stages E0–E6 mapped onto the existing codebase)

*Why this shape: identical dataflow to v5/v6 S1–S10 — your code mostly survives. The changes are localized; each stage below states the file touched, the upgrade, the acceptance target, and the impossible ceiling.*

```
E0 data re-normalization ─► E1 evaluator v2 (CRITICAL PATH) ─► E2 retrieval adjudication (offline)
─► E3 generation contract v2 ─► E4 dev counterfactuals + gate ─► E5 main run ─► E6 audit + stats + paper
```

Run-order law: **no live API spend beyond 5-row smokes until E1 exits.** K2 makes any earlier spend unmeasurable.

---

## 4. E0 — Data Re-normalization

**Files:** `scripts/prepare_public_data.py`, schema in `confab/schemas.py`.

**Upgrade:** carry the FinQA annotation payload that v1–v5 dropped. Per raw FinQA item, map:

```
qa.program      → gold_program        (string; offline use only, never enters a prompt)
qa.exe_ans      → gold_answer_numeric (precise executed value)
qa.answer       → gold_answer_string  (rounded/display form; defines rounding precision)
qa.gold_inds    → gold_evidence       (dict of text_i/table_j → content)
qa.steps        → gold_steps          (optional, for error analysis)
table / table_ori, pre_text, post_text → context blocks with stable line indices matching gold_inds keys
```

**Gold-operand extractor (new util, `confab/finance.py`):** parse `gold_program` over the FinQA DSL — ops {add, subtract, multiply, divide, exp, greater, table_sum, table_average, table_max, table_min}, args ∈ {numeric literal, const_N, #k (step reference)}. Operand set for retrieval recall = numeric literals only (resolve scale via the source cell when matchable); **exclude** `const_*` (not in the document) and `#k` (intermediate). Unit-test against 50 hand-checked programs.

**Evaluator implication:** gold comparison target becomes `gold_answer_numeric` (exe_ans), with rounding acceptance at the precision of `gold_answer_string` — this alone removes a class of rounding FNs.

**Target (9/10):** `gold_program` present on ≥99% of FinQA rows; operand extraction 50/50 on manual spot-check; ConvFinQA (if revived) normalized with `conversation_id`.
**Impossible (100/10):** lossless normalization of every table irregularity in raw filings.
**Solid:** stable line indices — `gold_inds` keys must resolve to the exact normalized lines, hash-logged.
**Forbidden:** letting `gold_program` or `gold_evidence` leak into any prompt or retrieval index.

---

## 5. E1 — Evaluator v2 (the centerpiece; attacks K2/K3)

**Files:** `confab/evaluators.py`, new `confab/formula_engine.py`, new `tests/test_evaluator_regression.py`.

### 5.1 Formula engine (kills the 16 FORMULA_OR_OPERAND_PARSE_BUG FNs)

Replace whatever string-level check exists with: **sanitize → Python `ast.parse` → whitelist walk → evaluate**.

Sanitization, in order: strip `$` and thousands-commas; map accounting negatives `(606)` → `-606` only when the token is purely numeric inside parens with no operator; map `x%` → `(x/100)`; normalize unicode minus/division signs. Whitelist AST nodes: `Expression, BinOp, UnaryOp, Constant, Add, Sub, Mult, Div, Pow, USub, Paren-equivalents`; anything else → `formula_parse_error` (a logged warning, not an automatic fail — see scoring split below).

Checks computed from the engine:
- `calculation_consistent`: |eval(formula) − normalized_value_base| ≤ max(0.01·|v|, abs_floor) **with percent-form tolerance** — also accept eval(formula)×100 or /100 when `unit ∈ {percent, ratio}` (models legitimately emit `(a−b)/b` for a percent answer).
- `formula_operands_bound`: every numeric literal in the formula matches some declared operand value after scale normalization (tolerance as above); unmatched literal → warning `formula_operand_unbound`.
- **Scoring split (new):** `formula_parse_error` and `formula_operand_unbound` are *warnings* that route the row to audit sampling; only `calculation_inconsistent` (parsed, evaluated, wrong) fails `evidence_supported`. Rationale: K3 shows parser brittleness was punishing correct answers; warnings preserve the signal without the false verdict.

### 5.2 Period normalizer (kills the 9 PERIOD_ONLY FNs)

`canon_period(s)` → set of years via `(19|20)\d{2}` + fiscal markers (`FY2019`≡`fiscal 2019`≡`year ended December 31, 2019`≡`2019`) + optional quarter. Matching rules:
- Single-period operations: year-sets intersect ⇒ match.
- **Change/growth/percentage_change operations span two periods by construction** — accept `period` = later year, `"Y1–Y2"`, or both endpoint years present across the operands' period fields. A single-period equality check is wrong for these operation types; that is the bug class behind most of the 9.
- Enforcement remains conditional (Phase-A rule retained): only when the question or gold metadata names a period.

### 5.3 Unit/scale predicate

Adopt v6 §4.3 verbatim (base-unit canonicalization, percent↔ratio coercion, gold-precision rounding via `gold_answer_string`, abs_floor 0.005 for |gold|<1). Schema v2 unit/scale separation (v6 §4.1) lands here too, with the legacy-token normalizer so old rows re-score.

### 5.4 Operand-support matcher

Two-tier: tier-1 — `source_quote` substring match (see E3) into the cited chunk after whitespace/comma/`$` normalization; tier-2 fallback — numeric scan of the cited chunk for any token t with |t × s − operand_base| ≤ tol for s ∈ {1, 1e3, 1e6, 1e9}. Log `support_tier ∈ {quote, scan, none}` per operand.

### 5.5 Validation protocol (the exit gate)

- **Regression set:** the 36 audited rows are the evaluator's dev set. Engineer until agreement on `manual_supported_correct` ≥ 34/36, with per-category unit tests (one test per K3 row class).
- **Held-out check (hygiene — you cannot tune and certify on the same 36):** fresh blinded audit of 40 new rows sampled across families/strata from the same pilot logs; require agreement ≥ 0.85 and FN rate on the numeric-correct stratum ≤ 0.15 (was 0.83).
- Re-score **all** historical pilot rows with v2; `rescored_results.jsonl` v2 replaces every prior summary.

**Target (9/10):** ≥34/36 regression, ≥0.85 held-out agreement, FN ≤0.15; evaluator runtime <50 ms/row.
**Impossible (100/10):** evaluator ≡ expert auditor on all financial reasoning types.
**Solid:** scoring split (§5.1) so brittleness routes to audit instead of corrupting metrics.
**Forbidden:** shipping any paper number from evaluator v1; certifying on the tuning set.

---

## 6. E2 — Retrieval Adjudication (offline first; attacks K4/K6)

**Files:** `confab/retrievers.py`, `scripts/evaluate_retrieval_only.py` (now unblocked by E0).

*Transition note: K6 is the reason this stage still exists. Your audit cleared retrieval for the provenance gap, but the numeric ceiling (~0.4) is unexplained, and retrieval misses concentrate in the numeric-wrong 60% your audit never sampled.*

**Protocol:**
1. Offline, FinQA-dev n≥300, paired per instance, old BM25 vs hybrid-safe vs (optionally) hybrid-v3 packing: compute `gold_inds_in_corpus_rate` (chunking loss), `gold_inds_retrieved@8` (ranking loss), `operand_recall@8`, **`all_operands_present@8`** (primary), `unit_context_present@8`, `period_present@8`. Paired bootstrap CIs.
2. Read the unconditional numbers against K1: if `all_operands_present@8` for old BM25 is ≥0.85, retrieval does **not** explain the numeric ceiling → the residual is model reasoning/prompting → E3 carries the burden and retrieval is frozen at old BM25 with hybrid reported as a measured negative ablation. If it is ≤0.7, retrieval *is* capping numeric accuracy → implement only the targeted v5-C3 components that the loss decomposition indicts (chunking loss → table-block format + neighbor rows; ranking loss → multi-query + coverage rerank), re-run step 1, decide by v6 §7.1's rule (paired CI excluding zero, then live FinQA-100 non-inferiority on evaluator-v2 metrics).
3. FinQA-30 live runs remain smoke-only, barred from comparison tables.

**Target (9/10):** a frozen retrieval regime chosen by unconditional evidence, with the chunking/ranking decomposition in the paper's analysis section.
**Impossible (100/10):** retriever always delivers every operand, unit note, and period header.
**Solid:** decision made offline at n≥300 before any retrieval-motivated API spend.
**Forbidden:** declaring "retrieval is fine" from the conditioned 36-row audit alone.

---

## 7. E3 — Generation Contract v2 (attacks the 4 model-side errors; hardens provenance)

**Files:** prompts in `scripts/run_confab_experiment.py` (or prompt module), `confab/schemas.py`.

Upgrades over v5's contract (v6 §5 retained, plus):
1. **`source_quote` per operand (new field, ≤15 tokens):** the verbatim snippet containing the operand value, copied from the cited evidence chunk. The validator string-matches it into the chunk (E1 tier-1). This converts citation correctness from a model promise into a checkable property — directly targets MODEL_CITES_WRONG_EVIDENCE and makes `evidence_supported` near-deterministic. Cost: ~10–20 completion tokens/operand.
2. Guided decoding as primary (`nvext.guided_json` → `response_format=json_object` → prompt-only+repair), `gen_mode` logged; decoding frozen at temperature 0.0, top_p 1.0, max_tokens 1024/1536; snapshot strings + timestamps per row (all v6 S4, retained).
3. One few-shot exemplar of a schema-true computed answer including `source_quote`s; explicit abstention triggers; operation-type guidance for change/growth questions ("period field = later year or Y1–Y2") so the model's output matches E1's period rules — contract and evaluator must agree on conventions or you manufacture FNs.
4. Operation-error mitigation (2 cases): one negative exemplar contrasting `percentage_change` vs `percentage_point_change` — the classic finance confusion.

**Target (9/10):** schema validity ≥0.99 with guided decoding; `source_quote` tier-1 match ≥0.90 among supported rows; wrong-evidence citations <2%; 5-row smoke per family passes before E4.
**Impossible (100/10):** zero repair retries, zero citation errors, perfect operand quoting, forever.
**Solid:** contract↔evaluator convention parity (point 3) is unit-tested, not assumed.
**Forbidden:** relaxing the schema for a weak model; fix prompt/decoding mode instead (v5 rule retained).

---

## 8. E4 — Dev Counterfactuals + Gate (v6 §8 adopted whole; deltas only)

Run full arbitration once over FinQA-dev (n=200, sized up from 150 — K7's p≈0.3 means more discordant pairs, better gate labels) + FinanceBench-dev-50, both families → `gate_counterfactuals.csv` with RESCUE/HARM/NEUTRAL labels under **evaluator v2**. Fit L2 logistic on the 13 conflict features; escalate when `P(RESCUE) − 1.5·P(HARM) > θ`; θ swept on dev → full escalation–quality curve; freeze `gate_v7_frozen.json` before first test call. Brackets reported always: oracle gate (ceiling), random budget-matched (floor), confidence-only routing (the cascade baseline to beat). Hard rules: v5's seven + v6's **agree-but-both-unsupported** (which `source_quote` now makes detectable instead of invisible). Tie-break S8b: schema-valid > evidence-supported > confidence > A, logged.

**Target (9/10):** dev oracle-capture ≥0.5 at escalation ∈ [0.20, 0.45]; gate strictly above random and confidence-only on dev curve.
**Impossible (100/10):** oracle-equal gate.
**Solid:** coefficients, κ, θ, hard rules frozen and versioned pre-test.
**Forbidden:** touching the gate after seeing any test row.

---

## 9. E5 — Main Run

**Systems (per v6 §9, all required):** `single_rag`, `self_check`, `self_consistency_k3` (temp 0.7, majority on `value_base`), `confidence_only_routing`, `random_budget_matched`, `full_arbitration`, `confab_llama`, `confab_qwen`, `cross_family_confab` (+ arbitrator-family swap on the escalated subset if any cross-family claim ships; arbitrator-preference table mandatory; A/B order randomized and logged, 50-row both-order swap-rate check).

**Data:** FinQA-test n=500 (powers 5–6 pt claims at p≈0.3); FinanceBench-test 100–150 under `oracle_gold` (no retrieval claims); ConvFinQA-300 optional, gold-history conditioning, cluster bootstrap by `conversation_id` — include only if E0–E4 finish a week early.

**Models (frozen from PLAN(1)):** `meta/llama-3.3-70b-instruct`, `qwen/qwen3-next-80b-a3b-instruct`; fallbacks unchanged; cost-unit caveat (dense vs MoE) one sentence in the paper.

**Call-volume estimate:** ≈ 2 families × ~11 effective calls/instance across the system set → FinQA-500 ≈ 11k, FinanceBench-150 ≈ 3.3k, dev pass ≈ 1.5k, smokes/retries ≈ 1k → **~17k calls**. At a pooled 40 req/min: ~7 wall-clock hours; the cache (§13) makes reruns ~free.

**Target (9/10):** all systems, identical splits/regimes/prompts/decoding, one run manifest hash per system.
**Impossible (100/10):** perfectly cost-matched, statistically saturated coverage of every dataset×family×system cell.
**Solid:** run manifest (`config hash, model snapshot, gate version, evaluator version, data hash`) embedded in every output row.
**Forbidden:** mid-run prompt/gate/evaluator edits — any change restarts the affected system's run.

---

## 10. E6 — Audit, Statistics, Paper

**Audit:** blinded (system/family stripped, shuffled), 200 stratified test rows (v5 strata + `support_tier=scan` rows + formula-warning rows); second annotator on ≥50 rows, report κ; fresh auto–manual agreement on **test** rows (the E1 certification does not transfer — re-certify on what you report).
**Statistics:** v5 stack retained (paired McNemar, Holm, bootstrap CIs, CPSC with null-on-zero) + decomposition triplet everywhere + abstention dual-reporting + ICER vs single RAG + oracle-capture.

**Power table at the new prior p≈0.30 (from K7):**

| n (paired) | Wilson 95% CI half-width at p̂=0.30 | Detectable paired Δ (~80% power, McNemar) |
|---|---|---|
| 100 | ±0.089 | ~13–16 pts |
| 200 | ±0.063 | ~9–11 pts |
| 300 | ±0.052 | ~7–8 pts |
| 500 | ±0.040 | ~5–6 pts |

Planning consequence: the FinQA-500 main run is what licenses C1's "indistinguishable from full arbitration" phrasing — a 5-pt non-inferiority margin is testable there and nowhere smaller.

**Paper mapping (6-page Industry / FinNLP format):** T1 main table (decomposition triplet + abstain + tokens + escalation), T2 rescue/harm/net + oracle-capture, T3 audit taxonomy **including the evaluator-v1→v2 story as a finding** — "automatic provenance scorers under-report supported correctness 4×; here is the audited fix" is itself an Industry-grade evaluation-methodology contribution and should be a subsection, not buried. F1 Pareto, F2 oracle-capture vs budget (CONFAB/random/confidence-only). Appendix: retrieval decomposition, threshold sweep, bias tables, prompts, power table. Limitations mandatory: contamination paragraph, oracle_gold scope, single-annotator strata if any, verbalized-confidence caveat.

---

## 11. GO/NO-GO v7

- **E1 GO:** ≥34/36 regression, ≥0.85 held-out agreement, FN ≤0.15. *No live spend before this.*
- **E2 GO:** retrieval regime frozen by unconditional paired evidence at n≥300.
- **E4 GO:** dev oracle-capture ≥0.5; gate > random and > confidence-only on dev curve; escalation ∈ [0.20, 0.45].
- **Paper P GO:** on test — CONFAB within 5-pt non-inferiority of full arbitration on supported accuracy (paired, Holm) AND ≥25% token savings AND above both random and confidence-only at matched budget AND audited rescues real/harms controlled.
- **Paper P → Paper N demotion trigger:** if the gate fails to beat confidence-only routing on test, the honest paper is "13-feature finance-aware gating does not beat confidence routing; here is why" — still publishable, still audit-backed; pre-commit to this framing now so the result, not the ego, picks the paper.

---

## 12. Execution Order (week-granular; each exit is binary)

- **W1:** E0 (2 days) → E1 (3–4 days; formula engine day 1–2, period/unit day 3, validation day 4). Exit: E1 GO + all pilot rows re-scored v2.
- **W2:** E2 offline (2 days) → decision → E3 contract + smokes (2 days) → E4 dev pass + gate freeze (2 days, ~1.5k calls).
- **W3:** E5 main run (1–2 days wall-clock with the pool) → automatic eval + paired stats (1 day) → audit queue → begin E6 audit.
- **W4:** finish audit (200 rows ≈ 2–3 days) → tables/figures → full draft → internal review → submit. Verify FinNLP/ARR deadline in W1 and back-schedule; if ARR July lands mid-W4, ConvFinQA is the first cut, the second is `self_consistency_k3` down to one family.

---

## 13. Infrastructure — key pool, cache, provenance (uses K11)

**Key pool manager (new `confab/keypool.py`):** per-key token-bucket (requests/min and tokens/min budgets), round-robin over healthy keys, 429/5xx → exponential backoff with jitter + key cooldown, per-key health ledger. `key_id` logged locally per row for debugging; **never** in paper artifacts.
**Response cache (bigger win than the keys):** `sha256(model_snapshot, decoding_params, messages)` → response, persisted; reruns, evaluator re-scoring, and crash recovery become free; cache hit-rate logged per run.
**Caveat, stated once:** if the 20 keys are separate free-tier accounts created to evade NIM rate limits, that is a provider-ToS violation and an avoidable integrity exposure for the paper — consolidate to keys you can defend (collaborators' legitimate accounts, paid credits). PLAN(1)'s own frozen assumption already said multi-accounting would never be methodological; keep it out of methodology *and* out of gray territory. The cache + concurrency design above makes ~17k calls feasible on far fewer keys regardless.

**Target (9/10):** zero lost rows on crash (cache-resume), full run manifest reproducibility.
**Impossible (100/10):** infinitely elastic, fully ToS-clean, zero-latency inference.
**Solid:** cache key includes evaluator-irrelevant fields excluded (evaluator changes must NOT invalidate generation cache).
**Forbidden:** presenting throughput tricks as methodology.

---

## 14. Risk Register (delta from v6)

| Risk | Detection | Mitigation |
|---|---|---|
| Evaluator v2 overfits the 36 | held-out 40-row agreement <0.85 | expand held-out audit; fix categories, not rows |
| True supported accuracy lands far from p≈0.3 prior | W2 dev pass numbers | re-run power table; resize FinQA-test before E5, not after |
| Retrieval caps numeric accuracy (K6 realized) | E2 `all_operands_present@8` ≤0.7 | targeted C3 components by loss type; timeline +4–5 days, ConvFinQA dies first |
| Gate loses to confidence-only on test | E5 paired curve | pre-committed demotion framing (§11) |
| NIM snapshot drift mid-run | per-row snapshot diff | pin snapshots; cache makes partial reruns cheap |
| Venue deadline mismatch | W1 verification | back-schedule §12; FinNLP is the slack option |
