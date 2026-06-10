# CONFAB — Gap Analysis & v7 Execution Plan (Paper P)

**Date:** 2026-06-10
**Scope:** audit of `confab_26/` against the v5→v6→v7 plan lineage; concrete change list; E0–E6 pipeline to the 9/10 target with the 100/10 ceiling as direction.
**Decision in force (v7):** June 16 Industry deadline is skipped. Target: **Paper P** (positive cost-quality CONFAB) at FinNLP@EMNLP 2026 or the next ARR cycle.

**Deadline reality check (verified 2026-06-10):** FinNLP (ACL SIG-FinTech, 11th edition) is confirmed co-located with EMNLP 2026, Budapest, Oct 24–29. Its paper deadline is not yet published — for an October workshop it historically lands late July–August. ARR has moved to 10-week cycles (5/year); the cycle after May 25 closes ≈ early August. **Working assumption: deadline window ≈ Aug 1–15 → ~7–8 weeks of runway. Pin both dates this week (W1 task).**

---

## 1. Verdict

The codebase is a clean, well-instrumented **v5-era** pipeline. The science upgrades that v6 specified and v7 made mandatory are **almost entirely unimplemented**. Most importantly, the **critical path (E1 — evaluator v2) does not exist yet**: the evaluator in the repo is the same instrument whose false-negative rate was measured at ~83% on the numeric-correct stratum (K2). Per v7's run-order law, **no live API spend beyond 5-row smokes is permitted until E1 exits.**

What is genuinely good and should be kept as-is:
- Run provenance bones: `run_key` resume, config hashes, prompt hashes, per-call usage/latency logging.
- Stats stack: exact McNemar, Holm, paired bootstrap, CPSC-null handling (`confab/significance.py`).
- Evidence-regime separation with leakage guards (`confab/evidence.py` raises on gold-ID leaks).
- Key loading already matches the 20-key layout (`NVIDIA_API_KEY_A1..A10`, `B1..B10`, Kaggle secrets).
- Hybrid-safe retriever with old-BM25 fallback and diagnostics (correct v5-C2 behavior: safe, unproven).
- Stdlib-only dependencies — keep this property; it makes Kaggle runs trivial.

Pilot artifacts (the 40-row manual audit, 40MB rescored pilot logs, paired old-vs-hybrid evals) live in **`D:\emnlp_indus\.codex_tmp\`** — a temp directory. They are the E1 regression/held-out material and the only physical evidence behind K1–K7. Rescue them first.

---

## 2. Component status vs v7

| v7 stage | Component | Status | Evidence |
|---|---|---|---|
| E0 | `qa.program` carried | ⚠️ partial | stored at `metadata.program`; v7 wants top-level `gold_program` |
| E0 | `qa.gold_inds` → `gold_evidence` | ❌ dropped | `normalize_finqa` hardcodes `gold_evidence: []` |
| E0 | `qa.exe_ans` → `gold_answer_numeric` | ❌ missing | only used as string fallback for `gold_answer` |
| E0 | Stable line indices (text_i/table_j) | ❌ missing | context flattened to one string; table stringified |
| E0 | Gold-operand DSL extractor | ❌ missing | regex-over-program counts `const_*`/`#k` as operands |
| E1 | Formula engine (ast-based) | ❌ missing | `validate_derivation` re-derives from op templates; never parses model formula |
| E1 | Period normalizer (two-period ops) | ❌ missing | `_period_supported` = exact canonical equality; first-year extraction |
| E1 | value_match (coercion+rounding+floor) | ❌ missing | no percent↔ratio coercion; no gold-precision rounding; `abs_tol=1e-6` |
| E1 | Structured value_base evaluation | ❌ missing | evaluator string-mines `answer` text, ignores `normalized_value`×`scale` |
| E1 | Scoring split (warn vs fail) | ❌ missing | hard conjunction |
| E1 | Regression tests vs audited rows | ❌ missing | no `test_evaluator_regression.py` |
| E2 | `evaluate_retrieval_only.py` + metrics | ❌ missing | also: `operand_coverage_score` reads `instance["program"]` — never set → dead diagnostic |
| E3 | `source_quote` per operand | ❌ missing | not in schema, prompts, or matcher |
| E3 | Guided decoding + `gen_mode` log | ❌ missing | `extra` never passed to `client.chat` |
| E3 | Frozen decoding 0.0/1.0 | ❌ violated | answerer at `temperature 0.1, top_p 0.9` in config |
| E3 | Few-shot exemplar, abstention triggers, op guidance | ❌ missing | prompt is requirements-only |
| E3 | Schema v2 unit/scale separation in prompt | ❌ violated | prompt still instructs compound `usd_million` tokens |
| E4 | Counterfactual labels + logistic gate | ❌ missing | `gating.py` is the v5 hand-weighted score |
| E4 | Agree-but-both-unsupported hard rule | ❌ missing | not in `hard_escalate` set |
| E4 | Oracle gate / oracle-capture | ❌ missing | not computed anywhere |
| E5 | `self_consistency_k3` | ❌ missing | not in runner |
| E5 | `confidence_only_routing` | ❌ missing | not in runner |
| E5 | A/B order randomization + swap test | ❌ missing | arbitrator always sees A then B |
| E5 | S8b tie-break (schema>support>conf>A) | ❌ violated | `choose_non_arbitrated_answer` is confidence-first |
| E6 | Decomposition triplet | ⚠️ partial | numeric + supported rates exist; `P(supported\|numeric_correct)` missing |
| E6 | Abstain dual reporting | ❌ missing | no `abstain_rate` in summary |
| E6 | Blinded audit queue | ❌ violated | CSV exposes `system`/`family` to auditor |
| §13 | Response cache | ❌ missing | biggest infra win; crash recovery is row-resume only |
| §13 | Keypool (token-bucket, cooldown, ledger) | ⚠️ partial | round-robin + global backoff only |
| §13 | Concurrency | ❌ missing | strictly sequential runner |
| — | Git version control | ❌ missing | `.gitignore` present, repo never initialized |
| — | GO thresholds in config | ❌ stale | still `token_savings ≥ 0.35` (v6 §8.6 proved unreachable), `evidence_supported_rate ≥ 0.9` (fantasy at measured 0.07–0.10) |
| — | `docs/FROZEN_CONFAB_EXPERIMENT_PROTOCOL.md` | ❌ stale | frozen 2026-06-01 with v1-era criteria; contradicts v6/v7 |

---

## 3. Change list with reasons (prioritized)

### P0 — Process safety (half a day, do first)

**C1. Rescue pilot artifacts.** Copy `D:\emnlp_indus\.codex_tmp\results_zip_analysis\` (40-row manual audit), `results_zip_eval_run\...\dataset_eval_v2\rescored_results.jsonl`, phase-B/C live evals, and paired old-vs-hybrid tables into `confab_26/artifacts/pilot_v1/` (treat as read-only). *Reason:* this is the E1 regression set and the physical basis of K1–K7; it currently lives in a temp folder one cleanup away from deletion.

**C2. `git init` + initial commit + private remote.** *Reason:* a paper pipeline without version control cannot honor "frozen before test" claims (gate freeze, prompt freeze, evaluator version) — freezing is a git tag, not a promise. The `.gitignore` already exists; the repo was simply never initialized.

**C3. Retire the stale frozen protocol.** Replace `docs/FROZEN_CONFAB_EXPERIMENT_PROTOCOL.md` with a v7-aligned protocol; move the old one to `docs/archive/`. Update `go_no_go` config: savings bar 0.35→0.25 at the operating point, drop `evidence_supported_rate_min: 0.9`, add oracle-capture ≥ 0.5 and the 5-pt non-inferiority statement. *Reason:* two normative documents disagreeing is how mid-run drift happens; the June-1 freeze encodes targets v6 §8.6 mathematically refuted.

### P1 — E0: data re-normalization (1.5 days)

**C4. Carry the full FinQA annotation payload** in `scripts/prepare_public_data.py`:
- `qa.program` → top-level `gold_program` (offline only, never in prompts)
- `qa.exe_ans` → `gold_answer_numeric`; `qa.answer` → `gold_answer_string` (defines rounding precision)
- `qa.gold_inds` → `gold_evidence` as `{line_key → text}` with **stable line indices** (`text_i`, `table_j`) resolving to exact normalized lines, hash-logged
- `qa.steps` → `gold_steps`
*Reason:* K5 — Stage-1 dropped these and blocked operand-recall retrieval metrics by our own hand. `gold_answer_numeric` + string precision also kills a rounding-FN class in E1.

**C5. Gold-operand extractor in `confab/finance.py`** parsing the FinQA DSL (`add, subtract, multiply, divide, exp, greater, table_*`), operand set = numeric literals only, **excluding** `const_*` and `#k` step refs; unit-test on 50 hand-checked programs. *Reason:* the current regex-over-program counts `const_1000` as a document operand → corrupts `operand_recall@k` before E2 even starts.

**C6. Fix the dead diagnostic.** `confab/evidence.py::_diagnostic_terms_from_instance` reads `instance["program"]`; the normalizer writes `metadata.program`. Every FinQA row silently returns operand coverage 0.0. After C4, point it at `gold_program`/extractor output. *Reason:* a diagnostic that always returns 0.0 is worse than none — it looks like signal.

### P2 — E1: evaluator v2, the critical path (3–4 days)

**C7. New `confab/formula_engine.py`:** sanitize → `ast.parse` → whitelist walk → evaluate.
- Sanitize: strip `$`/thousands-commas; accounting negatives `(606)`→`-606` (pure numeric in parens only); `x%`→`(x/100)`; unicode minus/division.
- Whitelist: `Expression, BinOp, UnaryOp, Constant, Add, Sub, Mult, Div, Pow, USub`.
- Checks: `calculation_consistent` with **percent-form tolerance** (accept `eval(f)`, `×100`, `/100` when unit ∈ {percent, ratio}); `formula_operands_bound` (every literal matches a declared operand after scale normalization).
*Reason:* 16/30 audited FNs are this bug class (K3). The current `validate_derivation` never reads the model's formula — it guesses from `operation_type` templates and is operand-order-dependent.

**C8. Scoring split.** `formula_parse_error` / `formula_operand_unbound` become *warnings* that route the row into audit sampling; only `calculation_inconsistent` (parsed, evaluated, wrong) fails `evidence_supported`. *Reason:* parser brittleness must stop masquerading as model failure; warnings preserve signal without false verdicts.

**C9. Period normalizer `canon_period(s)`:** year-set extraction + fiscal markers + optional quarter; **change/growth/percentage_change span two periods by construction** — accept later-year, `"Y1–Y2"`, or both endpoints across operand period fields; enforcement stays conditional. *Reason:* 9/30 FNs; current code canonicalizes the *first* year in the question and demands exact equality — structurally wrong for the most common FinQA operation family.

**C10. `value_match` per v6 §4.3, evaluated on structured fields:** `value_base = normalized_value × scale_multiplier(scale)`; candidates `{p, p/100, p·100}` when percent/ratio-like; 1% rel tol; gold-precision rounding acceptance against `gold_answer_string`; `abs_floor = 0.005` for |gold|<1. Compare against `gold_answer_numeric`. *Reason:* the evaluator currently regex-mines the free-text `answer` field and ignores the structured value entirely — discarding the very fields the schema contract pays tokens for; `14.1` vs `14.1%` is currently a false negative.

**C11. Unit/scale cleanup:** `infer_unit` stops emitting compound tokens; legacy normalizer maps `usd_million → (usd, million)` etc. so old pilot rows re-score; unit = dimension, scale = magnitude everywhere. *Reason:* v6 Δ7 — one quantity, two encodings guarantees evaluator guessing.

**C12. Operand matcher two-tier:** tier-1 `source_quote` substring match (after whitespace/comma/`$` normalization) into the cited chunk; tier-2 numeric scan with scale set {1, 1e3, 1e6, 1e9}; log `support_tier ∈ {quote, scan, none}`. *Reason:* tier-1 makes `evidence_supported` near-deterministic; `support_tier=scan` becomes an audit stratum.

**C13. Validation protocol (exit gate):**
- Regression set = the audited rows in `artifacts/pilot_v1/diagnostic_40_manual_audited.csv`; engineer until agreement on `manual_supported_correct` ≥ 34/36 on the numeric-correct stratum, one unit test per K3 category.
- Held-out: fresh blinded audit of 40 *new* rows from pilot logs; require agreement ≥ 0.85, FN ≤ 0.15.
- Re-score **all** pilot rows with v2; v2 `rescored_results.jsonl` replaces every prior summary.
*Forbidden:* certifying on the tuning set; reporting any evaluator-v1 number.

### P3 — E2: retrieval adjudication, offline (2 days)

**C14. New `scripts/evaluate_retrieval_only.py`:** FinQA-dev n≥300, paired per instance, old BM25 vs hybrid-safe (vs optional hybrid-v3 packing): `gold_inds_in_corpus_rate` (chunking loss), `gold_inds_retrieved@8` (ranking loss), `operand_recall@8`, **`all_operands_present@8` (primary)**, `unit_context_present@8`, `period_present@8`, paired bootstrap CIs. Decision rule: ≥0.85 for old BM25 → freeze old BM25, report hybrid as measured ablation, burden moves to E3; ≤0.7 → implement only the v5-C3 components the loss decomposition indicts, re-run, decide by v6 §7.1. *Reason:* K4/K6 — the n=30 "no difference" verdict was noise through a broken evaluator; the ~0.4 numeric ceiling is unexplained and retrieval misses concentrate in the 60% numeric-wrong mass the audit never sampled. Zero API cost.

### P4 — E3: generation contract v2 (2 days + smokes)

**C15. `source_quote` per operand** (≤15 tokens, verbatim from cited chunk) in schema, prompts, validator. *Reason:* converts citation from model promise to string-checkable property; directly targets the 2 WRONG_EVIDENCE audit cases; enables the agree-but-both-unsupported gate rule.

**C16. Guided decoding ladder:** `nvext.guided_json` → `response_format={"type":"json_object"}` → prompt-only+repair; `gen_mode` logged per row; schema-validity target 0.99. *Reason:* v6 Δ8 — parse failure eliminated by construction; the plumbing (`extra` param) already exists, it's just never used.

**C17. Freeze decoding:** answerer/self-check `temperature 0.0, top_p 1.0, max_tokens 1024`; arbitrator `1536`; print in paper. *Reason:* config currently runs answerers at 0.1/0.9 — both prior plans pinned 0.0/1.0; unpinned decoding = unreproducible paper. (`self_consistency_k3` is the only deliberate exception at temp 0.7.)

**C18. Prompt upgrades:** one few-shot exemplar of a schema-true computed answer including `source_quote`s; explicit abstention triggers (operand absent / period absent / unit indeterminable); operation guidance for change ops ("period = later year or Y1–Y2") **unit-tested for contract↔evaluator parity**; one negative exemplar contrasting `percentage_change` vs `percentage_point_change`; schema v2 unit enum (drop compound tokens). *Reason:* E1 and E3 must agree on conventions or we manufacture the next FN class ourselves.

**C19. S8b tie-break:** schema-valid > evidence-supported > confidence > A; log `selection_rule_fired`. *Reason:* v6 Δ15 — current code consults poorly-calibrated verbalized confidence first.

### P5 — E4: gate redesign (2 days, ~1.5k calls)

**C20. Counterfactual pipeline:** one full-arbitration pass over FinQA-dev-200 + FinanceBench-dev-50, both families, under evaluator v2 → `gate_counterfactuals.csv` (RESCUE/HARM/NEUTRAL). Fit L2 logistic on the 13 conflict features; escalate when `P(RESCUE) − 1.5·P(HARM) > θ`; sweep θ on dev for the full escalation–quality curve; freeze `gate_v7_frozen.json` (git tag) before any test call. Brackets always reported: oracle gate (ceiling), random budget-matched (floor), confidence-only routing (the baseline to beat). Fallback if dev too thin: keep weighted score but sweep τ against counterfactual labels. *Reason:* v6 Δ5 — eight free Greek weights have no defensible answer to "why these weights?"; the counterfactual pass converts gate design into supervised threshold selection and yields oracle-capture for free.

**C21. Hard rule #8: agree-but-both-unsupported → escalate** with evidence-recheck instruction. *Reason:* v6 Δ14 — identical hallucination from a bad evidence pack is the highest-risk silent failure; disagreement-only gates are blind to it by construction; `source_quote` makes it detectable.

### P6 — E5: runner & systems (2 days)

**C22. Add `self_consistency_k3`** (k=3, temp 0.7, majority on canonicalized `value_base`, ties by support then confidence). *Reason:* v6 Δ9 — Smit et al. (ICML 2024): MAD often loses to self-consistency; without it, "two agents + arbitrator" is unfalsifiable against the cheaper alternative.

**C23. Add `confidence_only_routing`** (escalate iff `min(conf) < c` or `|conf_A − conf_B| > g`, dev-tuned). *Reason:* the FrugalGPT cascade is the standard baseline; CONFAB's gate must beat it to justify 13 features. Pre-committed demotion framing if it doesn't (v7 §11).

**C24. Arbitrator bias controls:** randomize (A,B) order per call, log `ab_order`; 50-row both-order swap-rate check (>15% → run both orders on escalated rows); arbitrator-preference table from logs; family identity never in arbitrator prompt; arbitrator-family swap on escalated subset if any cross-family claim ships. *Reason:* v6 Δ10 — position and self-preference bias are documented review-killers.

### P7 — §13 infrastructure (1.5 days, parallel with E1–E3)

**C25. Response cache:** `sha256(model_snapshot, decoding_params, messages)` → response, persisted JSONL/SQLite; cache hit-rate logged. Evaluator changes must NOT invalidate generation cache (cache key excludes evaluator fields). *Reason:* reruns, re-scoring, and crash recovery become free; this is worth more than the key count.

**C26. `confab/keypool.py`:** per-key token-bucket (req/min + tokens/min), round-robin over healthy keys, 429/5xx → exponential backoff + per-key cooldown, health ledger; `key_id` logged locally, never in paper artifacts. **ToS caveat stands (v7 §13):** if the 20 keys are multi-account free-tier, consolidate to defensible keys; cache+concurrency makes ~17k calls feasible on far fewer.

**C27. Bounded concurrency** in the runner (thread pool over instances, ~8–32 workers, pool-aware). *Reason:* ~17k calls sequential at ~3–6s/call ≈ 14–28h; pooled at 40 req/min ≈ ~7h wall-clock. Kaggle's 12h session cap makes concurrency + cache + resume jointly necessary, not nice-to-have.

**C28. Kaggle run sharding:** runbook update — shard by dataset×system×family across sessions; persist cache + outputs to `/kaggle/working` and snapshot to a Kaggle Dataset between sessions; resume via run_key + cache. *Reason:* fits the 12h cap with zero lost rows.

### P8 — E6: evaluation, audit, paper (with E5 results)

**C29. Metrics:** add `P(supported | numeric_correct)` (triplet everywhere), `abstain_rate` + supported-accuracy dual reporting (answered-only and abstain=wrong), `oracle_capture`, ICER vs single RAG. *Reason:* v6 Δ2/Δ12 — localize failure, prevent abstention gaming.

**C30. Blind the audit queue:** strip `system`/`family`/`threshold_profile`, shuffle, restore via join key post-labeling; add strata `support_tier=scan` and formula-warning rows; 200 stratified test rows, second annotator ≥50, report κ; **re-certify auto–manual agreement on test rows** (E1 certification does not transfer). *Reason:* v6 §11 — current CSV leaks system identity to the auditor; self-audit without blinding is the textbook confirmation-bias failure.

**C31. Paper artifacts:** T1 (triplet + abstain + tokens + escalation), T2 (rescue/harm/net + oracle-capture), T3 (audit taxonomy **including the evaluator v1→v2 story as a named finding** — "automatic provenance scorers under-report supported correctness 4×; here is the audited fix"), F1 Pareto, F2 oracle-capture vs budget; appendix: retrieval decomposition, threshold sweep, bias tables, prompts, power table; mandatory Limitations (contamination, oracle_gold scope, single-annotator strata, verbalized-confidence caveat).

---

## 4. Pipeline & calendar (7–8 week runway, 4 weeks of work + buffer)

```
W1  Mon–Tue   P0 (rescue artifacts, git, protocol) + E0 (C4–C6)
    Wed–Sat   E1 (C7–C12) + regression harness (C13)        ← CRITICAL PATH
    Sun       E1 exit: ≥34/36 regression, ≥0.85 held-out, FN ≤0.15; re-score all pilot rows
              W1 side-task: pin FinNLP + ARR deadlines; infra C25–C27 in parallel
W2  Mon–Tue   E2 offline adjudication (C14) → retrieval regime frozen
    Wed–Thu   E3 contract v2 (C15–C19) + 5-row smokes per family
    Fri–Sat   E4 dev counterfactual pass (~1.5k calls) + gate freeze (C20–C21)
W3  Mon–Tue   E5 main run (~17k calls; Kaggle sharded, cache on)
    Wed       automatic eval + paired stats; audit queue built (blinded)
    Thu–Sun   E6 audit (200 rows)
W4  Mon–Tue   finish audit, κ; tables/figures
    Wed–Fri   full draft; internal review; SUI cross-citation compliance
    + buffer week(s) before the ~Aug deadline
```

**Call-volume estimate (unchanged from v7 §9):** ≈ 2 families × ~11 effective calls/instance × system set → FinQA-500 ≈ 11k + FinanceBench-150 ≈ 3.3k + dev ≈ 1.5k + smokes ≈ 1k ≈ **~17k calls**. Pooled 40 req/min ≈ 7h wall-clock; cache makes re-scoring free.

**GO gates (binary, v7 §11):**
- E1 GO: ≥34/36 regression; ≥0.85 held-out agreement; FN ≤0.15. *No live spend before this.*
- E2 GO: retrieval regime frozen by unconditional paired evidence, n≥300 offline.
- E4 GO: dev oracle-capture ≥0.5 at escalation ∈ [0.20, 0.45]; gate > random and > confidence-only on dev curve.
- Paper P GO: test — within 5-pt non-inferiority of full arbitration (paired, Holm) AND ≥25% token savings AND above both budget-matched baselines AND audited rescues real/harms controlled.
- Demotion pre-commitment: if the gate loses to confidence-only on test, the paper becomes "finance-aware gating does not beat confidence routing; here is why" — audit-backed, still publishable.

---

## 5. Goal ladder

**9/10 target:** C1/C2 demonstrated on FinQA-test n≥500 + FinanceBench-test (oracle_gold) with paired McNemar+Holm; oracle-capture ≥0.5 at the operating point; blinded audit auto–manual agreement ≥0.85; full cost/latency/escalation accounting; evaluator-v2 methodology subsection.

**100/10 impossible (direction, not deliverable):** a gate capturing 100% of oracle rescues at zero harms across all datasets/families/budgets, with an evaluator identical to expert audit. Engineering consequence of taking it seriously: every component logs its distance from its ceiling (gate → oracle-capture; evaluator → held-out agreement; retrieval → all_operands_present@8; contract → schema validity & tier-1 quote rate), so the paper can show *where* the remaining gap lives.

**Solid (non-negotiable):** evaluator v2 validated before any new API spend; no test-set tuning; every claim bound to its artifact; gate/prompts/evaluator frozen by git tag before test rows.

**Forbidden:** any number from evaluator v1; re-litigating retrieval through v1; tuning on the 36 and certifying on the 36; mid-run prompt/gate/evaluator edits (any change restarts that system's run); throughput tricks presented as methodology.

---

## 6. Risk register (delta-updated)

| Risk | Detection | Mitigation |
|---|---|---|
| Evaluator v2 overfits the 36/40 | held-out agreement <0.85 | fix categories, not rows; expand held-out audit |
| True supported accuracy far from p≈0.3 prior | W2 dev pass | re-run power table; resize FinQA-test before E5 |
| Retrieval caps numeric accuracy (K6 realized) | `all_operands_present@8` ≤0.7 | targeted C3 components by loss type; +4–5 days; ConvFinQA dies first |
| Gate loses to confidence-only | E5 paired curve | pre-committed demotion framing |
| Kaggle 12h cap mid-run | session telemetry | shard + cache + resume (C25–C28) |
| NIM snapshot drift | per-row snapshot diff | pin snapshots; cache makes partial reruns cheap |
| 20-key ToS exposure | — | consolidate to defensible keys; cache reduces need |
| FinNLP/ARR deadline earlier than assumed | W1 verification | back-schedule; cut order: ConvFinQA → self_consistency_k3 to one family |
| `.codex_tmp` cleanup destroys pilot evidence | — | C1 rescue, first action |
