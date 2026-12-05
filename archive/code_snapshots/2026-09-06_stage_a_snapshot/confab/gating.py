from __future__ import annotations

import json
import math
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from .finance import extract_amounts, extract_fiscal_period, infer_operation, infer_unit, polarity, units_compatible
from .provenance import evidence_id_overlap, evidence_support_score
from .schemas import AnswerRecord, ConflictFeatures


def answer_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, str(a).lower(), str(b).lower()).ratio()


def extract_first_number(x: str) -> float | None:
    nums = re.findall(r"[-+]?\d[\d,]*(?:\.\d+)?", str(x))
    if not nums:
        return None
    return float(nums[0].replace(",", ""))


def relative_numeric_diff(a: str, b: str) -> float | None:
    amounts_a = extract_amounts(a)
    amounts_b = extract_amounts(b)
    if amounts_a and amounts_b:
        best = float("inf")
        for amount_a in amounts_a:
            for amount_b in amounts_b:
                na = float(amount_a["normalized_value"])
                nb = float(amount_b["normalized_value"])
                denom = max(abs(na), abs(nb), 1e-9)
                best = min(best, abs(na - nb) / denom)
        return best
    na = extract_first_number(a)
    nb = extract_first_number(b)
    if na is None or nb is None:
        return None
    denom = max(abs(na), abs(nb), 1e-9)
    return abs(na - nb) / denom


def _answer_record(obj: AnswerRecord | dict[str, Any]) -> AnswerRecord:
    if isinstance(obj, AnswerRecord):
        return obj
    return AnswerRecord(
        answer=str(obj.get("answer") or obj.get("final_answer") or obj.get("revised_answer") or ""),
        confidence=float(obj.get("confidence") or 0.0),
        evidence_ids=[str(x) for x in (obj.get("evidence_ids") or obj.get("supporting_evidence") or [])],
        numeric_derivation=obj.get("numeric_derivation"),
        abstain=bool(obj.get("abstain")),
        raw_response=str(obj),
        parse_ok=True,
        normalized_value=_float_or_none(obj.get("normalized_value")),
        unit=obj.get("unit"),
        scale=obj.get("scale"),
        currency=obj.get("currency"),
        fiscal_period=obj.get("fiscal_period"),
        entity=obj.get("entity"),
        operation_type=obj.get("operation_type"),
        formula=obj.get("formula"),
        operands=list(obj.get("operands") or []),
        risk_flags=list(obj.get("risk_flags") or []),
    )


def _float_or_none(value: Any) -> float | None:
    try:
        return None if value in (None, "") else float(value)
    except (TypeError, ValueError):
        return None


def _record_unit(record: AnswerRecord) -> str | None:
    return record.unit or infer_unit(record.answer)


def _record_period(record: AnswerRecord) -> str | None:
    return record.fiscal_period or extract_fiscal_period(record.answer).get("canonical")


def _record_operation(record: AnswerRecord) -> str | None:
    return record.operation_type or infer_operation(record.answer)


def _score_bool(value: bool, weight: float) -> float:
    return weight if value else 0.0


def _diagnostic_support(obj: AnswerRecord | dict[str, Any]) -> bool | None:
    if isinstance(obj, AnswerRecord):
        return None
    diag = obj.get("evidence_diagnostics") if isinstance(obj.get("evidence_diagnostics"), dict) else {}
    value = diag.get("evidence_supported", obj.get("evidence_supported"))
    if value is None:
        return None
    return bool(value)


def _expected_utility(ans_a: AnswerRecord, ans_b: AnswerRecord, conflict_score: float, thresholds: dict[str, Any]) -> float | None:
    rescue = thresholds.get("estimated_rescue_prob")
    harm = thresholds.get("estimated_harm_prob")
    review_cost = thresholds.get("review_cost_proxy")
    if rescue is None or harm is None or review_cost is None:
        return None
    return float(rescue) * conflict_score - float(harm) * (1.0 - conflict_score) - float(review_cost)


def compute_conflict(
    ans_a: AnswerRecord | dict[str, Any],
    ans_b: AnswerRecord | dict[str, Any],
    thresholds: dict,
    *,
    evidence: list[dict[str, Any]] | None = None,
    question: str = "",
) -> ConflictFeatures:
    a = _answer_record(ans_a)
    b = _answer_record(ans_b)
    sim = answer_similarity(a.answer, b.answer)
    ndiff = relative_numeric_diff(a.answer, b.answer)
    eoverlap = evidence_id_overlap(a.evidence_ids, b.evidence_ids)
    cgap = abs(a.confidence - b.confidence)
    abstain_disagreement = a.abstain != b.abstain
    unit_a = _record_unit(a)
    unit_b = _record_unit(b)
    unit_mismatch = units_compatible(unit_a, unit_b) is False
    period_a = _record_period(a)
    period_b = _record_period(b)
    period_mismatch = bool(period_a and period_b and period_a != period_b)
    entity_mismatch = bool(a.entity and b.entity and str(a.entity).lower() != str(b.entity).lower())
    op_a = _record_operation(a)
    op_b = _record_operation(b)
    operation_mismatch = bool(op_a and op_b and op_a != op_b)
    polarity_a = polarity(a.answer)
    polarity_b = polarity(b.answer)
    polarity_mismatch = bool(polarity_a and polarity_b and polarity_a != polarity_b)
    support_a = _diagnostic_support(ans_a)
    support_b = _diagnostic_support(ans_b)
    if evidence is not None and isinstance(ans_a, dict) and isinstance(ans_b, dict):
        try:
            if support_a is None:
                support_a = bool(evidence_support_score(ans_a, evidence, question)["evidence_supported"])
            if support_b is None:
                support_b = bool(evidence_support_score(ans_b, evidence, question)["evidence_supported"])
        except Exception:  # noqa: BLE001 - gating must never crash a run
            pass
    evidence_support_mismatch = support_a is not None and support_b is not None and support_a != support_b
    # v6 delta 14: two models agreeing on an answer NEITHER can support is the
    # highest-risk silent failure; disagreement-only gates are blind to it.
    answers_agree = (
        ndiff is not None and ndiff <= float(thresholds.get("numeric_relative_diff_max", 0.01))
    ) or sim >= float(thresholds.get("answer_similarity_min", 0.72))
    agree_but_both_unsupported = bool(
        answers_agree and support_a is False and support_b is False and not (a.abstain or b.abstain)
    )

    triggered: list[str] = []
    if agree_but_both_unsupported:
        triggered.append("agree_but_both_unsupported")
    low_answer_similarity = sim < thresholds["answer_similarity_min"]
    numeric_mismatch = ndiff is not None and ndiff > thresholds["numeric_relative_diff_max"]
    low_evidence_overlap = eoverlap < thresholds["evidence_overlap_min"]
    if low_answer_similarity:
        triggered.append("low_answer_similarity")
    if numeric_mismatch:
        triggered.append("numeric_mismatch")
    if low_evidence_overlap:
        triggered.append("low_evidence_overlap")
    if cgap >= thresholds.get("confidence_gap_major", float("inf")):
        triggered.append("confidence_gap")
    if abstain_disagreement:
        triggered.append("abstain_disagreement")
    if unit_mismatch:
        triggered.append("unit_mismatch")
    if period_mismatch:
        triggered.append("period_mismatch")
    if entity_mismatch:
        triggered.append("entity_mismatch")
    if operation_mismatch:
        triggered.append("operation_mismatch")
    if polarity_mismatch:
        triggered.append("polarity_mismatch")
    if evidence_support_mismatch:
        triggered.append("evidence_support_mismatch")

    weights = dict(thresholds.get("weights") or {})
    if not weights:
        weights = {
            "answer_dissimilarity": 0.18,
            "numeric_mismatch": 0.25,
            "low_evidence_overlap": 0.12,
            "confidence_gap": 0.08,
            "abstain_disagreement": 0.15,
            "unit_mismatch": 0.25,
            "period_mismatch": 0.15,
            "entity_mismatch": 0.15,
            "operation_mismatch": 0.10,
            "polarity_mismatch": 0.25,
            "evidence_support_mismatch": 0.15,
        }
    score = 0.0
    score += max(0.0, min(1.0, (thresholds["answer_similarity_min"] - sim) / max(thresholds["answer_similarity_min"], 1e-9))) * float(weights.get("answer_dissimilarity", 0.0))
    if ndiff is not None:
        score += max(0.0, min(1.0, ndiff / max(float(thresholds["numeric_relative_diff_max"]), 1e-9))) * float(weights.get("numeric_mismatch", 0.0))
    score += max(0.0, min(1.0, (thresholds["evidence_overlap_min"] - eoverlap) / max(thresholds["evidence_overlap_min"], 1e-9))) * float(weights.get("low_evidence_overlap", 0.0))
    score += max(0.0, min(1.0, cgap / max(float(thresholds.get("confidence_gap_major", 1.0)), 1e-9))) * float(weights.get("confidence_gap", 0.0))
    score += _score_bool(abstain_disagreement, float(weights.get("abstain_disagreement", 0.0)))
    score += _score_bool(unit_mismatch, float(weights.get("unit_mismatch", 0.0)))
    score += _score_bool(period_mismatch, float(weights.get("period_mismatch", 0.0)))
    score += _score_bool(entity_mismatch, float(weights.get("entity_mismatch", 0.0)))
    score += _score_bool(operation_mismatch, float(weights.get("operation_mismatch", 0.0)))
    score += _score_bool(polarity_mismatch, float(weights.get("polarity_mismatch", 0.0)))
    score += _score_bool(evidence_support_mismatch, float(weights.get("evidence_support_mismatch", 0.0)))
    score = round(min(1.0, score), 6)
    gate_threshold = float(thresholds.get("conflict_score_threshold", 0.50))
    human_threshold = thresholds.get("human_review_threshold")
    human_threshold_f = float(human_threshold) if human_threshold is not None else None
    hard_escalate = any(
        rule in triggered
        for rule in [
            "numeric_mismatch",
            "unit_mismatch",
            "period_mismatch",
            "entity_mismatch",
            "operation_mismatch",
            "polarity_mismatch",
            "abstain_disagreement",
            "agree_but_both_unsupported",
        ]
    )
    human_review = human_threshold_f is not None and score >= human_threshold_f
    should_arbitrate = hard_escalate or score >= gate_threshold
    return ConflictFeatures(
        answer_similarity=sim,
        numeric_relative_diff=ndiff,
        evidence_overlap=eoverlap,
        confidence_gap=cgap,
        abstain_disagreement=abstain_disagreement,
        triggered_rules=triggered,
        should_arbitrate=should_arbitrate,
        conflict_score=score,
        unit_mismatch=unit_mismatch,
        period_mismatch=period_mismatch,
        entity_mismatch=entity_mismatch,
        operation_mismatch=operation_mismatch,
        polarity_mismatch=polarity_mismatch,
        evidence_support_mismatch=evidence_support_mismatch,
        numeric_mismatch=numeric_mismatch,
        low_answer_similarity=low_answer_similarity,
        low_evidence_overlap=low_evidence_overlap,
        agree_but_both_unsupported=agree_but_both_unsupported,
        gate_score=score,
        calibrated_escalation_probability=score,
        gate_decision="escalate" if should_arbitrate else "accept",
        gate_reasons=list(triggered),
        gate_threshold=gate_threshold,
        human_review_threshold=human_threshold_f,
        human_review_recommended=human_review,
        expected_utility_delta=_expected_utility(a, b, score, thresholds),
    )


# --- counterfactual-trained gate (plan E4, v6 section 8) -------------------------
# The hand-weighted score above (weighted_conflict_v1) is kept as the fallback and
# for hard rules; the paper gate is an L2 logistic model fit on RESCUE/HARM labels
# from a full-arbitration dev pass. Escalate when P(RESCUE) - kappa*P(HARM) > theta.

GATE_FEATURE_NAMES = [
    "answer_similarity",
    "numeric_relative_diff",
    "numeric_diff_missing",
    "evidence_overlap",
    "confidence_gap",
    "abstain_disagreement",
    "unit_mismatch",
    "period_mismatch",
    "entity_mismatch",
    "operation_mismatch",
    "polarity_mismatch",
    "evidence_support_mismatch",
    "agree_but_both_unsupported",
    "conflict_score",
]


def gate_feature_vector(conflict: dict[str, Any]) -> list[float]:
    """Shared between training and inference; order = GATE_FEATURE_NAMES."""
    ndiff = conflict.get("numeric_relative_diff")
    triggered = set(conflict.get("triggered_rules") or conflict.get("reasons") or [])
    return [
        float(conflict.get("answer_similarity") or 0.0),
        float(min(ndiff, 10.0)) if ndiff is not None else 0.0,
        1.0 if ndiff is None else 0.0,
        float(conflict.get("evidence_overlap") or 0.0),
        float(conflict.get("confidence_gap") or 0.0),
        1.0 if conflict.get("abstain_disagreement") else 0.0,
        1.0 if conflict.get("unit_mismatch") else 0.0,
        1.0 if conflict.get("period_mismatch") else 0.0,
        1.0 if conflict.get("entity_mismatch") else 0.0,
        1.0 if conflict.get("operation_mismatch") else 0.0,
        1.0 if conflict.get("polarity_mismatch") else 0.0,
        1.0 if conflict.get("evidence_support_mismatch") else 0.0,
        1.0 if "agree_but_both_unsupported" in triggered else 0.0,
        float(conflict.get("conflict_score") or 0.0),
    ]


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def fit_l2_logistic(
    rows: list[list[float]],
    labels: list[int],
    *,
    l2: float = 1.0,
    lr: float = 0.5,
    iters: int = 800,
) -> dict[str, Any]:
    """Deterministic batch-gradient L2 logistic regression (stdlib only).

    Features are standardized internally; the scaler ships with the
    coefficients so inference reproduces training exactly.
    """
    if not rows or len(rows) != len(labels):
        raise ValueError("fit_l2_logistic requires equal-length non-empty inputs")
    n, d = len(rows), len(rows[0])
    means = [sum(r[j] for r in rows) / n for j in range(d)]
    stds = []
    for j in range(d):
        var = sum((r[j] - means[j]) ** 2 for r in rows) / n
        stds.append(math.sqrt(var) if var > 1e-12 else 1.0)
    X = [[(r[j] - means[j]) / stds[j] for j in range(d)] for r in rows]
    w = [0.0] * d
    b = 0.0
    for _ in range(iters):
        grad_w = [0.0] * d
        grad_b = 0.0
        for x, y in zip(X, labels):
            p = _sigmoid(sum(wj * xj for wj, xj in zip(w, x)) + b)
            err = p - y
            for j in range(d):
                grad_w[j] += err * x[j]
            grad_b += err
        for j in range(d):
            w[j] = w[j] - lr * (grad_w[j] / n + l2 * w[j] / n)
        b = b - lr * grad_b / n
    return {"weights": w, "bias": b, "means": means, "stds": stds}


def _predict_logistic(model: dict[str, Any], features: list[float]) -> float:
    x = [
        (f - m) / s
        for f, m, s in zip(features, model["means"], model["stds"])
    ]
    return _sigmoid(sum(w * xi for w, xi in zip(model["weights"], x)) + model["bias"])


class LogisticGate:
    """Frozen counterfactual gate: escalate when P(RESCUE) - kappa*P(HARM) > theta.

    Hard rules always escalate regardless of the model score; they are listed in
    the frozen config so the gate file is self-describing.
    """

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.kappa = float(config.get("kappa", 1.5))
        self.theta = float(config.get("theta", 0.0))
        self.rescue_model = config["rescue_model"]
        self.harm_model = config["harm_model"]
        self.hard_rules = set(config.get("hard_rules") or [])
        self.version = str(config.get("version") or "gate_v7")

    @classmethod
    def load(cls, path: str | Path) -> "LogisticGate":
        with Path(path).open("r", encoding="utf-8") as f:
            return cls(json.load(f))

    def decide(self, conflict: dict[str, Any]) -> dict[str, Any]:
        features = gate_feature_vector(conflict)
        p_rescue = _predict_logistic(self.rescue_model, features)
        p_harm = _predict_logistic(self.harm_model, features)
        score = p_rescue - self.kappa * p_harm
        triggered = set(conflict.get("triggered_rules") or conflict.get("reasons") or [])
        hard = bool(triggered & self.hard_rules)
        return {
            "gate_policy": self.version,
            "p_rescue": p_rescue,
            "p_harm": p_harm,
            "gate_score": score,
            "calibrated_escalation_probability": p_rescue,
            "gate_theta": self.theta,
            "hard_rule_fired": hard,
            "escalate": hard or score > self.theta,
            "gate_decision": "escalate" if hard or score > self.theta else "accept",
            "gate_reasons": sorted(triggered),
        }
