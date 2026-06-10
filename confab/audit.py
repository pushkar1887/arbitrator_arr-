from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Any


REQUIRED_AUDIT_COLUMNS = [
    "run_id",
    "instance_id",
    "dataset",
    "system",
    "family",
    "threshold_profile",
    "evidence_regime",
    "question",
    "gold_answer",
    "answer_a",
    "answer_b",
    "final_answer",
    "evidence_preview",
    "final_correct",
    "value_correct",
    "unit_correct",
    "entity_correct",
    "year_correct",
    "operation_correct",
    "evidence_supported",
    "provenance_correct",
    "unsupported_claim",
    "unsupported_claim_present",
    "arbitration_outcome",
    "conflict_label",
    "error_category",
    "auditor_id",
    "audit_notes",
]


BOOL_VALUES = {True, False, "true", "false", "TRUE", "FALSE", "True", "False", "0", "1", 0, 1}


def load_manual_audit(path: str | Path) -> list[dict[str, Any]]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    fieldnames = set(rows[0].keys()) if rows else set()
    missing = [column for column in REQUIRED_AUDIT_COLUMNS if column not in fieldnames]
    if missing:
        raise ValueError(f"Missing audit columns: {missing}")
    bool_cols = [
        "final_correct",
        "value_correct",
        "unit_correct",
        "entity_correct",
        "year_correct",
        "operation_correct",
        "evidence_supported",
        "unsupported_claim",
        "provenance_correct",
        "unsupported_claim_present",
    ]
    for row in rows:
        for column in bool_cols:
            value = row.get(column)
            if value not in ("", None) and value not in BOOL_VALUES:
                raise ValueError(f"Invalid boolean value in {column}: {value}")
    return rows


def parse_bool(value: Any) -> int | None:
    text = str(value or "").strip().lower()
    if text in {"1", "true", "yes", "y"}:
        return 1
    if text in {"0", "false", "no", "n"}:
        return 0
    return None


def audit_item_key(row: dict[str, Any]) -> str:
    parts = [
        row.get("run_id"),
        row.get("instance_id"),
        row.get("dataset"),
        row.get("system"),
        row.get("family"),
        row.get("threshold_profile"),
        row.get("evidence_regime"),
    ]
    return "::".join(str(part or "") for part in parts)


def cohen_kappa(rows: list[dict[str, Any]], label_col: str = "final_correct") -> float | None:
    by_item: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for row in rows:
        val = parse_bool(row.get(label_col))
        auditor = str(row.get("auditor_id") or "").strip()
        if val is not None and auditor:
            by_item[audit_item_key(row)].append((auditor, val))
    pairs: list[tuple[int, int]] = []
    for vals in by_item.values():
        by_auditor: dict[str, int] = {}
        for auditor, val in vals:
            by_auditor.setdefault(auditor, val)
        if len(by_auditor) >= 2:
            ordered = sorted(by_auditor.items())[:2]
            pairs.append((ordered[0][1], ordered[1][1]))
    if not pairs:
        return None
    agree = sum(1 for a, b in pairs if a == b) / len(pairs)
    all_a = [pair[0] for pair in pairs]
    all_b = [pair[1] for pair in pairs]
    pa1 = sum(all_a) / len(all_a)
    pb1 = sum(all_b) / len(all_b)
    pe = pa1 * pb1 + (1 - pa1) * (1 - pb1)
    if pe == 1:
        return 1.0
    return (agree - pe) / (1 - pe)


def fleiss_kappa(rows: list[dict[str, Any]], label_col: str = "final_correct") -> float | None:
    by_item: dict[str, list[int]] = defaultdict(list)
    for row in rows:
        value = parse_bool(row.get(label_col))
        auditor = str(row.get("auditor_id") or "").strip()
        if value is not None and auditor:
            by_item[audit_item_key(row)].append(value)
    rated = [vals for vals in by_item.values() if len(vals) >= 2]
    if not rated:
        return None
    n_items = len(rated)
    category_totals = [0, 0]
    p_i: list[float] = []
    for vals in rated:
        n = len(vals)
        counts = [vals.count(0), vals.count(1)]
        category_totals[0] += counts[0]
        category_totals[1] += counts[1]
        p_i.append((sum(c * c for c in counts) - n) / (n * (n - 1)))
    p_bar = sum(p_i) / n_items
    total_ratings = sum(len(vals) for vals in rated)
    p_e = sum((count / total_ratings) ** 2 for count in category_totals)
    if p_e == 1:
        return 1.0
    return (p_bar - p_e) / (1 - p_e)


def krippendorff_alpha_binary(rows: list[dict[str, Any]], label_col: str = "final_correct") -> float | None:
    by_item: dict[str, list[int]] = defaultdict(list)
    all_values: list[int] = []
    for row in rows:
        value = parse_bool(row.get(label_col))
        auditor = str(row.get("auditor_id") or "").strip()
        if value is not None and auditor:
            by_item[audit_item_key(row)].append(value)
            all_values.append(value)
    rated = [vals for vals in by_item.values() if len(vals) >= 2]
    if not rated or len(set(all_values)) <= 1:
        return None
    observed_disagreements = 0.0
    observed_pairs = 0
    for vals in rated:
        for idx, a in enumerate(vals):
            for b in vals[idx + 1 :]:
                observed_disagreements += 0.0 if a == b else 1.0
                observed_pairs += 1
    if observed_pairs == 0:
        return None
    do = observed_disagreements / observed_pairs
    p1 = sum(all_values) / len(all_values)
    de = 2 * p1 * (1 - p1)
    if de == 0:
        return None
    return 1 - (do / de)


def adjudicated_label(rows: list[dict[str, Any]], label_col: str = "final_correct") -> dict[str, Any]:
    labels = [parse_bool(row.get(label_col)) for row in rows]
    labels = [label for label in labels if label is not None]
    if not labels:
        return {"label": None, "needs_adjudication": True, "votes": {}}
    votes = {0: labels.count(0), 1: labels.count(1)}
    if votes[0] == votes[1]:
        return {"label": None, "needs_adjudication": True, "votes": votes}
    return {"label": 1 if votes[1] > votes[0] else 0, "needs_adjudication": False, "votes": votes}


def audit_validity(
    rows: list[dict[str, Any]],
    label_col: str = "final_correct",
    min_double_labeled_items: int = 30,
    min_kappa: float = 0.6,
) -> dict[str, Any]:
    by_item: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_item[audit_item_key(row)].append(row)
    double_labeled = 0
    needs_adjudication = 0
    for item_rows in by_item.values():
        auditors = {str(row.get("auditor_id") or "").strip() for row in item_rows if str(row.get("auditor_id") or "").strip()}
        labeled = [row for row in item_rows if parse_bool(row.get(label_col)) is not None]
        if len(auditors) >= 2 and len(labeled) >= 2:
            double_labeled += 1
            if adjudicated_label(labeled, label_col)["needs_adjudication"]:
                needs_adjudication += 1
    kappa = cohen_kappa(rows, label_col)
    fleiss = fleiss_kappa(rows, label_col)
    alpha = krippendorff_alpha_binary(rows, label_col)
    failures: list[str] = []
    if double_labeled < min_double_labeled_items:
        failures.append(f"double_labeled_items < {min_double_labeled_items}")
    if kappa is None:
        failures.append(f"{label_col}_kappa missing")
    elif kappa < min_kappa:
        failures.append(f"{label_col}_kappa < {min_kappa}")
    if needs_adjudication:
        failures.append("unadjudicated_disagreements_present")
    return {
        "items": len(by_item),
        "double_labeled_items": double_labeled,
        "needs_adjudication_items": needs_adjudication,
        "cohen_kappa": kappa,
        "fleiss_kappa": fleiss,
        "krippendorff_alpha": alpha,
        "valid": not failures,
        "failures": failures,
    }
