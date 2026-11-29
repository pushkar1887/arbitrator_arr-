from __future__ import annotations

from typing import Any, Iterable, Sequence


EXHAUSTIVE_SYSTEMS = {"full_arbitration", "cross_family_full_arbitration"}

DEFAULT_HARD_RULES = {
    "numeric_mismatch",
    "unit_mismatch",
    "period_mismatch",
    "entity_mismatch",
    "operation_mismatch",
    "polarity_mismatch",
    "abstain_disagreement",
    "agree_but_both_unsupported",
}

PRIMITIVE_FEATURE_NAMES = {
    "confidence": ["confidence_min", "confidence_gap", "abstain_disagreement"],
    "generic_conflict": ["answer_dissimilarity", "numeric_relative_diff", "numeric_diff_missing"],
    "evidence": ["inverse_evidence_overlap", "evidence_support_mismatch", "agree_but_both_unsupported"],
    "contract": [
        "unit_mismatch",
        "period_mismatch",
        "entity_mismatch",
        "operation_mismatch",
        "polarity_mismatch",
    ],
}
PRIMITIVE_FEATURE_NAMES["combined"] = [
    name
    for group in ("confidence", "generic_conflict", "evidence", "contract")
    for name in PRIMITIVE_FEATURE_NAMES[group]
]


def _eval_bool(row: dict[str, Any], key: str, field: str = "automatic_supported_correct") -> bool | None:
    value = row.get(key)
    if not isinstance(value, dict):
        return None
    for candidate in (field, "supported_correct", "final_correct"):
        if candidate in value:
            return bool(value.get(candidate))
    return None


def _answer(row: dict[str, Any], source: str) -> dict[str, Any]:
    value = row.get(source)
    return value if isinstance(value, dict) else {}


def _confidence(answer: dict[str, Any]) -> float:
    try:
        return max(0.0, min(1.0, float(answer.get("confidence") or 0.0)))
    except (TypeError, ValueError):
        return 0.0


def _schema_valid(answer: dict[str, Any]) -> bool | None:
    value = answer.get("schema_valid")
    return None if value is None else bool(value)


def _evidence_supported(row: dict[str, Any], source: str) -> bool | None:
    eval_value = _eval_bool(row, f"{source}_eval", "evidence_supported")
    if eval_value is not None:
        return eval_value
    answer = _answer(row, source)
    value = answer.get("evidence_supported")
    return None if value is None else bool(value)


def select_baseline_source(row: dict[str, Any]) -> tuple[str, str]:
    """Reproduce the frozen non-arbitration A/B selector without using gold."""

    answer_a = _answer(row, "answer_a")
    answer_b = _answer(row, "answer_b")

    abstain_a = bool(answer_a.get("abstain"))
    abstain_b = bool(answer_b.get("abstain"))
    if abstain_a != abstain_b:
        return ("answer_b", "non_abstaining") if abstain_a else ("answer_a", "non_abstaining")

    schema_a = _schema_valid(answer_a)
    schema_b = _schema_valid(answer_b)
    if schema_a is not None and schema_b is not None and schema_a != schema_b:
        return ("answer_a", "schema_valid") if schema_a else ("answer_b", "schema_valid")

    support_a = _evidence_supported(row, "answer_a")
    support_b = _evidence_supported(row, "answer_b")
    if support_a is not None and support_b is not None and support_a != support_b:
        return ("answer_a", "evidence_supported") if support_a else ("answer_b", "evidence_supported")

    confidence_a = _confidence(answer_a)
    confidence_b = _confidence(answer_b)
    if confidence_a != confidence_b:
        return ("answer_a", "confidence") if confidence_a > confidence_b else ("answer_b", "confidence")
    return "answer_a", "answer_a_default"


def _arbitrator_usage(row: dict[str, Any]) -> tuple[int, float]:
    calls = row.get("calls") if isinstance(row.get("calls"), list) else []
    call: dict[str, Any] | None = None
    for candidate in calls:
        if isinstance(candidate, dict) and candidate.get("role") == "arbitrator":
            call = candidate
    if call is None and len(calls) >= 3 and isinstance(calls[-1], dict):
        call = calls[-1]
    if call is None:
        return 0, 0.0
    usage = call.get("usage") if isinstance(call.get("usage"), dict) else {}
    try:
        tokens = int(usage.get("total_tokens") or 0)
    except (TypeError, ValueError):
        tokens = 0
    if call.get("latency_ms") is not None:
        try:
            latency_ms = float(call.get("latency_ms") or 0.0)
        except (TypeError, ValueError):
            latency_ms = 0.0
    else:
        try:
            latency_ms = 1000.0 * float(call.get("latency_s") or 0.0)
        except (TypeError, ValueError):
            latency_ms = 0.0
    return tokens, latency_ms


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def counterfactual_record(row: dict[str, Any]) -> dict[str, Any] | None:
    """Build one observable no-arbitration/arbitration outcome pair."""

    if str(row.get("system")) not in EXHAUSTIVE_SYSTEMS:
        return None
    baseline_source, selection_rule = select_baseline_source(row)
    baseline_correct = _eval_bool(row, f"{baseline_source}_eval")
    arbitrated_correct = _eval_bool(row, "final_eval")
    if baseline_correct is None or arbitrated_correct is None:
        return None
    if not baseline_correct and arbitrated_correct:
        label = "RESCUE"
    elif baseline_correct and not arbitrated_correct:
        label = "HARM"
    else:
        label = "NEUTRAL"

    answer_a = _answer(row, "answer_a")
    answer_b = _answer(row, "answer_b")
    conflict = row.get("conflict") if isinstance(row.get("conflict"), dict) else {}
    numeric_diff = conflict.get("numeric_relative_diff")
    triggered = [str(value) for value in (conflict.get("triggered_rules") or conflict.get("reasons") or [])]
    hard_rules = set(triggered) & DEFAULT_HARD_RULES
    arbitrator_tokens, arbitrator_latency_ms = _arbitrator_usage(row)

    return {
        "instance_id": str(row.get("instance_id") or ""),
        "dataset": str(row.get("dataset") or "unknown"),
        "system": str(row.get("system") or "unknown"),
        "family": str(row.get("family") or "unknown"),
        "threshold_profile": str(row.get("threshold_profile") or "none"),
        "evidence_regime": str(row.get("evidence_regime") or "unknown"),
        "baseline_source": baseline_source,
        "selection_rule": selection_rule,
        "baseline_supported_correct": baseline_correct,
        "arbitrated_supported_correct": arbitrated_correct,
        "label": label,
        "confidence_a": _confidence(answer_a),
        "confidence_b": _confidence(answer_b),
        "confidence_min": min(_confidence(answer_a), _confidence(answer_b)),
        "confidence_gap": abs(_confidence(answer_a) - _confidence(answer_b)),
        "answer_similarity": _float(conflict.get("answer_similarity")),
        "numeric_relative_diff": None if numeric_diff is None else min(_float(numeric_diff), 10.0),
        "numeric_diff_missing": numeric_diff is None,
        "evidence_overlap": _float(conflict.get("evidence_overlap")),
        "abstain_disagreement": bool(conflict.get("abstain_disagreement")),
        "unit_mismatch": bool(conflict.get("unit_mismatch")),
        "period_mismatch": bool(conflict.get("period_mismatch")),
        "entity_mismatch": bool(conflict.get("entity_mismatch")),
        "operation_mismatch": bool(conflict.get("operation_mismatch")),
        "polarity_mismatch": bool(conflict.get("polarity_mismatch")),
        "evidence_support_mismatch": bool(conflict.get("evidence_support_mismatch")),
        "agree_but_both_unsupported": bool(conflict.get("agree_but_both_unsupported")),
        "legacy_conflict_score": _float(conflict.get("conflict_score")),
        "triggered_rules": triggered,
        "hard_rule_fired": bool(hard_rules),
        "hard_rules": sorted(hard_rules),
        "arbitrator_tokens": arbitrator_tokens,
        "arbitrator_latency_ms": arbitrator_latency_ms,
        "auto_eval_version": str((row.get("final_eval") or {}).get("auto_eval_version") or "unknown"),
    }


def counterfactual_rows(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    return [record for row in rows if (record := counterfactual_record(row)) is not None]


def primitive_feature_groups(record: dict[str, Any]) -> dict[str, list[float]]:
    confidence = [
        _float(record.get("confidence_min")),
        _float(record.get("confidence_gap")),
        1.0 if record.get("abstain_disagreement") else 0.0,
    ]
    generic_conflict = [
        1.0 - max(0.0, min(1.0, _float(record.get("answer_similarity")))),
        _float(record.get("numeric_relative_diff")),
        1.0 if record.get("numeric_diff_missing") else 0.0,
    ]
    evidence = [
        1.0 - max(0.0, min(1.0, _float(record.get("evidence_overlap")))),
        1.0 if record.get("evidence_support_mismatch") else 0.0,
        1.0 if record.get("agree_but_both_unsupported") else 0.0,
    ]
    contract = [
        1.0 if record.get("unit_mismatch") else 0.0,
        1.0 if record.get("period_mismatch") else 0.0,
        1.0 if record.get("entity_mismatch") else 0.0,
        1.0 if record.get("operation_mismatch") else 0.0,
        1.0 if record.get("polarity_mismatch") else 0.0,
    ]
    return {
        "confidence": confidence,
        "generic_conflict": generic_conflict,
        "evidence": evidence,
        "contract": contract,
        "combined": confidence + generic_conflict + evidence + contract,
    }


def fit_isotonic(xs: Sequence[float], ys: Sequence[int | bool]) -> list[tuple[float, float]]:
    """Fit deterministic non-decreasing isotonic regression with PAV."""

    if len(xs) != len(ys) or not xs:
        raise ValueError("fit_isotonic requires equal-length non-empty inputs")
    ordered = sorted((float(x), 1.0 if bool(y) else 0.0) for x, y in zip(xs, ys))
    blocks: list[dict[str, float]] = []
    for x, y in ordered:
        if blocks and blocks[-1]["max_x"] == x:
            blocks[-1]["sum_y"] += y
            blocks[-1]["count"] += 1.0
        else:
            blocks.append({"max_x": x, "sum_y": y, "count": 1.0})
        while len(blocks) >= 2:
            left = blocks[-2]
            right = blocks[-1]
            if left["sum_y"] / left["count"] <= right["sum_y"] / right["count"]:
                break
            blocks[-2:] = [
                {
                    "max_x": right["max_x"],
                    "sum_y": left["sum_y"] + right["sum_y"],
                    "count": left["count"] + right["count"],
                }
            ]
    return [(block["max_x"], block["sum_y"] / block["count"]) for block in blocks]


def predict_isotonic(model: Sequence[tuple[float, float]], x: float) -> float:
    if not model:
        raise ValueError("predict_isotonic requires a fitted model")
    value = float(x)
    for max_x, prediction in model:
        if value <= max_x:
            return max(0.0, min(1.0, float(prediction)))
    return max(0.0, min(1.0, float(model[-1][1])))


def average_precision(labels: Sequence[int | bool], scores: Sequence[float]) -> float | None:
    if len(labels) != len(scores):
        raise ValueError("average_precision requires equal-length inputs")
    positives = sum(1 for label in labels if bool(label))
    if positives == 0:
        return None
    ranked = sorted(
        ((float(score), 1 if bool(label) else 0) for label, score in zip(labels, scores)),
        key=lambda item: -item[0],
    )
    seen = true_positives = 0
    ap = 0.0
    idx = 0
    while idx < len(ranked):
        score = ranked[idx][0]
        end = idx
        group_positives = 0
        while end < len(ranked) and ranked[end][0] == score:
            group_positives += ranked[end][1]
            end += 1
        seen += end - idx
        true_positives += group_positives
        if group_positives:
            ap += (true_positives / seen) * (group_positives / positives)
        idx = end
    return ap


def predictor_metrics(
    labels: Sequence[int | bool],
    scores: Sequence[float],
    *,
    bins: int = 10,
    min_events: int = 20,
) -> dict[str, Any]:
    if len(labels) != len(scores) or not labels:
        raise ValueError("predictor_metrics requires equal-length non-empty inputs")
    if bins <= 0:
        raise ValueError("bins must be positive")
    clipped = [max(0.0, min(1.0, float(score))) for score in scores]
    binary = [1 if bool(label) else 0 for label in labels]
    buckets = [
        {"bin": idx, "n": 0, "score_sum": 0.0, "event_sum": 0}
        for idx in range(bins)
    ]
    for label, score in zip(binary, clipped):
        idx = min(bins - 1, int(score * bins))
        buckets[idx]["n"] += 1
        buckets[idx]["score_sum"] += score
        buckets[idx]["event_sum"] += label
    reliability = []
    for bucket in buckets:
        n = int(bucket["n"])
        reliability.append(
            {
                "bin": int(bucket["bin"]),
                "n": n,
                "avg_score": bucket["score_sum"] / n if n else None,
                "event_rate": bucket["event_sum"] / n if n else None,
            }
        )
    positive_n = sum(binary)
    return {
        "n": len(binary),
        "positive_n": positive_n,
        "prevalence": positive_n / len(binary),
        "average_precision": average_precision(binary, clipped),
        "brier_score": sum((score - label) ** 2 for score, label in zip(clipped, binary)) / len(binary),
        "insufficient_events": positive_n < min_events,
        "min_events": min_events,
        "reliability_bins": reliability,
    }


def summarize_policy(
    records: Sequence[dict[str, Any]],
    decisions: Sequence[bool],
    *,
    kappa: float = 1.0,
) -> dict[str, Any]:
    if len(records) != len(decisions) or not records:
        raise ValueError("summarize_policy requires equal-length non-empty inputs")
    escalations = correct = rescues = harms = tokens = 0
    latency_ms = 0.0
    total_rescues = sum(1 for record in records if record.get("label") == "RESCUE")
    total_harms = sum(1 for record in records if record.get("label") == "HARM")
    for record, escalate in zip(records, decisions):
        baseline = bool(record.get("baseline_supported_correct"))
        arbitrated = bool(record.get("arbitrated_supported_correct"))
        chosen = arbitrated if escalate else baseline
        correct += int(chosen)
        if escalate:
            escalations += 1
            tokens += int(record.get("arbitrator_tokens") or 0)
            latency_ms += _float(record.get("arbitrator_latency_ms"))
            rescues += int((not baseline) and arbitrated)
            harms += int(baseline and (not arbitrated))
    return {
        "n": len(records),
        "escalations": escalations,
        "escalation_rate": escalations / len(records),
        "correct": correct,
        "supported_accuracy": correct / len(records),
        "rescues": rescues,
        "harms": harms,
        "total_available_rescues": total_rescues,
        "total_available_harms": total_harms,
        "rescue_capture": rescues / total_rescues if total_rescues else None,
        "arbitrator_tokens": tokens,
        "arbitrator_latency_ms": latency_ms,
        "kappa": float(kappa),
        "net_utility": rescues - float(kappa) * harms,
    }


def ranked_policy_curve(
    records: Sequence[dict[str, Any]],
    scores: Sequence[float],
    *,
    kappa: float = 1.0,
    budgets: Sequence[int] | None = None,
) -> list[dict[str, Any]]:
    if len(records) != len(scores) or not records:
        raise ValueError("ranked_policy_curve requires equal-length non-empty inputs")
    n = len(records)
    requested = sorted(set(max(0, min(n, int(value))) for value in (budgets or range(n + 1))))
    ranked = sorted(
        range(n),
        key=lambda idx: (-float(scores[idx]), str(records[idx].get("instance_id") or ""), idx),
    )
    out: list[dict[str, Any]] = []
    for budget in requested:
        selected = set(ranked[:budget])
        summary = summarize_policy(records, [idx in selected for idx in range(n)], kappa=kappa)
        summary["budget_count"] = budget
        out.append(summary)
    return out


def ranked_policy_at_token_budget(
    records: Sequence[dict[str, Any]],
    scores: Sequence[float],
    *,
    token_budget: int,
    kappa: float = 1.0,
) -> dict[str, Any]:
    if len(records) != len(scores) or not records:
        raise ValueError("ranked_policy_at_token_budget requires equal-length non-empty inputs")
    budget = max(0, int(token_budget))
    ranked = sorted(
        range(len(records)),
        key=lambda idx: (
            -float(scores[idx]) / max(1, int(records[idx].get("arbitrator_tokens") or 0)),
            -float(scores[idx]),
            str(records[idx].get("instance_id") or ""),
            idx,
        ),
    )
    selected: set[int] = set()
    spent = 0
    for idx in ranked:
        cost = max(0, int(records[idx].get("arbitrator_tokens") or 0))
        if spent + cost <= budget:
            selected.add(idx)
            spent += cost
    summary = summarize_policy(
        records,
        [idx in selected for idx in range(len(records))],
        kappa=kappa,
    )
    summary["token_budget"] = budget
    summary["unused_token_budget"] = budget - int(summary["arbitrator_tokens"])
    return summary
