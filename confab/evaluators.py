from __future__ import annotations

import re
from typing import Any

import re as _re

from .finance import (
    QUALITATIVE_ANSWER_TYPES,
    SCALE_MULTIPLIER,
    best_numeric_match,
    canon_unit_scale,
    classify_answer_type,
    extract_amounts,
    extract_years,
    infer_operation,
    infer_operation_type,
    infer_unit,
    normalize_text as finance_normalize_text,
    operation_compatible,
    polarity,
    qualitative_tokens,
    units_compatible,
    units_compatible_v2,
    value_match,
    years_compatible,
)
from .formula_engine import coerce_operands
from .provenance import evidence_support_score, evidence_ids_from_answer
from .schemas import AnswerRecord, EvalResult

AUTO_EVAL_VERSION = "evaluator_v3_2_qualitative_certified"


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


def _is_year_like(value: Any) -> bool:
    """True for a bare 4-digit fiscal-year integer (1900-2099).

    Fiscal years leak into both gold and prediction value candidates ("FY2022"
    -> 2022) and then spuriously satisfy value_match on the year token instead of
    the financial metric (evaluator v3.1: JnJ turnover 2.49 credited via
    2022==2022, MS IRS-years 15 credited via "9" inside "1999")."""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return False
    return f.is_integer() and 1900.0 <= f <= 2099.0


_CATEGORICAL_STOPWORDS = {
    "the", "a", "an", "of", "in", "for", "to", "and", "is", "was", "were",
    "with", "on", "at", "by", "s",
}


def _categorical_tokens(text: Any) -> set[str]:
    tokens = set(qualitative_tokens(text))
    if tokens:
        return tokens
    return {
        tok
        for tok in re.findall(r"[a-z0-9]+", normalize_text(text))
        if tok not in _CATEGORICAL_STOPWORDS
    }


def _categorical_match(answer: Any, gold: Any) -> bool:
    """Stopword-insensitive token-subset match for categorical/argmax answers.

    Gold answers like "Developed Rest of the World" carry no number; the model's
    "Developed Rest of World" must match on the content tokens, not on a numeric
    value (evaluator v3.1: Pfizer biggest-drop region, round-3 false negative)."""
    answer_tokens = _categorical_tokens(answer)
    gold_tokens = _categorical_tokens(gold)
    if not gold_tokens or not answer_tokens:
        return False
    if gold_tokens <= answer_tokens or answer_tokens <= gold_tokens:
        return True
    overlap = len(answer_tokens & gold_tokens)
    return (
        overlap >= 2
        and overlap / max(len(answer_tokens), 1) >= 0.75
        and overlap / max(len(gold_tokens), 1) >= 0.25
    )


def _qualitative_value_match(answer: Any, gold: Any) -> bool:
    answer_text = normalize_text(answer)
    if not answer_text or answer_text in {"unknown", "n/a", "not enough information", "cannot determine"}:
        return False
    pred_pol = answer_polarity(answer)
    gold_pol = answer_polarity(gold)
    if gold_pol is not None:
        return pred_pol == gold_pol
    if _categorical_match(answer, gold):
        return True
    answer_tokens = _categorical_tokens(answer)
    gold_tokens = _categorical_tokens(gold)
    if not answer_tokens or not gold_tokens:
        return False
    overlap = len(answer_tokens & gold_tokens)
    return (
        overlap >= 2
        and overlap / max(len(answer_tokens), 1) >= 0.30
        and overlap / max(len(gold_tokens), 1) >= 0.20
    )


def automatic_value_correct(pred: Any, gold: Any, tolerance: float = 0.01) -> bool:
    pred_pol = answer_polarity(pred)
    gold_pol = answer_polarity(gold)
    if gold_pol is not None and pred_pol != gold_pol:
        return False
    p = normalize_text(pred)
    g = normalize_text(gold)
    if not g:
        return False
    if p == g:
        return True
    nums_g = extract_numbers(gold)
    # Substring containment is only safe for textual/categorical golds; a short
    # numeric gold ("9") substring-matches inside a larger number ("1999")
    # (evaluator v3.1: MS IRS-years false positive). Numeric golds take the
    # numeric path below.
    if not nums_g and (g in p or p in g):
        return True
    nums_p = extract_numbers(pred)
    if nums_p and nums_g:
        # Drop fiscal-year tokens from the comparison when the gold carries a
        # real (non-year) number, so 2022==2022 can't certify a wrong metric.
        gold_nonyear = [n for n in nums_g if not _is_year_like(n)]
        if gold_nonyear:
            nums_g = gold_nonyear
            nums_p = [n for n in nums_p if not _is_year_like(n)] or nums_p
        return any(numeric_close(x, y, rel_tol=tolerance) for x in nums_p for y in nums_g)
    return False


def json_answer_text(answer_obj: dict[str, Any] | None) -> str:
    if not isinstance(answer_obj, dict):
        return ""
    for key in ("answer", "final_answer", "revised_answer"):
        value = answer_obj.get(key)
        if value not in (None, ""):
            return str(value)
    return ""


def _gold_value_candidates(
    gold_answer: str,
    gold_answer_numeric: Any = None,
    gold_answer_string: Any = None,
) -> list[tuple[float, str]]:
    """(value, display_text) pairs the prediction may match.

    When E0 supplies the executed program value (`exe_ans`), it is the precise
    target and the display string defines rounding acceptance. Otherwise both the
    normalized (percent->ratio) and raw display forms of every number in the gold
    text are admitted - percent<->ratio coercion is finished inside value_match.
    """
    display = str(gold_answer_string if gold_answer_string is not None else gold_answer)
    candidates: list[tuple[float, str]] = []
    if gold_answer_numeric is not None:
        try:
            candidates.append((float(gold_answer_numeric), display))
        except (TypeError, ValueError):
            pass
    for amount in extract_amounts(gold_answer):
        span = str(amount.get("span") or display)
        for key in ("normalized_value", "value_raw"):
            try:
                value = float(amount[key])
            except (KeyError, TypeError, ValueError):
                continue
            if all(abs(value - seen) > 1e-12 for seen, _ in candidates):
                candidates.append((value, span))
    return candidates


def _pred_value_candidates(answer_record: AnswerRecord) -> list[tuple[float, Any, Any]]:
    """(value, unit, scale) candidates for the prediction, structured fields first."""
    candidates: list[tuple[float, Any, Any]] = []
    if answer_record.normalized_value is not None:
        try:
            candidates.append(
                (float(answer_record.normalized_value), answer_record.unit, answer_record.scale)
            )
        except (TypeError, ValueError):
            pass
    for amount in extract_amounts(answer_record.answer):
        for key in ("value_raw", "normalized_value"):
            try:
                value = float(amount[key])
            except (KeyError, TypeError, ValueError):
                continue
            if all(abs(value - seen) > 1e-12 for seen, _, _ in candidates):
                candidates.append((value, amount.get("unit"), amount.get("scale")))
    return candidates


def evaluate_financial_answer(
    pred: AnswerRecord | dict[str, Any],
    gold_answer: str,
    question: str,
    evidence_texts: list[str] | list[dict[str, Any]],
    available_evidence_ids: set[str] | None = None,
    *,
    gold_answer_numeric: Any = None,
    gold_answer_string: Any = None,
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
            operands=coerce_operands(pred.get("operands")),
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
            unsupported_correct=False,
            provenance_correct=False,
            automatic_supported_correct=False,
            automatic_screen_pass=False,
            evidence_ids_valid=False,
            evidence_claim_coverage=0.0,
            calculation_consistent=False,
            unsupported_reasons=["parse_error"],
            auto_eval_version=AUTO_EVAL_VERSION,
        )

    # Value check (v2): the structured normalized_value x scale is the primary
    # signal - the schema contract pays completion tokens for these fields, so the
    # evaluator must read them. Text extraction and the legacy string match remain
    # as fallbacks for malformed structured fields.
    gold_candidates = _gold_value_candidates(gold_answer, gold_answer_numeric, gold_answer_string)
    pred_candidates = _pred_value_candidates(answer_record)
    # Prefer non-year candidates so a fiscal-year token (2022) cannot certify the
    # value; keep the raw lists only when stripping years would empty them (a
    # genuine "which year" answer). (evaluator v3.1)
    gold_nonyear = [c for c in gold_candidates if not _is_year_like(c[0])]
    pred_nonyear = [c for c in pred_candidates if not _is_year_like(c[0])]
    gc = gold_nonyear or gold_candidates
    pc = pred_nonyear or pred_candidates
    structured_match = any(
        value_match(p, g, pred_unit=unit, pred_scale=scale, gold_text=gold_text)
        for p, unit, scale in pc
        for g, gold_text in gc
    )
    legacy_match, pred_val, gold_val = best_numeric_match(answer_record.answer, gold_answer, rel_tol=0.01)
    if legacy_match and gold_nonyear and _is_year_like(pred_val) and _is_year_like(gold_val):
        # The legacy text match pinned on a year token while a real metric exists.
        legacy_match = False
    # Boolean / categorical answers carry their correctness in the answer string,
    # not in normalized_value (evaluator v3.1 round-3 false negatives).
    gold_pol = answer_polarity(gold_answer)
    is_boolean_answer = gold_pol is not None and answer_polarity(answer_record.answer) is not None
    boolean_value_correct = is_boolean_answer and answer_polarity(answer_record.answer) == gold_pol
    is_categorical_gold = not gold_nonyear and not is_boolean_answer
    categorical_value_correct = is_categorical_gold and _categorical_match(answer_record.answer, gold_answer)
    answer_type = classify_answer_type(
        question,
        {
            "answer": answer_record.answer,
            "operation_type": answer_record.operation_type,
            "normalized_value": answer_record.normalized_value,
            "formula": answer_record.formula,
            "operands": answer_record.operands,
        },
    )
    qualitative_value_correct = (
        answer_type in QUALITATIVE_ANSWER_TYPES
        and _qualitative_value_match(answer_record.answer, gold_answer)
    )
    value_correct = bool(
        structured_match
        or legacy_match
        or boolean_value_correct
        or categorical_value_correct
        or qualitative_value_correct
        or automatic_value_correct(answer_record.answer, gold_answer)
    )
    if not value_correct:
        # Direction words carry the sign: "decreased by 8.35%" states a positive
        # magnitude whose direction the gold encodes as -8.4% (held-out audit row
        # 214bf2322d0d). Re-try with the verbally-implied sign applied.
        direction = polarity(answer_record.answer)
        if direction in {"negative", "positive"}:
            sign = -1.0 if direction == "negative" else 1.0
            value_correct = any(
                value_match(sign * abs(p), g, pred_unit=unit, pred_scale=scale, gold_text=gold_text)
                for p, unit, scale in pred_candidates
                for g, gold_text in gold_candidates
            )
    if not value_correct:
        # Some FinQA gold answers are raw table totals while the model states a
        # rounded display value. If the declared sum operands themselves equal
        # the gold target, the value is correct; this is deliberately restricted
        # to sum-like operations so a mere list of components is not rewarded as
        # the requested total.
        op_key = finance_normalize_text(answer_record.operation_type).replace(" ", "_")
        if op_key == "sum" and answer_record.formula:
            operand_values: list[float] = []
            for operand in coerce_operands(answer_record.operands):
                try:
                    operand_values.append(float(operand.get("value", operand.get("normalized_value"))))
                except (TypeError, ValueError, AttributeError):
                    continue
            if operand_values:
                operand_sum = sum(operand_values)
                value_correct = any(
                    value_match(operand_sum, g, gold_text=gold_text)
                    for g, gold_text in gold_candidates
                )
    # Question-scale assertion: when the question fixes a magnitude ("in millions")
    # and the answer declares a DIFFERENT magnitude, display-vs-display equality is
    # spurious ("227 thousand barrels/day" vs gold "227" million) - only base-value
    # agreement counts. Same-scale and unscaled answers are unaffected, so v6's
    # "1,200 thousand == 1.2 million" rule still holds via the base comparison.
    q_scale_match = _re.search(r"\bin (thousands?|millions?|billions?)\b", str(question or ""), _re.I)
    if q_scale_match and value_correct and answer_record.normalized_value is not None:
        question_scale = q_scale_match.group(1).lower().rstrip("s")
        _, pred_scale = canon_unit_scale(answer_record.unit, answer_record.scale)
        if pred_scale and pred_scale not in {question_scale, "ones"}:
            # Only the structured as-stated value may be re-based here; text-extracted
            # candidates can already be normalized and would double-scale.
            q_mult = SCALE_MULTIPLIER.get(question_scale, 1.0)
            p_mult = SCALE_MULTIPLIER.get(pred_scale, 1.0)
            try:
                stated = float(answer_record.normalized_value)
            except (TypeError, ValueError):
                stated = None
            value_correct = stated is not None and any(
                value_match(stated * p_mult, g * q_mult, gold_text=gold_text)
                for g, gold_text in gold_candidates
            )
    if pred_val is None and pred_candidates:
        pred_val = pred_candidates[0][0]
    if gold_val is None and gold_candidates:
        gold_val = gold_candidates[0][0]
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
        "scale": answer_record.scale,
        "currency": answer_record.currency,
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
    # Conservative gold-unit veto (v3.1): only the gold ANSWER's own explicit unit
    # token may veto. infer_unit on a bare-number gold ("-147") or on the question
    # is unreliable and produced spurious dimension mismatches (CMCSA round-3 FN:
    # USD answer vetoed against an inferred "ratio"). A question-inferred unit may
    # still upgrade a match to True but never fail one.
    gold_answer_unit = infer_unit(gold_answer)
    gold_unit = gold_answer_unit or infer_unit(question)
    # Dimension-only comparison (v2); the legacy compound-token check remains the
    # fallback so pre-v2 rows keep re-scoring identically.
    unit_correct = units_compatible_v2(
        pred_unit, gold_unit, pred_scale=answer_record.scale
    )
    if unit_correct is False and units_compatible(pred_unit, gold_unit) is True:
        unit_correct = True
    if unit_correct is False and gold_answer_unit is None:
        # Gold gave no explicit unit; the mismatch is against an inferred unit only.
        unit_correct = None
    year_correct = years_compatible(answer_record.answer, gold_answer, question)
    if is_boolean_answer or is_categorical_gold:
        # Yes/no and categorical answers have no numeric dimension or period to
        # reconcile; unit/year checks must not veto them (v3.1).
        unit_correct = None if unit_correct is False else unit_correct
        year_correct = None if year_correct is False else year_correct
    if answer_type in QUALITATIVE_ANSWER_TYPES:
        # Qualitative FinanceBench answers are judged on claim/category support,
        # not on an absent numeric unit.
        unit_correct = True if unit_correct is False else unit_correct
        year_correct = None if year_correct is False and not extract_years(answer_record.answer) else year_correct
    expected_op = infer_operation_type(question)
    op = answer_record.operation_type or expected_op or infer_operation(question)
    operation_correct = operation_compatible(op, expected_op)
    calculation_consistent = support.get("calculation_consistent")
    # Calculation inconsistency blocks only when the support layer required a
    # calculation (computed operation types); comparison/lookup answers have no
    # meaningful numeric derivation to reconcile.
    calculation_blocking = (
        answer_type == "numeric_computation"
        and support.get("calculation_consistent") is False
    )
    scale_correct = True
    if answer_type in QUALITATIVE_ANSWER_TYPES and value_correct and evidence_supported:
        operation_correct = True if operation_correct is False else operation_correct
    supported_correct = bool(
        value_correct
        and unit_correct is not False
        and year_correct is not False
        and evidence_supported
        and not calculation_blocking
    )
    unsupported_correct = bool(value_correct and not evidence_supported)
    return EvalResult(
        final_correct=supported_correct,
        supported_correct=supported_correct,
        unsupported_correct=unsupported_correct,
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
        eval_warnings=list(support.get("warnings") or []),
        support_tier=support.get("support_tier"),
        auto_eval_version=AUTO_EVAL_VERSION,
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
