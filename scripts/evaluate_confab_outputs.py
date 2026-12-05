from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
REPO_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(PACKAGE_ROOT))
sys.path.insert(0, str(REPO_ROOT))

try:
    from confab.answer_validation import enrich_answer_with_acceptance
    from confab.audit import audit_item_key, audit_validity, cohen_kappa, load_manual_audit as validate_manual_audit, parse_bool
    from confab.calibration import calibration_table, stratified_calibration
    from confab.counterfactuals import counterfactual_rows, predictor_metrics, summarize_policy
    from confab.evaluators import classify_arbitration_outcome, evaluate_financial_answer
    from confab.formula_engine import check_formula
    from confab.gating import LogisticGate
    from confab.schemas import to_dict, validate_answer_schema
    from confab.significance import holm_bonferroni, mcnemar_exact, paired_bootstrap_cost_delta, paired_bootstrap_delta
except ImportError:
    from confab_emnlp2026.confab.answer_validation import enrich_answer_with_acceptance
    from confab_emnlp2026.confab.audit import audit_item_key, audit_validity, cohen_kappa, load_manual_audit as validate_manual_audit, parse_bool
    from confab_emnlp2026.confab.calibration import calibration_table, stratified_calibration
    from confab_emnlp2026.confab.counterfactuals import counterfactual_rows, predictor_metrics, summarize_policy
    from confab_emnlp2026.confab.evaluators import classify_arbitration_outcome, evaluate_financial_answer
    from confab_emnlp2026.confab.formula_engine import check_formula
    from confab_emnlp2026.confab.gating import LogisticGate
    from confab_emnlp2026.confab.schemas import to_dict, validate_answer_schema
    from confab_emnlp2026.confab.significance import holm_bonferroni, mcnemar_exact, paired_bootstrap_cost_delta, paired_bootstrap_delta

from confab_lib import (
    automatic_answer_correct,
    automatic_numeric_correct,
    bootstrap_ci,
    json_answer_text,
    mean,
    read_jsonl,
    relative_numeric_diff,
    write_csv,
    write_json,
    write_jsonl,
)


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(ordered) - 1)
    frac = pos - lo
    return ordered[lo] * (1 - frac) + ordered[hi] * frac


def answerer_correct(row: dict[str, Any], key: str) -> bool | None:
    eval_key = f"{key}_eval"
    eval_obj = row.get(eval_key) if isinstance(row.get(eval_key), dict) else {}
    if "final_correct" in eval_obj:
        return bool(eval_obj.get("final_correct"))
    obj = row.get(key)
    if not isinstance(obj, dict):
        return None
    return automatic_answer_correct(json_answer_text(obj), row.get("gold_answer", ""))


def final_correct(row: dict[str, Any]) -> bool | None:
    eval_obj = row.get("final_eval") or row.get("automatic_eval") or {}
    if isinstance(eval_obj, dict) and "automatic_supported_correct" in eval_obj:
        return bool(eval_obj.get("automatic_supported_correct"))
    if isinstance(eval_obj, dict) and "supported_correct" in eval_obj:
        return bool(eval_obj.get("supported_correct"))
    if isinstance(eval_obj, dict) and "final_correct" in eval_obj:
        return bool(eval_obj.get("final_correct"))
    if "automatic_correct" in row:
        return bool(row.get("automatic_correct"))
    return None


def _auto_bool(row: dict[str, Any], key: str = "automatic_eval") -> bool | None:
    eval_obj = row.get(key) if isinstance(row.get(key), dict) else {}
    if "automatic_supported_correct" in eval_obj:
        return bool(eval_obj.get("automatic_supported_correct"))
    if "supported_correct" in eval_obj:
        return bool(eval_obj.get("supported_correct"))
    if "final_correct" in eval_obj:
        return bool(eval_obj.get("final_correct"))
    return None


def _available_evidence_ids(row: dict[str, Any]) -> set[str]:
    evidence = row.get("evidence") if isinstance(row.get("evidence"), list) else []
    return {
        str(item.get("evidence_id"))
        for item in evidence
        if isinstance(item, dict) and item.get("evidence_id") not in (None, "")
    }


def prompt_compliance(row: dict[str, Any], key: str = "final_answer") -> dict[str, Any]:
    answer = row.get(key) if isinstance(row.get(key), dict) else {}
    return validate_answer_schema(answer, _available_evidence_ids(row))


def _truth(row: dict[str, Any], key: str = "final_eval") -> bool | None:
    eval_obj = row.get(key) if isinstance(row.get(key), dict) else {}
    for field in ("automatic_supported_correct", "supported_correct", "final_correct"):
        if field in eval_obj:
            return bool(eval_obj.get(field))
    return None


def _value_truth(row: dict[str, Any], key: str = "final_eval") -> bool | None:
    eval_obj = row.get(key) if isinstance(row.get(key), dict) else {}
    if "value_correct" in eval_obj:
        return bool(eval_obj.get("value_correct"))
    return None


def _evidence_truth(row: dict[str, Any], key: str = "final_eval") -> bool | None:
    eval_obj = row.get(key) if isinstance(row.get(key), dict) else {}
    if "evidence_supported" in eval_obj:
        return bool(eval_obj.get("evidence_supported"))
    return None


def _norm_text(value: Any) -> str:
    return " ".join(str(value or "").lower().split())


def _evidence_map(row: dict[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    evidence = row.get("evidence") if isinstance(row.get("evidence"), list) else []
    for idx, item in enumerate(evidence, start=1):
        if not isinstance(item, dict):
            continue
        evidence_id = str(item.get("evidence_id") or item.get("id") or f"e{idx}")
        out[evidence_id] = str(item.get("text") or item.get("content") or "")
    return out


def _answer_agrees(row: dict[str, Any], threshold: float = 0.01) -> bool:
    answer_a = row.get("answer_a") if isinstance(row.get("answer_a"), dict) else {}
    answer_b = row.get("answer_b") if isinstance(row.get("answer_b"), dict) else {}
    text_a = json_answer_text(answer_a)
    text_b = json_answer_text(answer_b)
    actual_diff = relative_numeric_diff(text_a, text_b)
    if actual_diff is not None:
        return actual_diff <= threshold
    conflict = row.get("conflict") if isinstance(row.get("conflict"), dict) else {}
    ndiff = conflict.get("numeric_relative_diff")
    if ndiff is not None:
        try:
            return float(ndiff) <= threshold
        except (TypeError, ValueError):
            pass
    return _norm_text(text_a) == _norm_text(text_b)


def _grouped_rows(rows: list[dict[str, Any]]) -> dict[tuple[str, str, str, str, str], list[dict[str, Any]]]:
    grouped: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[group_key(row)].append(row)
    return grouped


def attribution_metrics_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Citation and attribution metrics for paper-safe provenance reporting.

    Precision/recall are operand-citation metrics: cited evidence IDs are the
    prediction's citations; relevant evidence IDs are the operand evidence IDs.
    This does not claim gold relevance, so it is safe for public retrieved runs.
    """

    out: list[dict[str, Any]] = []
    for key, group in sorted(_grouped_rows(rows).items()):
        dataset, system, family, threshold_profile, evidence_regime = key
        precision_values: list[float] = []
        recall_values: list[float] = []
        quote_values: list[float] = []
        unsupported_correct = []
        supported_correct = []
        for row in group:
            final = row.get("final_answer") if isinstance(row.get("final_answer"), dict) else {}
            cited = {str(eid) for eid in (final.get("evidence_ids") or []) if str(eid).strip()}
            operands = final.get("operands") if isinstance(final.get("operands"), list) else []
            operand_ids = {
                str(operand.get("evidence_id"))
                for operand in operands
                if isinstance(operand, dict) and str(operand.get("evidence_id") or "").strip()
            }
            if cited:
                precision_values.append(len(cited & operand_ids) / len(cited))
            if operand_ids:
                recall_values.append(len(cited & operand_ids) / len(operand_ids))
            evidence_by_id = _evidence_map(row)
            quote_checks = []
            for operand in operands:
                if not isinstance(operand, dict):
                    continue
                quote = _norm_text(operand.get("source_quote"))
                evidence_text = _norm_text(evidence_by_id.get(str(operand.get("evidence_id"))))
                if quote:
                    quote_checks.append(1.0 if quote in evidence_text else 0.0)
            if quote_checks:
                quote_values.append(mean(quote_checks) or 0.0)
            value_ok = _value_truth(row)
            evidence_ok = _evidence_truth(row)
            final_ok = _truth(row)
            if value_ok is not None and evidence_ok is not None:
                unsupported_correct.append(1.0 if value_ok and not evidence_ok else 0.0)
            if final_ok is not None:
                supported_correct.append(1.0 if final_ok else 0.0)
        out.append(
            {
                "dataset": dataset,
                "system": system,
                "family": family,
                "threshold_profile": threshold_profile,
                "evidence_regime": evidence_regime,
                "n": len(group),
                "citation_precision": mean(precision_values),
                "citation_recall": mean(recall_values),
                "source_quote_valid_rate": mean(quote_values),
                "unsupported_correct_rate": mean(unsupported_correct),
                "supported_correct_rate": mean(supported_correct),
            }
        )
    return out


def wrong_agreement_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for key, group in sorted(_grouped_rows(rows).items()):
        dataset, system, family, threshold_profile, evidence_regime = key
        counts = defaultdict(int)
        for row in group:
            a = _auto_bool(row, "answer_a_eval")
            b = _auto_bool(row, "answer_b_eval")
            final = _truth(row)
            if a is None or b is None:
                continue
            agree = _answer_agrees(row)
            counts["n"] += 1
            if agree and a and b:
                counts["both_agree_correct"] += 1
            elif agree and not a and not b:
                counts["both_agree_wrong"] += 1
            elif not agree and a and not b:
                counts["disagree_A_correct"] += 1
            elif not agree and b and not a:
                counts["disagree_B_correct"] += 1
            elif not agree and not a and not b:
                counts["disagree_both_wrong"] += 1
            if a != b:
                counts["arbitration_rescue_possible"] += 1
            if final is False and (a or b):
                counts["arbitration_harm"] += 1
            if final is True and (not a or not b):
                counts["arbitration_rescue"] += 1
        n = counts["n"]
        if not n:
            continue
        rec = {
            "dataset": dataset,
            "system": system,
            "family": family,
            "threshold_profile": threshold_profile,
            "evidence_regime": evidence_regime,
            **{name: counts[name] for name in [
                "n",
                "both_agree_correct",
                "both_agree_wrong",
                "disagree_A_correct",
                "disagree_B_correct",
                "disagree_both_wrong",
                "arbitration_rescue_possible",
                "arbitration_rescue",
                "arbitration_harm",
            ]},
        }
        rec["both_agree_wrong_rate"] = counts["both_agree_wrong"] / n
        rec["arbitration_harm_rate"] = counts["arbitration_harm"] / n
        rec["arbitration_rescue_rate"] = counts["arbitration_rescue"] / n
        out.append(rec)
    return out


def _failure_buckets(row: dict[str, Any]) -> set[str]:
    buckets: set[str] = set()
    eval_obj = row.get("final_eval") if isinstance(row.get("final_eval"), dict) else {}
    final = row.get("final_answer") if isinstance(row.get("final_answer"), dict) else {}
    errors = {
        str(err).lower()
        for err in (final.get("acceptance_errors") or row.get("acceptance_errors") or [])
    }
    unsupported = {str(reason).lower() for reason in (eval_obj.get("unsupported_reasons") or [])}
    warnings = {str(w).lower() for w in (eval_obj.get("eval_warnings") or final.get("acceptance_warnings") or [])}
    conflict = row.get("conflict") if isinstance(row.get("conflict"), dict) else {}
    triggered = {str(r).lower() for r in (conflict.get("triggered_rules") or conflict.get("reasons") or [])}
    if eval_obj.get("unit_correct") is False or "unit_mismatch" in triggered:
        buckets.add("unit mismatch")
    if eval_obj.get("scale_correct") is False or any("scale" in err for err in errors | unsupported):
        buckets.add("scale mismatch")
    if eval_obj.get("year_correct") is False or "period_mismatch" in triggered or "period_not_supported" in unsupported:
        buckets.add("period mismatch")
    if eval_obj.get("operation_correct") is False or "operation_mismatch" in triggered:
        buckets.add("operation mismatch")
    if any("denominator" in item for item in errors | unsupported | warnings):
        buckets.add("wrong denominator")
    if "operand_not_supported" in errors or "operand_not_supported" in unsupported:
        buckets.add("unsupported operand")
    if "invalid_evidence_id" in errors or "invalid_evidence_id" in unsupported:
        buckets.add("invalid evidence ID")
    if any("source_quote" in item for item in errors | warnings):
        buckets.add("source quote mismatch")
    if {"value_not_supported", "operand_not_supported"} & (errors | unsupported):
        buckets.add("retrieval miss")
    if row.get("both_candidates_invalid") or (not _auto_bool(row, "answer_a_eval") and not _auto_bool(row, "answer_b_eval") and _answer_agrees(row)):
        buckets.add("agreement-but-wrong")
    if _truth(row) is False and (_auto_bool(row, "answer_a_eval") or _auto_bool(row, "answer_b_eval")):
        buckets.add("arbitrator-induced harm")
    if bool(final.get("abstain")) and eval_obj.get("evidence_supported") is True:
        buckets.add("unsupported abstention")
    if eval_obj.get("unsupported_claim") is True:
        buckets.add("unsupported final claim")
    if not buckets and _truth(row) is False:
        buckets.add("other wrong")
    return buckets


def failure_taxonomy_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: dict[tuple[str, str, str, str, str, str], int] = defaultdict(int)
    totals: dict[tuple[str, str, str, str, str], int] = defaultdict(int)
    for row in rows:
        base = group_key(row)
        totals[base] += 1
        for bucket in _failure_buckets(row):
            counts[(*base, bucket)] += 1
    out = []
    for (dataset, system, family, threshold_profile, evidence_regime, bucket), n in sorted(counts.items()):
        total = totals[(dataset, system, family, threshold_profile, evidence_regime)]
        out.append(
            {
                "dataset": dataset,
                "system": system,
                "family": family,
                "threshold_profile": threshold_profile,
                "evidence_regime": evidence_regime,
                "failure_bucket": bucket,
                "n": n,
                "rate": n / total if total else None,
            }
        )
    return out


def _counterfactual_groups(rows: list[dict[str, Any]]) -> dict[tuple[str, str, str, str, str], list[dict[str, Any]]]:
    grouped: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in counterfactual_rows(rows):
        grouped[
            (
                str(record["dataset"]),
                str(record["system"]),
                str(record["family"]),
                str(record["threshold_profile"]),
                str(record["evidence_regime"]),
            )
        ].append(record)
    return dict(grouped)


def _legacy_conflict_from_counterfactual(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "answer_similarity": record.get("answer_similarity"),
        "numeric_relative_diff": record.get("numeric_relative_diff"),
        "evidence_overlap": record.get("evidence_overlap"),
        "confidence_gap": record.get("confidence_gap"),
        "abstain_disagreement": record.get("abstain_disagreement"),
        "unit_mismatch": record.get("unit_mismatch"),
        "period_mismatch": record.get("period_mismatch"),
        "entity_mismatch": record.get("entity_mismatch"),
        "operation_mismatch": record.get("operation_mismatch"),
        "polarity_mismatch": record.get("polarity_mismatch"),
        "evidence_support_mismatch": record.get("evidence_support_mismatch"),
        "agree_but_both_unsupported": record.get("agree_but_both_unsupported"),
        "triggered_rules": list(record.get("triggered_rules") or []),
        "conflict_score": record.get("legacy_conflict_score", 0.0),
    }


def gate_ablation_rows(
    rows: list[dict[str, Any]],
    *,
    gate: LogisticGate | Any | None = None,
    min_confidence: float = 0.6,
    confidence_gap: float = 0.25,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for key, group in sorted(_counterfactual_groups(rows).items()):
        dataset, system, family, threshold_profile, evidence_regime = key
        decisions: dict[str, list[bool]] = {
            "never": [False] * len(group),
            "always": [True] * len(group),
            "historical_confidence": [
                float(record["confidence_min"]) < min_confidence
                or float(record["confidence_gap"]) > confidence_gap
                for record in group
            ],
            "numeric_only": [
                record.get("numeric_relative_diff") is not None
                and float(record["numeric_relative_diff"]) > 0.01
                for record in group
            ],
            "hard_rules_only": [bool(record["hard_rule_fired"]) for record in group],
        }
        if gate is not None:
            gate_decisions = [gate.decide(_legacy_conflict_from_counterfactual(record)) for record in group]
            decisions["legacy_learned_only"] = [
                float(decision["gate_score"]) > float(gate.theta) for decision in gate_decisions
            ]
            decisions["legacy_union"] = [bool(decision["escalate"]) for decision in gate_decisions]
        for policy, policy_decisions in decisions.items():
            summary = summarize_policy(group, policy_decisions, kappa=1.5)
            out.append(
                {
                    "dataset": dataset,
                    "system": system,
                    "family": family,
                    "threshold_profile": threshold_profile,
                    "evidence_regime": evidence_regime,
                    "gate_policy": policy,
                    "validity_scope": "same_row_exhaustive_replay",
                    **summary,
                    "supported_accuracy_under_policy": summary["supported_accuracy"],
                    "rescue_count": summary["rescues"],
                    "harm_count": summary["harms"],
                    "net_rescue": summary["rescues"] - summary["harms"],
                }
            )
    return out


def _gate_score(row: dict[str, Any]) -> float | None:
    conflict = row.get("conflict") if isinstance(row.get("conflict"), dict) else {}
    for field in ("calibrated_escalation_probability", "gate_score", "conflict_score"):
        try:
            value = conflict.get(field)
            if value is not None:
                return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            continue
    return None


def _gate_label(row: dict[str, Any]) -> int | None:
    a = _auto_bool(row, "answer_a_eval")
    b = _auto_bool(row, "answer_b_eval")
    final = _truth(row)
    if a is None or b is None or final is None:
        return None
    return int((a != b) or (final != a))


def gate_calibration_rows(
    rows: list[dict[str, Any]],
    *,
    gate: LogisticGate | Any | None = None,
    bins: int = 10,
    min_events: int = 20,
) -> list[dict[str, Any]]:
    if gate is None:
        return []
    out: list[dict[str, Any]] = []
    for key, group in sorted(_counterfactual_groups(rows).items()):
        dataset, system, family, threshold_profile, evidence_regime = key
        decisions = [gate.decide(_legacy_conflict_from_counterfactual(record)) for record in group]
        for target, score_key in (("RESCUE", "p_rescue"), ("HARM", "p_harm")):
            scores = [float(decision[score_key]) for decision in decisions]
            labels = [int(record["label"] == target) for record in group]
            metrics = predictor_metrics(labels, scores, bins=bins, min_events=min_events)
            out.append(
                {
                    "dataset": dataset,
                    "system": system,
                    "family": family,
                    "threshold_profile": threshold_profile,
                    "evidence_regime": evidence_regime,
                    "target": target,
                    "score_semantics": f"legacy_gate_p_{target.lower()}",
                    "validity_scope": "same_row_exhaustive_replay",
                    "metric": "brier_score",
                    "bin": None,
                    "n": metrics["n"],
                    "positive_n": metrics["positive_n"],
                    "insufficient_events": metrics["insufficient_events"],
                    "avg_score": None,
                    "event_rate": None,
                    "value": metrics["brier_score"],
                }
            )
            for bucket in metrics["reliability_bins"]:
                if not bucket["n"]:
                    continue
                out.append(
                    {
                        "dataset": dataset,
                        "system": system,
                        "family": family,
                        "threshold_profile": threshold_profile,
                        "evidence_regime": evidence_regime,
                        "target": target,
                        "score_semantics": f"legacy_gate_p_{target.lower()}",
                        "validity_scope": "same_row_exhaustive_replay",
                        "metric": "reliability_bin",
                        "bin": bucket["bin"],
                        "n": bucket["n"],
                        "positive_n": metrics["positive_n"],
                        "insufficient_events": metrics["insufficient_events"],
                        "avg_score": bucket["avg_score"],
                        "event_rate": bucket["event_rate"],
                        "value": abs(float(bucket["avg_score"]) - float(bucket["event_rate"])),
                    }
                )
    return out


def gate_calibration_svg(rows: list[dict[str, Any]]) -> str:
    points = [
        row
        for row in rows
        if row.get("metric") == "reliability_bin"
        and row.get("avg_score") not in (None, "")
        and row.get("event_rate") not in (None, "")
    ]
    width, height = 640, 420
    pad = 58

    def xy(x: float, y: float) -> tuple[float, float]:
        return (
            pad + x * (width - 2 * pad),
            height - pad - y * (height - 2 * pad),
        )

    circles = []
    for row in points:
        try:
            x = float(row["avg_score"])
            y = float(row["event_rate"])
            n = max(1.0, float(row.get("n") or 1.0))
        except (TypeError, ValueError):
            continue
        cx, cy = xy(max(0.0, min(1.0, x)), max(0.0, min(1.0, y)))
        radius = max(3.0, min(12.0, 2.5 + n ** 0.5))
        circles.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" fill="#2563eb" fill-opacity="0.55" />'
        )
    x0, y0 = xy(0, 0)
    x1, y1 = xy(1, 1)
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            '<rect width="100%" height="100%" fill="white" />',
            '<text x="58" y="30" font-family="Arial" font-size="18" font-weight="700">Gate calibration</text>',
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="#16a34a" stroke-width="2" stroke-dasharray="6 5" />',
            f'<line x1="{pad}" y1="{height-pad}" x2="{width-pad}" y2="{height-pad}" stroke="#111827" />',
            f'<line x1="{pad}" y1="{pad}" x2="{pad}" y2="{height-pad}" stroke="#111827" />',
            f'<text x="{width/2-80:.1f}" y="{height-16}" font-family="Arial" font-size="13">Mean gate score</text>',
            f'<text x="16" y="{height/2+60:.1f}" font-family="Arial" font-size="13" transform="rotate(-90 16,{height/2+60:.1f})">Observed escalation-usefulness rate</text>',
            *circles,
            "</svg>",
        ]
    )


def threshold_sweep_rows(rows: list[dict[str, Any]], thresholds: list[float] | None = None) -> list[dict[str, Any]]:
    thresholds = thresholds or [round(i / 20, 2) for i in range(0, 21)]
    out: list[dict[str, Any]] = []
    for key, group in sorted(_grouped_rows(rows).items()):
        dataset, system, family, threshold_profile, evidence_regime = key
        if not any(_gate_score(row) is not None for row in group):
            continue
        for threshold in thresholds:
            escalations = rescue = harm = correct = compared = 0
            for row in group:
                score = _gate_score(row)
                a = _auto_bool(row, "answer_a_eval")
                final = _truth(row)
                if score is None or a is None or final is None:
                    continue
                compared += 1
                escalated = score >= threshold
                escalations += int(escalated)
                policy_correct = final if escalated else a
                correct += int(bool(policy_correct))
                rescue += int(escalated and final and not a)
                harm += int(escalated and not final and a)
            if compared:
                out.append(
                    {
                        "dataset": dataset,
                        "system": system,
                        "family": family,
                        "threshold_profile": threshold_profile,
                        "evidence_regime": evidence_regime,
                        "threshold": threshold,
                        "n": compared,
                        "escalation_rate": escalations / compared,
                        "supported_accuracy": correct / compared,
                        "rescue_count": rescue,
                        "harm_count": harm,
                        "net_rescue": rescue - harm,
                    }
                )
    return out


def deterministic_recompute_ablation_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for key, group in sorted(_grouped_rows(rows).items()):
        dataset, system, family, threshold_profile, evidence_regime = key
        n_computed = consistent = deterministic_correct = 0
        for row in group:
            final = row.get("final_answer") if isinstance(row.get("final_answer"), dict) else {}
            if not final.get("formula") and not final.get("operands"):
                continue
            engine = check_formula(
                final.get("formula"),
                final.get("operands"),
                final.get("normalized_value"),
                unit=final.get("unit"),
                scale=final.get("scale"),
                operation_type=final.get("operation_type"),
                numeric_derivation=final.get("numeric_derivation"),
            )
            if engine.get("computed_value") is None:
                continue
            n_computed += 1
            consistent += int(engine.get("calculation_consistent") is True)
            evidence_texts, available_ids = _evidence_texts_and_ids(row)
            repaired = dict(final)
            repaired["normalized_value"] = engine.get("computed_value")
            repaired["answer"] = str(engine.get("computed_value"))
            eval_obj = to_dict(
                evaluate_financial_answer(
                    repaired,
                    str(row.get("gold_answer") or ""),
                    str(row.get("question") or ""),
                    evidence_texts,
                    available_ids,
                )
            )
            deterministic_correct += int(bool(eval_obj.get("value_correct")))
        if n_computed:
            out.append(
                {
                    "dataset": dataset,
                    "system": system,
                    "family": family,
                    "threshold_profile": threshold_profile,
                    "evidence_regime": evidence_regime,
                    "n_computed": n_computed,
                    "formula_consistency_rate": consistent / n_computed,
                    "deterministic_value_accuracy": deterministic_correct / n_computed,
                }
            )
    return out


def cost_decomposition_rows(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "dataset": row.get("dataset"),
            "system": row.get("system"),
            "family": row.get("family"),
            "threshold_profile": row.get("threshold_profile"),
            "evidence_regime": row.get("evidence_regime"),
            "n": row.get("n"),
            "supported_accuracy": row.get("supported_accuracy"),
            "avg_prompt_tokens": row.get("avg_prompt_tokens"),
            "avg_completion_tokens": row.get("avg_completion_tokens"),
            "avg_total_tokens": row.get("avg_total_tokens"),
            "avg_latency_s": row.get("avg_latency_s"),
            "p95_latency_s": row.get("p95_latency_s"),
            "escalation_rate": row.get("escalation_rate"),
            "cost_per_supported_correct": row.get("cost_per_supported_correct"),
        }
        for row in summary_rows
    ]


def baseline_ladder_rows(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    order = {
        "single_rag": 0,
        "self_check": 1,
        "self_consistency_k3": 2,
        "confidence_only_routing": 3,
        "random_budget_matched": 4,
        "confab": 5,
        "full_arbitration": 6,
        "cross_family_confab": 7,
    }
    rows = sorted(
        summary_rows,
        key=lambda r: (
            str(r.get("dataset")),
            str(r.get("family")),
            str(r.get("evidence_regime")),
            order.get(str(r.get("system")), 99),
            str(r.get("threshold_profile")),
        ),
    )
    return [
        {
            "dataset": row.get("dataset"),
            "family": row.get("family"),
            "evidence_regime": row.get("evidence_regime"),
            "system": row.get("system"),
            "threshold_profile": row.get("threshold_profile"),
            "n": row.get("n"),
            "supported_accuracy": row.get("supported_accuracy"),
            "evidence_supported_rate": row.get("evidence_supported_rate"),
            "answer_acceptance_rate": row.get("answer_acceptance_rate"),
            "avg_total_tokens": row.get("avg_total_tokens"),
            "p95_latency_s": row.get("p95_latency_s"),
            "escalation_rate": row.get("escalation_rate"),
        }
        for row in rows
    ]


def summarize_group(rows: list[dict[str, Any]]) -> dict[str, Any]:
    correct = [1.0 if c else 0.0 for c in (final_correct(row) for row in rows) if c is not None]
    numeric = []
    supported = []
    unsupported_claim = []
    unsupported_correct = []
    # Decomposition triplet (v6 delta 2) + abstention dual reporting (delta 12).
    abstained = []
    answered_correct = []  # supported accuracy on the answered subset
    numeric_and_supported = []  # P(supported | numeric_correct) numerator basis
    prompt_tokens = []
    completion_tokens = []
    total_tokens = []
    latency = []
    escalated = []
    parse_fail = []
    stale = []
    schema_valid = []
    computed_answer = []
    operand_presence = []
    formula_presence = []
    operand_evidence_id = []
    valid_citation = []
    calculation_consistency = []
    answer_acceptance = []
    operand_role = []
    both_candidates_invalid = []
    for row in rows:
        eval_obj = row.get("final_eval") or row.get("automatic_eval") or {}
        compliance = prompt_compliance(row)
        schema_valid.append(1.0 if compliance.get("schema_valid") else 0.0)
        computed_answer.append(1.0 if compliance.get("computed_answer") else 0.0)
        if compliance.get("computed_answer"):
            operand_presence.append(1.0 if compliance.get("operands_present") else 0.0)
            formula_presence.append(1.0 if compliance.get("formula_present") else 0.0)
            operand_evidence_id.append(float(compliance.get("operand_evidence_id_rate") or 0.0))
        if compliance.get("valid_citation") is not None:
            valid_citation.append(1.0 if compliance.get("valid_citation") else 0.0)
        final_answer = row.get("final_answer") if isinstance(row.get("final_answer"), dict) else {}
        if final_answer.get("answer_valid_for_acceptance") is not None:
            answer_acceptance.append(1.0 if final_answer.get("answer_valid_for_acceptance") else 0.0)
        if final_answer.get("operand_role_rate") is not None:
            operand_role.append(float(final_answer.get("operand_role_rate") or 0.0))
        if row.get("both_candidates_invalid") is not None:
            both_candidates_invalid.append(1.0 if row.get("both_candidates_invalid") else 0.0)
        row_abstained = bool(final_answer.get("abstain"))
        abstained.append(1.0 if row_abstained else 0.0)
        row_correct = final_correct(row)
        if not row_abstained and row_correct is not None:
            answered_correct.append(1.0 if row_correct else 0.0)
        row_numeric: bool | None = None
        if isinstance(eval_obj, dict) and "value_correct" in eval_obj:
            row_numeric = bool(eval_obj.get("value_correct"))
            numeric.append(1.0 if row_numeric else 0.0)
        else:
            n = automatic_numeric_correct(row.get("final_answer_text", ""), row.get("gold_answer", ""))
            if n is not None:
                row_numeric = bool(n)
                numeric.append(1.0 if n else 0.0)
        if isinstance(eval_obj, dict) and "evidence_supported" in eval_obj:
            supported.append(1.0 if eval_obj.get("evidence_supported") else 0.0)
            if row_numeric:
                numeric_and_supported.append(1.0 if eval_obj.get("evidence_supported") else 0.0)
        if isinstance(eval_obj, dict) and "unsupported_claim" in eval_obj:
            unsupported_claim.append(1.0 if eval_obj.get("unsupported_claim") else 0.0)
        if isinstance(eval_obj, dict) and "unsupported_correct" in eval_obj:
            unsupported_correct.append(1.0 if eval_obj.get("unsupported_correct") else 0.0)
        if isinstance(eval_obj, dict) and eval_obj.get("calculation_consistent") is not None:
            calculation_consistency.append(1.0 if eval_obj.get("calculation_consistent") else 0.0)
        usage = row.get("usage") or {}
        if "prompt_tokens" in usage:
            prompt_tokens.append(float(usage["prompt_tokens"]))
        if "completion_tokens" in usage:
            completion_tokens.append(float(usage["completion_tokens"]))
        if "total_tokens" in usage:
            total_tokens.append(float(usage["total_tokens"]))
        if "latency_s" in usage:
            latency.append(float(usage["latency_s"]))
        if "escalated" in row:
            escalated.append(1.0 if row.get("escalated") else 0.0)
        parse_fail.append(1.0 if row.get("parse_warning") == "json_parse_failed" else 0.0)
        stale.append(1.0 if row.get("stale_output") else 0.0)
    lo, hi = bootstrap_ci(correct)
    supported_n = sum(correct)
    total_tokens_sum = sum(total_tokens)
    return {
        "n": len(rows),
        "accuracy": mean(correct),
        "supported_accuracy": mean(correct),
        "supported_accuracy_ci_low": lo,
        "supported_accuracy_ci_high": hi,
        "accuracy_ci_low": lo,
        "accuracy_ci_high": hi,
        "numeric_accuracy": mean(numeric),
        "numeric_n": len(numeric),
        "evidence_supported_rate": mean(supported),
        "p_supported_given_numeric_correct": mean(numeric_and_supported),
        "p_supported_given_numeric_n": len(numeric_and_supported),
        "abstain_rate": mean(abstained),
        "supported_accuracy_answered_only": mean(answered_correct),
        "answered_n": len(answered_correct),
        "unsupported_claim_rate": mean(unsupported_claim),
        "unsupported_correct_rate": mean(unsupported_correct),
        "avg_prompt_tokens": mean(prompt_tokens),
        "avg_completion_tokens": mean(completion_tokens),
        "avg_total_tokens": mean(total_tokens),
        "avg_latency_s": mean(latency),
        "p95_latency_s": percentile(latency, 0.95),
        "escalation_rate": mean(escalated),
        "json_failure_rate": mean(parse_fail),
        "stale_output_rate": mean(stale),
        "cost_per_supported_correct": total_tokens_sum / supported_n if supported_n else None,
        "schema_valid_rate": mean(schema_valid),
        "computed_answer_rate": mean(computed_answer),
        "operand_presence_rate": mean(operand_presence),
        "formula_presence_rate": mean(formula_presence),
        "operand_evidence_id_rate": mean(operand_evidence_id),
        "valid_citation_rate": mean(valid_citation),
        "calculation_consistency_rate": mean(calculation_consistency),
        "answer_acceptance_rate": mean(answer_acceptance),
        "operand_role_rate": mean(operand_role),
        "both_candidates_invalid_rate": mean(both_candidates_invalid),
    }


def arbitration_outcomes(rows: list[dict[str, Any]]) -> dict[str, Any]:
    candidates = [r for r in rows if r.get("answer_b") or r.get("escalated")]
    disagreements = 0
    counts: dict[str, int] = defaultdict(int)
    for row in candidates:
        answer_a = row.get("answer_a") if isinstance(row.get("answer_a"), dict) else {}
        answer_b = row.get("answer_b") if isinstance(row.get("answer_b"), dict) else {}
        diff = relative_numeric_diff(json_answer_text(answer_a), json_answer_text(answer_b))
        text_disagree = (row.get("conflict") or {}).get("decision") == "major_conflict_arbitrate"
        if text_disagree or (diff is not None and diff > 0.01):
            disagreements += 1
        counts[classify_arbitration_outcome(row)] += 1
    total = sum(counts.values())
    return {
        "cross_family_disagreements": disagreements,
        "arbitration_outcome_counts": dict(sorted(counts.items())),
        "arbitration_outcome_rates": {
            key: value / total for key, value in sorted(counts.items())
        } if total else {},
    }


def complementarity_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if not isinstance(row.get("answer_a_eval"), dict) or not isinstance(row.get("answer_b_eval"), dict):
            continue
        groups[group_key(row)].append(row)
    out: list[dict[str, Any]] = []
    for (dataset, system, family, threshold_profile, evidence_regime), group in sorted(groups.items()):
        both_correct = a_only = b_only = wrong_agreement = final_rescue = final_harm = compared = 0
        for row in group:
            a = _auto_bool(row, "answer_a_eval")
            b = _auto_bool(row, "answer_b_eval")
            final = _auto_bool(row, "automatic_eval")
            if a is None or b is None:
                continue
            compared += 1
            if a and b:
                both_correct += 1
            elif a and not b:
                a_only += 1
            elif b and not a:
                b_only += 1
            else:
                wrong_agreement += 1
            if final is True and (a is False or b is False):
                final_rescue += 1
            if final is False and (a is True or b is True):
                final_harm += 1
        if compared:
            out.append(
                {
                    "dataset": dataset,
                    "system": system,
                    "family": family,
                    "threshold_profile": threshold_profile,
                    "evidence_regime": evidence_regime,
                    "n": compared,
                    "both_correct": both_correct,
                    "a_only_correct": a_only,
                    "b_only_correct": b_only,
                    "wrong_agreement": wrong_agreement,
                    "wrong_agreement_rate": wrong_agreement / compared,
                    "complementarity_rate": (a_only + b_only) / compared,
                    "automatic_rescue_count": final_rescue,
                    "automatic_harm_count": final_harm,
                    "automatic_net_rescue": final_rescue - final_harm,
                }
            )
    return out


def row_threshold(row: dict[str, Any]) -> str:
    return str(row.get("threshold_profile") or "none")


def comparable_key(row: dict[str, Any], system: str | None = None) -> tuple[str, str, str, str, str]:
    return (
        str(row.get("instance_id")),
        system or str(row.get("system")),
        str(row.get("family")),
        row_threshold(row),
        str(row.get("evidence_regime") or "unknown"),
    )


def cost_per_corrected(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_instance_system: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for row in rows:
        key = comparable_key(row)
        by_instance_system[key] = row
    out: list[dict[str, Any]] = []
    grouped: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(str(row.get("dataset")), str(row.get("family")), row_threshold(row), str(row.get("evidence_regime") or "unknown"))].append(row)
    for (dataset, family, threshold_profile, evidence_regime), group in grouped.items():
        systems = sorted({str(r.get("system")) for r in group if r.get("system") != "single_rag"})
        for system in systems:
            fixed = 0
            extra_tokens = 0.0
            compared = 0
            for row in group:
                if row.get("system") != system:
                    continue
                row_ev = str(row.get("evidence_regime") or "unknown")
                base = by_instance_system.get((str(row.get("instance_id")), "single_rag", family, threshold_profile, row_ev))
                if not base:
                    base = by_instance_system.get((str(row.get("instance_id")), "single_rag", family, "none", row_ev))
                if not base:
                    continue
                compared += 1
                row_correct = bool(final_correct(row))
                base_correct = bool(final_correct(base))
                if row_correct and not base_correct:
                    fixed += 1
                extra_tokens += float((row.get("usage") or {}).get("total_tokens", 0)) - float((base.get("usage") or {}).get("total_tokens", 0))
            if compared:
                out.append(
                    {
                        "dataset": dataset,
                        "family": family,
                        "threshold_profile": threshold_profile,
                        "evidence_regime": evidence_regime,
                        "system": system,
                        "compared": compared,
                        "errors_fixed_vs_single_rag": fixed,
                        "avg_extra_tokens_vs_single_rag": extra_tokens / compared,
                        "tokens_per_corrected_answer": extra_tokens / fixed if fixed else None,
                    }
                )
    return out


def pairwise_tradeoffs(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lookup = {
        (row["dataset"], row["system"], row["family"], row["threshold_profile"], row.get("evidence_regime", "unknown")): row
        for row in summary_rows
    }
    out: list[dict[str, Any]] = []
    for row in summary_rows:
        if row["system"] != "confab":
            continue
        evreg = row.get("evidence_regime", "unknown")
        key_full = (row["dataset"], "full_arbitration", row["family"], "none", evreg)
        full = lookup.get(key_full) or lookup.get((row["dataset"], "full_arbitration", row["family"], row["threshold_profile"], evreg))
        single = lookup.get((row["dataset"], "single_rag", row["family"], "none", evreg))
        rec = {
            "dataset": row["dataset"],
            "family": row["family"],
            "threshold_profile": row["threshold_profile"],
            "evidence_regime": evreg,
            "confab_accuracy": row.get("accuracy"),
            "confab_avg_total_tokens": row.get("avg_total_tokens"),
        }
        if full:
            full_tokens = full.get("avg_total_tokens") or 0
            rec.update(
                {
                    "full_arbitration_accuracy": full.get("accuracy"),
                    "quality_gap_vs_full_arbitration": (full.get("accuracy") or 0) - (row.get("accuracy") or 0),
                    "token_savings_vs_full_arbitration": 1 - ((row.get("avg_total_tokens") or 0) / full_tokens) if full_tokens else None,
                }
            )
        if single:
            rec.update(
                {
                    "single_rag_accuracy": single.get("accuracy"),
                    "accuracy_gain_vs_single_rag": (row.get("accuracy") or 0) - (single.get("accuracy") or 0),
                    "token_multiplier_vs_single_rag": ((row.get("avg_total_tokens") or 0) / (single.get("avg_total_tokens") or 1)),
                }
            )
        out.append(rec)
    return out


def group_key(row: dict[str, Any]) -> tuple[str, str, str, str, str]:
    return (
        str(row.get("dataset")),
        str(row.get("system")),
        str(row.get("family")),
        row_threshold(row),
        str(row.get("evidence_regime") or "unknown"),
    )


def system_instance_scores(rows: list[dict[str, Any]]) -> dict[tuple[str, str, str, str, str], dict[str, int]]:
    out: dict[tuple[str, str, str, str, str], dict[str, int]] = defaultdict(dict)
    for row in rows:
        score = final_correct(row)
        if score is None:
            continue
        out[group_key(row)][str(row.get("instance_id"))] = 1 if score else 0
    return out


def paired_comparisons(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    scores = system_instance_scores(rows)
    out: list[dict[str, Any]] = []
    comparison_map = {
        "confab": [
            "single_rag",
            "self_check",
            "self_consistency_k3",
            "confidence_only_routing",
            "random_budget_matched",
            "full_arbitration",
        ],
        "cross_family_confab": ["cross_family_full_arbitration"],
    }
    for key, confab_scores in scores.items():
        dataset, system, family, threshold, evidence_regime = key
        if system not in comparison_map:
            continue
        for baseline in comparison_map[system]:
            base_thresholds = [threshold] if baseline == "random_budget_matched" else ["none", threshold]
            baseline_scores = None
            for base_threshold in base_thresholds:
                baseline_scores = scores.get((dataset, baseline, family, base_threshold, evidence_regime))
                if baseline_scores:
                    break
            if not baseline_scores:
                continue
            ids = sorted(set(confab_scores) & set(baseline_scores))
            if not ids:
                continue
            a = [confab_scores[item_id] for item_id in ids]
            b = [baseline_scores[item_id] for item_id in ids]
            confab_rows = [
                row for row in rows
                if group_key(row) == key and str(row.get("instance_id")) in ids
            ]
            baseline_rows = [
                row for row in rows
                if str(row.get("dataset")) == dataset
                and str(row.get("system")) == baseline
                and str(row.get("family")) == family
                and row_threshold(row) in base_thresholds
                and str(row.get("evidence_regime") or "unknown") == evidence_regime
                and str(row.get("instance_id")) in ids
            ]
            confab_cost_by_id = {str(row.get("instance_id")): float((row.get("usage") or {}).get("total_tokens", 0.0) or 0.0) for row in confab_rows}
            baseline_cost_by_id = {str(row.get("instance_id")): float((row.get("usage") or {}).get("total_tokens", 0.0) or 0.0) for row in baseline_rows}
            cost_ids = [item_id for item_id in ids if item_id in confab_cost_by_id and item_id in baseline_cost_by_id]
            boot = paired_bootstrap_delta([float(x) for x in a], [float(x) for x in b], n_boot=2000, seed=13)
            mc = mcnemar_exact(a, b)
            cost_boot = None
            if cost_ids:
                cost_boot = paired_bootstrap_cost_delta(
                    [confab_cost_by_id[item_id] for item_id in cost_ids],
                    [baseline_cost_by_id[item_id] for item_id in cost_ids],
                    n_boot=2000,
                    seed=13,
                )
            out.append(
                {
                    "dataset": dataset,
                    "family": family,
                    "threshold_profile": threshold,
                    "evidence_regime": evidence_regime,
                    "target_system": system,
                    "baseline": baseline,
                    "n_pairs": len(ids),
                    "supported_accuracy_delta": boot["delta_mean"],
                    "ci_low": boot["ci_low"],
                    "ci_high": boot["ci_high"],
                    "confab_wrong_baseline_right": mc["b01_a_wrong_b_right"],
                    "confab_right_baseline_wrong": mc["b10_a_right_b_wrong"],
                    "mcnemar_p": mc["p_value"],
                    "cost_delta_mean": None if cost_boot is None else cost_boot["delta_mean"],
                    "cost_delta_ci_low": None if cost_boot is None else cost_boot["ci_low"],
                    "cost_delta_ci_high": None if cost_boot is None else cost_boot["ci_high"],
                }
            )
    corrections = holm_bonferroni([float(row["mcnemar_p"]) for row in out]) if out else []
    for row, correction in zip(out, corrections):
        row["holm_adjusted_mcnemar_p"] = correction["holm_adjusted_p"]
        row["holm_reject_0_05"] = correction["holm_reject"]
    return out


def flag_stale(rows: list[dict[str, Any]], protocol_version: str | None, evidence_regime: str | None) -> None:
    for row in rows:
        stale = False
        if protocol_version and str(row.get("protocol_version")) != protocol_version:
            stale = True
        if evidence_regime and str(row.get("evidence_regime")) != evidence_regime:
            stale = True
        row["stale_output"] = stale


def _answer_for_eval(row: dict[str, Any], key: str) -> dict[str, Any] | None:
    answer = row.get(key)
    if not isinstance(answer, dict):
        return None
    answer = dict(answer)
    if row.get("parse_warning") == "json_parse_failed" and key == "final_answer":
        answer["_parse_error"] = True
    return answer


def _evidence_texts_and_ids(row: dict[str, Any]) -> tuple[list[dict[str, str]], set[str]]:
    evidence = row.get("evidence") if isinstance(row.get("evidence"), list) else []
    texts: list[dict[str, str]] = []
    ids: set[str] = set()
    for idx, item in enumerate(evidence, start=1):
        if not isinstance(item, dict):
            continue
        evidence_id = str(item.get("evidence_id") or item.get("id") or f"e{idx}")
        text = item.get("text")
        if evidence_id not in (None, ""):
            ids.add(str(evidence_id))
        texts.append({"evidence_id": str(evidence_id), "text": str(text or "")})
    return texts, ids


def recompute_automatic_evals(rows: list[dict[str, Any]]) -> dict[str, Any]:
    changed_final = 0
    changed_evidence = 0
    for row in rows:
        evidence_texts, available_evidence_ids = _evidence_texts_and_ids(row)
        question = str(row.get("question", ""))
        gold = str(row.get("gold_answer", ""))
        previous_eval = row.get("final_eval") if isinstance(row.get("final_eval"), dict) else {}
        final_answer = _answer_for_eval(row, "final_answer")
        if final_answer is not None:
            final_answer = enrich_answer_with_acceptance(final_answer, evidence_texts, question)
            row["final_answer"] = final_answer
            final_eval = to_dict(evaluate_financial_answer(final_answer, gold, question, evidence_texts, available_evidence_ids))
            if previous_eval.get("automatic_supported_correct") != final_eval.get("automatic_supported_correct"):
                changed_final += 1
            if previous_eval.get("evidence_supported") != final_eval.get("evidence_supported"):
                changed_evidence += 1
            row["final_eval"] = final_eval
            row["automatic_eval"] = final_eval
            row["automatic_correct"] = bool(final_eval.get("automatic_supported_correct"))
            row["automatic_supported_correct"] = final_eval.get("automatic_supported_correct")
            row["automatic_screen_pass"] = final_eval.get("automatic_screen_pass", final_eval.get("automatic_supported_correct"))
            row["automatic_screening_only"] = True
            row["manual_required"] = True
            row["answer_valid_for_acceptance"] = final_answer.get("answer_valid_for_acceptance")
            row["acceptance_errors"] = final_answer.get("acceptance_errors")
            row["acceptance_warnings"] = final_answer.get("acceptance_warnings")
            row["answer_acceptance"] = {
                key: final_answer.get(key)
                for key in [
                    "answer_valid_for_acceptance",
                    "manual_required",
                    "acceptance_errors",
                    "acceptance_warnings",
                    "qualitative_answer",
                    "computed_answer",
                    "computed_value",
                    "calculation_consistent",
                    "calculation_engine_tier",
                    "operand_role_rate",
                    "evidence_supported",
                    "evidence_ids_valid",
                    "support_tier",
                ]
            }
        answer_a = _answer_for_eval(row, "answer_a")
        if answer_a is not None:
            answer_a = enrich_answer_with_acceptance(answer_a, evidence_texts, question)
            row["answer_a"] = answer_a
            row["answer_a_eval"] = to_dict(evaluate_financial_answer(answer_a, gold, question, evidence_texts, available_evidence_ids))
        answer_b = _answer_for_eval(row, "answer_b")
        if answer_b is not None:
            answer_b = enrich_answer_with_acceptance(answer_b, evidence_texts, question)
            row["answer_b"] = answer_b
            row["answer_b_eval"] = to_dict(evaluate_financial_answer(answer_b, gold, question, evidence_texts, available_evidence_ids))
        if answer_a is not None and answer_b is not None:
            pair_acceptance = {
                "answer_a_valid_for_acceptance": bool(answer_a.get("answer_valid_for_acceptance")),
                "answer_b_valid_for_acceptance": bool(answer_b.get("answer_valid_for_acceptance")),
                "manual_required": not (
                    bool(answer_a.get("answer_valid_for_acceptance"))
                    or bool(answer_b.get("answer_valid_for_acceptance"))
                ),
                "reason": (
                    "both_candidates_invalid"
                    if not bool(answer_a.get("answer_valid_for_acceptance"))
                    and not bool(answer_b.get("answer_valid_for_acceptance"))
                    else "candidate_available"
                ),
            }
            row["answer_pair_acceptance"] = pair_acceptance
            row["both_candidates_invalid"] = pair_acceptance["reason"] == "both_candidates_invalid"
    return {
        "recomputed_auto_eval": True,
        "auto_eval_version": "finqa_operand_support_v2",
        "rows_rescored": len(rows),
        "automatic_supported_correct_changed_rows": changed_final,
        "evidence_supported_changed_rows": changed_evidence,
    }


def oracle_capture_rows(
    rows: list[dict[str, Any]],
    *,
    gate: LogisticGate | Any | None = None,
    min_confidence: float = 0.6,
    confidence_gap: float = 0.25,
) -> list[dict[str, Any]]:
    """Replay policies on one shared set of exhaustive arbitration outcomes."""

    out: list[dict[str, Any]] = []
    for key, group in sorted(_counterfactual_groups(rows).items()):
        dataset, source_system, family, threshold_profile, evidence_regime = key
        decisions: dict[str, list[bool]] = {
            "historical_confidence": [
                float(record["confidence_min"]) < min_confidence
                or float(record["confidence_gap"]) > confidence_gap
                for record in group
            ],
            "hard_rules_only": [bool(record["hard_rule_fired"]) for record in group],
            "always": [True] * len(group),
        }
        if gate is not None:
            replay = [gate.decide(_legacy_conflict_from_counterfactual(record)) for record in group]
            decisions["legacy_learned_only"] = [
                float(decision["gate_score"]) > float(gate.theta) for decision in replay
            ]
            decisions["legacy_union"] = [bool(decision["escalate"]) for decision in replay]
        for policy, policy_decisions in decisions.items():
            summary = summarize_policy(group, policy_decisions, kappa=1.5)
            out.append(
                {
                    "system": policy,
                    "source_system": source_system,
                    "dataset": dataset,
                    "family": family,
                    "threshold_profile": threshold_profile,
                    "evidence_regime": evidence_regime,
                    "paired_instances": summary["n"],
                    "oracle_rescues": summary["total_available_rescues"],
                    "captured_rescues": summary["rescues"],
                    "oracle_capture": summary["rescue_capture"],
                    "escalation_rate": summary["escalation_rate"],
                    "realized_harms": summary["harms"],
                    "validity_scope": "same_row_exhaustive_replay",
                }
            )
    return out


def icer_rows(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """ICER vs single RAG: marginal tokens per additional supported-correct
    answer - the literal deployment question (v6 section 10)."""
    base: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for rec in summary_rows:
        if rec.get("system") == "single_rag":
            base[(rec["dataset"], rec["family"], rec["evidence_regime"], rec["threshold_profile"])] = rec
    out: list[dict[str, Any]] = []
    for rec in summary_rows:
        if rec.get("system") == "single_rag":
            continue
        baseline = base.get(
            (rec["dataset"], rec["family"], rec["evidence_regime"], rec["threshold_profile"])
        ) or base.get((rec["dataset"], rec["family"], rec["evidence_regime"], "none"))
        if baseline is None:
            continue
        try:
            quality_delta = float(rec["supported_accuracy"]) - float(baseline["supported_accuracy"])
            cost_delta = float(rec["avg_total_tokens"]) - float(baseline["avg_total_tokens"])
        except (TypeError, ValueError):
            continue
        out.append(
            {
                "system": rec["system"],
                "dataset": rec["dataset"],
                "family": rec["family"],
                "threshold_profile": rec["threshold_profile"],
                "evidence_regime": rec["evidence_regime"],
                "supported_accuracy_delta_vs_single": quality_delta,
                "avg_tokens_delta_vs_single": cost_delta,
                "icer_tokens_per_supported_correct": (
                    cost_delta / quality_delta if abs(quality_delta) > 1e-9 else None
                ),
            }
        )
    return out


def arbitrator_preference_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Self-preference audit (v6 delta 10): P(arbitrator selects same-family
    answer | A correct only, B correct only, both, neither), from logs at zero
    cost. Mandatory whenever any cross-family claim ships."""
    out: list[dict[str, Any]] = []
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if str(row.get("system")) != "cross_family_confab" or not row.get("escalated"):
            continue
        selected = str((row.get("final_answer") or {}).get("selected_source") or "")
        if selected not in {"answer_a", "answer_b"}:
            continue
        groups[(str(row.get("dataset")), str(row.get("arbitrator_model") or ""))].append(row)
    for (dataset, arbitrator), group in sorted(groups.items()):
        strata: dict[str, dict[str, int]] = defaultdict(lambda: {"same_family": 0, "total": 0})
        for row in group:
            a_ok = _auto_bool(row, "answer_a_eval")
            b_ok = _auto_bool(row, "answer_b_eval")
            stratum = (
                "both_correct" if a_ok and b_ok
                else "a_correct_only" if a_ok
                else "b_correct_only" if b_ok
                else "neither_correct"
            )
            selected = str((row.get("final_answer") or {}).get("selected_source"))
            # In cross_family runs answer_a comes from the first family of the pair
            # ("llama+qwen|arb=llama" in June, "nemotron+minimax|arb=nemotron" in R1);
            # the arbitrator family comes from the "...|arb=<fam>" suffix.
            label = str(row.get("family") or "")
            arb_family = label.rsplit("arb=", 1)[-1]
            a_family = label.split("|", 1)[0].split("+", 1)[0] if "+" in label else "llama"
            same_family_choice = (selected == "answer_a") == (arb_family == a_family)
            strata[stratum]["total"] += 1
            strata[stratum]["same_family"] += int(same_family_choice)
        for stratum, counts in sorted(strata.items()):
            out.append(
                {
                    "dataset": dataset,
                    "arbitrator_model": arbitrator,
                    "stratum": stratum,
                    "n": counts["total"],
                    "p_selects_same_family": (
                        counts["same_family"] / counts["total"] if counts["total"] else None
                    ),
                }
            )
    return out


def order_swap_rate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Both-order consistency on rows run with --force_ab_order ab AND ba
    (matched on instance/system/family): rate of arbitrator verdict flips."""
    by_key: dict[tuple[str, str, str, str], dict[str, str]] = defaultdict(dict)
    for row in rows:
        order = row.get("ab_order")
        if order not in {"ab", "ba"} or not row.get("escalated"):
            continue
        run_key = str(row.get("run_key") or "")
        if "::ab_" not in run_key:
            continue  # only forced both-order runs are paired
        key = (
            str(row.get("instance_id")),
            str(row.get("system")),
            str(row.get("family")),
            row_threshold(row),
        )
        selected = str((row.get("final_answer") or {}).get("selected_source") or "")
        by_key[key][order] = selected
    paired = [v for v in by_key.values() if "ab" in v and "ba" in v]
    swaps = sum(1 for v in paired if v["ab"] != v["ba"])
    return {
        "paired_rows": len(paired),
        "swaps": swaps,
        "order_swap_rate": swaps / len(paired) if paired else None,
    }


def load_manual_audit(path: str | None) -> list[dict[str, Any]]:
    if not path:
        return []
    return validate_manual_audit(path)


def parse_binary(value: Any) -> float | None:
    text = str(value or "").strip().lower()
    if text in {"1", "true", "yes", "y"}:
        return 1.0
    if text in {"0", "false", "no", "n"}:
        return 0.0
    return None


def manual_audit_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"n": 0}
    out: dict[str, Any] = {"n": len(rows)}
    for key in [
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
    ]:
        vals = [v for v in (parse_binary(row.get(key)) for row in rows) if v is not None]
        out[f"{key}_rate"] = mean(vals)
        out[f"{key}_labeled_n"] = len(vals)
    out["labeled_n"] = min(
        int(out.get("final_correct_labeled_n") or 0),
        int(out.get("evidence_supported_labeled_n") or out.get("provenance_correct_labeled_n") or 0),
    )
    by_system: dict[str, list[float]] = defaultdict(list)
    by_pair_key: dict[tuple[str, str, str, str, str], dict[str, float]] = defaultdict(dict)
    for row in rows:
        value = parse_binary(row.get("final_correct"))
        if value is not None:
            system = str(row.get("system") or "unknown")
            by_system[system].append(value)
            pair_key = (
                str(row.get("instance_id")),
                str(row.get("dataset")),
                str(row.get("family")),
                str(row.get("threshold_profile") or "none"),
                str(row.get("evidence_regime") or "unknown"),
            )
            by_pair_key[pair_key][system] = value
    out["final_correct_rate_by_system"] = {
        system: mean(vals) for system, vals in sorted(by_system.items()) if vals
    }
    def paired_delta(baseline: str) -> float | None:
        deltas = [vals["confab"] - vals[baseline] for vals in by_pair_key.values() if "confab" in vals and baseline in vals]
        out[f"manual_paired_n_vs_{baseline}"] = len(deltas)
        return mean(deltas)

    out["manual_final_accuracy_delta_vs_single"] = paired_delta("single_rag")
    out["manual_final_accuracy_delta_vs_self_check"] = paired_delta("self_check")
    out["manual_final_accuracy_delta_vs_random_budget_matched"] = paired_delta("random_budget_matched")
    counts: dict[str, dict[str, int]] = {}
    for key in ["conflict_label", "arbitration_outcome", "error_category"]:
        bucket: dict[str, int] = defaultdict(int)
        for row in rows:
            value = str(row.get(key) or "").strip() or "unlabeled"
            bucket[value] += 1
        counts[key] = dict(sorted(bucket.items()))
    out["label_counts"] = counts
    arbitration = {
        key: value
        for key, value in counts.get("arbitration_outcome", {}).items()
        if key != "unlabeled"
    }
    arbitration_total = sum(arbitration.values())
    if arbitration_total:
        out["manual_harm_rate"] = arbitration.get("harm", 0) / arbitration_total
        out["manual_rescue_rate"] = arbitration.get("rescue", 0) / arbitration_total
    out["cohen_kappa_final_correct"] = cohen_kappa(rows, "final_correct")
    out["cohen_kappa_evidence_supported"] = cohen_kappa(rows, "evidence_supported")
    out["validity_final_correct"] = audit_validity(rows, "final_correct", min_double_labeled_items=1)
    out["validity_evidence_supported"] = audit_validity(rows, "evidence_supported", min_double_labeled_items=1)
    return out


def manual_auto_agreement_rows(auto_rows: list[dict[str, Any]], manual_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    auto_lookup: dict[tuple[str, str, str, str, str, str], dict[str, Any]] = {}
    for row in auto_rows:
        key = (
            str(row.get("instance_id")),
            str(row.get("dataset")),
            str(row.get("system")),
            str(row.get("family")),
            str(row.get("threshold_profile") or "none"),
            str(row.get("evidence_regime") or "unknown"),
        )
        auto_lookup[key] = row
    out: list[dict[str, Any]] = []
    for row in manual_rows:
        key = (
            str(row.get("instance_id")),
            str(row.get("dataset")),
            str(row.get("system")),
            str(row.get("family")),
            str(row.get("threshold_profile") or "none"),
            str(row.get("evidence_regime") or "unknown"),
        )
        auto = auto_lookup.get(key)
        if not auto:
            continue
        manual_final = parse_bool(row.get("final_correct"))
        manual_supported = parse_bool(row.get("evidence_supported"))
        auto_final = _auto_bool(auto, "automatic_eval")
        eval_obj = auto.get("automatic_eval") if isinstance(auto.get("automatic_eval"), dict) else {}
        auto_supported = eval_obj.get("evidence_supported")
        out.append(
            {
                "audit_key": audit_item_key(row),
                "instance_id": row.get("instance_id"),
                "dataset": row.get("dataset"),
                "system": row.get("system"),
                "family": row.get("family"),
                "threshold_profile": row.get("threshold_profile") or "none",
                "evidence_regime": row.get("evidence_regime") or "unknown",
                "manual_final_correct": manual_final,
                "automatic_supported_correct": 1 if auto_final else 0 if auto_final is not None else None,
                "manual_evidence_supported": manual_supported,
                "automatic_evidence_supported": 1 if auto_supported else 0 if auto_supported is not None else None,
                "final_agreement": None if manual_final is None or auto_final is None else int(bool(manual_final) == bool(auto_final)),
                "evidence_agreement": None if manual_supported is None or auto_supported is None else int(bool(manual_supported) == bool(auto_supported)),
            }
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--out_dir", required=True)
    parser.add_argument("--manual_audit", default=None)
    parser.add_argument("--protocol_version", default=None)
    parser.add_argument("--evidence_regime", default=None)
    parser.add_argument("--gate_config", default=None)
    parser.add_argument("--experiment_config", default=None)
    parser.add_argument("--exclude_stale", action="store_true")
    parser.add_argument("--no_recompute_auto_eval", action="store_true")
    args = parser.parse_args()

    rows = [r for r in read_jsonl(args.input) if not r.get("error")]
    flag_stale(rows, args.protocol_version, args.evidence_regime)
    if args.exclude_stale:
        rows = [row for row in rows if not row.get("stale_output")]
    out_dir = Path(args.out_dir)
    recompute_summary = {"recomputed_auto_eval": False}
    if not args.no_recompute_auto_eval:
        recompute_summary = recompute_automatic_evals(rows)
    groups: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[
            (
                str(row.get("dataset")),
                str(row.get("system")),
                str(row.get("family")),
                row_threshold(row),
                str(row.get("evidence_regime") or "unknown"),
            )
        ].append(row)
    summary_rows: list[dict[str, Any]] = []
    for (dataset, system, family, threshold_profile, evidence_regime), group in sorted(groups.items()):
        rec = {
            "dataset": dataset,
            "system": system,
            "family": family,
            "threshold_profile": threshold_profile,
            "evidence_regime": evidence_regime,
        }
        rec.update(summarize_group(group))
        summary_rows.append(rec)
    tradeoffs = pairwise_tradeoffs(summary_rows)
    manual_rows = load_manual_audit(args.manual_audit)

    gate = LogisticGate.load(args.gate_config) if args.gate_config else None
    confidence_min = 0.6
    confidence_gap = 0.25
    if args.experiment_config:
        experiment_config = json.loads(Path(args.experiment_config).read_text(encoding="utf-8"))
        confidence_config = experiment_config.get("confidence_only_routing") or {}
        confidence_min = float(confidence_config.get("min_confidence", confidence_min))
        confidence_gap = float(confidence_config.get("confidence_gap", confidence_gap))

    oracle_capture = oracle_capture_rows(
        rows,
        gate=gate,
        min_confidence=confidence_min,
        confidence_gap=confidence_gap,
    )
    icer = icer_rows(summary_rows)
    arbitrator_bias = arbitrator_preference_table(rows)
    attribution = attribution_metrics_rows(rows)
    wrong_agreement = wrong_agreement_rows(rows)
    failure_taxonomy = failure_taxonomy_rows(rows)
    gate_ablation = gate_ablation_rows(
        rows,
        gate=gate,
        min_confidence=confidence_min,
        confidence_gap=confidence_gap,
    )
    gate_calibration = gate_calibration_rows(rows, gate=gate)
    gate_threshold_sweep = threshold_sweep_rows(rows)
    deterministic_recompute = deterministic_recompute_ablation_rows(rows)
    cost_decomposition = cost_decomposition_rows(summary_rows)
    baseline_ladder = baseline_ladder_rows(summary_rows)
    summary = {
        "input": args.input,
        "num_records": len(rows),
        "groups": summary_rows,
        "arbitration": arbitration_outcomes(rows),
        "cost_per_corrected": cost_per_corrected(rows),
        "tradeoffs": tradeoffs,
        "paired_comparisons": paired_comparisons(rows),
        "complementarity": complementarity_summary(rows),
        "oracle_capture": oracle_capture,
        "icer_vs_single_rag": icer,
        "arbitrator_preference": arbitrator_bias,
        "attribution_metrics": attribution,
        "wrong_agreement": wrong_agreement,
        "failure_taxonomy": failure_taxonomy,
        "gate_ablation": gate_ablation,
        "gate_calibration": gate_calibration,
        "gate_threshold_sweep": gate_threshold_sweep,
        "deterministic_recompute_ablation": deterministic_recompute,
        "cost_decomposition": cost_decomposition,
        "baseline_ladder": baseline_ladder,
        "order_swap_rate": order_swap_rate(rows),
        "calibration": calibration_table(rows),
        "stratified_calibration": stratified_calibration(rows),
        "manual_audit": manual_audit_summary(manual_rows),
        "recompute": recompute_summary,
    }
    manual_auto = manual_auto_agreement_rows(rows, manual_rows)
    write_json(out_dir / "summary.json", summary)
    write_csv(out_dir / "summary.csv", summary_rows)
    write_csv(out_dir / "cost_per_corrected.csv", summary["cost_per_corrected"])
    write_csv(out_dir / "tradeoffs.csv", tradeoffs)
    write_csv(out_dir / "paired_comparisons.csv", summary["paired_comparisons"])
    write_csv(out_dir / "complementarity.csv", summary["complementarity"])
    write_csv(out_dir / "oracle_capture.csv", oracle_capture)
    write_csv(out_dir / "icer_vs_single_rag.csv", icer)
    write_csv(out_dir / "arbitrator_bias.csv", arbitrator_bias)
    write_csv(out_dir / "attribution_metrics.csv", attribution)
    write_csv(out_dir / "wrong_agreement.csv", wrong_agreement)
    write_csv(out_dir / "failure_taxonomy.csv", failure_taxonomy)
    write_csv(out_dir / "gate_ablation.csv", gate_ablation)
    write_csv(out_dir / "gate_calibration.csv", gate_calibration)
    (out_dir / "gate_calibration.svg").write_text(gate_calibration_svg(gate_calibration), encoding="utf-8")
    write_csv(out_dir / "gate_threshold_sweep.csv", gate_threshold_sweep)
    write_csv(out_dir / "deterministic_recompute_ablation.csv", deterministic_recompute)
    write_csv(out_dir / "cost_decomposition.csv", cost_decomposition)
    write_csv(out_dir / "baseline_ladder.csv", baseline_ladder)
    write_csv(out_dir / "rescue_harm.csv", wrong_agreement)
    write_csv(out_dir / "manual_auto_agreement.csv", manual_auto)
    write_json(out_dir / "calibration.json", summary["calibration"])
    write_csv(out_dir / "stratified_calibration.csv", summary["stratified_calibration"])
    write_jsonl(out_dir / "rescored_results.jsonl", rows)
    print(json.dumps({"records": len(rows), "groups": len(summary_rows), "out_dir": str(out_dir)}, indent=2))


if __name__ == "__main__":
    main()
