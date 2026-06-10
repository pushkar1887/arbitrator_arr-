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


def normalize_text(x: Any) -> str:
    x = "" if x is None else str(x)
    x = x.lower()
    x = re.sub(r"\\boxed\s*\{([^{}]*)\}", r"\1", x)
    x = re.sub(r"\s+", " ", x).strip()
    return x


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
    if any(w in q for w in ["average of high and low", "average high and low"]):
        return "average"
    if any(w in q for w in ["total amount", "total balance", "total expected", "total payments", "total contractual"]):
        return "sum_or_lookup"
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
    if any(w in q for w in ["ratio", "percentage of", "as a percent", "as a percentage of"]):
        return "ratio"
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
        "return_rate": {"return_rate", "ratio"},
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
