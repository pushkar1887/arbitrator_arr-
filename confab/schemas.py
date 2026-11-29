from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Optional


REQUIRED_ANSWER_FIELDS = [
    "answer",
    "normalized_value",
    "unit",
    "operation_type",
    "formula",
    "operands",
    "evidence_ids",
    "confidence",
    "abstain",
]

COMPUTED_OPERATION_TYPES = {
    "sum",
    "difference",
    "ratio",
    "margin",
    "growth_rate",
    "percentage_change",
    "percentage_point_change",
    "average",
    "return_rate",
}


class EvidenceRegime(str, Enum):
    ORACLE_GOLD = "oracle_gold"
    PRESELECTED_PUBLIC = "preselected_public"
    RETRIEVED_BM25 = "retrieved_bm25"
    RETRIEVED_BM25_TABLE = "retrieved_bm25_table"
    RETRIEVED_DENSE = "retrieved_dense"
    NO_EVIDENCE = "no_evidence"


class ModelRole(str, Enum):
    ANSWERER = "answerer"
    SELF_CHECK = "self_check"
    ARBITRATOR = "arbitrator"


@dataclass
class EvidenceItem:
    evidence_id: str
    text: str
    source: str
    score: Optional[float] = None
    is_gold: bool = False
    doc_id: Optional[str] = None
    page: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AnswerRecord:
    answer: str
    confidence: float
    evidence_ids: list[str]
    numeric_derivation: Optional[str]
    abstain: bool
    raw_response: str
    parse_ok: bool
    normalized_value: Optional[float] = None
    unit: Optional[str] = None
    scale: Optional[str] = None
    currency: Optional[str] = None
    fiscal_period: Optional[str] = None
    entity: Optional[str] = None
    operation_type: Optional[str] = None
    formula: Optional[str] = None
    operands: list[dict[str, Any]] = field(default_factory=list)
    risk_flags: list[str] = field(default_factory=list)


@dataclass
class ConflictFeatures:
    answer_similarity: float
    numeric_relative_diff: Optional[float]
    evidence_overlap: float
    confidence_gap: float
    abstain_disagreement: bool
    triggered_rules: list[str]
    should_arbitrate: bool
    conflict_score: float = 0.0
    unit_mismatch: bool = False
    period_mismatch: bool = False
    entity_mismatch: bool = False
    operation_mismatch: bool = False
    polarity_mismatch: bool = False
    evidence_support_mismatch: bool = False
    numeric_mismatch: bool = False
    low_answer_similarity: bool = False
    low_evidence_overlap: bool = False
    agree_but_both_unsupported: bool = False
    gate_score: float = 0.0
    calibrated_escalation_probability: Optional[float] = None
    gate_decision: str = "accept"
    gate_reasons: list[str] = field(default_factory=list)
    gate_threshold: float = 0.0
    human_review_threshold: Optional[float] = None
    gate_policy: str = "weighted_conflict_v1"
    human_review_recommended: bool = False
    expected_utility_delta: Optional[float] = None


@dataclass
class EvalResult:
    final_correct: Optional[bool]
    value_correct: Optional[bool]
    unit_correct: Optional[bool]
    entity_correct: Optional[bool]
    year_correct: Optional[bool]
    operation_correct: Optional[bool]
    evidence_supported: Optional[bool]
    unsupported_claim: Optional[bool]
    parse_error: bool
    explanation: str
    supported_correct: Optional[bool] = None
    unsupported_correct: Optional[bool] = None
    provenance_correct: Optional[bool] = None
    scale_correct: Optional[bool] = None
    predicted_value: Optional[float] = None
    gold_value: Optional[float] = None
    predicted_unit: Optional[str] = None
    gold_unit: Optional[str] = None
    predicted_years: list[str] = field(default_factory=list)
    gold_years: list[str] = field(default_factory=list)
    operation_type: Optional[str] = None
    automatic_supported_correct: Optional[bool] = None
    automatic_screen_pass: Optional[bool] = None
    screening_only: bool = True
    manual_required: bool = True
    evidence_ids_valid: Optional[bool] = None
    evidence_claim_coverage: Optional[float] = None
    calculation_consistent: Optional[bool] = None
    abstention_valid: Optional[bool] = None
    unsupported_reasons: list[str] = field(default_factory=list)
    eval_warnings: list[str] = field(default_factory=list)
    support_tier: Optional[str] = None
    auto_eval_version: str = "finqa_operand_support_v2"


@dataclass
class ResultRecord:
    run_id: str
    protocol_version: str
    dataset: str
    split: str
    instance_id: str
    system: str
    evidence_regime: EvidenceRegime
    gold_evidence_used: bool
    model_a: str
    model_b: Optional[str]
    arbitrator_model: Optional[str]
    answer_a: Optional[AnswerRecord]
    answer_b: Optional[AnswerRecord]
    final_answer: AnswerRecord
    conflict_features: Optional[ConflictFeatures]
    escalated: bool
    decision_source: str
    automatic_eval: EvalResult
    usage: dict[str, Any]
    latency_ms: dict[str, Any]
    errors: list[str] = field(default_factory=list)


def to_dict(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if hasattr(value, "__dataclass_fields__"):
        return {key: to_dict(item) for key, item in asdict(value).items()}
    if isinstance(value, list):
        return [to_dict(item) for item in value]
    if isinstance(value, dict):
        return {key: to_dict(item) for key, item in value.items()}
    return value


def _non_empty(value: Any) -> bool:
    return value is not None and value != ""


def _as_float(value: Any) -> float | None:
    try:
        return None if value in (None, "") else float(value)
    except (TypeError, ValueError):
        return None


def _evidence_ids(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [part.strip() for part in value.replace(";", ",").split(",") if part.strip()]
    return []


def validate_answer_schema(
    answer_obj: dict[str, Any] | None,
    available_evidence_ids: set[str] | list[str] | None = None,
) -> dict[str, Any]:
    answer = answer_obj if isinstance(answer_obj, dict) else {}
    available_ids = {str(item) for item in (available_evidence_ids or []) if str(item).strip()}
    missing = [field for field in REQUIRED_ANSWER_FIELDS if field not in answer]
    errors = [f"missing_required_field:{field}" for field in missing]

    evidence_ids = _evidence_ids(answer.get("evidence_ids"))
    operands = answer.get("operands")
    operands = operands if isinstance(operands, list) else []
    operation_type = str(answer.get("operation_type") or "unknown").strip()
    abstain = bool(answer.get("abstain"))
    computed_answer = operation_type in COMPUTED_OPERATION_TYPES and not abstain
    formula_present = _non_empty(answer.get("formula"))
    operands_present = bool(operands)

    if "confidence" in answer:
        confidence = _as_float(answer.get("confidence"))
        if confidence is None or confidence < 0.0 or confidence > 1.0:
            errors.append("confidence_out_of_range")

    if "evidence_ids" in answer and not evidence_ids and not abstain:
        errors.append("missing_evidence_ids")

    invalid_evidence_ids: list[str] = []
    if evidence_ids and available_ids:
        invalid_evidence_ids = [evidence_id for evidence_id in evidence_ids if evidence_id not in available_ids]
        if invalid_evidence_ids:
            errors.append("invalid_evidence_id")

    operand_source_quotes = [
        str(operand.get("source_quote") or "").strip()
        for operand in operands
        if isinstance(operand, dict)
    ]
    # Contract v2 requests a verbatim source_quote per operand; presence is
    # measured (E3 target: tier-1 match >= 0.90) but not schema-blocking, so
    # pre-v2 rows keep validating identically.
    operand_source_quote_rate = (
        sum(1.0 for quote in operand_source_quotes if quote) / len(operand_source_quotes)
        if operand_source_quotes
        else 0.0
    )
    operand_evidence_ids = [
        str(operand.get("evidence_id") or "").strip()
        for operand in operands
        if isinstance(operand, dict)
    ]
    operand_values_present = [
        isinstance(operand, dict) and operand.get("value") is not None
        for operand in operands
    ]
    operand_evidence_id_rate = (
        sum(1.0 for evidence_id in operand_evidence_ids if evidence_id) / len(operand_evidence_ids)
        if operand_evidence_ids
        else 0.0
    )
    operand_value_rate = (
        sum(1.0 for present in operand_values_present if present) / len(operand_values_present)
        if operand_values_present
        else 0.0
    )
    invalid_operand_evidence_ids = [
        evidence_id
        for evidence_id in operand_evidence_ids
        if evidence_id and available_ids and evidence_id not in available_ids
    ]
    if invalid_operand_evidence_ids:
        errors.append("invalid_operand_evidence_id")

    if computed_answer:
        if not formula_present:
            errors.append("missing_formula_for_computed_answer")
        if len(operands) < 2:
            errors.append("missing_operands_for_computed_answer")
        if any(not evidence_id for evidence_id in operand_evidence_ids) or len(operand_evidence_ids) < len(operands):
            errors.append("missing_operand_evidence_id")
        if any(not present for present in operand_values_present) or len(operand_values_present) < len(operands):
            errors.append("missing_operand_value")

    valid_citation = bool(evidence_ids) and not invalid_evidence_ids
    if not available_ids and evidence_ids:
        valid_citation = True

    schema_valid = not errors
    return {
        "schema_valid": schema_valid,
        "schema_errors": sorted(set(errors)),
        "missing_required_fields": missing,
        "computed_answer": computed_answer,
        "formula_present": formula_present,
        "operands_present": operands_present,
        "operand_count": len(operands),
        "operand_evidence_id_rate": operand_evidence_id_rate,
        "operand_value_rate": operand_value_rate,
        "operand_source_quote_rate": operand_source_quote_rate,
        "valid_citation": valid_citation,
        "invalid_evidence_ids": invalid_evidence_ids,
        "invalid_operand_evidence_ids": invalid_operand_evidence_ids,
        "manual_required": not schema_valid,
    }
