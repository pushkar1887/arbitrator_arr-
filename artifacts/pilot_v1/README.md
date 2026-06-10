# Pilot v1 artifacts (rescued 2026-06-11)

Read-only evidence from the v1–v5-era pilot runs, rescued verbatim from
`D:\emnlp_indus\.codex_tmp\` on 2026-06-11. These files are the physical basis
of the v7 plan's knowledge base (K1–K7) and the evaluator-v2 regression /
held-out material. **Do not edit anything in this tree.** Integrity is pinned
in `MANIFEST.sha256.csv`.

Key items:

- `results_zip_analysis/diagnostic_40_manual_audited.csv` — the 40-row manual
  audit with `error_category` labels (E1 regression set; the v7 plan's
  "30/36 actually supported-correct" fact comes from here).
- `results_zip_analysis/diagnostic_40_value_correct_but_unsupported.csv` —
  the sampled numeric-correct-but-unsupported stratum before labeling.
- `results_zip_eval_run/confab_runs/finqa_retrieved_bm25_frozen_v3_balanced/`
  — full FinQA pilot logs (`dataset_eval_v2/rescored_results.jsonl`, ~40 MB)
  used for evaluator re-scoring and the held-out audit sample.
- `phase_b_30_live/`, `phase_c_old_bm25_30/`, `phase_c_table_bm25_30/` —
  Phase B/C live FinQA-30 runs (old BM25 vs hybrid-safe paired evidence).
- `phase_c_diagnosis/` — Phase C paired old-vs-hybrid diagnostics.
- Mock smokes (`*_mock*`, `confab_upgrade_smoke/`) — engineering smoke
  evidence only; never citable in comparisons.

Rules (v7):

- Numbers produced by **evaluator v1** in these logs are void for the paper;
  rows must be re-scored with evaluator v2.
- FinQA-30 live runs are smoke tests; they are barred from comparison tables.
- The 40 audited rows are the evaluator's **tuning set**; certification
  requires a fresh held-out audit (40 new rows).
