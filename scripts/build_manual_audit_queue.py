from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
REPO_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(REPO_ROOT))

try:
    from confab.audit import REQUIRED_AUDIT_COLUMNS
    from confab.evaluators import classify_arbitration_outcome
except ImportError:
    from confab_emnlp2026.confab.audit import REQUIRED_AUDIT_COLUMNS
    from confab_emnlp2026.confab.evaluators import classify_arbitration_outcome

from confab_lib import compact, json_answer_text, read_jsonl, write_csv


def evidence_preview(row: dict[str, Any]) -> str:
    evidence = row.get("evidence") or []
    if not isinstance(evidence, list):
        return ""
    parts = []
    for item in evidence[:4]:
        if isinstance(item, dict):
            parts.append(f"[{item.get('evidence_id')}] {compact(item.get('text'), 600)}")
    return "\n".join(parts)


def priority(row: dict[str, Any]) -> int:
    if row.get("parse_warning"):
        return 0
    if row.get("system") == "cross_family_confab" and row.get("conflict", {}).get("decision") == "major_conflict_arbitrate":
        return 1
    if row.get("escalated"):
        return 2
    if not row.get("automatic_correct"):
        return 3
    return 4


def audit_row(row: dict[str, Any]) -> dict[str, Any]:
    a = row.get("answer_a") if isinstance(row.get("answer_a"), dict) else {}
    b = row.get("answer_b") if isinstance(row.get("answer_b"), dict) else {}
    final_eval = row.get("final_eval") if isinstance(row.get("final_eval"), dict) else {}
    evidence_diag = row.get("evidence_diagnostics") if isinstance(row.get("evidence_diagnostics"), dict) else {}
    conflict = row.get("conflict") if isinstance(row.get("conflict"), dict) else {}
    diagnostic_value_correct_but_unsupported = (
        final_eval.get("value_correct") is True
        and final_eval.get("evidence_supported") is False
    )
    rec = {
        "priority": priority(row),
        "audit_stratum": (
            "parse_error" if row.get("parse_warning") else
            "diagnostic_value_correct_but_unsupported" if diagnostic_value_correct_but_unsupported else
            "human_review_recommended" if row.get("human_review_recommended") else
            "escalated" if row.get("escalated") else
            "screen_fail" if not row.get("automatic_supported_correct", row.get("automatic_correct")) else
            "screen_pass"
        ),
        "run_id": row.get("run_id"),
        "instance_id": row.get("instance_id"),
        "dataset": row.get("dataset"),
        "system": row.get("system"),
        "family": row.get("family"),
        "threshold_profile": row.get("threshold_profile"),
        "evidence_regime": row.get("evidence_regime"),
        "question": row.get("question"),
        "gold_answer": row.get("gold_answer"),
        "answer_a": json_answer_text(a),
        "answer_b": json_answer_text(b),
        "final_answer": row.get("final_answer_text"),
        "automatic_correct": row.get("automatic_correct"),
        "auto_eval_version": final_eval.get("auto_eval_version"),
        "automatic_value_correct": final_eval.get("value_correct"),
        "automatic_unit_correct": final_eval.get("unit_correct"),
        "automatic_operation_correct": final_eval.get("operation_correct"),
        "automatic_evidence_supported": final_eval.get("evidence_supported"),
        "automatic_supported_correct": final_eval.get("automatic_supported_correct", final_eval.get("supported_correct")),
        "automatic_screen_pass": final_eval.get("automatic_screen_pass"),
        "escalated": row.get("escalated"),
        "conflict_score": conflict.get("conflict_score"),
        "human_review_recommended": row.get("human_review_recommended"),
        "conflict_decision": conflict.get("decision"),
        "conflict_reasons": ";".join(conflict.get("reasons") or []),
        "automatic_arbitration_outcome": classify_arbitration_outcome(row),
        "arbitration_outcome": "",
        "evidence_ids_valid_auto": final_eval.get("evidence_ids_valid"),
        "evidence_claim_coverage_auto": final_eval.get("evidence_claim_coverage"),
        "calculation_consistent_auto": final_eval.get("calculation_consistent"),
        "unsupported_reasons_auto": ";".join(final_eval.get("unsupported_reasons") or []),
        "formula": row.get("final_answer", {}).get("formula") if isinstance(row.get("final_answer"), dict) else "",
        "operands": row.get("final_answer", {}).get("operands") if isinstance(row.get("final_answer"), dict) else "",
        "retriever": evidence_diag.get("retriever"),
        "offline_gold_recall": (evidence_diag.get("offline_gold_recall") or {}).get("gold_recall_at_k"),
        "evidence_preview": evidence_preview(row),
        "source_answer_a_correct": "",
        "source_answer_b_correct": "",
        "selected_source_correct": "",
        "calculation_valid": "",
        "scale_correct": "",
        "period_correct": "",
        "evidence_ids_valid": "",
        "answer_supported_by_cited_evidence": "",
        "final_correct": "",
        "value_correct": "",
        "unit_correct": "",
        "entity_correct": "",
        "year_correct": "",
        "operation_correct": "",
        "evidence_supported": "",
        "unsupported_claim": "",
        "provenance_correct": "",
        "unsupported_claim_present": "",
        "conflict_label": "",
        "error_category": "",
        "auditor_id": "",
        "audit_notes": "",
        "notes": "",
    }
    for column in REQUIRED_AUDIT_COLUMNS:
        rec.setdefault(column, "")
    return rec


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--max_rows", type=int, default=120)
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--double_label_rate", type=float, default=0.0)
    parser.add_argument("--auditors", default="auditor_a,auditor_b")
    args = parser.parse_args()

    rows = [r for r in read_jsonl(args.input) if not r.get("error")]
    rows.sort(key=lambda r: (priority(r), str(r.get("dataset")), str(r.get("instance_id")), str(r.get("system"))))
    required = [r for r in rows if priority(r) <= 2]
    rest = [r for r in rows if priority(r) > 2]
    rng = random.Random(args.seed)
    if len(required) < args.max_rows:
        rest = rng.sample(rest, min(len(rest), args.max_rows - len(required)))
    else:
        rest = []
    selected = required + rest
    audit_rows = [audit_row(r) for r in selected]
    auditors = [part.strip() for part in args.auditors.split(",") if part.strip()]
    if args.double_label_rate > 0 and len(auditors) >= 2:
        duplicate_n = int(round(len(audit_rows) * max(0.0, min(1.0, args.double_label_rate))))
        duplicate_indices = set(rng.sample(range(len(audit_rows)), min(len(audit_rows), duplicate_n)))
        expanded: list[dict[str, Any]] = []
        for idx, row in enumerate(audit_rows):
            first = dict(row)
            first["auditor_id"] = auditors[0]
            expanded.append(first)
            if idx in duplicate_indices:
                second = dict(row)
                second["auditor_id"] = auditors[1]
                second["audit_duplicate"] = "1"
                expanded.append(second)
        audit_rows = expanded
    write_csv(args.out, audit_rows)
    print(f"wrote {len(audit_rows)} audit rows to {args.out} ({len(required)} required, {len(rest)} sampled)")


if __name__ == "__main__":
    main()
