"""Acceptance-time validation for structured finance answers.

This layer is intentionally stricter than provenance scoring. Provenance asks
whether cited evidence grounds the answer or its operands; acceptance asks
whether the structured answer is internally usable: schema-valid, grounded, and
arithmetically reproducible when it claims to compute a financial value.
"""

from __future__ import annotations

import re
from typing import Any

from .formula_engine import check_formula, coerce_operands
from .provenance import evidence_support_score
from .schemas import COMPUTED_OPERATION_TYPES, validate_answer_schema


DERIVED_OPERATION_TYPES = set(COMPUTED_OPERATION_TYPES) | {"sum_or_lookup", "bps_change"}
QUALITATIVE_OPERATION_TYPES = {
    "qualitative",
    "yes_no",
    "yes/no",
    "boolean",
    "claim",
    "claim_classification",
    "entailment",
    "comparison",
}
ROLE_SENSITIVE_OPERATION_TYPES = {
    "ratio",
    "margin",
    "return_rate",
    "growth_rate",
    "percentage_change",
    "percentage_point_change",
    "bps_change",
}
QUALITATIVE_STOPWORDS = {
    "about",
    "answer",
    "company",
    "describe",
    "describes",
    "does",
    "filing",
    "have",
    "material",
    "question",
    "there",
    "this",
    "what",
    "whether",
    "with",
    "yes",
}


def _operation_key(value: Any) -> str:
    return str(value or "unknown").strip().lower().replace(" ", "_")


def _available_evidence_ids(evidence_items: list[dict[str, Any]] | list[str] | None) -> set[str]:
    ids: set[str] = set()
    for idx, item in enumerate(evidence_items or [], start=1):
        if isinstance(item, dict):
            evidence_id = item.get("evidence_id") or item.get("id") or f"e{idx}"
        else:
            evidence_id = f"e{idx}"
        if str(evidence_id).strip():
            ids.add(str(evidence_id).strip())
    return ids


def _evidence_map(evidence_items: list[dict[str, Any]] | list[str] | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for idx, item in enumerate(evidence_items or [], start=1):
        if isinstance(item, dict):
            evidence_id = str(item.get("evidence_id") or item.get("id") or f"e{idx}").strip()
            text = str(item.get("text") or item.get("content") or "")
        else:
            evidence_id = f"e{idx}"
            text = str(item)
        if evidence_id:
            out[evidence_id] = text
    return out


def _evidence_ids(answer_obj: dict[str, Any]) -> list[str]:
    value = answer_obj.get("evidence_ids") or answer_obj.get("supporting_evidence") or []
    if isinstance(value, str):
        return [part.strip() for part in re.split(r"[,;]\s*", value) if part.strip()]
    if isinstance(value, list):
        return [str(part).strip() for part in value if str(part).strip()]
    return []


def _content_tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z][a-z0-9_'-]{2,}", text.lower())
        if token not in QUALITATIVE_STOPWORDS
    }


def _qualitative_evidence_supported(
    answer_obj: dict[str, Any],
    evidence_items: list[dict[str, Any]] | list[str] | None,
    question: str,
) -> bool:
    evidence_by_id = _evidence_map(evidence_items)
    ids = _evidence_ids(answer_obj)
    cited_text = " ".join(evidence_by_id[eid] for eid in ids if eid in evidence_by_id)
    if not cited_text:
        return False
    evidence_tokens = _content_tokens(cited_text)
    claim_tokens = _content_tokens(f"{question} {answer_obj.get('answer') or ''}")
    if not claim_tokens:
        return False
    overlap = claim_tokens & evidence_tokens
    required = 2 if len(claim_tokens) >= 2 else 1
    return len(overlap) >= required


def _operand_role_rate(operands: list[dict[str, Any]]) -> float:
    if not operands:
        return 0.0
    with_roles = 0
    for operand in operands:
        role = str(operand.get("role") or operand.get("operand_role") or "").strip()
        if role:
            with_roles += 1
    return with_roles / len(operands)


def _is_qualitative_answer(answer_obj: dict[str, Any], operation_type: str) -> bool:
    if operation_type in QUALITATIVE_OPERATION_TYPES:
        return True
    if operation_type in DERIVED_OPERATION_TYPES:
        return False
    normalized = answer_obj.get("normalized_value")
    operands = coerce_operands(answer_obj.get("operands"))
    return normalized in (None, "") and not operands


def validate_answer_for_acceptance(
    answer_obj: dict[str, Any] | None,
    evidence_items: list[dict[str, Any]] | list[str] | None = None,
    question: str = "",
    *,
    strict_roles: bool = False,
) -> dict[str, Any]:
    """Return acceptance diagnostics for one structured answer.

    `answer_valid_for_acceptance=True` means this answer can be treated as a
    structurally valid candidate for automatic routing. It is still not a
    paper-grade correctness label; correctness against gold remains screening
    until manual certification.
    """

    answer = dict(answer_obj or {})
    operands = coerce_operands(answer.get("operands"))
    answer["operands"] = operands
    available_ids = _available_evidence_ids(evidence_items)
    schema = validate_answer_schema(answer, available_ids)
    operation_type = _operation_key(answer.get("operation_type"))
    qualitative = _is_qualitative_answer(answer, operation_type)
    abstain = bool(answer.get("abstain"))
    acceptance_errors = list(schema.get("schema_errors") or [])
    acceptance_warnings: list[str] = []

    role_rate = _operand_role_rate(operands)
    if operation_type in ROLE_SENSITIVE_OPERATION_TYPES and operands and role_rate < 1.0:
        acceptance_warnings.append("operand_roles_missing")
        if strict_roles:
            acceptance_errors.append("operand_roles_missing")

    formula_result: dict[str, Any] = {
        "computed_value": None,
        "calculation_consistent": None,
        "engine_tier": None,
        "warnings": [],
    }
    if operation_type in DERIVED_OPERATION_TYPES and not abstain:
        formula_result = check_formula(
            answer.get("formula"),
            operands,
            answer.get("normalized_value"),
            unit=answer.get("unit"),
            scale=answer.get("scale"),
            operation_type=operation_type,
            numeric_derivation=answer.get("numeric_derivation"),
        )
        acceptance_warnings.extend(str(w) for w in formula_result.get("warnings") or [])
        if formula_result.get("calculation_consistent") is False:
            acceptance_errors.append("calculation_inconsistent")
        elif formula_result.get("calculation_consistent") is None:
            acceptance_errors.append("calculation_unverifiable")

    support: dict[str, Any] | None = None
    if evidence_items and not abstain:
        support = evidence_support_score(answer, evidence_items, question)
        acceptance_warnings.extend(str(w) for w in support.get("warnings") or [])
        if support.get("evidence_supported") is False:
            acceptance_errors.extend(str(reason) for reason in support.get("unsupported_reasons") or [])
            acceptance_errors.append("evidence_unsupported")

    # Qualitative answers are allowed to have no formula or operands. They still
    # need valid citations and must pass the evidence support check above.
    if qualitative:
        qualitative_supported = _qualitative_evidence_supported(answer, evidence_items, question)
        if qualitative_supported:
            acceptance_errors = [
                error
                for error in acceptance_errors
                if error not in {"value_not_supported", "evidence_unsupported"}
            ]
        elif evidence_items and not abstain:
            acceptance_errors.append("qualitative_claim_not_supported")
        acceptance_errors = [
            error
            for error in acceptance_errors
            if error
            not in {
                "missing_formula_for_computed_answer",
                "missing_operands_for_computed_answer",
                "missing_operand_evidence_id",
                "missing_operand_value",
                "calculation_unverifiable",
            }
        ]

    errors = sorted(set(acceptance_errors))
    warnings = sorted(set(acceptance_warnings))
    return {
        **schema,
        "answer_valid_for_acceptance": not errors,
        "manual_required": bool(errors),
        "acceptance_errors": errors,
        "acceptance_warnings": warnings,
        "qualitative_answer": qualitative,
        "operation_type": operation_type,
        "operand_count": len(operands),
        "operand_role_rate": role_rate,
        "computed_value": formula_result.get("computed_value"),
        "calculation_consistent": formula_result.get("calculation_consistent"),
        "calculation_engine_tier": formula_result.get("engine_tier"),
        "formula_engine": {
            "engine_tier": formula_result.get("engine_tier"),
            "computed_value": formula_result.get("computed_value"),
            "match_form": formula_result.get("match_form"),
            "operands_bound": formula_result.get("operands_bound"),
        },
        "evidence_supported": None if support is None else support.get("evidence_supported"),
        "evidence_ids_valid": None if support is None else support.get("evidence_ids_valid"),
        "claim_coverage": None if support is None else support.get("claim_coverage"),
        "support_tier": None if support is None else support.get("support_tier"),
    }


def enrich_answer_with_acceptance(
    answer_obj: dict[str, Any] | None,
    evidence_items: list[dict[str, Any]] | list[str] | None = None,
    question: str = "",
    *,
    strict_roles: bool = False,
) -> dict[str, Any]:
    """Return a copy of an answer object with acceptance diagnostics attached."""

    answer = dict(answer_obj or {})
    answer.update(
        validate_answer_for_acceptance(
            answer,
            evidence_items,
            question,
            strict_roles=strict_roles,
        )
    )
    return answer


def validate_answer_pair_for_acceptance(
    answer_a: dict[str, Any] | None,
    answer_b: dict[str, Any] | None,
    evidence_items: list[dict[str, Any]] | list[str] | None = None,
    question: str = "",
    *,
    strict_roles: bool = False,
) -> dict[str, Any]:
    """Diagnose whether a two-answer selector has any acceptable candidate."""

    validation_a = validate_answer_for_acceptance(
        answer_a,
        evidence_items,
        question,
        strict_roles=strict_roles,
    )
    validation_b = validate_answer_for_acceptance(
        answer_b,
        evidence_items,
        question,
        strict_roles=strict_roles,
    )
    valid_a = bool(validation_a.get("answer_valid_for_acceptance"))
    valid_b = bool(validation_b.get("answer_valid_for_acceptance"))
    if valid_a and not valid_b:
        preferred = "answer_a"
        reason = "only_answer_a_valid"
    elif valid_b and not valid_a:
        preferred = "answer_b"
        reason = "only_answer_b_valid"
    elif valid_a and valid_b:
        preferred = None
        reason = "both_candidates_valid"
    else:
        preferred = None
        reason = "both_candidates_invalid"
    return {
        "answer_a": validation_a,
        "answer_b": validation_b,
        "answer_a_valid_for_acceptance": valid_a,
        "answer_b_valid_for_acceptance": valid_b,
        "preferred_candidate": preferred,
        "manual_required": not (valid_a or valid_b),
        "reason": reason,
    }
