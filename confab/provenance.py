from __future__ import annotations

import re
from typing import Any

from .finance import (
    extract_amounts,
    extract_fiscal_period,
    infer_operation_type,
    infer_unit,
    normalize_text,
    operation_compatible,
    units_compatible,
    validate_derivation,
)
from .schemas import COMPUTED_OPERATION_TYPES


DERIVED_OPERATION_TYPES = set(COMPUTED_OPERATION_TYPES) | {"sum_or_lookup", "bps_change"}
SCALE_FACTORS = {"thousand": 1e3, "million": 1e6, "billion": 1e9}
QUESTION_ENTITY_STOPWORDS = {
    "At",
    "For",
    "From",
    "How",
    "In",
    "Of",
    "The",
    "To",
    "Was",
    "What",
    "When",
    "Which",
    "Who",
    "Why",
}
QUESTION_ENTITY_STOPWORDS |= {
    "FY",
    "Q1",
    "Q2",
    "Q3",
    "Q4",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
}


def check_evidence_ids_exist(predicted_ids: list[str], available_ids: set[str]) -> bool:
    return bool(predicted_ids) and all(eid in available_ids for eid in predicted_ids)


def evidence_id_overlap(ids_a: list[str], ids_b: list[str]) -> float:
    a = set(ids_a)
    b = set(ids_b)
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def unsupported_evidence_ids(predicted_ids: list[str], available_ids: set[str]) -> list[str]:
    return [eid for eid in predicted_ids if eid not in available_ids]


def evidence_ids_from_answer(answer_obj: dict[str, Any] | None) -> list[str]:
    if not isinstance(answer_obj, dict):
        return []
    value = answer_obj.get("evidence_ids") or answer_obj.get("supporting_evidence") or []
    if isinstance(value, str):
        return [part.strip() for part in re.split(r"[,;]\s*", value) if part.strip()]
    if isinstance(value, list):
        return [str(part).strip() for part in value if str(part).strip()]
    return []


def evidence_contains_answer_signal(answer: Any, evidence_texts: list[str]) -> bool:
    text = " ".join(str(item or "") for item in evidence_texts).lower()
    answer_text = str(answer or "").lower()
    numbers = re.findall(r"[-+]?\d[\d,]*(?:\.\d+)?%?", answer_text)
    if numbers and any(num.replace(",", "") in text.replace(",", "") for num in numbers):
        return True
    words = [w for w in re.findall(r"[a-zA-Z]{4,}", answer_text) if w not in {"million", "billion", "percent"}]
    if not words:
        return False
    hits = sum(1 for word in words[:12] if word in text)
    return hits >= max(1, min(3, len(words)))


def _as_evidence_map(evidence_items: list[dict[str, Any]] | list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for idx, item in enumerate(evidence_items, start=1):
        if isinstance(item, dict):
            evidence_id = str(item.get("evidence_id") or item.get("id") or f"e{idx}")
            out[evidence_id] = str(item.get("text") or item.get("content") or "")
        else:
            out[f"e{idx}"] = str(item)
    return out


def _ids(answer_obj: dict[str, Any]) -> list[str]:
    return evidence_ids_from_answer(answer_obj)


def _close(a: float, b: float, tolerance: float = 0.01) -> bool:
    denom = max(abs(a), abs(b), 1e-12)
    return abs(a - b) / denom <= tolerance


def _scale_from_unit(unit: Any) -> str | None:
    unit_text = normalize_text(unit).replace("usd_", "")
    return unit_text if unit_text in SCALE_FACTORS else None


def _numeric_value_supported(value: Any, evidence_text: str, unit: Any = None, tolerance: float = 0.01) -> bool:
    try:
        target = float(value)
    except (TypeError, ValueError):
        return False
    predicted_scale = _scale_from_unit(unit)
    for evidence_amount in extract_amounts(evidence_text):
        candidates = [
            evidence_amount.get("value"),
            evidence_amount.get("value_raw"),
            evidence_amount.get("normalized_value"),
        ]
        if predicted_scale:
            factor = SCALE_FACTORS[predicted_scale]
            candidates.extend(
                [
                    float(evidence_amount.get("value") or 0.0) / factor,
                    float(evidence_amount.get("value_raw") or 0.0) / factor,
                    float(evidence_amount.get("normalized_value") or 0.0) / factor,
                ]
            )
        for candidate in candidates:
            try:
                if _close(target, float(candidate), tolerance):
                    return True
            except (TypeError, ValueError):
                continue
    return False


def _best_value_supported(answer_text: str, evidence_text: str, tolerance: float = 0.01) -> bool:
    answer_amounts = extract_amounts(answer_text)
    if not answer_amounts:
        return bool(normalize_text(answer_text)) and normalize_text(answer_text) in normalize_text(evidence_text)
    for answer_amount in answer_amounts:
        if _numeric_value_supported(answer_amount.get("value"), evidence_text, answer_amount.get("unit"), tolerance):
            return True
        if _numeric_value_supported(answer_amount.get("normalized_value"), evidence_text, None, tolerance):
            return True
    return False


def _operation_key(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return normalize_text(value).replace(" ", "_")


def _requires_calculation(answer_obj: dict[str, Any], question: str) -> bool:
    operands = answer_obj.get("operands") if isinstance(answer_obj.get("operands"), list) else []
    predicted = _operation_key(answer_obj.get("operation_type"))
    expected = _operation_key(infer_operation_type(question))
    if predicted in DERIVED_OPERATION_TYPES:
        return True
    if expected in DERIVED_OPERATION_TYPES:
        return True
    return expected == "sum_or_lookup" and len(operands) >= 2


def _calculation_operation(answer_obj: dict[str, Any], question: str) -> str | None:
    operands = answer_obj.get("operands") if isinstance(answer_obj.get("operands"), list) else []
    predicted = _operation_key(answer_obj.get("operation_type")) or "lookup"
    expected = _operation_key(infer_operation_type(question))
    if expected == "sum_or_lookup" and predicted == "lookup" and len(operands) >= 2:
        return "sum_or_lookup"
    return predicted


def _entity_candidates_from_question(question: str) -> list[str]:
    candidates: list[str] = []
    for match in re.finditer(r"\b[A-Z][A-Za-z&.]+(?:\s+[A-Z][A-Za-z&.]+)*\b", str(question or "")):
        raw = match.group(0).strip()
        parts = [part for part in raw.split() if part not in QUESTION_ENTITY_STOPWORDS and not re.fullmatch(r"FY?\d{4}|Q[1-4]", part)]
        candidate = " ".join(parts).strip()
        if candidate:
            candidates.append(normalize_text(candidate))
    return sorted(set(candidates))


def _period_supported(answer_obj: dict[str, Any], evidence_text: str, question: str) -> bool | None:
    # Only enforce period support when the question itself names a concrete period.
    # Generic horizons such as "next 12 months" should not make model-emitted FY tags
    # hard failures.
    target = extract_fiscal_period(question).get("canonical")
    if not target:
        return None
    normalized_target = str(target).upper().replace(" ", "")
    answer_target = answer_obj.get("fiscal_period") or extract_fiscal_period(answer_obj.get("answer") or "").get("canonical")
    if answer_target and str(answer_target).upper().replace(" ", "") != normalized_target:
        return False
    evidence_period = extract_fiscal_period(evidence_text).get("canonical")
    if evidence_period:
        return normalized_target == str(evidence_period).upper().replace(" ", "")
    return target[-4:] in evidence_text if len(str(target)) >= 4 else False


def _entity_supported(answer_obj: dict[str, Any], evidence_text: str, question: str) -> bool | None:
    entity = answer_obj.get("entity")
    if not entity:
        return None
    entity_norm = normalize_text(entity)
    if not entity_norm:
        return None
    question_entities = _entity_candidates_from_question(question)
    if question_entities:
        answer_matches_question = any(entity_norm == candidate or entity_norm in candidate or candidate in entity_norm for candidate in question_entities)
        if not answer_matches_question:
            return False
        evidence_norm = normalize_text(evidence_text)
        return entity_norm in evidence_norm or any(candidate in evidence_norm for candidate in question_entities)
    if entity_norm not in normalize_text(question):
        return None
    return entity_norm in normalize_text(evidence_text)


def _operands_supported(answer_obj: dict[str, Any], evidence_text: str) -> bool | None:
    operands = answer_obj.get("operands")
    if not operands:
        return None
    for operand in operands:
        if not isinstance(operand, dict):
            return False
        value = operand.get("span") or operand.get("value") or operand.get("normalized_value")
        if value is None:
            return False
        unit = operand.get("unit") or operand.get("scale")
        if not _numeric_value_supported(value, evidence_text, unit):
            return False
    return True


def _formula_supported(answer_obj: dict[str, Any], question: str) -> bool | None:
    expected = infer_operation_type(question)
    predicted = answer_obj.get("operation_type")
    if predicted is None:
        return None
    return operation_compatible(str(predicted), expected)


def _calculation_consistent(answer_obj: dict[str, Any], question: str) -> bool | None:
    predicted_value = answer_obj.get("normalized_value")
    if predicted_value is None:
        amounts = extract_amounts(answer_obj.get("answer") or "")
        predicted_value = amounts[0]["value"] if amounts else None
    result = validate_derivation(_calculation_operation(answer_obj, question), list(answer_obj.get("operands") or []), predicted_value)
    return result.get("consistent")


def _has_unsupported_claim(answer_obj: dict[str, Any]) -> bool:
    if bool(answer_obj.get("unsupported_claim")):
        return True
    unsupported_claims = answer_obj.get("unsupported_claims")
    if isinstance(unsupported_claims, list) and unsupported_claims:
        return True
    risk_flags = [normalize_text(flag) for flag in (answer_obj.get("risk_flags") or [])]
    return any("unsupported" in flag and "no_unsupported" not in flag for flag in risk_flags)


def evidence_support_score(
    answer_obj: dict[str, Any] | None,
    evidence_items: list[dict[str, Any]] | list[str],
    question: str = "",
    gold_answer: str | None = None,
) -> dict[str, Any]:
    answer_obj = answer_obj or {}
    evidence_map = _as_evidence_map(evidence_items)
    available_ids = set(evidence_map)
    ids = _ids(answer_obj)
    unsupported: list[str] = []
    invalid = unsupported_evidence_ids(ids, available_ids)
    evidence_ids_valid = bool(ids) and not invalid
    if not ids:
        unsupported.append("missing_evidence_id")
    if invalid:
        unsupported.append("invalid_evidence_id")

    cited_text = " ".join(evidence_map[eid] for eid in ids if eid in evidence_map)
    if not cited_text:
        cited_text = " ".join(evidence_map.values())

    answer_text = str(answer_obj.get("answer") or answer_obj.get("final_answer") or answer_obj.get("revised_answer") or "")
    normalized_answer_value = answer_obj.get("normalized_value")
    final_value_directly_supported = (
        _numeric_value_supported(normalized_answer_value, cited_text, answer_obj.get("unit") or infer_unit(answer_text))
        if normalized_answer_value is not None
        else _best_value_supported(answer_text, cited_text)
    )

    pred_unit = answer_obj.get("unit") or infer_unit(answer_text)
    evidence_unit = infer_unit(cited_text)
    question_unit = infer_unit(question)
    unit_supported = units_compatible(pred_unit, evidence_unit)
    question_unit_supported = units_compatible(pred_unit, question_unit)
    if question_unit_supported is True:
        unit_supported = True
    elif unit_supported is None:
        unit_supported = question_unit_supported
    if unit_supported is False:
        unsupported.append("unit_not_supported")

    period_supported = _period_supported(answer_obj, cited_text, question)
    if period_supported is False:
        unsupported.append("period_not_supported")

    entity_supported = _entity_supported(answer_obj, cited_text, question)
    if entity_supported is False:
        unsupported.append("entity_not_supported")

    operands_supported = _operands_supported(answer_obj, cited_text)
    if operands_supported is False:
        unsupported.append("operand_not_supported")

    formula_supported = _formula_supported(answer_obj, question)
    if formula_supported is False:
        unsupported.append("formula_not_supported")

    calculation_required = _requires_calculation(answer_obj, question)
    calculation_consistent = _calculation_consistent(answer_obj, question)
    if calculation_required and calculation_consistent is False:
        unsupported.append("calculation_inconsistent")

    computed_answer_supported = bool(
        operands_supported is True
        and formula_supported is not False
        and (not calculation_required or calculation_consistent is not False)
    )
    if not final_value_directly_supported and not computed_answer_supported:
        unsupported.append("value_not_supported")

    no_unsupported_claim = not _has_unsupported_claim(answer_obj)
    if not no_unsupported_claim:
        unsupported.append("unsupported_final_claim")

    checks = [
        evidence_ids_valid,
        final_value_directly_supported or computed_answer_supported,
        unit_supported,
        period_supported,
        entity_supported,
        operands_supported,
        formula_supported,
        calculation_consistent,
        no_unsupported_claim,
    ]
    required = [item for item in checks if item is not None]
    claim_coverage = sum(1.0 for item in required if item) / len(required) if required else 0.0
    evidence_supported = bool(
        evidence_ids_valid
        and no_unsupported_claim
        and unit_supported is not False
        and period_supported is not False
        and entity_supported is not False
        and (
            final_value_directly_supported
            or computed_answer_supported
        )
    )
    return {
        "evidence_supported": evidence_supported,
        "evidence_ids_valid": evidence_ids_valid,
        "citation_valid": evidence_ids_valid,
        "invalid_evidence_ids": invalid,
        "cited_evidence_count": len([eid for eid in ids if eid in available_ids]),
        "value_supported": final_value_directly_supported or computed_answer_supported,
        "final_value_directly_supported": final_value_directly_supported,
        "unit_supported": unit_supported,
        "period_supported": period_supported,
        "entity_supported": entity_supported,
        "operands_present": bool(answer_obj.get("operands")),
        "operands_supported": operands_supported,
        "formula_supported": formula_supported,
        "formula_valid": formula_supported,
        "calculation_consistent": calculation_consistent,
        "computed_answer_supported": computed_answer_supported,
        "no_unsupported_claim": no_unsupported_claim,
        "claim_coverage": claim_coverage,
        "unsupported_reasons": sorted(set(unsupported)),
    }
