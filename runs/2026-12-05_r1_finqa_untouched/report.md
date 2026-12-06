# R1 confirmation run: FinQA

**Status: complete (2026-12-06).** Registered run R1 under pre-registration `prereg-v1` with Amendment 1 (`prereg-v1.1`, D21). This report covers what ran and how; it holds no accuracy or hypothesis result. Those come from C1 (`runs/2026-12-06_c1_confirmatory/`).

## What ran

- **Input:** `data/derived/finqa_r1_in_scope.jsonl (1,158 in-scope untouched items: official test 1,025 + dev 133)`; `--split test (run keys carry each item's own split: 1,025 test, 133 dev)`; exclusion list `data/derived/used_item_ids.csv`; BM25 retrieval, top 8.
- **Config:** `configs/r1_v1_1_config.json` (inherits the pinned pilot config, replaces only `model_families`); gate `configs/gate_v7_frozen.json`.
- **Models (NVIDIA NIM free tier; ids carry no version, the run date pins the served model):**
  - `nemotron`: `nvidia/nemotron-3.5-super-vl-120b-a12b`, personas and arbitrator.
  - `minimax`: `minimaxai/minimax-m3.1-flash`, personas and arbitrator.
  - `w2s`: personas `nvidia/nemotron-3.5-lightning-30b-a3b`, arbitrator `nvidia/nemotron-3-ultra-550b-a55b` (thinking on).
  - `ultra`: `nvidia/nemotron-3-ultra-550b-a55b` alone (thinking on).
- **Decoding:** answerer, arbitrator and self-check at temperature 0 (`max_tokens` 1,024 / 1,536 / 1,024); self-consistency k = 5 at temperature 0.7. Thinking off for personas and same-tier arbitrators.

| File | Systems | Run keys (final) | Raw rows | API cache entries | Size |
|---|---|---|---|---|---|
| `results_primary.jsonl` | 9 systems × {nemotron, minimax} (cross-family arms once): 16 system-family arms | 18,528 = 16 × 1,158 | 18,593 | 25,457 | 1,140 MB |
| `results_w2s.jsonl` | `single_rag`, `full_arbitration` | 2,316 = 2 × 1,158 | 2,316 | 4,693 | 145 MB |
| `results_ultra.jsonl` | `single_rag` | 1,158 | 1,158 | 1,182 | 43 MB |

Each `results_*.final.jsonl` holds one row per run key (`tools/finalize_run.py`; summary in `*.final.summary.json`): 0 keys still failed. The primary raw file has 65 repeated keys: the 64 `TimeoutError` rows of the 19:29 relaunch (D22 iv) plus one duplicate clean row, each superseded by a clean re-run row.

## Timeline (IST)

| When | Event | Log |
|---|---|---|
| Dec 5 19:24 | all six processes launched | `results_*.log` |
| Dec 5 19:29 | primaries restarted in system-major order (`--task_order system_major`) | `results_primary.resume1.log` |
| Dec 5 19:38–19:40 | primaries stalled on compounding key cooldowns, 64 failed rows each; relaunched with the AIMD key pool (`--key_rpm 40 --key_adaptive --key_cooldown_max_s 60`, commit b365c97) | `results_primary.resume2.log` |
| Dec 5 20:54 / 21:15 | `ultra` / `w2s` complete, 0 failed rows | |
| Dec 5 23:50 | primaries killed with the Claude session; every arm complete except self-consistency (279 of 2,316 rows) | |
| Dec 6 14:44–15:31 | resume through WMI; killed again by a console control event after 610 self-consistency rows | `results_primary.resume3.log` |
| Dec 6 15:34–16:57 | consoleless resume under a supervisor; last 1,427 self-consistency rows; normal exit | `results_primary.resume4.log` |

All 14 non-self-consistency primary arms (every system any hypothesis test reads) were generated on Dec 5. Self-consistency (exploratory, Amendment 1) spans Dec 5–6. Payloads, decoding, run keys and cache keys never changed across resumes; only pacing and process launch did (Log L-2026-12-05-05, -06, L-2026-12-06-01).

## Throughput and keys

- 6 of the 24 NIM keys answered; the other 18 return 403 and the pool disables them.
- Observed ceiling about 30 calls per minute per key across all processes (about 180 per minute in total). Adding workers or processes did not raise it.
- The secondaries (old client, `--key_rpm 600`) ran about 105 rows per minute between them. Under AIMD the primaries settled at a summed rate of 38–59 calls per minute per process while the secondaries ran, and about 12.7 self-consistency rows per minute per process on Dec 6.

## Meaning

R1 is complete for both primary datasets and both secondary arms, inside Amendment 1. C1 reads `results_primary.final.jsonl`; the secondaries feed the exploratory strong-baseline comparison.
