from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import random
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
REPO_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(PACKAGE_ROOT))
sys.path.insert(0, str(REPO_ROOT))

try:
    from confab.audit import REQUIRED_AUDIT_COLUMNS
    from confab.evaluators import classify_arbitration_outcome
except ImportError:
    from confab_emnlp2026.confab.audit import REQUIRED_AUDIT_COLUMNS
    from confab_emnlp2026.confab.evaluators import classify_arbitration_outcome

from confab_lib import compact, json_answer_text, read_jsonl, write_csv


def evidence_preview(row: dict[str, Any]) -> str:
    # FULL evidence pack, every chunk. The pilot audit used a 4-chunk x 600-char
    # preview and produced RETRIEVAL_MISS labels for operands that were literally
    # present beyond the truncation (see tests/test_evaluator_regression.py).
    # The auditor must see exactly what the model saw.
    evidence = row.get("evidence") or []
    if not isinstance(evidence, list):
        return ""
    parts = []
    for item in evidence:
        if isinstance(item, dict):
            parts.append(f"[{item.get('evidence_id')}] {compact(item.get('text'), 12000)}")
    return "\n".join(parts)


def row_key(row: dict[str, Any]) -> tuple[str, str, str]:
    return (
        str(row.get("instance_id") or ""),
        str(row.get("system") or ""),
        str(row.get("family") or ""),
    )


def load_key_file(path: str | None) -> set[tuple[str, str, str]]:
    """Load audit keys from either a CSV audit file or tuple-per-line text.

    The preview-suspect file written by tests/test_evaluator_regression.py uses
    lines like:

        ('ID', 'system', 'family') category=... notes=...

    Existing audit CSVs use instance_id/system/family columns. Supporting both
    lets certification queues exclude the tuning set while force-including rows
    that need full-evidence re-audit.
    """
    if not path:
        return set()
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(path)
    keys: set[tuple[str, str, str]] = set()
    if source.suffix.lower() == ".csv":
        with source.open("r", encoding="utf-8-sig", newline="") as f:
            for rec in csv.DictReader(f):
                key = row_key(rec)
                if all(key):
                    keys.add(key)
        return keys
    with source.open("r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            tuple_text = line.split(" category=", 1)[0].strip()
            try:
                parsed = ast.literal_eval(tuple_text)
            except (SyntaxError, ValueError):
                continue
            if isinstance(parsed, tuple) and len(parsed) >= 3:
                key = (str(parsed[0]), str(parsed[1]), str(parsed[2]))
                if all(key):
                    keys.add(key)
    return keys


def _final_eval(row: dict[str, Any]) -> dict[str, Any]:
    return row.get("final_eval") if isinstance(row.get("final_eval"), dict) else {}


def priority(row: dict[str, Any]) -> int:
    if row.get("parse_warning"):
        return 0
    if row.get("system") == "cross_family_confab" and row.get("conflict", {}).get("decision") == "major_conflict_arbitrate":
        return 1
    if row.get("escalated"):
        return 2
    # Evaluator-v2 audit strata (plan E6): pack-level operand support and
    # formula-engine warnings are exactly where the automatic verdict is least
    # trustworthy - they must be over-sampled, not skipped.
    if _final_eval(row).get("support_tier") in {"scan_pack", "derived", "none"}:
        return 2
    if any("formula" in str(w) for w in (_final_eval(row).get("eval_warnings") or [])):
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
            "support_tier_scan_pack" if final_eval.get("support_tier") == "scan_pack" else
            "formula_warning" if any("formula" in str(w) for w in (final_eval.get("eval_warnings") or [])) else
            "human_review_recommended" if row.get("human_review_recommended") else
            "escalated" if row.get("escalated") else
            "screen_fail" if not row.get("automatic_supported_correct", row.get("automatic_correct")) else
            "screen_pass"
        ),
        "support_tier": final_eval.get("support_tier"),
        "eval_warnings": ";".join(final_eval.get("eval_warnings") or []),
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


BLINDED_COLUMNS = (
    "system",
    "family",
    "threshold_profile",
    "run_id",
    "escalated",
    "conflict_decision",
    "conflict_reasons",
    "conflict_score",
    "automatic_arbitration_outcome",
    "human_review_recommended",
)

AUTO_BLINDED_COLUMNS = (
    "support_tier",
    "eval_warnings",
    "automatic_correct",
    "auto_eval_version",
    "automatic_value_correct",
    "automatic_unit_correct",
    "automatic_operation_correct",
    "automatic_evidence_supported",
    "automatic_supported_correct",
    "automatic_screen_pass",
    "evidence_ids_valid_auto",
    "evidence_claim_coverage_auto",
    "calculation_consistent_auto",
    "unsupported_reasons_auto",
    "offline_gold_recall",
)


def blind_rows(
    audit_rows: list[dict[str, Any]],
    seed: int,
    blind_auto: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """v6 section 11: the auditor must not know which system produced a row.

    Rows are shuffled and system-identifying columns are moved to a separate
    join-key file (keyed by audit_row_id) that is merged back AFTER labeling.
    When blind_auto is true, automatic evaluator outputs are also hidden so
    the E1 certifier cannot unconsciously copy the model-side verdict.
    """
    rng = random.Random(seed * 7919 + 17)
    secret_columns = set(BLINDED_COLUMNS)
    if blind_auto:
        secret_columns.update(AUTO_BLINDED_COLUMNS)
    blinded: list[dict[str, Any]] = []
    key_rows: list[dict[str, Any]] = []
    for row in audit_rows:
        audit_row_id = hashlib.sha256(
            f"{row.get('run_id')}::{row.get('instance_id')}::{row.get('system')}::{row.get('family')}::{row.get('auditor_id')}".encode("utf-8")
        ).hexdigest()[:12]
        public = {"audit_row_id": audit_row_id}
        secret = {"audit_row_id": audit_row_id}
        for key, value in row.items():
            if key in secret_columns:
                secret[key] = value
            else:
                public[key] = value
        blinded.append(public)
        key_rows.append(secret)
    rng.shuffle(blinded)
    return blinded, key_rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--max_rows", type=int, default=120)
    parser.add_argument(
        "--fresh_rows",
        type=int,
        default=None,
        help=(
            "select exactly this many non-included rows, after applying "
            "--exclude_keys; forced --include_keys rows are added on top"
        ),
    )
    parser.add_argument(
        "--include_keys",
        default=None,
        help="CSV audit file or tuple-per-line file of rows to force include",
    )
    parser.add_argument(
        "--exclude_keys",
        default=None,
        help="CSV audit file or tuple-per-line file of rows to exclude from fresh sampling",
    )
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--double_label_rate", type=float, default=0.0)
    parser.add_argument("--auditors", default="auditor_a,auditor_b")
    parser.add_argument(
        "--blind",
        action="store_true",
        help="strip system/family columns into <out>.blind_key.csv and shuffle rows",
    )
    parser.add_argument(
        "--blind_auto",
        action="store_true",
        help="with --blind, also hide automatic evaluator columns for certification",
    )
    args = parser.parse_args()

    rng = random.Random(args.seed)
    rows = [r for r in read_jsonl(args.input) if not r.get("error")]
    rows.sort(key=lambda r: (priority(r), str(r.get("dataset")), str(r.get("instance_id")), str(r.get("system"))))
    include_keys = load_key_file(args.include_keys)
    exclude_keys = load_key_file(args.exclude_keys)
    forced_by_key = {row_key(r): r for r in rows if row_key(r) in include_keys}
    forced = [forced_by_key[k] for k in sorted(forced_by_key)]
    fresh_candidates = [
        r for r in rows
        if row_key(r) not in include_keys and row_key(r) not in exclude_keys
    ]
    fresh_target = args.fresh_rows if args.fresh_rows is not None else args.max_rows
    required = [r for r in fresh_candidates if priority(r) <= 2]
    rest = [r for r in fresh_candidates if priority(r) > 2]
    if args.fresh_rows is not None and len(required) >= fresh_target:
        selected_fresh = sorted(
            rng.sample(required, fresh_target),
            key=lambda r: (priority(r), str(r.get("dataset")), str(r.get("instance_id")), str(r.get("system"))),
        )
        sampled_required_n = len(selected_fresh)
        sampled_rest_n = 0
    elif len(required) < fresh_target:
        sampled_rest = rng.sample(rest, min(len(rest), fresh_target - len(required)))
        selected_fresh = required + sampled_rest
        sampled_required_n = len(required)
        sampled_rest_n = len(sampled_rest)
    else:
        selected_fresh = required
        sampled_required_n = len(required)
        sampled_rest_n = 0
    selected = forced + selected_fresh
    audit_rows = [audit_row(r) for r in selected]
    for rec in audit_rows:
        key = row_key(rec)
        if key in include_keys:
            rec["priority"] = 0
            rec["audit_stratum"] = "preview_suspect_reaudit"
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
    if args.blind:
        blinded, key_rows = blind_rows(audit_rows, args.seed, blind_auto=args.blind_auto)
        write_csv(args.out, blinded)
        key_path = f"{args.out}.blind_key.csv"
        write_csv(key_path, key_rows)
        print(
            f"wrote {len(blinded)} BLINDED audit rows to {args.out} "
            f"({len(forced)} forced, {sampled_required_n} priority, {sampled_rest_n} sampled); "
            f"join key in {key_path} - "
            "do not open the key file until labeling is complete"
        )
    else:
        write_csv(args.out, audit_rows)
        print(
            f"wrote {len(audit_rows)} audit rows to {args.out} "
            f"({len(forced)} forced, {sampled_required_n} priority, {sampled_rest_n} sampled)"
        )


if __name__ == "__main__":
    main()
