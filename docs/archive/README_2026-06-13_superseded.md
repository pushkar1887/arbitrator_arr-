# CONFAB EMNLP 2026 Experiment Package

CONFAB is an **evidence-aware, cost-gated arbitration** pipeline for financial
document QA. Two cheap answerers run per query; an expensive arbitrator is
invoked **only when a learned, finance-aware gate predicts arbitration will
rescue the answer**; every answer is proven with operand-level evidence and
scored by a human-certified automatic evaluator. Llama + Qwen via NVIDIA NIM,
with a mock mode for local smoke tests.

The research question is not *"does arbitration help"* but *"when is arbitration
worth paying for"* — a routing/cascade question (FrugalGPT/RouteLLM lineage)
specialized with finance-aware evidence signals.

## Status (2026-06-13)

- **Evaluator** `evaluator_v3_2_qualitative_certified` — frozen. Blinded human
  certification: numeric round-3 agreement **0.975** (FN 0.0); qualitative-path
  Check B agreement **0.867**. The automatic evaluator is a certified *screen*;
  manual audit is final for headline numbers.
- **Gate** `configs/gate_v7_frozen.json` — counterfactual L2-logistic, frozen at
  **θ=0.060** (dev escalation 0.39, oracle-capture 0.82, net utility +12.5).
- **Datasets** — FinQA (`retrieved_bm25`, primary) and FinanceBench
  (`oracle_gold`, secondary/diagnostic). Test splits are **leakage-verified**:
  FinQA-500 and FinanceBench-100 have zero instance overlap with the gate-fit
  dev rows.
- **Dev pilot finding (locks the framing):** evidence-aware gating's value is
  *conditional on confidence calibration*. On extractive FinQA (ceiling effect)
  all routers tie — the gate is a **cost** win over full arbitration. On
  multi-step FinanceBench, errors are confident and correlated, confidence-only
  routing never escalates, and the gate's evidence features earn an **accuracy**
  win. Cross-family is a demoted **diagnostic**, not a positive result.
- **158 regression tests green.** Each audited bug class is pinned as a test.

See `docs/PAPER_BLUEPRINT.md` for the full reasoning, claims, and citations, and
`docs/FROZEN_CONFAB_EXPERIMENT_PROTOCOL.md` for the co-author protocol.

## Architecture and flow

```
question
   │
   ▼
evidence selection (regime-controlled: BM25 top-8  |  oracle_gold)
   │
   ▼
┌─────────────────────── CONFAB decision layer ───────────────────────┐
│  answerer A (persona: forensic) ─┐                                   │
│                                  ├─► 14 conflict features + 8 hard   │
│  answerer B (persona: portfolio)─┘   rules ─► frozen logistic gate   │
│        (cross-family arm: A=Llama, B=Qwen)   P(rescue)−1.5·P(harm)>θ │
│                                            │                         │
│                    ┌───────────────────────┴──────────────────────┐ │
│             no escalation                                escalation  │
│                    │                                          │      │
│       deterministic selection (S8b:                      arbitrator  │
│       non-abstain > schema-valid >                   (re-verifies     │
│       evidence-supported > confidence)                operands; A/B   │
│                    │                                  order random)   │
│                    └──────────────────┬───────────────────┘          │
└───────────────────────────────────────┼─────────────────────────────┘
                                         ▼
              canonical finance answer  (value, unit, scale, period,
              formula, operands each with a verbatim source_quote,
              evidence_ids)
                                         ▼
              supported-correctness screen (certified evaluator v3_2)
                 = value ∧ unit ∧ period ∧ evidence_supported ∧ ¬calc-inconsistent
              computed answer is supported ⟺ operands grounded ∧ calc consistent
                                         ▼
              metrics + audit sampling + (manual audit = final truth)
```

Every answer object — answerers, self-check, and arbitrator alike — is the
**same canonical JSON schema**, so the gate, the selector, and the evaluator all
operate on identical structure. Cost model: with `r = T_arb/T_A ∈ [1.5, 2.0]`
and escalation rate `e`, `CONFAB = (2 + e·r)·T_A` vs `full-arb = (2 + r)·T_A`;
savings vs full = `(1−e)·r/(2+r)`.

The deterministic-recompute path (extract operands → compute in code) is kept as
an **offline ablation only**, not a system component: on this data it matches the
model's stated value (stated↔formula consistency is already 0.73–0.92), because
the bottleneck is operation *planning*, not arithmetic *execution*.

## What is implemented

- Public-data adapters for FinanceBench and FinQA (ConvFinQA: future work).
- NIM model-family config for Llama and Qwen.
- Same-family systems (the baseline ladder + the system):
  - `single_rag` (floor)
  - `self_check` (intra-model verification)
  - `self_consistency_k3` (sampling baseline)
  - `confidence_only_routing` (the cascade baseline CONFAB must beat)
  - `random_budget_matched` (selectivity floor)
  - `full_arbitration` (quality ceiling + counterfactual label source)
  - `confab` (the system: persona A/B → conflict features → frozen gate)
- Cross-family arm (diagnostic):
  - `cross_family_confab` / `cross_family_full_arbitration`
  - Llama answerer + Qwen answerer, configurable Llama/Qwen arbitrator
  - position-bias (ab_order randomization) and self-preference (arbitrator swap) controls
- Metrics:
  - automatic supported-correctness screen (not final truth)
  - numeric accuracy
  - finance scale/unit/period/operation diagnostics
  - evidence ID validity, claim coverage, unsupported reasons, and calculation consistency
  - evidence-supported correctness
  - prompt/completion/total token accounting
  - p95 latency
  - token and latency accounting
  - escalation rate
  - cost per supported-correct screen
  - token savings vs full arbitration
  - arbitration outcome taxonomy: rescue, harm, both-wrong failure, and unclear/noise.
  - complementarity, stratified calibration, paired tests, cost deltas, and Holm-corrected p-values.
- Manual-audit-gated pilot go/no-go report generation.
- Manual audit queue generation for provenance and unsupported-claim labels.
- Threshold sweep orchestration.
- Paper table and SVG figure generation.

The frozen co-author protocol is in
`docs/FROZEN_CONFAB_EXPERIMENT_PROTOCOL.md`.

## Quick smoke test

Run from this directory or the repository root:

```powershell
python confab_emnlp2026/scripts/run_confab_experiment.py `
  --config confab_emnlp2026/configs/confab_pilot_config.json `
  --input confab_emnlp2026/data/smoke/smoke_financebench.jsonl `
  --out confab_emnlp2026/outputs/smoke/results.jsonl `
  --systems single_rag,self_check,full_arbitration,random_budget_matched,confab,cross_family_confab `
  --families llama,qwen `
  --threshold_profile balanced `
  --evidence_regime retrieved_bm25 `
  --retriever_top_k 3 `
  --protocol_version smoke_v2 `
  --mock `
  --limit 3

python confab_emnlp2026/scripts/evaluate_confab_outputs.py `
  --input confab_emnlp2026/outputs/smoke/results.jsonl `
  --out_dir confab_emnlp2026/outputs/smoke/eval

python confab_emnlp2026/scripts/make_go_no_go_report.py `
  --summary confab_emnlp2026/outputs/smoke/eval/summary.json `
  --config confab_emnlp2026/configs/confab_pilot_config.json `
  --out confab_emnlp2026/outputs/smoke/go_no_go.md

python confab_emnlp2026/scripts/make_paper_artifacts.py `
  --summary confab_emnlp2026/outputs/smoke/eval/summary.json `
  --out_dir confab_emnlp2026/outputs/smoke/paper_artifacts
```

## Live NVIDIA NIM run

Set at least one API key:

```powershell
$env:NVIDIA_API_KEY="..."
```

The scripts also search for `NVIDIA_API_KEYS`,
`NVIDIA_API_KEY_A1..A10`, and `NVIDIA_API_KEY_B1..B10`, matching the
existing Kaggle workflow in this repository.

Then run the same commands without `--mock`. Keep pilot runs small until JSON
stability and rate limits are confirmed.

## Main files

- `configs/confab_pilot_config.json`: locked pilot model/system/metric config.
- `configs/confab_main_config.json`: larger main-experiment config.
- `scripts/prepare_public_data.py`: normalizes public datasets into JSONL.
- `scripts/run_confab_experiment.py`: runs live or mock systems.
- `scripts/evaluate_confab_outputs.py`: computes automatic metrics and tables.
- `scripts/build_manual_audit_queue.py`: creates human audit CSVs.
- `scripts/make_go_no_go_report.py`: applies the pilot go/no-go criteria.
- `scripts/run_threshold_sweep.py`: runs conservative/balanced/aggressive CONFAB sweeps.
- `scripts/make_paper_artifacts.py`: emits paper tables and simple SVG figures.
- `docs/KAGGLE_CONFAB_RUNBOOK.md`: Kaggle execution cells and commands.
- `docs/PAPER_BLUEPRINT.md`: abstract, intro, methods, experiments skeleton.
