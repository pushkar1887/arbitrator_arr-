# Kaggle Runbook — CONFAB v7 (E0–E6)

Kaggle sessions cap at ~12 h. The run design assumes interruption: every row is
resumable (`--resume` via run_key), every API response is cached
(`--cache_file`), and work is sharded by dataset x system group so no single
session carries the whole main run. **A killed session costs nothing but the
time since the last cache append.**

## 1. Secrets (20-key pool)

Add Kaggle secrets named:

- `NVIDIA_API_KEY_A1` … `NVIDIA_API_KEY_A10`
- `NVIDIA_API_KEY_B1` … `NVIDIA_API_KEY_B10`
- (also accepted: `NVIDIA_API_KEY`, comma-separated `NVIDIA_API_KEYS`, or
  `--api_key_file keys.txt` with one key per line)

The pool gives each key a request budget (`--key_rpm`, default 2 req/min/key →
~40 req/min pooled across 20 keys) and cools down keys that return 429/5xx.
Key identities are logged locally only — never in paper artifacts.

## 2. Data normalization (E0 — once, output becomes a Kaggle Dataset)

```bash
python confab_26/scripts/prepare_public_data.py \
  --dataset finqa \
  --input /kaggle/input/confab-raw/finqa_dev.json \
  --out /kaggle/working/confab_data/finqa_dev.jsonl \
  --split dev

python confab_26/scripts/prepare_public_data.py \
  --dataset finqa \
  --input /kaggle/input/confab-raw/finqa_test.json \
  --out /kaggle/working/confab_data/finqa_test.jsonl \
  --split test --limit 500 --sample_seed 13
```

The E0 format carries `gold_program`, `gold_answer_numeric`, `gold_answer_string`,
`gold_evidence` (from `gold_inds`, with stable `text_i`/`table_j` line ids in
`documents`), and `gold_operands`. These are offline-only fields — they never
enter prompts or retrieval.

## 3. E2 offline retrieval adjudication (zero API cost — run locally or on Kaggle CPU)

```bash
python confab_26/scripts/evaluate_retrieval_only.py \
  --input /kaggle/working/confab_data/finqa_dev.jsonl \
  --out_dir /kaggle/working/retrieval_eval --top_k 8 --limit 300
```

Decision per v7 §6: old BM25 `all_operands_present@8 ≥ 0.85` → freeze old BM25.
Note: FinQA contexts produce only ~2–6 chunks at the pilot chunking, so top-8
covers the whole document; report the reduced-k ablation (`--top_k 2`) for the
hybrid comparison.

## 4. E4 dev counterfactual pass (~1.5k calls, one session)

```bash
python confab_26/scripts/run_confab_experiment.py \
  --config confab_26/configs/confab_pilot_config.json \
  --input /kaggle/working/confab_data/finqa_dev.jsonl \
  --out /kaggle/working/runs/dev_full_arb.jsonl \
  --cache_file /kaggle/working/runs/dev_full_arb.jsonl.cache.jsonl \
  --systems full_arbitration --families llama,qwen \
  --threshold_profile balanced --evidence_regime retrieved_bm25 \
  --retriever_top_k 6 --protocol_version dev_counterfactual_v7 \
  --split dev --workers 8 --resume --limit 200

python confab_26/scripts/build_gate_counterfactuals.py \
  --input /kaggle/working/runs/dev_full_arb.jsonl \
  --out_dir /kaggle/working/gate_dev --fit \
  --gate_out confab_26/configs/gate_v7_frozen.json
```

Freeze `gate_v7_frozen.json` (commit/tag it) BEFORE any test-split call. Add to
the run config: `"gate": {"file": "gate_v7_frozen.json"}` so confab systems use
the logistic gate.

## 5. E5 main run — sharded sessions

Shard by dataset x system group; each shard is one notebook session with its
own output + cache file. Suggested shards (FinQA-test 500, both families):

| shard | systems | est. calls |
|---|---|---|
| S1 | single_rag,self_check | ~3k |
| S2 | self_consistency_k3 | ~3k |
| S3 | confidence_only_routing,random_budget_matched | ~5k |
| S4 | full_arbitration | ~3k |
| S5 | confab,cross_family_confab | ~4k |

```bash
python confab_26/scripts/run_confab_experiment.py \
  --config confab_26/configs/confab_pilot_config.json \
  --input /kaggle/working/confab_data/finqa_test.jsonl \
  --out /kaggle/working/runs/test_S5.jsonl \
  --cache_file /kaggle/working/runs/test_S5.jsonl.cache.jsonl \
  --systems confab,cross_family_confab --families llama,qwen \
  --threshold_profile balanced --evidence_regime retrieved_bm25 \
  --retriever_top_k 6 --protocol_version main_v7 --split test \
  --workers 8 --resume
```

**Between sessions:** snapshot `/kaggle/working/runs/` (outputs + cache files)
into a Kaggle Dataset version; the next session copies them back before
resuming. `--resume` skips completed run_keys; the cache makes any re-issued
call free.

**Swap-rate check (50 rows, both orders, escalated subset):** rerun a 50-row
slice with `--force_ab_order ab` and `--force_ab_order ba`; the evaluation
reports `order_swap_rate`.

## 6. Evaluate + audit queue (CPU only)

```bash
python confab_26/scripts/evaluate_confab_outputs.py \
  --input /kaggle/working/runs/test_ALL.jsonl \
  --out_dir /kaggle/working/eval/test

python confab_26/scripts/build_manual_audit_queue.py \
  --input /kaggle/working/runs/test_ALL.jsonl \
  --out /kaggle/working/eval/test/manual_audit_queue.csv \
  --max_rows 200 --blind
```

The audit queue is **blinded** (`--blind` strips system/family columns; the join
key restores them after labeling) and shows the FULL evidence pack — the pilot
audit's truncated preview produced false RETRIEVAL_MISS labels
(see tests/test_evaluator_regression.py).

## 7. Wall-clock budget

~17k calls at a pooled 40 req/min ≈ 7 h — fits one session per shard with slack.
If a shard stalls (keys cooling down), kill it, snapshot, resume in a fresh
session: the cache guarantees zero lost work.
