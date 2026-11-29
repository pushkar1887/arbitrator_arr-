from __future__ import annotations

import math
import re
from typing import Any


_YEAR_RE = re.compile(r"\b(?:FY|fiscal year|year ended)?\s*(20\d{2}|19\d{2})\b", re.I)
_PERIOD_RE = re.compile(
    r"\b(?:(FY|fiscal year)\s*)?(?P<year>20\d{2}|19\d{2})(?:\s*(?P<q>Q[1-4]|quarter\s+[1-4]))?\b|"
    r"\b(?P<qfirst>Q[1-4]|quarter\s+[1-4])\s*(?:FY)?\s*(?P<year2>20\d{2}|19\d{2})\b",
    re.I,
)
_NUM_RE = re.compile(
    r"(?P<currency>[$]|USD|US\$)?\s*"
    r"(?P<num>[-+]?\d[\d,]*(?:\.\d+)?)\s*"
    r"(?P<unit>%|percent|percentage points|percentage point|pp|bps|basis points|basis point|million|millions|billion|billions|thousand|thousands|m|mm|bn|b)?",
    re.I,
)

UNIT_ALIASES = {
    "%": "percent",
    "percent": "percent",
    "percentage points": "pp",
    "percentage point": "pp",
    "pp": "pp",
    "bps": "bps",
    "basis points": "bps",
    "basis point": "bps",
    "million": "million",
    "millions": "million",
    "m": "million",
    "mm": "million",
    "billion": "billion",
    "billions": "billion",
    "bn": "billion",
    "b": "billion",
    "thousand": "thousand",
    "thousands": "thousand",
}

SCALE = {"thousand": 1e3, "million": 1e6, "billion": 1e9}
CURRENCY_ALIASES = {"$": "USD", "usd": "USD", "us$": "USD"}

FORMULA_TEMPLATES = {
    "lookup": "x",
    "sum_or_lookup": "x or sum(operands)",
    "difference": "a - b",
    "sum": "sum(operands)",
    "average": "sum(operands) / n",
    "margin": "numerator / denominator",
    "ratio": "numerator / denominator",
    "growth_rate": "(current - prior) / abs(prior)",
    "percentage_change": "(current - prior) / abs(prior)",
    "percentage_point_change": "current_percent - prior_percent",
    "bps_change": "(current_percent - prior_percent) * 10000",
    "comparison": "compare(a, b)",
    "return_rate": "return / investment",
}

QUALITATIVE_ANSWER_TYPES = {
    "categorical_lookup",
    "comparison_direction",
    "qualitative_explanation",
    "yes_no_supported",
    "list_extraction",
}


def normalize_text(x: Any) -> str:
    x = "" if x is None else str(x)
    x = x.lower()
    x = re.sub(r"\\boxed\s*\{([^{}]*)\}", r"\1", x)
    x = re.sub(r"\s+", " ", x).strip()
    return x


def qualitative_tokens(text: Any) -> list[str]:
    """Content tokens for qualitative FinanceBench support checks.

    This intentionally stays lexical and deterministic. It is not an entailment
    model; it only prevents numeric-only support rules from rejecting plainly
    grounded category, ranking, yes/no, and driver answers.
    """
    stop = {
        "a", "an", "and", "are", "as", "at", "be", "because", "by", "company",
        "compared", "did", "does", "due", "during", "for", "from", "had", "has",
        "have", "how", "in", "inc", "is", "it", "its", "of", "or", "please",
        "primary", "primarily", "the", "there", "this", "to", "was", "were",
        "what", "which", "who", "why", "with", "year",
    }
    aliases = {
        "airlines": "airline",
        "customers": "customer",
        "governments": "government",
        "resorts": "resort",
        "operations": "operation",
        "assets": "asset",
        "liabilities": "liability",
        "investments": "investment",
        "bonds": "bond",
        "sales": "sale",
        "revenues": "revenue",
        "expenses": "expense",
        "decreased": "decrease",
        "declined": "decrease",
        "increased": "increase",
        "improved": "increase",
        "higher": "high",
        "highest": "high",
        "largest": "large",
        "lower": "low",
        "lowest": "low",
    }
    out: list[str] = []
    for token in re.findall(r"[a-z0-9]+", normalize_text(text)):
        if token in stop or len(token) <= 1 or token.isdigit():
            continue
        token = aliases.get(token, token)
        if len(token) > 4 and token.endswith("s") and not token.endswith("ss"):
            token = token[:-1]
        if token not in stop:
            out.append(token)
    return out


def classify_answer_type(question: Any, answer_obj: Any = None) -> str:
    """Internal evaluator rubric selection; does not change public schemas."""
    q = normalize_text(question)
    obj = answer_obj if isinstance(answer_obj, dict) else {}
    op = normalize_text(obj.get("operation_type") or "").replace(" ", "_")
    if op in {"qualitative", "yes_no"}:
        return "yes_no_supported" if op == "yes_no" else "qualitative_explanation"
    if op in {"sum", "difference", "ratio", "margin", "growth_rate", "percentage_change", "percentage_point_change", "bps_change", "average", "return_rate", "sum_or_lookup"}:
        return "numeric_computation"
    if any(term in q for term in ("highest", "largest", "lowest", "smallest", "more than", "less than", "compare", "compared", "higher", "lower")):
        return "comparison_direction"
    if q.startswith(("who ", "which ", "what type", "what are the", "name ", "identify ")):
        return "categorical_lookup"
    if q.startswith(("does ", "did ", "is ", "was ", "were ", "are ", "has ", "have ")):
        return "yes_no_supported"
    if any(term in q for term in ("what drove", "why", "explain", "describe", "driver", "drivers")):
        return "qualitative_explanation"
    if any(term in q for term in ("list", "reportable segments", "segments")):
        return "list_extraction"
    if op == "lookup" or any(term in q for term in ("what was", "how much", "amount", "rate")):
        return "numeric_lookup"
    return "unknown"


def extract_years(text: Any) -> list[str]:
    return sorted(set(_YEAR_RE.findall(str(text or ""))))


def _quarter(raw: str | None) -> str | None:
    if not raw:
        return None
    match = re.search(r"([1-4])", raw)
    return f"Q{match.group(1)}" if match else None


def extract_fiscal_period(text: Any) -> dict[str, Any]:
    s = str(text or "")
    for match in _PERIOD_RE.finditer(s):
        year = match.group("year") or match.group("year2")
        quarter = _quarter(match.group("q") or match.group("qfirst"))
        if year:
            return {
                "year": year,
                "quarter": quarter,
                "canonical": f"FY{year}{quarter or ''}",
            }
    years = extract_years(s)
    if years:
        return {"year": years[0], "quarter": None, "canonical": f"FY{years[0]}"}
    return {"year": None, "quarter": None, "canonical": None}


def infer_unit(text: Any) -> str | None:
    s = normalize_text(text)
    # "cost/price per share" is a currency quantity, not a share count -
    # classifying the question as dimension "shares" failed correct USD answers
    # (held-out audit row c50fe756cecf).
    if "per share" in s and any(w in s for w in ("$", "usd", "dollar", "cost", "price", "paid", "value")):
        return "usd"
    if "$" in s or "usd" in s or "dollar" in s:
        if "billion" in s or "billions" in s or re.search(r"\bbn\b", s):
            return "usd_billion"
        if "million" in s or "millions" in s or re.search(r"\bm\b", s):
            return "usd_million"
        if "thousand" in s or "thousands" in s:
            return "usd_thousand"
        return "usd"
    if "billion" in s or "billions" in s or re.search(r"\bbn\b", s):
        return "billion"
    if "million" in s or "millions" in s or re.search(r"\bmm\b", s):
        return "million"
    if "thousand" in s or "thousands" in s:
        return "thousand"
    if "basis point" in s or re.search(r"\bbps\b", s):
        return "bps"
    if "percentage point" in s or re.search(r"\bpp\b", s):
        return "pp"
    if "%" in s or "percent" in s:
        return "percent"
    if "share" in s or "shares" in s:
        return "shares"
    if "ratio" in s or "margin" in s or "multiple" in s:
        return "ratio"
    return None


def normalize_amounts(text: Any) -> list[dict[str, Any]]:
    s = str(text or "")
    out: list[dict[str, Any]] = []
    for match in _NUM_RE.finditer(s):
        raw_num = match.group("num")
        if raw_num is None:
            continue
        try:
            value = float(raw_num.replace(",", ""))
        except ValueError:
            continue
        raw_unit = (match.group("unit") or "").lower().strip()
        scale = UNIT_ALIASES.get(raw_unit)
        raw_currency = (match.group("currency") or "").lower().strip()
        currency = CURRENCY_ALIASES.get(raw_currency)
        unit: str | None = scale
        normalized_value = value
        if scale in SCALE:
            normalized_value = value * SCALE[scale]
            if currency:
                unit = f"usd_{scale}"
        elif scale == "percent":
            normalized_value = value / 100.0
            unit = "percent"
        elif scale == "pp":
            normalized_value = value / 100.0
            unit = "pp"
        elif scale == "bps":
            normalized_value = value / 10000.0
            unit = "bps"
        elif currency:
            unit = "usd"
        out.append(
            {
                "value": value,
                "value_raw": value,
                "normalized_value": normalized_value,
                "unit": unit,
                "scale": scale if scale in SCALE else None,
                "currency": currency,
                "span": match.group(0).strip(),
                "display_unit": raw_unit or ("currency" if currency else None),
            }
        )
    return out


def extract_amounts(text: Any) -> list[dict[str, Any]]:
    return normalize_amounts(text)


def best_numeric_match(pred: Any, gold: Any, rel_tol: float = 0.01, abs_tol: float = 1e-6) -> tuple[bool, float | None, float | None]:
    pred_amounts = extract_amounts(pred)
    gold_amounts = extract_amounts(gold)
    if not pred_amounts or not gold_amounts:
        return normalize_text(pred) == normalize_text(gold) and bool(normalize_text(gold)), None, None
    best = (False, None, None, float("inf"))
    for pred_amount in pred_amounts:
        for gold_amount in gold_amounts:
            pred_value = float(pred_amount["normalized_value"])
            gold_value = float(gold_amount["normalized_value"])
            denom = max(abs(gold_value), 1e-12)
            rel = abs(pred_value - gold_value) / denom
            ok = abs(pred_value - gold_value) <= max(abs_tol, rel_tol * denom)
            if rel < best[3]:
                best = (ok, pred_value, gold_value, rel)
    return best[0], best[1], best[2]


def infer_operation_type(question: Any) -> str | None:
    q = normalize_text(question)
    if "total return" in q or "cumulative return" in q or "cumulative total return" in q:
        return "return_rate"
    if any(w in q for w in ["average of high and low", "average high and low"]):
        return "average"
    if any(w in q for w in ["return on assets", "return on equity", "roa", "roe"]):
        return "return_rate"
    if any(w in q for w in ["growth", "grew", "decline", "yoy", "year over year", "year-over-year"]):
        return "growth_rate"
    if any(w in q for w in ["basis point", "bps"]):
        return "bps_change"
    if any(w in q for w in ["percentage point", "pp"]):
        return "percentage_point_change"
    if any(w in q for w in ["margin"]):
        return "margin"
    if any(w in q for w in ["roi", "return on investment"]):
        return "return_rate"
    if any(w in q for w in ["ratio", "percentage of", "as a percent", "as a percentage of", "percent of", "portion of"]):
        return "ratio"
    if any(w in q for w in ["total amount", "total balance", "total expected", "total payments", "total contractual"]):
        return "sum_or_lookup"
    if any(w in q for w in ["difference", "how much more", "how much less"]):
        return "difference"
    if any(w in q for w in ["percent change", "percentage change"]):
        return "percentage_change"
    if any(w in q for w in ["increase from", "decrease from"]):
        return "difference"
    if any(w in q for w in ["sum", "total", "combined"]):
        return "sum"
    if any(w in q for w in ["average", "mean"]):
        return "average"
    if any(w in q for w in ["outperform", "underperform", "higher than", "lower than"]):
        return "comparison"
    if any(w in q for w in ["what was", "which", "when"]):
        return "lookup"
    return None


def infer_operation(question: Any) -> str | None:
    return infer_operation_type(question)


def operation_compatible(pred_operation: str | None, expected_operation: str | None) -> bool | None:
    if expected_operation is None:
        return None
    if pred_operation is None:
        return False
    pred = normalize_text(pred_operation).replace(" ", "_")
    expected = normalize_text(expected_operation).replace(" ", "_")
    if pred == expected:
        return True
    compatible = {
        "sum_or_lookup": {"sum", "lookup", "sum_or_lookup"},
        "percentage_change": {"percentage_change", "growth_rate"},
        "growth_rate": {"growth_rate", "percentage_change"},
        "margin": {"margin", "ratio"},
        "ratio": {"ratio", "margin", "return_rate"},
        "return_rate": {"return_rate", "ratio", "percentage_change", "growth_rate"},
    }
    return pred in compatible.get(expected, set())


def expected_formula(operation_type: str | None) -> str | None:
    if not operation_type:
        return None
    return FORMULA_TEMPLATES.get(operation_type)


def _operand_values(operands: list[dict[str, Any]]) -> list[float]:
    values: list[float] = []
    for operand in operands:
        if not isinstance(operand, dict):
            continue
        value = operand.get("normalized_value", operand.get("value"))
        try:
            values.append(float(value))
        except (TypeError, ValueError):
            continue
    return values


def validate_derivation(
    operation_type: str | None,
    operands: list[dict[str, Any]] | None,
    predicted_value: Any,
    rel_tol: float = 0.01,
) -> dict[str, Any]:
    op = operation_type or "lookup"
    values = _operand_values(list(operands or []))
    try:
        pred = float(predicted_value)
    except (TypeError, ValueError):
        return {"operation_type": op, "formula": expected_formula(op), "consistent": None, "computed_value": None}
    computed: float | None = None
    if op == "difference" and len(values) >= 2:
        computed = values[0] - values[1]
    elif op in {"sum", "sum_or_lookup"} and values:
        computed = sum(values)
    elif op == "average" and values:
        computed = sum(values) / len(values)
    elif op in {"margin", "ratio"} and len(values) >= 2 and values[1] != 0:
        computed = values[0] / values[1]
    elif op in {"growth_rate", "percentage_change"} and len(values) >= 2 and values[1] != 0:
        computed = (values[0] - values[1]) / abs(values[1])
    elif op == "percentage_point_change" and len(values) >= 2:
        computed = values[0] - values[1]
    elif op == "bps_change" and len(values) >= 2:
        computed = (values[0] - values[1]) * 10000.0
    elif op == "lookup" and values:
        computed = values[0]
    consistent = None if computed is None else approx_equal(computed, pred, rel_tol=rel_tol)
    return {
        "operation_type": op,
        "formula": expected_formula(op),
        "consistent": consistent,
        "computed_value": computed,
    }


def polarity(text: Any) -> str | None:
    s = normalize_text(text)
    if re.match(r"^(no|not|false)\b", s):
        return "negative"
    if re.match(r"^(yes|true)\b", s):
        return "positive"
    if any(w in s for w in ["increase", "higher", "grew", "gain", "positive"]):
        return "positive"
    if any(w in s for w in ["decrease", "lower", "declined", "loss", "negative"]):
        return "negative"
    return None


def units_compatible(pred_unit: str | None, gold_unit: str | None) -> bool | None:
    if gold_unit is None:
        return None
    if pred_unit is None:
        return False
    if pred_unit == gold_unit:
        return True
    pred_scale = pred_unit.replace("usd_", "") if pred_unit else None
    gold_scale = gold_unit.replace("usd_", "") if gold_unit else None
    if pred_scale == gold_scale and pred_scale in {"thousand", "million", "billion"}:
        return True
    if pred_unit.startswith("usd") and gold_unit.startswith("usd"):
        return True
    if {pred_unit, gold_unit} <= {"percent", "pp", "bps", "ratio"}:
        return True
    return False


def unit_correct(pred: Any, gold: Any, question: Any = "") -> bool | None:
    pred_unit = infer_unit(pred)
    gold_unit = infer_unit(gold) or infer_unit(question)
    return units_compatible(pred_unit, gold_unit)


def years_compatible(pred_text: Any, gold_text: Any, question: Any) -> bool | None:
    gold_years = set(extract_years(gold_text)) | set(extract_years(question))
    pred_years = set(extract_years(pred_text))
    if not gold_years:
        return None
    if not pred_years:
        return True
    return bool(pred_years & gold_years)


def approx_equal(a: float, b: float, rel_tol: float = 0.01) -> bool:
    return math.isclose(a, b, rel_tol=rel_tol, abs_tol=1e-9)


def periods_compatible(pred_period: str | None, target_text: Any, question: Any) -> bool | None:
    target = extract_fiscal_period(f"{target_text} {question}").get("canonical")
    if not target:
        return None
    if not pred_period:
        return False
    return str(pred_period).upper().replace(" ", "") == str(target).upper().replace(" ", "")


# --- evaluator v2 canonical layer (plan E1) -------------------------------------
# unit carries dimension only, scale carries magnitude only; periods are year SETS
# with two-period awareness for change/growth operations; value equality follows
# v6 section 4.3 (base-unit canonicalization, percent<->ratio coercion, gold-precision
# rounding, absolute floor near zero).

SCALE_MULTIPLIER = {
    "ones": 1.0,
    "thousand": 1e3,
    "million": 1e6,
    "billion": 1e9,
}

_SCALE_TOKEN_ALIASES = {
    "ones": "ones",
    "thousand": "thousand",
    "thousands": "thousand",
    "k": "thousand",
    "million": "million",
    "millions": "million",
    "m": "million",
    "mm": "million",
    "billion": "billion",
    "billions": "billion",
    "b": "billion",
    "bn": "billion",
}

_DIMENSION_TOKENS = (
    ("bps", ("bps", "basis point", "basis points")),
    ("pp", ("pp", "percentage point", "percentage points")),
    ("percent", ("%", "percent", "percentage", "pct")),
    ("usd", ("usd", "$", "us$", "dollar", "dollars")),
    ("eur", ("eur", "€", "euro", "euros")),
    ("shares", ("share", "shares")),
    ("ratio", ("ratio", "multiple", "x", "index point", "index points", "index value", "times")),
    ("count", ("count", "units",)),
)

# Operations whose answer spans two periods by construction; a model reporting the
# later year (or the range) is correct, and single-period equality checks are wrong.
TWO_PERIOD_OPERATIONS = {
    "difference",
    "growth_rate",
    "percentage_change",
    "percentage_point_change",
    "bps_change",
    "comparison",
}

_YEAR_RANGE_RE = re.compile(
    r"\b(?P<y1>(?:19|20)\d{2})\s*(?:-|–|—|to|through|and|vs\.?|versus)\s*(?P<y2>(?:19|20)\d{2})\b",
    re.I,
)


def canon_scale(scale: Any) -> str | None:
    """Map a raw scale token ('millions', 'M', 'mm') to the canonical enum, else None."""
    token = normalize_text(scale).replace(".", "")
    return _SCALE_TOKEN_ALIASES.get(token)


def scale_multiplier(scale: Any) -> float:
    canonical = canon_scale(scale)
    return SCALE_MULTIPLIER.get(canonical or "ones", 1.0)


def canon_unit_scale(unit_raw: Any, scale_raw: Any = None) -> tuple[str | None, str | None]:
    """Split any legacy/free-form unit+scale pair into (dimension, magnitude).

    Handles the observed zoo: 'usd_million', 'million USD', 'millions', '%',
    scale='percentage', scale='M'. Compound tokens are deprecated upstream but
    must keep re-scoring old rows correctly.
    """
    unit_text = normalize_text(unit_raw)
    dimension: str | None = None
    for canonical, aliases in _DIMENSION_TOKENS:
        if any(alias in unit_text for alias in aliases if len(alias) > 1) or unit_text in {
            alias for alias in aliases if len(alias) == 1
        }:
            dimension = canonical
            break
    scale: str | None = None
    for word in re.findall(r"[a-z]+", unit_text):
        if word in _SCALE_TOKEN_ALIASES and word not in {"m", "b", "k"}:
            scale = _SCALE_TOKEN_ALIASES[word]
            break
    if scale is None and unit_text in _SCALE_TOKEN_ALIASES:
        scale = _SCALE_TOKEN_ALIASES[unit_text]
    if scale is None:
        scale = canon_scale(scale_raw)
    if dimension is None:
        scale_text = normalize_text(scale_raw)
        if scale_text in {"percent", "percentage"}:
            dimension = "percent"
    return dimension, scale


def units_compatible_v2(pred_unit: Any, gold_unit: Any, *, pred_scale: Any = None, gold_scale: Any = None) -> bool | None:
    """Dimension-only comparison; magnitude is absorbed into value_base by value_match.

    A unit the model STATED but we cannot canonicalize ("per year", "thousand
    barrels per day") is unknown, not wrong - a dimension conflict cannot be
    claimed against an unparsed token, so it routes to audit as None. Only an
    entirely missing unit fails against a gold dimension.
    """
    pred_dim, _ = canon_unit_scale(pred_unit, pred_scale)
    gold_dim, _ = canon_unit_scale(gold_unit, gold_scale)
    if gold_dim is None:
        return None
    if pred_dim is None:
        has_stated_unit = bool(normalize_text(pred_unit)) or bool(normalize_text(pred_scale))
        return None if has_stated_unit else False
    if pred_dim == gold_dim:
        return True
    if {pred_dim, gold_dim} <= {"percent", "pp", "bps", "ratio"}:
        return True
    return False


def canon_period(text: Any) -> dict[str, Any]:
    """Canonicalize a period expression into year/quarter sets.

    'FY2019' == 'fiscal 2019' == 'year ended December 31, 2019' == '2019';
    '2018-2019' and 'from 2018 to 2019' yield both endpoint years.
    """
    s = str(text or "")
    years: set[str] = set()
    for match in _YEAR_RANGE_RE.finditer(s):
        years.add(match.group("y1"))
        years.add(match.group("y2"))
    years.update(_YEAR_RE.findall(s))
    quarters: set[str] = set()
    for match in re.finditer(r"\b(?:Q([1-4])|quarter\s+([1-4]))\b", s, re.I):
        quarters.add(f"Q{match.group(1) or match.group(2)}")
    return {"years": frozenset(years), "quarters": frozenset(quarters)}


def period_assertion_ok(
    pred_period: Any,
    question: Any,
    *,
    operation_type: Any = None,
    operand_periods: list[Any] | None = None,
    extra_pred_text: Any = "",
) -> bool | None:
    """Conditional period check with two-period awareness.

    None when the question names no period (not enforced); True when the answer
    asserts no period (missing is not wrong, Phase-A rule); for change/growth
    operations any subset of the question's years is acceptable - the later year
    alone, the range, or endpoint coverage via operand period fields.
    """
    question_years = canon_period(question)["years"]
    if not question_years:
        return None
    q_norm = normalize_text(question)
    operand_norms = [normalize_text(period) for period in (operand_periods or [])]
    # Maturity/aging buckets such as "due after 2011" are not the fiscal period
    # of the answer. If an operand explicitly carries the same bucket, a separate
    # fiscal-period assertion like "2006" should not veto support.
    for year in question_years:
        bucket_patterns = (
            f"after {year}",
            f"after-{year}",
            f"thereafter",
            f"following years",
            f"beyond {year}",
        )
        if any(pattern in q_norm for pattern in bucket_patterns):
            if any(
                any(pattern in operand for pattern in bucket_patterns)
                for operand in operand_norms
            ):
                return True
    pred_years = set(canon_period(pred_period)["years"]) | set(
        canon_period(extra_pred_text)["years"]
    )
    if not pred_years:
        return True
    op = normalize_text(operation_type).replace(" ", "_")
    two_period = op in TWO_PERIOD_OPERATIONS or len(question_years) >= 2
    if two_period:
        if pred_years <= set(question_years):
            return True
        operand_years: set[str] = set()
        for period in operand_periods or []:
            operand_years |= set(canon_period(period)["years"])
        return bool((pred_years | operand_years) & set(question_years)) and pred_years <= (
            set(question_years) | operand_years
        )
    return bool(pred_years & set(question_years))


# --- FinQA gold-program DSL (plan E0) -------------------------------------------
# Offline use only: gold programs never enter a prompt or a retrieval index.

FINQA_PROGRAM_OPS = {
    "add",
    "subtract",
    "multiply",
    "divide",
    "exp",
    "greater",
    "table_sum",
    "table_average",
    "table_max",
    "table_min",
}

_PROGRAM_STEP_RE = re.compile(r"([a-z_]+)\(([^()]*)\)")


def parse_gold_program(program: Any) -> list[dict[str, Any]]:
    """Parse a FinQA DSL program string into [{op, args}] steps.

    Args are kept verbatim; classification happens in extract_gold_operands.
    Unknown op names are preserved (and surfaced) rather than dropped.
    """
    steps: list[dict[str, Any]] = []
    for match in _PROGRAM_STEP_RE.finditer(str(program or "")):
        op = match.group(1)
        args = [arg.strip() for arg in match.group(2).split(",") if arg.strip()]
        steps.append({"op": op, "args": args, "known_op": op in FINQA_PROGRAM_OPS})
    return steps


def extract_gold_operands(program: Any) -> dict[str, Any]:
    """Operand set for retrieval recall: numeric literals only.

    Excluded by design (v7 E0): const_* (not present in the document) and #k
    step references (intermediate values). Table-op row labels are strings and
    are likewise not retrieval operands. Percent suffixes are stripped; the
    numeral is what appears in the document.
    """
    operands: list[float] = []
    consts: list[str] = []
    step_refs: list[str] = []
    row_labels: list[str] = []
    steps = parse_gold_program(program)
    for step in steps:
        for arg in step["args"]:
            if arg.startswith("#"):
                step_refs.append(arg)
                continue
            if arg.startswith("const_"):
                consts.append(arg)
                continue
            cleaned = arg.replace(",", "").rstrip("%")
            try:
                value = float(cleaned)
            except ValueError:
                row_labels.append(arg)
                continue
            if all(abs(value - seen) > 1e-12 for seen in operands):
                operands.append(value)
    return {
        "operands": operands,
        "steps": steps,
        "ops": [step["op"] for step in steps],
        "const_args": consts,
        "step_refs": step_refs,
        "row_labels": row_labels,
        "has_table_op": any(step["op"].startswith("table_") for step in steps),
        "all_ops_known": all(step["known_op"] for step in steps),
    }


def gold_precision(gold_text: Any) -> int | None:
    """Decimal places of the gold display string; defines rounding acceptance."""
    match = re.search(r"\d+\.(\d+)", str(gold_text or ""))
    if match:
        return len(match.group(1))
    if re.search(r"\d", str(gold_text or "")):
        return 0
    return None


def _abs_floor(gold_value: float) -> float:
    return 0.005 if abs(gold_value) < 1 else 0.0


def gold_is_ratio_like(gold_value: float) -> bool:
    return 0.0 < abs(gold_value) < 1.0


def value_match(
    pred_value: Any,
    gold_value: Any,
    *,
    pred_unit: Any = None,
    pred_scale: Any = None,
    gold_text: Any = None,
    rel_tol: float = 0.01,
) -> bool:
    """v6 section 4.3 equality predicate, the evaluator's single source of truth."""
    try:
        pred = float(pred_value)
        gold = float(gold_value)
    except (TypeError, ValueError):
        return False
    pred_dim, pred_mag = canon_unit_scale(pred_unit, pred_scale)
    candidates = {pred, pred * SCALE_MULTIPLIER.get(pred_mag or "ones", 1.0)}
    percent_like = pred_dim in {"percent", "ratio", "pp", "bps"} or gold_is_ratio_like(gold) or (
        "%" in str(gold_text or "")
    )
    if percent_like:
        candidates |= {c / 100.0 for c in list(candidates)} | {c * 100.0 for c in list(candidates)}
    precision = gold_precision(gold_text if gold_text is not None else gold_value)
    # Rounding acceptance is only meaningful when the rounding bucket is fine
    # relative to the gold value: round(0.73, 0) == round(0.78, 0) == 1 must NOT
    # count as a match (held-out audit false positive e1214a82eef6). The bucket
    # half-width 0.5*10^-p has to stay within 5% of |gold|.
    rounding_ok = (
        precision is not None
        and 0.5 * (10.0 ** -precision) <= 0.05 * max(abs(gold), 1e-9)
    )
    for candidate in candidates:
        if abs(candidate - gold) <= max(rel_tol * abs(gold), _abs_floor(gold)):
            return True
        if rounding_ok and round(candidate, precision) == round(gold, precision):
            return True
    return False
