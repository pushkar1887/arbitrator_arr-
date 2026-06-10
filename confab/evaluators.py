from __future__ import annotations

import re
from typing import Any

from .finance import (
    best_numeric_match,
    extract_years,
    infer_operation,
    infer_operation_type,
    infer_unit,
    normalize_text as finance_normalize_text,
    operation_compatible,
    units_compatible,
    years_compatible,
)
from .provenance import evidence_support_score, evidence_ids_from_answer
from .schemas import AnswerRecord, EvalResult


def normalize_text(x: Any) -> str:
    return finance_normalize_text(x)


def extract_numbers(x: Any) -> list[float]:
    nums: list[float] = []
    for match in re.finditer(r"[-+]?\d[\d,]*(?:\.\d+)?\s*%?", str(x or "")):
        raw = match.group(0).strip()
        pct = raw.endswith("%")
        raw = raw.replace(",", "").rstrip("%").strip()
        try:
            value = float(raw)
            nums.append(value / 100.0 if pct else value)
        except ValueError:
            pass
    return nums


def numeric_close(pred: float, gold: float, rel_tol: float = 0.01, abs_tol: float = 1e-6) -> bool:
    return abs(pred - gold) <= max(abs_tol, rel_tol * max(abs(gold), 1e-12))


def answer_polarity(x: Any) -> str | None:
    text = normalize_text(x)
    if re.match(r"^(no|not)\b", text):
        return "no"
    if re.match(r"^yes\b", text):
        return "yes"
    return None


def automatic_value_correct(pred: Any, gold: Any, tolerance: float = 0.01) -> bool:
    pred_pol = answer_polarity(pred)
    gold_pol = answer_polarity(gold)
    if gold_pol is not None and pred_pol != gold_pol:
        return False
    p = normalize_text(pred)
    g = normalize_text(gold)
    if not g:
        return False
    if p == g or g in p or p in g:
        return True
    nums_p = extract_numbers(pred)
    nums_g = extract_numbers(gold)
    if nums_p and nums_g:
        ok, _, _ = best_numeric_match(pred, gold, rel_tol=tolerance)
        return bool(ok) or any(numeric_close(x, y, rel_tol=tolerance) for x in nums_p for y in nums_g)
    return False


def json_answer_text(answer_obj: dict[str, Any] | None) -> str:
    if not isinstance(answer_obj, dict):
        return ""
    for key in ("answer", "final_answer", "revised_answer"):
        value = answer_obj.get(key)
        if value not in (None, ""):
            return str(value)
    return ""


def evaluate_financial_answer(
    pred: AnswerRecord | dict[str, Any],
    gold_answer: str,
    question: str,
    evidence_texts: list[str] | list[dict[str, Any]],
    available_evidence_ids: set[str] | None = None,
) -> EvalResult:
    if isinstance(pred, dict):
        evidence_ids = [str(x) for x in (pred.get("evidence_ids") or pred.get("supporting_evidence") or [])]
        answer_record = AnswerRecord(
            answer=str(pred.get("answer") or pred.get("final_answer") or pred.get("revised_answer") or ""),
            confidence=float(pred.get("confidence") or 0.0),
            evidence_ids=evidence_ids,
            numeric_derivation=pred.get("numeric_derivation"),
            abstain=bool(pred.get("abstain")),
            raw_response=str(pred),
            parse_ok=not bool(pred.get("parse_error") or pred.get("_parse_error")),
            normalized_value=pred.get("normalized_value"),
            unit=pred.get("unit"),
            scale=pred.get("scale"),
            currency=pred.get("currency"),
            fiscal_period=pred.get("fiscal_period"),
            entity=pred.get("entity"),
            operation_type=pred.get("operation_type"),
            formula=pred.get("formula"),
            operands=list(pred.get("operands") or []),
            risk_flags=list(pred.get("risk_flags") or []),
        )
    else:
        answer_record = pred

    if not answer_record.parse_ok:
        return EvalResult(
            final_correct=False,
            value_correct=False,
            unit_correct=None,
            entity_correct=None,
            year_correct=None,
            operation_correct=None,
            evidence_supported=False,
            unsupported_claim=True,
            parse_error=True,
            explanation="Prediction JSON parse failed.",
            supported_correct=False,
            provenance_correct=False,
            automatic_supported_correct=False,
            automatic_screen_pass=False,
            evidence_ids_valid=False,
            evidence_claim_coverage=0.0,
            calculation_consistent=False,
            unsupported_reasons=["parse_error"],
            auto_eval_version="finqa_operand_support_v2",
        )

    value_correct, pred_val, gold_val = best_numeric_match(answer_record.answer, gold_answer, rel_tol=0.01)
    value_correct = bool(value_correct or automatic_value_correct(answer_record.answer, gold_answer))
    if available_evidence_ids is None:
        available_evidence_ids = set()
    if evidence_texts and all(isinstance(item, dict) for item in evidence_texts):
        evidence_items = [
            {"evidence_id": str(item.get("evidence_id") or item.get("id") or f"e{idx}"), "text": str(item.get("text") or item.get("content") or "")}
            for idx, item in enumerate(evidence_texts, start=1)
        ]
        available_evidence_ids = {item["evidence_id"] for item in evidence_items}
    else:
        text_values = [str(text or "") for text in evidence_texts]
        evidence_items = [
            {"evidence_id": evidence_id, "text": text}
            for evidence_id, text in zip(sorted(available_evidence_ids), text_values)
        ]
        # If callers did not preserve evidence-id order, fall back to generated ids.
        if len(evidence_items) != len(text_values):
            evidence_items = [{"evidence_id": f"e{idx}", "text": text} for idx, text in enumerate(text_values, start=1)]
    answer_obj = {
        "answer": answer_record.answer,
        "evidence_ids": answer_record.evidence_ids,
        "numeric_derivation": answer_record.numeric_derivation,
        "unit": answer_record.unit,
        "fiscal_period": answer_record.fiscal_period,
        "entity": answer_record.entity,
        "operation_type": answer_record.operation_type,
        "formula": answer_record.formula,
        "operands": answer_record.operands,
        "normalized_value": answer_record.normalized_value,
    }
    ids = evidence_ids_from_answer(answer_obj)
    support = evidence_support_score(answer_obj, evidence_items, question)
    provenance_correct = bool(support["evidence_ids_valid"])
    evidence_supported = bool(support["evidence_supported"])
    pred_unit = infer_unit(answer_record.answer)
    if answer_record.unit:
        pred_unit = answer_record.unit
    gold_unit = infer_unit(gold_answer) or infer_unit(question)
    unit_correct = units_compatible(pred_unit, gold_unit)
    year_correct = years_compatible(answer_record.answer, gold_answer, question)
    expected_op = infer_operation_type(question)
    op = answer_record.operation_type or expected_op or infer_operation(question)
    operation_correct = operation_compatible(op, expected_op)
    calculation_consistent = support.get("calculation_consistent")
    scale_correct = True
    supported_correct = bool(
        value_correct
        and unit_correct is not False
        and year_correct is not False
        and evidence_supported
        and calculation_consistent is not False
    )
    return EvalResult(
        final_correct=supported_correct,
        supported_correct=supported_correct,
        automatic_supported_correct=supported_correct,
        automatic_screen_pass=supported_correct,
        value_correct=value_correct,
        unit_correct=unit_correct,
        entity_correct=None,
        year_correct=year_correct,
        operation_correct=operation_correct,
        scale_correct=scale_correct,
        evidence_supported=evidence_supported,
        provenance_correct=provenance_correct,
        unsupported_claim=not evidence_supported,
        parse_error=False,
        explanation="Automatic finance screening evaluator; final paper metric must be manual-audited.",
        predicted_value=pred_val,
        gold_value=gold_val,
        predicted_unit=pred_unit,
        gold_unit=gold_unit,
        predicted_years=extract_years(answer_record.answer),
        gold_years=sorted(set(extract_years(gold_answer)) | set(extract_years(question))),
        operation_type=op,
        screening_only=True,
        manual_required=True,
        evidence_ids_valid=bool(support["evidence_ids_valid"]),
        evidence_claim_coverage=float(support["claim_coverage"]),
        calculation_consistent=calculation_consistent,
        abstention_valid=False if answer_record.abstain and evidence_supported else None,
        unsupported_reasons=list(support["unsupported_reasons"]),
        auto_eval_version="finqa_operand_support_v2",
    )


def classify_arbitration_outcome(row: dict[str, Any]) -> str:
    a_correct = (row.get("answer_a_eval") or {}).get("final_correct")
    b_correct = (row.get("answer_b_eval") or {}).get("final_correct")
    final_eval = row.get("final_eval") or row.get("automatic_eval") or {}
    final_correct = final_eval.get("final_correct")
    final_supported = final_eval.get("evidence_supported")
    if final_correct is True and final_supported is True and (a_correct is False or b_correct is False):
        return "rescue"
    if final_correct is False and (a_correct is True or b_correct is True):
        return "harm"
    if a_correct is False and b_correct is False and final_correct is False:
        return "both_wrong_fail"
    if a_correct is True and b_correct is True and final_correct is True:
        return "both_correct_no_gain"
    if row.get("escalated") and final_correct is None:
        return "needs_manual_review"
    return "noise_or_unclear"
