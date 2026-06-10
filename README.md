# CONFAB EMNLP 2026 Experiment Package

CONFAB is a cost-gated arbitration pipeline for financial document QA. This
package implements the revised Llama + Qwen model-family evaluation plan with
NVIDIA NIM-only live inference and a mock mode for local smoke tests.

## What is implemented

- Public-data adapters for FinanceBench, FinQA, and ConvFinQA.
- NIM model-family config for Llama and Qwen.
- Same-family systems:
  - single RAG
  - single RAG + self-check
  - full arbitration
  - random budget-matched arbitration
  - CONFAB selective arbitration
- Cross-family CONFAB:
  - Llama answerer + Qwen answerer
  - configurable Llama/Qwen arbitrator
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
