"""Reversible restructure of the CONFAB research workspace (D:\\emnlp_indus).

Dry run is the default. Nothing is ever deleted and nothing is ever overwritten:

    python -I tools/restructure_workspace.py --workspace D:\\emnlp_indus            # print the plan
    python -I tools/restructure_workspace.py --workspace D:\\emnlp_indus --apply    # execute + manifest
    python -I tools/restructure_workspace.py --undo D:\\emnlp_indus\\archive\\restructure\\<manifest>.jsonl

Rules
- Moves only. Byte-identical duplicates are moved to archive/duplicates/, not deleted.
- A destination that already exists aborts the whole plan before anything moves.
- Every completed operation is appended to the manifest immediately (write-ahead),
  so a crash mid-run can still be undone exactly.
- Files outside the workspace (~/Downloads) are copied, never moved.
- Plaintext API keys leave the workspace for ~/.secrets/confab/.
- After --apply, the four run inputs pinned by Stage A's INPUT_MANIFEST_BEFORE.csv
  are re-hashed at their new paths; any mismatch is reported as a failure.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
SECRETS = HOME / ".secrets" / "confab"
DOWNLOADS = HOME / "Downloads"

# (source relative to workspace, destination relative to workspace, why)
MOVES: list[tuple[str, str, str]] = [
    # ---------------- runs: immutable experiment outputs, named <first-date>_<what> --------------
    ("New folder/.codex_tmp", "runs/2026-06-07_pilot_phase_runs", "16 pilot/phase-B/phase-C runs; provenance of artifacts/pilot_v1"),
    ("connfab_down/results (3).jsonl", "runs/2026-06-08_kaggle_pilot/results_3.jsonl", "Kaggle pilot outputs"),
    ("connfab_down/results (4).jsonl", "runs/2026-06-08_kaggle_pilot/results_4.jsonl", "Kaggle pilot outputs (39 MB)"),
    ("connfab_down/smoke_results.jsonl", "runs/2026-06-08_kaggle_pilot/smoke_results.jsonl", "Kaggle smoke outputs"),
    ("connfab_down/summary.json", "runs/2026-06-08_kaggle_pilot/summary.json", "Kaggle pilot evaluator summary"),
    ("New folder/confab_runs_v7_clean", "runs/2026-06-11_v7_clean_certification", "evaluator certification rounds + prepilot failure risk"),
    ("New folder/confab_runs_pilot_clean", "runs/2026-06-13_pilot_clean", "clean pilot, all systems"),
    ("New folder/confab_runs_v8_dev", "runs/2026-06-13_v8_dev_gate_fit", "full-arbitration dev rows used to fit gate_v7_frozen.json"),
    ("New folder/confab_runs_final", "runs/2026-06-14_final_test", "FinQA-500 + FinanceBench-100 test runs (headline numbers)"),
    ("confab_stage_a_20260906", "runs/2026-09-06_stage_a_repair", "Stage A zero-call scientific repair + G1 gate"),
    # ---------------- data: public datasets (raw) and derived files ---------------------------
    ("New folder/datasets/FinQA", "data/raw/finqa", "FinQA public release"),
    ("New folder/datasets/financebench", "data/raw/financebench", "FinanceBench open-source 150 + document info"),
    ("connfab_down/finqa_pilot_normalized.jsonl", "data/derived/finqa_pilot_normalized.jsonl", "normalized pilot input"),
    ("connfab_down/financebench_sample_150.csv", "data/derived/financebench_sample_150.csv", "FinanceBench 150 as CSV"),
    # ---------------- audit: human labels = ground truth ----------------------------------------
    ("connfab_down/dataset_manual_audit_queue.csv", "audit/2026-06-08_diagnostic_40/dataset_manual_audit_queue.csv", "diagnostic audit queue"),
    ("connfab_down/diagnostic_40_manual_audit_summary.md", "audit/2026-06-08_diagnostic_40/summary.md", "diagnostic audit summary"),
    ("connfab_down/heldout_40_strict_blind_round2_labeled.csv", "audit/2026-06-12_heldout_40_round2/labeled.csv", "round-2 strict blind labels"),
    ("connfab_down/heldout_40_strict_blind_round2_prefilled.csv", "audit/2026-06-12_heldout_40_round2/prefilled.csv", "round-2 prefilled sheet"),
    ("connfab_down/heldout_40_strict_blind_round2_summary.md", "audit/2026-06-12_heldout_40_round2/summary.md", "round-2 summary"),
    ("connfab_down/heldout_40_plus_preview_reaudit_strict_blind_labeled.csv", "audit/2026-06-12_preview_reaudit_58/labeled.csv", "preview re-audit labels"),
    ("connfab_down/heldout_40_plus_preview_reaudit_strict_blind_summary.md", "audit/2026-06-12_preview_reaudit_58/summary.md", "preview re-audit summary"),
    ("connfab_down/heldout_40_round3_strict_blind_labeled.csv", "audit/2026-06-12_heldout_40_round3_certification/labeled.csv", "round-3 certification labels (fresh items)"),
    ("connfab_down/check_b_15_qualitative_blind_labeled.csv", "audit/2026-06-13_check_b_15_qualitative/labeled.csv", "qualitative Check B labels"),
    ("connfab_down/check_b_15_qualitative_blind_v2qual_labeled.csv", "audit/2026-06-13_check_b_15_qualitative/labeled_v2qual.csv", "qualitative Check B, v2qual rescore"),
    ("connfab_down/check_b_15_qualitative_blind_summary.md", "audit/2026-06-13_check_b_15_qualitative/summary.md", "qualitative Check B summary"),
    # ---------------- paper ---------------------------------------------------------------------
    ("New folder/confab_acl_structure_rewrite.tex", "paper/drafts_2026-06_emnlp_industry/confab_acl_structure_rewrite.tex", "June draft"),
    ("New folder/confab_emnlp_polished.tex", "paper/drafts_2026-06_emnlp_industry/confab_emnlp_polished.tex", "June draft"),
    ("New folder/confab_emnlp_format_fixed.tex", "paper/drafts_2026-06_emnlp_industry/confab_emnlp_format_fixed.tex", "June draft (latest)"),
    ("Claude consultation/pushkar_arr_industry_extracted.txt", "paper/submitted_2026_arr_industry/arr_industry_extracted.txt", "text of the submitted ARR industry PDF"),
    ("tmp/proposed-main-results-table-preview.html", "paper/figure_drafts/proposed_main_results_table_preview.html", "table mock-up"),
    ("tmp/pdfs", "paper/figure_drafts/table_audit_pngs", "table audit images"),
    # ---------------- literature ----------------------------------------------------------------
    ("New folder/papers", "literature/pdfs", "28 related-work PDFs"),
    (".codex_tmp/cascade_2604.12262.pdf", "literature/pdfs/cascade_2604.12262.pdf", "related-work PDF"),
    (".codex_tmp/parmar_2606.02866.pdf", "literature/pdfs/parmar_2606.02866.pdf", "related-work PDF"),
    (".codex_tmp/ucci_2605.18796.pdf", "literature/pdfs/ucci_2605.18796.pdf", "related-work PDF"),
    (".codex_tmp/wynn_2509.05396.pdf", "literature/pdfs/wynn_2509.05396.pdf", "related-work PDF"),
    ("New folder/.noteweave", "literature/notes_2026-06_noteweave", "June routing-literature session notes"),
    ("limitations_sections.md", "literature/limitations_sections_2026-11-28.md", "limitations of 26 cited papers"),
    # ---------------- notebooks -----------------------------------------------------------------
    ("connfab_down/CONFAB_Kaggle_Official_Datasets_Runner.ipynb", "notebooks/2026-06-07_kaggle_official_datasets_runner.ipynb", "Kaggle runner"),
    ("connfab_down/notebooka5a37fad32.ipynb", "notebooks/2026-06-07_kaggle_notebook_a5a37fad32.ipynb", "Kaggle notebook"),
    ("connfab_down/emnlp-ind (2).ipynb", "notebooks/2026-06-07_kaggle_emnlp_ind_v2.ipynb", "Kaggle notebook"),
    ("connfab_down/emnlp-ind-rep2.ipynb", "notebooks/2026-06-08_kaggle_emnlp_ind_rep2.ipynb", "Kaggle notebook"),
    # ---------------- archive: superseded documents (merged verbatim into CONFAB_MASTER.md) ----
    ("New folder/PLAN (1).md", "archive/docs/2026-06_plans/plan_v1_initial.md", "June plan v1"),
    ("connfab_down/PLAN_CONFAB_IMPLEMENTED_v2.md", "archive/docs/2026-06_plans/plan_v2_implemented.md", "June plan v2"),
    ("connfab_down/CONFAB_Latest_Plan_v3_EMNLP_Industry.docx", "archive/docs/2026-06_plans/plan_v3_emnlp_industry.docx", "June plan v3 (docx)"),
    ("connfab_down/CONFAB_Updated_Complete_Plan_v4_Current.md", "archive/docs/2026-06_plans/plan_v4_updated_complete.md", "June plan v4"),
    ("connfab_down/CONFAB_Technical_Complete_Plan_v5.md", "archive/docs/2026-06_plans/plan_v5_technical_complete.md", "June plan v5"),
    ("connfab_down/CONFAB_Technical_Plan_v6.md", "archive/docs/2026-06_plans/plan_v6_technical.md", "June plan v6"),
    ("connfab_down/CONFAB_Technical_Plan_v7_PaperP.md", "archive/docs/2026-06_plans/plan_v7_paper_p.md", "June plan v7"),
    ("connfab_down/CONFAB_Final_End_to_End_System_Plan_v8.md", "archive/docs/2026-06_plans/plan_v8_final_end_to_end_system.md", "June plan v8"),
    ("CONFAB_AUDIT_2026-09-02.md", "archive/docs/2026-09_main_track/CONFAB_AUDIT_2026-09-02.md", "September audit"),
    ("CONFAB_MAIN_TRACK_ROADMAP.md", "archive/docs/2026-09_main_track/CONFAB_MAIN_TRACK_ROADMAP.md", "September roadmap"),
    ("CONFAB_GAP_ANALYSIS_AND_EXPERIMENT_GUIDE.md", "archive/docs/2026-09_main_track/CONFAB_GAP_ANALYSIS_AND_EXPERIMENT_GUIDE.md", "September gap analysis"),
    ("CONFAB_GAP_SOLUTIONS_AND_FINAL_DESIGN.md", "archive/docs/2026-09_main_track/CONFAB_GAP_SOLUTIONS_AND_FINAL_DESIGN.md", "September gap solutions"),
    ("CONFAB_MAIN_TRACK_EVIDENCE_LEDGER.md", "archive/docs/2026-09_main_track/CONFAB_MAIN_TRACK_EVIDENCE_LEDGER.md", "September evidence ledger"),
    ("Claude consultation/CLAUDE_MAIN_TRACK_CONSULTATION_PROMPT.md", "archive/docs/2026-09_main_track/consultation/CLAUDE_MAIN_TRACK_CONSULTATION_PROMPT.md", "consultation prompt"),
    ("Claude consultation/CLAUDE_OPUS_MAIN_TRACK_CONSULTATION.md", "archive/docs/2026-09_main_track/consultation/CLAUDE_OPUS_MAIN_TRACK_CONSULTATION.md", "consultation answer"),
    ("Claude consultation/CLAUDE_CONSULTATION_ADJUDICATION.md", "archive/docs/2026-09_main_track/consultation/CLAUDE_CONSULTATION_ADJUDICATION.md", "consultation adjudication"),
    (".codex_tmp/confab_stage_a_snapshot_20260906", "archive/code_snapshots/2026-09-06_stage_a_snapshot", "code snapshot taken by Stage A"),
    (".codex_tmp/baseline_research", "archive/code_snapshots/2026-08-13_baseline_research_empty", "empty folder tree (0 files)"),
    ("connfab_down/confab_8plus_patch.zip", "archive/misc/confab_8plus_patch.zip", "June patch zip"),
    ("connfab_down/expert-mentor-style.skill", "archive/misc/expert-mentor-style.skill", "skill file, not project data"),
    # ---------------- byte-identical duplicates (md5-verified) --------------------------------
    ("Claude outputs/CONFAB_GAP_ANALYSIS_AND_EXPERIMENT_GUIDE.md", "archive/duplicates/claude_outputs/CONFAB_GAP_ANALYSIS_AND_EXPERIMENT_GUIDE.md", "md5 f291fc74 = root copy"),
    ("Claude outputs/CONFAB_GAP_SOLUTIONS_AND_FINAL_DESIGN.md", "archive/duplicates/claude_outputs/CONFAB_GAP_SOLUTIONS_AND_FINAL_DESIGN.md", "md5 07d37d06 = root copy"),
    ("connfab_down/CONFAB_Technical_Complete_Plan_v5 (1).md", "archive/duplicates/plan_v5_technical_complete_copy.md", "md5 1d50cbe0 = plan v5"),
    # ---------------- in-repo docs merged into CONFAB_MASTER.md (repo keeps them in docs/archive)
    ("confab/confab_26/docs/FROZEN_CONFAB_EXPERIMENT_PROTOCOL.md", "confab/confab_26/docs/archive/2026-11-29_merged_into_master/FROZEN_CONFAB_EXPERIMENT_PROTOCOL.md", "merged"),
    ("confab/confab_26/docs/GAP_ANALYSIS_AND_V7_EXECUTION_PLAN.md", "confab/confab_26/docs/archive/2026-11-29_merged_into_master/GAP_ANALYSIS_AND_V7_EXECUTION_PLAN.md", "merged"),
    ("confab/confab_26/docs/KAGGLE_CONFAB_RUNBOOK.md", "confab/confab_26/docs/archive/2026-11-29_merged_into_master/KAGGLE_CONFAB_RUNBOOK.md", "merged"),
    ("confab/confab_26/docs/MANUAL_AUDIT_GUIDE.md", "confab/confab_26/docs/archive/2026-11-29_merged_into_master/MANUAL_AUDIT_GUIDE.md", "merged"),
    ("confab/confab_26/docs/PAPER_TECH_DOC.md", "confab/confab_26/docs/archive/2026-11-29_merged_into_master/PAPER_TECH_DOC.md", "merged"),
    ("confab/confab_26/docs/superpowers", "confab/confab_26/docs/archive/2026-11-29_merged_into_master/superpowers", "Stage A plan + spec, merged"),
]

# (absolute source outside the workspace, destination relative to workspace, why) - COPIED
COPIES: list[tuple[Path, str, str]] = [
    (DOWNLOADS / "CONFAB_PAPER_ARCHITECTURE.md", "archive/docs/external_copies/2026-06-15_paper_architecture.md", "copy from Downloads"),
    (DOWNLOADS / "CONFAB_QWEN_FRAMING.md", "archive/docs/external_copies/2026-06-15_qwen_framing.md", "copy from Downloads"),
    (DOWNLOADS / "CONFAB_WRITING_PLAN.md", "archive/docs/external_copies/2026-06-15_writing_plan.md", "copy from Downloads"),
    (DOWNLOADS / "compass_artifact_wf-caa5e43e-1cf9-58bb-beaf-d99ea52ca85d_text_markdown.md",
     "archive/docs/external_copies/2026-09-06_compass_gap_mining_six_papers.md", "copy from Downloads"),
    (DOWNLOADS / "compass_artifact_wf-eb7005b6-8328-5ddf-9515-55436e6d0d93_text_markdown.md",
     "archive/docs/external_copies/2026-09-06_compass_literature_competitive_landscape.md", "copy from Downloads"),
]

# (source relative to workspace, absolute destination, why) - secrets leave the workspace
SECRET_MOVES: list[tuple[str, Path, str]] = [
    ("nvidia_keys.txt", SECRETS / "nvidia_keys.txt", "24 plaintext NVIDIA keys must not live in a project tree"),
    ("New folder/nvidia_key_check.csv", SECRETS / "nvidia_key_check.csv", "key-check table (masked), kept with the keys"),
]

# Folders expected to be empty after the plan; removed only if truly empty.
EMPTY_AFTER = ["New folder/datasets", "New folder", "connfab_down", "Claude consultation", "Claude outputs", "tmp", ".codex_tmp"]

# Stage A pinned inputs: old absolute path -> new path relative to workspace.
PINNED = {
    r"D:\emnlp_indus\New folder\confab_runs_v8_dev\fa_finqa.jsonl": "runs/2026-06-13_v8_dev_gate_fit/fa_finqa.jsonl",
    r"D:\emnlp_indus\New folder\confab_runs_v8_dev\fa_financebench.jsonl": "runs/2026-06-13_v8_dev_gate_fit/fa_financebench.jsonl",
    r"D:\emnlp_indus\New folder\confab_runs_final\finqa_test.jsonl": "runs/2026-06-14_final_test/finqa_test.jsonl",
    r"D:\emnlp_indus\New folder\confab_runs_final\financebench_test.jsonl": "runs/2026-06-14_final_test/financebench_test.jsonl",
    r"D:\emnlp_indus\confab\confab_26\configs\gate_v7_frozen.json": "confab/confab_26/configs/gate_v7_frozen.json",
    r"D:\emnlp_indus\confab\confab_26\configs\confab_pilot_config.json": "confab/confab_26/configs/confab_pilot_config.json",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest().upper()


def plan(ws: Path) -> tuple[list[dict], list[str]]:
    ops: list[dict] = []
    problems: list[str] = []
    seen_dst: set[str] = set()
    for src, dst, why in MOVES:
        ops.append({"op": "move", "src": str(ws / src), "dst": str(ws / dst), "why": why})
    for src, dst, why in COPIES:
        ops.append({"op": "copy", "src": str(src), "dst": str(ws / dst), "why": why})
    for src, dst, why in SECRET_MOVES:
        ops.append({"op": "move", "src": str(ws / src), "dst": str(dst), "why": why})
    for op in ops:
        s, d = Path(op["src"]), Path(op["dst"])
        if not s.exists():
            problems.append(f"missing source: {s}")
        if d.exists():
            problems.append(f"destination exists (refusing to overwrite): {d}")
        if op["dst"].lower() in seen_dst:
            problems.append(f"two operations target the same destination: {d}")
        seen_dst.add(op["dst"].lower())
    # anything left behind in folders we expect to empty?
    covered = {Path(op["src"]).resolve() for op in ops if op["op"] == "move"}
    for rel in EMPTY_AFTER:
        root = ws / rel
        if not root.exists():
            continue
        for child in root.iterdir():
            if child.resolve() in covered:
                continue
            if any(child.resolve() == (ws / e).resolve() for e in EMPTY_AFTER):
                continue
            problems.append(f"not covered by plan (would be left behind): {child}")
    return ops, problems


def apply(ws: Path, ops: list[dict]) -> Path:
    log_dir = ws / "archive" / "restructure"
    log_dir.mkdir(parents=True, exist_ok=True)
    manifest = log_dir / f"restructure_{time.strftime('%Y%m%d_%H%M%S')}.jsonl"
    with open(manifest, "a", encoding="utf-8") as log:
        for op in ops:
            s, d = Path(op["src"]), Path(op["dst"])
            d.parent.mkdir(parents=True, exist_ok=True)
            if op["op"] == "copy":
                shutil.copy2(s, d)
            else:
                try:
                    os.replace(s, d)          # same volume: atomic rename
                except OSError:
                    shutil.move(str(s), str(d))  # cross volume (secrets to C:)
            log.write(json.dumps({**op, "done_unix": time.time()}) + "\n")
            log.flush()
            os.fsync(log.fileno())
        for rel in EMPTY_AFTER:
            p = ws / rel
            if p.exists() and p.is_dir() and not any(p.iterdir()):
                p.rmdir()
                log.write(json.dumps({"op": "rmdir_empty", "src": str(p), "done_unix": time.time()}) + "\n")
    return manifest


def undo(manifest: Path) -> None:
    entries = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    for e in reversed(entries):
        if e["op"] == "rmdir_empty":
            Path(e["src"]).mkdir(parents=True, exist_ok=True)
        elif e["op"] == "move":
            Path(e["src"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(e["dst"], e["src"])
        elif e["op"] == "copy":
            Path(e["dst"]).unlink(missing_ok=True)
    print(f"undone {len(entries)} operations from {manifest}")


def verify_pinned(ws: Path) -> int:
    before = ws / "runs" / "2026-09-06_stage_a_repair" / "INPUT_MANIFEST_BEFORE.csv"
    expected = {row["path"]: row["sha256"].upper() for row in csv.DictReader(open(before, encoding="utf-8"))}
    failures = 0
    for old, new in PINNED.items():
        path = ws / new
        got = sha256(path) if path.exists() else "MISSING"
        ok = got == expected.get(old)
        failures += 0 if ok else 1
        print(f"  {'OK ' if ok else 'BAD'} {new}  sha256={got[:16]}...")
    return failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", type=Path, default=Path(r"D:\emnlp_indus"))
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--undo", type=Path)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    if args.undo:
        undo(args.undo)
        return 0
    ws = args.workspace
    if args.verify_only:
        return 1 if verify_pinned(ws) else 0
    ops, problems = plan(ws)
    for op in ops:
        print(f"{op['op']:<5} {op['src']}\n   -> {op['dst']}   [{op['why']}]")
    print(f"\n{len(ops)} operations; {len(problems)} problems")
    for p in problems:
        print("  PROBLEM:", p)
    if problems:
        return 2
    if not args.apply:
        print("\nDry run only. Re-run with --apply to execute.")
        return 0
    manifest = apply(ws, ops)
    print(f"\nApplied. Manifest (use with --undo): {manifest}")
    print("Re-hashing Stage A pinned inputs at their new paths:")
    return 1 if verify_pinned(ws) else 0


if __name__ == "__main__":
    sys.exit(main())
