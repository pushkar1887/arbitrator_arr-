# Frozen CONFAB Experiment Protocol — v7 (Paper P)

Date frozen: 2026-06-11. Supersedes the 2026-06-01 protocol
(`docs/archive/FROZEN_CONFAB_EXPERIMENT_PROTOCOL_2026-06-01_superseded.md`),
whose GO bars predated the v6 cost arithmetic and the evaluator-v1 audit.

**Target:** Paper P — positive cost-quality CONFAB — at FinNLP@EMNLP 2026
(Budapest, Oct 24–29; deadline ~Aug, verify) or the next ARR cycle (~early Aug).
The June 16 Industry deadline is skipped (v7 decision).

## Thesis and primary claim

Financial RAG should not pay for full arbitration on every query; escalation
must be evidence-aware, finance-aware, budget-aware. **C1/C2:** CONFAB attains
supported correctness statistically indistinguishable from full arbitration
(5-pt non-inferiority, paired McNemar + Holm) at ≥25% lower token cost, and
strictly dominates random budget-matched AND confidence-only routing on the
escalation–quality curve. Secondary **C3:** same-family vs cross-family with
bias controls (ab_order randomization, arbitrator-preference table).

## Run-order law

**No live API spend beyond 5-row smokes until E1 (evaluator v2) exits:**
≥17/20 audited supported rows recovered, all reliable unsupported rows kept,
held-out fresh audit agreement ≥0.85 (`tests/test_evaluator_regression.py`).
Every number produced by evaluator v1 is void for the paper.

## Pipeline (E0–E6)

```
E0 prepare_public_data.py     gold_program/exe_ans/gold_inds carried; stable line ids
E1 evaluator v2               formula engine + two-period rules + value_match + tiers
E2 evaluate_retrieval_only.py offline n>=300; all_operands_present@8 decides; FREEZE retrieval
E3 contract v2                source_quote, guided-JSON ladder, decoding 0.0/1.0 frozen
E4 build_gate_counterfactuals dev full-arb pass -> RESCUE/HARM labels -> logistic gate
                              -> gate_v7_frozen.json FROZEN (git tag) before any test call
E5 run_confab_experiment.py   8 systems x 2 families; FinQA-test 500 + FinanceBench-test
                              ~150 (oracle_gold); cache + keypool + workers; Kaggle sharded
E6 evaluate + blinded audit   triplet, abstain dual, oracle-capture, ICER, bias tables;
                              200 stratified rows, --blind, FULL evidence shown
```

## Frozen settings

- Models: `meta/llama-3.3-70b-instruct`, `qwen/qwen3-next-80b-a3b-instruct`
  (fallbacks per config); snapshot strings + timestamps logged per row.
- Decoding: temperature 0.0, top_p 1.0, max_tokens 1024 (answerer/self-check)
  / 1536 (arbitrator); `self_consistency_k3` alone samples at 0.7.
- Retrieval: FinQA = `retrieved_bm25` (old) unless E2 paired evidence says
  otherwise; FinanceBench = `oracle_gold`, labeled, no retrieval claims.
- Schema v2: unit = dimension only, scale = magnitude only; `source_quote`
  per operand; compound tokens deprecated (legacy normalizer re-scores old rows).
- Gate: `gate_v7_frozen.json` — L2 logistic on 14 conflict features,
  escalate when P(RESCUE) − 1.5·P(HARM) > θ; hard rules incl.
  agree-but-both-unsupported. Tie-break S8b: schema-valid > evidence-supported
  > confidence > A (`selection_rule_fired` logged).

## Systems (all required)

single_rag, self_check, self_consistency_k3 (Smit et al. baseline),
confidence_only_routing (FrugalGPT baseline), random_budget_matched,
full_arbitration, confab (per family), cross_family_confab
(+ arbitrator-family swap on the escalated subset if any cross-family claim
ships; arbitrator-preference table mandatory; 50-row both-order swap check).

## Metrics

Decomposition triplet everywhere: numeric_accuracy, evidence_supported_rate,
P(supported | numeric_correct). Abstention dual reporting (answered-only and
abstain=wrong). oracle_capture, ICER vs single RAG, order_swap_rate,
arbitrator-preference table, escalation rate, tokens, p95 latency.
Paired McNemar + Holm + bootstrap CIs; CPSC null-on-zero.
`automatic_supported_correct_screen ≠ final truth` — manual audit is final.

## Audit

Blinded (`--blind`: system/family stripped to a join-key file, shuffled),
FULL evidence pack shown (the pilot's truncated preview produced false
RETRIEVAL_MISS labels — never truncate again), 200 stratified test rows
(strata include support_tier=scan_pack and formula-warning rows), second
annotator ≥50 rows, report κ. Auto–manual agreement re-certified on test rows.

## GO / NO-GO (v7 §11)

- **E1 GO:** regression + held-out bars above. No live spend before this.
- **E2 GO:** retrieval regime frozen by unconditional paired evidence, n≥300.
- **E4 GO:** dev oracle-capture ≥0.5 at escalation ∈ [0.20, 0.45]; gate above
  random and confidence-only on the dev curve.
- **Paper P GO:** test — within 5-pt non-inferiority of full arbitration
  (paired, Holm) AND ≥25% token savings AND above both budget-matched
  baselines AND audited rescues real / harms ≤2%.
- **Demotion (pre-committed):** if the gate loses to confidence-only on test,
  the paper is "finance-aware gating does not beat confidence routing; here is
  why" — audit-backed, still submitted.

## Forbidden

Any evaluator-v1 number; tuning on the 40-row audit set and certifying on it;
mid-run prompt/gate/evaluator edits (any change restarts that system's run);
gold_program/gold_evidence in any prompt or retrieval index; FinQA-30 live
rows in comparison tables; key identities or throughput tricks in methodology.

## Limitations section (mandatory)

Contamination paragraph (FinQA predates model cutoffs; paired design),
oracle_gold scope on FinanceBench, single-annotator strata if any,
verbalized-confidence caveat, dense-vs-MoE cost-unit caveat (tokens primary),
and the evaluator v1→v2 measurement story (reported as a finding, not buried).
