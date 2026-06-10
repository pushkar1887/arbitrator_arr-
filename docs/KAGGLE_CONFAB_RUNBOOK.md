# Kaggle Runbook: CONFAB Llama + Qwen Pilot

## 1. Secrets

Add one or more Kaggle secrets:

- `NVIDIA_API_KEY`
- or `NVIDIA_API_KEY_A1` through `NVIDIA_API_KEY_A10`
- or `NVIDIA_API_KEY_B1` through `NVIDIA_API_KEY_B10`

The runner also accepts comma-separated `NVIDIA_API_KEYS`.

## 2. Normalize data

Upload raw FinanceBench, FinQA, and ConvFinQA files into
`/kaggle/input/confab-raw/`.

```bash
python confab_emnlp2026/scripts/prepare_public_data.py \
  --dataset financebench \
  --input /kaggle/input/confab-raw/financebench.csv \
  --out /kaggle/working/confab_data/financebench.jsonl \
  --split pilot \
  --limit 50

python confab_emnlp2026/scripts/prepare_public_data.py \
  --dataset finqa \
  --input /kaggle/input/confab-raw/finqa_test.json \
  --out /kaggle/working/confab_data/finqa.jsonl \
  --split pilot \
  --limit 100
```

## 3. Run pilot systems

```bash
python confab_emnlp2026/scripts/run_confab_experiment.py \
  --config confab_emnlp2026/configs/confab_pilot_config.json \
  --input /kaggle/working/confab_data/financebench.jsonl \
  --out /kaggle/working/confab_outputs/financebench_pilot.jsonl \
  --systems single_rag,self_check,full_arbitration,random_budget_matched,confab,cross_family_confab \
  --families llama,qwen \
  --threshold_profile balanced \
  --evidence_regime retrieved_bm25 \
  --retriever_top_k 6 \
  --protocol_version pilot_v2_public_retrieval \
  --split pilot \
  --resume
```

Repeat for FinQA and ConvFinQA. Use `--limit` for quick shakedowns.

## 4. Evaluate

```bash
python confab_emnlp2026/scripts/evaluate_confab_outputs.py \
  --input /kaggle/working/confab_outputs/financebench_pilot.jsonl \
  --out_dir /kaggle/working/confab_eval/financebench

python confab_emnlp2026/scripts/make_go_no_go_report.py \
  --summary /kaggle/working/confab_eval/financebench/summary.json \
  --config confab_emnlp2026/configs/confab_pilot_config.json \
  --out /kaggle/working/confab_eval/financebench/go_no_go.md
```

The go/no-go report is manual-audit gated. It should remain NO-GO until the
manual audit CSV has been labeled and passed back to
`evaluate_confab_outputs.py --manual_audit`.

## 5. Manual audit queue

```bash
python confab_emnlp2026/scripts/build_manual_audit_queue.py \
  --input /kaggle/working/confab_outputs/financebench_pilot.jsonl \
  --out /kaggle/working/confab_eval/financebench/manual_audit_queue.csv \
  --max_rows 120
```

## 6. Threshold sweep after pilot GO

```bash
python confab_emnlp2026/scripts/run_threshold_sweep.py \
  --config confab_emnlp2026/configs/confab_pilot_config.json \
  --input /kaggle/working/confab_data/financebench.jsonl \
  --out /kaggle/working/confab_outputs/financebench_threshold_sweep.jsonl \
  --systems confab,cross_family_confab \
  --families llama,qwen \
  --profiles conservative,balanced,aggressive \
  --evidence_regime retrieved_bm25 \
  --retriever_top_k 6 \
  --protocol_version pilot_v2_public_retrieval_sweep \
  --split pilot \
  --resume
```

## 7. Paper artifacts

```bash
python confab_emnlp2026/scripts/make_paper_artifacts.py \
  --summary /kaggle/working/confab_eval/financebench/summary.json \
  --out_dir /kaggle/working/confab_eval/financebench/paper_artifacts
```
