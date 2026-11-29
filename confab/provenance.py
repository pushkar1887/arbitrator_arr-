from __future__ import annotations

import re
from typing import Any

from .finance import (
    QUALITATIVE_ANSWER_TYPES,
    classify_answer_type,
    extract_amounts,
    extract_fiscal_period,
    infer_operation_type,
    infer_unit,
    normalize_text,
    operation_compatible,
    period_assertion_ok,
    qualitative_tokens,
    units_compatible,
    validate_derivation,
)
from .formula_engine import check_formula, coerce_operands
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
# Sentence-initial auxiliaries/instruction verbs glue onto the company name in
# title-cased question spans ("Is Verizon ...", "Has Microsoft ...") and must
# not survive into entity candidates (evaluator v3).
QUESTION_ENTITY_STOPWORDS |= {
    "Are",
    "Assume",
    "Based",
    "Basing",
    "By",
    "Calculate",
    "Can",
    "Compare",
    "Compared",
    "Consider",
    "Could",
    "Did",
    "Do",
    "Does",
    "Had",
    "Has",
    "Have",
    "If",
    "Is",
    "On",
    "Per",
    "Please",
    "Should",
    "Show",
    "Using",
    "We",
    "Were",
    "Will",
    "With",
    "Would",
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


def _numeric_value_supported(
    value: Any,
    evidence_text: str,
    unit: Any = None,
    tolerance: float = 0.01,
    scaled_tolerance: float = 1e-3,
) -> bool:
    """Numeric scan of evidence for an operand/answer value.

    Verbatim (factor-1) matches keep the 1% tolerance; scale-bridged matches
    (thousand/million/billion) are exact unit conversions in source tables, so
    they get a tight tolerance - a loose scaled match is how unrelated numbers
    collide and retrieval misses masquerade as support.
    """
    try:
        target = float(value)
    except (TypeError, ValueError):
        return False
    del unit  # legacy parameter; scale bridging is now symmetric over all factors
    factors = (100.0, 1e3, 1e6, 1e9)  # 100 bridges percent<->ratio presentation
    for evidence_amount in extract_amounts(evidence_text):
        for key in ("value", "value_raw"):
            try:
                candidate = float(evidence_amount.get(key))
            except (TypeError, ValueError):
                continue
            if _close(target, candidate, tolerance):
                return True
            for factor in factors:
                if _close(target * factor, candidate, scaled_tolerance):
                    return True
                if _close(target, candidate * factor, scaled_tolerance):
                    return True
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


def _qualitative_claim_supported(answer_obj: dict[str, Any], cited_text: str, question: str) -> bool | None:
    answer_text = str(answer_obj.get("answer") or answer_obj.get("final_answer") or answer_obj.get("revised_answer") or "")
    answer_norm = normalize_text(answer_text)
    if not answer_norm or answer_norm in {"unknown", "n/a", "not enough information", "cannot determine"}:
        return False
    answer_type = classify_answer_type(question, answer_obj)
    if answer_type not in QUALITATIVE_ANSWER_TYPES:
        return None
    evidence_norm = normalize_text(cited_text)
    if answer_norm and answer_norm in evidence_norm:
        return True

    if answer_type == "yes_no_supported" and answer_norm in {"yes", "no"}:
        evidence_tokens = set(qualitative_tokens(cited_text))
        question_tokens = [
            tok for tok in qualitative_tokens(question)
            if tok not in {"does", "did", "is", "was", "were", "are", "have", "has"}
        ]
        hits = sum(1 for tok in question_tokens if tok in evidence_tokens)
        affirming = {
            "consecutive", "increase", "stable", "routine", "maintain",
            "paid", "without", "continue", "continued", "positive",
        }
        denying = {"no", "not", "none", "without", "absence", "absent", "decline", "decrease"}
        if answer_norm == "yes":
            return hits >= 1 and bool(evidence_tokens & affirming)
        return hits >= 1 and bool(evidence_tokens & denying)

    answer_tokens = qualitative_tokens(answer_text)
    evidence_tokens = set(qualitative_tokens(cited_text))
    question_tokens = set(qualitative_tokens(question))
    if not answer_tokens or not evidence_tokens:
        return False

    # Keep answer-specific terms first, but fall back to all answer terms for
    # short categorical answers such as "Las Vegas Strip Resorts".
    answer_specific = [tok for tok in answer_tokens if tok not in question_tokens]
    support_tokens = answer_specific or answer_tokens
    hits = sum(1 for tok in support_tokens if tok in evidence_tokens)
    if len(support_tokens) <= 3:
        return hits == len(support_tokens)
    return hits >= 2 and hits / len(support_tokens) >= 0.60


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


def _is_quantity_or_period_token(part: str) -> bool:
    # Period tokens (FY2023, Q1, Q22023, H1, 1H, bare years) and quantity tokens
    # (200bp, 14m, 5.1x, 12%) are never company names. They slip into candidates
    # because the digit-initial allowance for issuers like "3M" is permissive
    # (evaluator v3.1: "200bp" wrongly contradicted JPMorgan, JPM/2009 round-3 FN).
    return bool(
        re.fullmatch(r"(?i)(FY|Q|H)\d+", part)
        or re.fullmatch(r"\d{4}", part)
        or re.fullmatch(r"\d+[Hh]", part)
        # Single-letter unit suffixes are matched lowercase only, so the issuer
        # "3M" (uppercase M) survives while the quantity "3m" / "14k" does not.
        or re.fullmatch(r"\d+(?:\.\d+)?(?:bp|bps|pp|mm|bn|[kmbx])", part)
        or re.fullmatch(r"\d+(?:\.\d+)?%", part)
        or re.fullmatch(r"\d+(?:\.\d+)?", part)
    )


def _entity_candidates_from_question(question: str) -> list[str]:
    # Evaluator v3: leading [A-Z0-9] admits digit-initial issuers ("3M");
    # possessives are stripped ("Boeing's" -> "Boeing"). v3.1: quantity/period
    # tokens are dropped, and a digit-initial token survives only when it carries
    # an uppercase letter (ticker-like "3M") - lowercase quantities ("200bp") do
    # not. A candidate must retain at least one alphabetic, non-stopword part.
    candidates: list[str] = []
    for match in re.finditer(r"\b[A-Z0-9][A-Za-z0-9&.'\-]*(?:\s+[A-Z0-9][A-Za-z0-9&.'\-]*)*", str(question or "")):
        raw = match.group(0).strip()
        parts = []
        for part in raw.split():
            part = re.sub(r"'s$", "", part)
            if part in QUESTION_ENTITY_STOPWORDS:
                continue
            if _is_quantity_or_period_token(part):
                continue
            if part[:1].isdigit() and not any(ch.isupper() for ch in part):
                # digit-initial but no uppercase letter -> a quantity, not a ticker.
                continue
            if re.search(r"[A-Za-z]", part):
                parts.append(part)
        candidate = " ".join(parts).strip()
        if candidate:
            candidates.append(normalize_text(candidate))
    return sorted(set(candidates))


def _period_supported(answer_obj: dict[str, Any], evidence_text: str, question: str) -> bool | None:
    # Conditional, two-period-aware assertion check (evaluator v2). Enforced only when
    # the question names a concrete period; a missing answer period is never a failure;
    # change/growth operations span two periods by construction, so the later year,
    # the range, or endpoint coverage via operand periods all match.
    operand_periods = [
        operand.get("period")
        for operand in (answer_obj.get("operands") or [])
        if isinstance(operand, dict) and operand.get("period")
    ]
    return period_assertion_ok(
        answer_obj.get("fiscal_period") or answer_obj.get("period"),
        question,
        operation_type=answer_obj.get("operation_type") or infer_operation_type(question),
        operand_periods=operand_periods,
        extra_pred_text="" if answer_obj.get("fiscal_period") or answer_obj.get("period") else answer_obj.get("answer"),
    )


def _entity_supported(answer_obj: dict[str, Any], evidence_text: str, question: str) -> bool | None:
    entity = answer_obj.get("entity")
    if not entity:
        return None
    entity_norm = normalize_text(entity)
    if not entity_norm:
        return None
    question_entities = _entity_candidates_from_question(question)
    def entity_tokens_supported(candidate: str, haystack: str) -> bool:
        stop = {
            "and",
            "the",
            "company",
            "corporation",
            "corp",
            "inc",
            "co",
            "common",
            "stock",
            "shares",
            "class",
            "ordinary",
        }
        tokens = [
            tok
            for tok in re.findall(r"[a-z0-9]+", normalize_text(candidate))
            if len(tok) > 1 and tok not in stop and not tok.isdigit()
        ]
        if not tokens:
            tokens = [
                tok
                for tok in re.findall(r"[a-z0-9]+", normalize_text(candidate))
                if len(tok) > 1 and not tok.isdigit()
            ]
        hay_tokens = set(re.findall(r"[a-z0-9]+", normalize_text(haystack)))
        return bool(tokens) and all(tok in hay_tokens for tok in tokens)

    def entity_token_set(candidate: str) -> set[str]:
        stop = {
            "and", "the", "company", "companies", "corporation", "corp",
            "inc", "co", "plc", "ltd", "llc", "group", "holdings",
            "subsidiaries", "common", "stock", "shares", "class", "ordinary",
        }
        tokens = {
            tok
            for tok in re.findall(r"[a-z0-9]+", normalize_text(candidate))
            if len(tok) > 1 and tok not in stop and not tok.isdigit()
        }
        if not tokens:
            tokens = {
                tok
                for tok in re.findall(r"[a-z0-9]+", normalize_text(candidate))
                if len(tok) > 1 and not tok.isdigit()
            }
        return tokens

    # Evaluator v3 semantics: this is a CONTRADICTION check, not a coverage
    # check. Financial-statement excerpts routinely omit the issuer's name
    # from the page body (a balance-sheet table cites no company string), so
    # absence of the name in the cited text must not fail support. The hazard
    # the check guards against is an answer about a DIFFERENT company than the
    # question asks about, or an entity nowhere grounded in question or
    # evidence.
    evidence_norm = normalize_text(evidence_text)
    found_in_evidence = entity_norm in evidence_norm or entity_tokens_supported(entity_norm, evidence_norm)
    if question_entities:
        entity_tokens = entity_token_set(entity_norm)
        answer_matches_question = any(
            entity_norm == candidate
            or entity_norm in candidate
            or candidate in entity_norm
            or (entity_tokens and entity_token_set(candidate) and (
                entity_tokens <= entity_token_set(candidate)
                or entity_token_set(candidate) <= entity_tokens
            ))
            for candidate in question_entities
        )
        if found_in_evidence:
            return True
        if answer_matches_question:
            # Consistent with the question; the excerpt just never repeats the
            # name. Not assessable from the cited text alone.
            return None
        return False
    if entity_norm not in normalize_text(question):
        return None
    return True if found_in_evidence else None


def _norm_quote(text: Any) -> str:
    s = str(text or "").lower()
    s = s.replace("$", "").replace(",", "")
    return re.sub(r"\s+", " ", s).strip()


def _derivable_from_evidence_pair(value: Any, evidence_text: str, rel_tol: float = 1e-4) -> bool:
    """True when the value equals a + b or a - b for two numbers in the evidence.

    Models legitimately declare derived intermediates as operands ("estimated
    total berths after additions" = 503000 + 173000, both in the table) - the
    manual audit treats those as supported (held-out row 1d867b8a7593). The
    tight tolerance keeps random pair-sums from colliding.
    """
    try:
        target = float(value)
    except (TypeError, ValueError):
        return False
    amounts: list[float] = []
    for amount in extract_amounts(evidence_text):
        try:
            amounts.append(float(amount.get("value")))
        except (TypeError, ValueError):
            continue
        if len(amounts) >= 80:
            break
    for i, a in enumerate(amounts):
        for b in amounts[i:]:
            for candidate in (a + b, a - b, b - a):
                if abs(candidate) < 1e-9:
                    continue
                if abs(target - candidate) <= rel_tol * max(abs(target), abs(candidate)):
                    return True
    return False


def _operand_support_tier(operand: dict[str, Any], cited_text: str, pack_text: str) -> str:
    """Tiered operand-support matcher (evaluator v2).

    quote     - the operand's source_quote is a verbatim snippet of the cited
                evidence (after whitespace/comma/$ normalization).
    scan      - the operand value appears numerically in the cited evidence.
    scan_pack - the value appears only in UNcited chunks of the supplied pack:
                provenance exists but the citation is sloppy. Counts as supported
                (the manual audit treats pack-level presence as support) but is
                surfaced as a warning and an audit stratum.
    derived   - the value is an a+b / a-b combination of two evidence numbers
                (a model-declared intermediate). Supported, audit-routed.
    none      - not found anywhere in the supplied evidence.
    """
    quote = _norm_quote(operand.get("source_quote"))
    if quote and quote in _norm_quote(cited_text):
        return "quote"
    value = operand.get("span") or operand.get("value") or operand.get("normalized_value")
    if value is None:
        return "none"
    unit = operand.get("unit") or operand.get("scale")
    if _numeric_value_supported(value, cited_text, unit):
        return "scan"
    if quote and quote in _norm_quote(pack_text):
        return "scan_pack"
    if pack_text != cited_text and _numeric_value_supported(value, pack_text, unit):
        return "scan_pack"
    if _derivable_from_evidence_pair(value, cited_text) or (
        pack_text != cited_text and _derivable_from_evidence_pair(value, pack_text)
    ):
        return "derived"
    return "none"


def _operands_supported(
    answer_obj: dict[str, Any], cited_text: str, pack_text: str
) -> tuple[bool | None, list[str]]:
    operands = answer_obj.get("operands")
    if not operands:
        return None, []
    tiers: list[str] = []
    ok = True
    for operand in operands:
        if not isinstance(operand, dict):
            tiers.append("none")
            ok = False
            continue
        tier = _operand_support_tier(operand, cited_text, pack_text)
        tiers.append(tier)
        if tier == "none":
            ok = False
    return ok, tiers


def _formula_supported(answer_obj: dict[str, Any], question: str) -> bool | None:
    expected = infer_operation_type(question)
    predicted = answer_obj.get("operation_type")
    if predicted is None:
        return None
    return operation_compatible(str(predicted), expected)


def _calculation_consistent(answer_obj: dict[str, Any], question: str) -> dict[str, Any]:
    """Formula-engine consistency check (evaluator v2).

    Returns the full engine result; `calculation_consistent` is False only when a
    tier evaluated and nothing matched (parsed, evaluated, wrong) - parse and
    binding failures are warnings that route the row to audit sampling instead.
    """
    predicted_value = answer_obj.get("normalized_value")
    if predicted_value is None:
        amounts = extract_amounts(answer_obj.get("answer") or "")
        predicted_value = amounts[0]["value"] if amounts else None
    return check_formula(
        answer_obj.get("formula"),
        list(answer_obj.get("operands") or []),
        predicted_value,
        unit=answer_obj.get("unit"),
        scale=answer_obj.get("scale"),
        operation_type=_calculation_operation(answer_obj, question),
        numeric_derivation=answer_obj.get("numeric_derivation"),
    )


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
    answer_obj = dict(answer_obj or {})
    answer_obj["operands"] = coerce_operands(answer_obj.get("operands"))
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

    warnings: list[str] = []
    pack_text = " ".join(evidence_map.values())
    cited_text = " ".join(evidence_map[eid] for eid in ids if eid in evidence_map)
    if not cited_text:
        cited_text = pack_text

    answer_text = str(answer_obj.get("answer") or answer_obj.get("final_answer") or answer_obj.get("revised_answer") or "")
    answer_type = classify_answer_type(question, answer_obj)
    normalized_answer_value = answer_obj.get("normalized_value")
    pred_unit = answer_obj.get("unit") or infer_unit(answer_text)
    final_value_directly_supported = (
        _numeric_value_supported(normalized_answer_value, cited_text, pred_unit)
        if normalized_answer_value is not None
        else _best_value_supported(answer_text, cited_text)
    )
    qualitative_claim_supported = _qualitative_claim_supported(answer_obj, cited_text, question)
    if not final_value_directly_supported and pack_text != cited_text:
        # Provenance exists in the supplied pack but the citation missed it -
        # supported (matches manual-audit truth) with an audit-routing warning.
        in_pack = (
            _numeric_value_supported(normalized_answer_value, pack_text, pred_unit)
            if normalized_answer_value is not None
            else _best_value_supported(answer_text, pack_text)
        )
        if in_pack:
            final_value_directly_supported = True
            warnings.append("value_supported_outside_citation")

    # Evidence-side unit inference is noisy (free-form table headers, "index
    # points", scale words far from the value); in v2 a mismatch routes to audit
    # instead of vetoing support. Unit-vs-gold correctness is checked separately.
    evidence_unit = infer_unit(cited_text)
    question_unit = infer_unit(question)
    unit_supported = units_compatible(pred_unit, evidence_unit)
    question_unit_supported = units_compatible(pred_unit, question_unit)
    if question_unit_supported is True:
        unit_supported = True
    elif unit_supported is None:
        unit_supported = question_unit_supported
    if unit_supported is False:
        warnings.append("unit_not_supported_by_evidence")

    period_supported = _period_supported(answer_obj, cited_text, question)
    if period_supported is False:
        unsupported.append("period_not_supported")

    entity_supported = _entity_supported(answer_obj, cited_text, question)
    if entity_supported is False:
        unsupported.append("entity_not_supported")
    elif (
        entity_supported is None
        and answer_obj.get("entity")
        and _entity_candidates_from_question(question)
    ):
        # v3: question names the company, answer agrees, but the cited excerpt
        # never repeats the name (typical statement page). Routed to audit as
        # a warning, never an automatic failure.
        warnings.append("entity_not_in_cited_evidence")

    operands_supported, support_tiers = _operands_supported(answer_obj, cited_text, pack_text)
    if operands_supported is False:
        unsupported.append("operand_not_supported")
    if any(tier == "scan_pack" for tier in support_tiers):
        warnings.append("operand_supported_outside_citation")
    if any(tier == "derived" for tier in support_tiers):
        warnings.append("operand_derived_from_evidence_pair")

    # Operation-compatibility is inferred from question phrasing, which is noisy;
    # in v2 a mismatch is a warning routed to audit, not an evidence failure.
    formula_supported = _formula_supported(answer_obj, question)
    if formula_supported is False:
        warnings.append("operation_incompatible_with_question")

    calculation_required = _requires_calculation(answer_obj, question)
    engine = _calculation_consistent(answer_obj, question)
    calculation_consistent = engine.get("calculation_consistent")
    warnings.extend(engine.get("warnings") or [])
    # v3.1: provenance "support" answers whether the operands are GROUNDED in the
    # evidence and the operation matches the question - not whether the model's
    # stated value exactly reproduces its own formula. A right answer the model
    # rounded sloppily (stated -13.2 for a true -13.34, PM/2017 round-3 FN) is
    # still operand-grounded. Arithmetic correctness is the evaluator's
    # value_correct signal (checked against gold); a stated-vs-formula mismatch is
    # routed to audit as a warning, never an automatic support failure.
    if calculation_required and calculation_consistent is False:
        warnings.append("calculation_inconsistent")

    computed_answer_supported = bool(operands_supported is True)
    answer_value_supported = bool(
        final_value_directly_supported
        or computed_answer_supported
        or qualitative_claim_supported is True
    )
    if not answer_value_supported:
        unsupported.append("value_not_supported")

    no_unsupported_claim = not _has_unsupported_claim(answer_obj)
    if not no_unsupported_claim:
        unsupported.append("unsupported_final_claim")

    checks = [
        evidence_ids_valid,
        answer_value_supported,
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
        and period_supported is not False
        and entity_supported is not False
        and (
            answer_value_supported
        )
    )
    support_tier = "none"
    if support_tiers:
        if all(tier == "quote" for tier in support_tiers):
            support_tier = "quote"
        elif all(tier in {"quote", "scan"} for tier in support_tiers):
            support_tier = "scan"
        elif all(tier in {"quote", "scan", "scan_pack"} for tier in support_tiers):
            support_tier = "scan_pack"
        elif all(tier in {"quote", "scan", "scan_pack", "derived"} for tier in support_tiers):
            support_tier = "derived"
    return {
        "evidence_supported": evidence_supported,
        "evidence_ids_valid": evidence_ids_valid,
        "citation_valid": evidence_ids_valid,
        "invalid_evidence_ids": invalid,
        "cited_evidence_count": len([eid for eid in ids if eid in available_ids]),
        "value_supported": answer_value_supported,
        "final_value_directly_supported": final_value_directly_supported,
        "qualitative_claim_supported": qualitative_claim_supported,
        "answer_type": answer_type,
        "unit_supported": unit_supported,
        "period_supported": period_supported,
        "entity_supported": entity_supported,
        "operands_present": bool(answer_obj.get("operands")),
        "operands_supported": operands_supported,
        "operand_support_tiers": support_tiers,
        "support_tier": support_tier,
        "formula_supported": formula_supported,
        "formula_valid": formula_supported,
        "calculation_consistent": calculation_consistent,
        "formula_engine": {
            "engine_tier": engine.get("engine_tier"),
            "computed_value": engine.get("computed_value"),
            "match_form": engine.get("match_form"),
            "operands_bound": engine.get("operands_bound"),
        },
        "computed_answer_supported": computed_answer_supported,
        "no_unsupported_claim": no_unsupported_claim,
        "claim_coverage": claim_coverage,
        "unsupported_reasons": sorted(set(unsupported)),
        "warnings": sorted(set(warnings)),
    }
