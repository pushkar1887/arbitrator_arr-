"""Formula engine for evaluator v2 (plan E1, attacks the FORMULA_OR_OPERAND_PARSE_BUG class).

Three tiers, tried in order, all tolerance-checked against the answer's stated value:

  arithmetic  - the formula string is sanitized and parsed with ast over a whitelist
                ("(534648 - 419651) / 419651", "($587 million / $2859 million) * 100").
  symbolic    - the formula names variables ("(2011 net sales - 2010 net sales) / 2010
                net sales"); variables are bound to declared operands by year/token
                similarity, then by permutation when few enough.
  template    - no parsable formula ("sum of pension and retiree payments", None);
                the value is re-derived from operation_type over the operand values,
                permutation-tolerant for order-sensitive operations.

Scoring split (the load-bearing rule): a parse/bind failure is a *warning* that routes
the row to audit sampling. `calculation_consistent` is False only when at least one
tier produced a number and no tier matched - parsed, evaluated, wrong.
"""

from __future__ import annotations

import ast
import itertools
import re
from typing import Any

ALLOWED_AST_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Constant,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.USub,
    ast.UAdd,
)

SCALE_MULTIPLIERS = {
    "ones": 1.0,
    "thousand": 1e3,
    "thousands": 1e3,
    "k": 1e3,
    "million": 1e6,
    "millions": 1e6,
    "m": 1e6,
    "mm": 1e6,
    "billion": 1e9,
    "billions": 1e9,
    "b": 1e9,
    "bn": 1e9,
}

# Literals that act as formula constants (percent conversion, averaging, off-by-one in
# growth formulas), never as document operands. Mirrors excluding const_* in the FinQA DSL.
FORMULA_CONSTANT_LITERALS = {1.0, 2.0, 100.0, 1000.0, 10000.0}

PERCENT_UNIT_TOKENS = {"percent", "percentage", "%", "pct", "ratio", "pp", "bps"}

_NUMERIC_SEGMENT_RE = re.compile(r"^[-+]?\d+(?:\.\d+)?$")
_WORD_SCALE_RE = re.compile(
    r"(?P<num>\d+(?:\.\d+)?)\s*(?P<scale>millions?|billions?|thousands?|bn|mm)\b", re.I
)
_PERCENT_LITERAL_RE = re.compile(r"(?P<num>\d+(?:\.\d+)?)\s*%")
_ACCOUNTING_NEG_RE = re.compile(r"\(\s*(\d[\d.]*)\s*\)")
_COMMA_IN_NUMBER_RE = re.compile(r"(?<=\d),(?=\d)")
_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")

COMPARISON_OPERATORS = (">", "<", ">=", "<=", "==")

TWO_OPERAND_TEMPLATES = {
    "difference",
    "growth_rate",
    "percentage_change",
    "percentage_point_change",
    "bps_change",
    "ratio",
    "margin",
    "return_rate",
}


def _safe_eval(expr: str) -> float | None:
    """Parse and evaluate a pure-arithmetic expression over the AST whitelist."""
    try:
        tree = ast.parse(expr, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return None
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_AST_NODES):
            return None
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float)):
            return None
    try:
        value = eval(compile(tree, "<formula>", "eval"), {"__builtins__": {}}, {})  # noqa: S307 - AST whitelisted above
    except (ZeroDivisionError, OverflowError, ValueError, TypeError):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        result = float(value)
        return result if result == result and abs(result) != float("inf") else None
    return None


def split_formula_clauses(formula: Any) -> list[str]:
    """Split a multi-clause model formula into independent expressions.

    Models often pack several calculations into one formula string
    ("(6021 - 6948) / 6948 and (6948 - 6849) / 6849", evaluator v3.1 PM/2017
    round-3 false negative). Each clause is checked independently and the answer
    is consistent if ANY clause reproduces the stated value - the model put the
    requested calculation alongside a supporting one. Single-clause formulas pass
    through unchanged. The right-hand side of "expr = value" is preserved per
    clause by sanitize_formula downstream.
    """
    text = str(formula or "").strip()
    if not text:
        return []
    # Only split on separators when they join arithmetic clauses, not inside one
    # expression. Comparison formulas (a > b) are left intact for the comparison
    # short-circuit. Split on " and ", ";", and a comma that sits between two
    # operator-bearing chunks.
    if any(op in text for op in COMPARISON_OPERATORS):
        return [text]
    parts = re.split(r"\s+and\s+|;", text)
    if len(parts) == 1:
        # A bare comma only separates clauses when both sides carry arithmetic.
        comma_parts = [p.strip() for p in text.split(",") if p.strip()]
        if len(comma_parts) > 1 and all(re.search(r"[-+*/]", p) for p in comma_parts):
            parts = comma_parts
    clauses = [p.strip() for p in parts if p.strip() and re.search(r"[-+*/]", p)]
    return clauses or [text]


def sanitize_formula(formula: Any) -> list[str]:
    """Produce candidate arithmetic strings from a raw model formula.

    Returns multiple candidates because some rewrites are ambiguous - accounting
    negatives "(606)" may denote -606 or a plain parenthesized 606 - and the
    consistency check accepts a match under any candidate.
    """
    text = str(formula or "").strip()
    if not text:
        return []
    text = (
        text.replace("−", "-")
        .replace("–", "-")
        .replace("—", "-")
        .replace("×", "*")
        .replace("÷", "/")
    )
    # "729 + 170 = 899" -> keep the side that carries the arithmetic.
    if "=" in text and not any(op in text for op in COMPARISON_OPERATORS):
        left, _, right = text.partition("=")
        text = left if re.search(r"[-+*/]", left) else right
    text = re.sub(r"\bUS\$|\bUSD\b|\$", "", text, flags=re.I)
    text = _COMMA_IN_NUMBER_RE.sub("", text)
    text = _WORD_SCALE_RE.sub(
        lambda m: repr(float(m.group("num")) * SCALE_MULTIPLIERS[m.group("scale").lower()]),
        text,
    )
    text = _PERCENT_LITERAL_RE.sub(lambda m: f"({m.group('num')}/100)", text)
    text = text.strip()
    if not text:
        return []
    candidates = [text]
    negatived = _ACCOUNTING_NEG_RE.sub(lambda m: f"-{m.group(1)}", text)
    if negatived != text:
        candidates.append(negatived)
    return candidates


def formula_numeric_literals(formula: Any) -> list[float]:
    """Numeric literals appearing in the sanitized formula (first candidate)."""
    candidates = sanitize_formula(formula)
    if not candidates:
        return []
    out: list[float] = []
    for match in re.finditer(r"\d+(?:\.\d+)?", candidates[0]):
        try:
            out.append(float(match.group(0)))
        except ValueError:
            continue
    return out


def _segments(text: str) -> list[str]:
    """Split a formula on arithmetic operators/parens, keeping segment text."""
    return [seg.strip() for seg in re.split(r"[()+\-*/]", text) if seg.strip()]


def _variable_segments(text: str) -> list[str]:
    """Unique non-numeric segments (symbolic variables), in first-seen order."""
    seen: list[str] = []
    for seg in _segments(text):
        if _NUMERIC_SEGMENT_RE.fullmatch(seg):
            continue
        if not re.search(r"[A-Za-z]", seg):
            continue
        if seg not in seen:
            seen.append(seg)
    return seen


def coerce_operands(value: Any) -> list[dict[str, Any]]:
    """Normalize the operand field's observed shapes to a list of dicts.

    Models emit operands as a list of dicts, a name->value mapping
    ({"liability_2006": 7327}), a name->dict mapping, or a bare value list.
    """
    if isinstance(value, dict):
        out: list[dict[str, Any]] = []
        for name, item in value.items():
            if isinstance(item, dict):
                out.append({"name": str(name), **item})
            else:
                out.append({"name": str(name), "value": item})
        return out
    if isinstance(value, list):
        return [item if isinstance(item, dict) else {"value": item} for item in value]
    return []


def _operand_values(operands: list[dict[str, Any]] | None) -> list[float]:
    values: list[float] = []
    for operand in coerce_operands(operands):
        raw = operand.get("value", operand.get("normalized_value"))
        try:
            values.append(float(raw))
        except (TypeError, ValueError):
            continue
    return values


def _operand_label(operand: dict[str, Any]) -> str:
    parts = [
        str(operand.get("name") or ""),
        str(operand.get("label") or ""),
        str(operand.get("description") or ""),
        str(operand.get("period") or ""),
        str(operand.get("source_quote") or ""),
    ]
    return " ".join(part for part in parts if part).lower()


def _tokens(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[a-z0-9]+", text.lower()) if len(tok) > 1}


def _bind_by_similarity(variables: list[str], operands: list[dict[str, Any]]) -> dict[str, float] | None:
    """Bind each variable to the operand sharing a year or the most tokens."""
    binding: dict[str, float] = {}
    for variable in variables:
        var_years = set(_YEAR_RE.findall(variable))
        var_tokens = _tokens(variable)
        best_score, best_value = 0.0, None
        for operand in operands:
            if not isinstance(operand, dict):
                continue
            try:
                value = float(operand.get("value", operand.get("normalized_value")))
            except (TypeError, ValueError):
                continue
            label = _operand_label(operand)
            label_years = set(_YEAR_RE.findall(label))
            score = 0.0
            if var_years and var_years & label_years:
                score += 10.0
            overlap = var_tokens & _tokens(label)
            score += len(overlap)
            if score > best_score:
                best_score, best_value = score, value
        if best_value is None or best_score <= 0.0:
            return None
        binding[variable] = best_value
    return binding


def _evaluate_with_binding(text: str, variables: list[str], binding: dict[str, float]) -> float | None:
    expr = text
    # Longest variables first so "2011 net sales" is replaced before "net sales".
    for variable in sorted(variables, key=len, reverse=True):
        if variable not in binding:
            return None
        expr = expr.replace(variable, repr(binding[variable]))
    if re.search(r"[A-Za-z]", expr):
        return None
    return _safe_eval(expr)


def _close(a: float, b: float, rel_tol: float = 0.01, abs_tol: float = 1e-6) -> bool:
    return abs(a - b) <= max(abs_tol, rel_tol * abs(b))


def candidate_targets(
    normalized_value: Any,
    scale: Any = None,
    unit: Any = None,
) -> list[tuple[float, str]]:
    """Value forms the computed result is allowed to match.

    as_stated      - the value at its stated unit x scale (what the model wrote).
    base           - value x scale multiplier (models often compute in base units).
    percent_x100 / percent_div100 - percent<->ratio presentation of the same number,
    admitted when the unit is percent/ratio-like (a model legitimately emits
    "(a-b)/b" for an answer it reports as a percentage).
    """
    try:
        value = float(normalized_value)
    except (TypeError, ValueError):
        return []
    targets: list[tuple[float, str]] = [(value, "as_stated")]
    scale_token = str(scale or "").strip().lower()
    multiplier = SCALE_MULTIPLIERS.get(scale_token)
    if multiplier and multiplier != 1.0:
        targets.append((value * multiplier, "base"))
    unit_token = str(unit or "").strip().lower()
    percent_like = (
        any(token in unit_token for token in PERCENT_UNIT_TOKENS)
        or scale_token in {"percent", "percentage"}
    )
    if percent_like:
        targets.append((value / 100.0, "percent_div100"))
        targets.append((value * 100.0, "percent_x100"))
    return targets


def _match_targets(computed: float, targets: list[tuple[float, str]]) -> str | None:
    for target, label in targets:
        if _close(computed, target):
            return label
    return None


def _template_candidates(operation_type: Any, values: list[float]) -> list[float]:
    """Re-derive candidate results from operation_type over operand values.

    Order-sensitive operations are evaluated under both operand orders: the audit
    showed operand-order flips punishing correct answers when the template assumed
    a fixed order. Free-form operation tokens ("decrease", "percentage increase")
    are aliased onto the change/growth templates.
    """
    op = str(operation_type or "").strip().lower().replace(" ", "_")
    known = {
        "sum", "sum_or_lookup", "average", "lookup", "difference",
        "percentage_point_change", "growth_rate", "percentage_change",
        "ratio", "margin", "return_rate", "bps_change",
    }
    if op and op not in known:
        if any(word in op for word in ("growth", "increase", "decrease", "decline", "change")):
            # Try both the relative-change and absolute-difference readings.
            return _template_candidates("growth_rate", values) + _template_candidates(
                "difference", values
            )
        if any(word in op for word in ("percent", "percentage", "portion", "proportion", "ratio")):
            return _template_candidates("ratio", values)
    out: list[float] = []
    if not values:
        return out
    if op in {"sum", "sum_or_lookup"}:
        out.append(sum(values))
    if op == "average":
        out.append(sum(values) / len(values))
    if op in {"lookup", "sum_or_lookup"}:
        out.extend(values)
    if len(values) >= 2:
        pairs = list(itertools.permutations(values, 2)) if len(values) <= 4 else [
            (values[0], values[1]),
            (values[1], values[0]),
        ]
        for a, b in pairs:
            if op in {"difference", "percentage_point_change"}:
                out.append(a - b)
            elif op in {"growth_rate", "percentage_change"} and b != 0:
                out.append((a - b) / abs(b))
            elif op in {"ratio", "margin", "return_rate"} and b != 0:
                out.append(a / b)
            elif op == "bps_change":
                out.append((a - b) * 10000.0)
    return out


def check_formula(
    formula: Any,
    operands: list[dict[str, Any]] | None,
    normalized_value: Any,
    *,
    unit: Any = None,
    scale: Any = None,
    operation_type: Any = None,
    numeric_derivation: Any = None,
) -> dict[str, Any]:
    """Tiered formula/derivation consistency check. See module docstring."""
    warnings: list[str] = []
    targets = candidate_targets(normalized_value, scale=scale, unit=unit)
    operand_scales = {
        str(operand.get("scale") or "").strip().lower()
        for operand in coerce_operands(operands)
        if isinstance(operand, dict) and operand.get("scale")
    }
    answer_scale = str(scale or "").strip().lower()
    if len(operand_scales) == 1 and answer_scale:
        operand_scale = next(iter(operand_scales))
        operand_multiplier = SCALE_MULTIPLIERS.get(operand_scale)
        answer_multiplier = SCALE_MULTIPLIERS.get(answer_scale)
        if operand_multiplier and answer_multiplier and operand_multiplier != answer_multiplier:
            try:
                targets.append(
                    (
                        float(normalized_value) * answer_multiplier / operand_multiplier,
                        "answer_in_operand_scale",
                    )
                )
            except (TypeError, ValueError):
                pass
    result: dict[str, Any] = {
        "engine_tier": None,
        "parsed": False,
        "computed_value": None,
        "calculation_consistent": None,
        "match_form": None,
        "warnings": warnings,
        "operands_bound": None,
    }
    if not targets:
        warnings.append("no_stated_value")
        return result

    formula_text = str(formula or "").strip()
    op_token = str(operation_type or "").lower()
    if (
        (formula_text and any(op in formula_text for op in COMPARISON_OPERATORS))
        or "comparison" in op_token
        or "greater" in op_token
        or "less" in op_token
    ):
        # Yes/no comparisons have no meaningful normalized_value to reconcile;
        # numeric consistency is undefined, not failed.
        result["engine_tier"] = "comparison"
        warnings.append("comparison_not_numerically_checked")
        return result

    evaluated: list[tuple[float, str]] = []

    # Tier 1 - arithmetic: the formula (or the numeric_derivation fallback) is numbers.
    # Guard: "(2016 - 2017) / 2016" uses YEARS as variable labels, not numbers -
    # evaluating it literally produces a confident wrong verdict. When the
    # non-constant literals are all year-like and none binds to an operand value,
    # the formula is symbolic in disguise; skip the arithmetic tier.
    operand_values_for_guard = _operand_values(operands)
    formula_clauses = split_formula_clauses(formula)
    arithmetic_sources = [*formula_clauses, numeric_derivation] if formula_clauses else [formula, numeric_derivation]
    for source in arithmetic_sources:
        for candidate in sanitize_formula(source):
            literals = [
                lit
                for lit in (
                    float(m.group(0)) for m in re.finditer(r"\d+(?:\.\d+)?", candidate)
                )
                if lit not in FORMULA_CONSTANT_LITERALS
            ]
            years_as_labels = bool(literals) and all(
                1900 <= lit <= 2099 and float(lit).is_integer() for lit in literals
            ) and not any(
                any(_close(lit, value) for value in operand_values_for_guard)
                for lit in literals
            )
            if years_as_labels:
                warnings.append("formula_year_labels")
                continue
            computed = _safe_eval(candidate)
            if computed is not None:
                evaluated.append((computed, "arithmetic"))
        if evaluated:
            break
    if formula_text and not evaluated:
        # Tier 2 - symbolic: bind named variables to operands.
        candidates = sanitize_formula(formula)
        base = candidates[0] if candidates else formula_text
        variables = _variable_segments(base)
        values = _operand_values(operands)
        if variables and values:
            binding = _bind_by_similarity(variables, coerce_operands(operands))
            if binding is not None:
                computed = _evaluate_with_binding(base, variables, binding)
                if computed is not None:
                    evaluated.append((computed, "symbolic"))
            if not evaluated and len(variables) <= 3 and len(values) >= len(variables):
                for perm in itertools.permutations(values, len(variables)):
                    computed = _evaluate_with_binding(
                        base, variables, dict(zip(variables, perm))
                    )
                    if computed is not None:
                        evaluated.append((computed, "symbolic"))
        if formula_text and not evaluated:
            warnings.append("formula_parse_error")
    elif not formula_text:
        warnings.append("formula_missing")

    # Tier 3 - template: re-derive from operation_type over operand values.
    if not any(_match_targets(value, targets) for value, _ in evaluated):
        for computed in _template_candidates(operation_type, _operand_values(operands)):
            evaluated.append((computed, "template"))

    matched_tier: str | None = None
    for computed, tier in evaluated:
        form = _match_targets(computed, targets)
        sign_flipped = False
        if form is None:
            # Change quantities often differ from the stated value only in sign
            # ("decreased by 8.35%" vs computed -0.0835): magnitude agreement
            # counts, with an audit-routing warning.
            form = _match_targets(-computed, targets)
            sign_flipped = form is not None
        if form is not None:
            result.update(
                {
                    "engine_tier": tier,
                    "parsed": True,
                    "computed_value": computed,
                    "calculation_consistent": True,
                    "match_form": form,
                }
            )
            if sign_flipped:
                warnings.append("calculation_sign_flip")
            matched_tier = tier
            break

    if matched_tier is None:
        if evaluated:
            computed, tier = evaluated[0]
            result.update(
                {
                    "engine_tier": tier,
                    "parsed": True,
                    "computed_value": computed,
                    "calculation_consistent": False,
                }
            )
        else:
            warnings.append("calculation_unverifiable")
    elif matched_tier == "template" and formula_text and any(
        tier == "arithmetic" for _, tier in evaluated
    ):
        # The literal formula evaluated to something else but the declared operands
        # under the declared operation do produce the value - transcription slip,
        # not a provenance failure. Route to audit, do not fail.
        warnings.append("formula_inconsistent_template_consistent")

    # Operand binding: every non-constant literal in an arithmetic formula should
    # correspond to a declared operand value (after scale normalization).
    literals = [
        lit
        for lit in formula_numeric_literals(formula)
        if lit not in FORMULA_CONSTANT_LITERALS
    ]
    if literals:
        values = _operand_values(operands)
        scale_factors = (1.0, 1e3, 1e6, 1e9)
        bound = True
        for literal in literals:
            literal_ok = any(
                _close(literal * factor, value) or _close(literal, value * factor)
                for value in values
                for factor in scale_factors
            )
            if not literal_ok:
                bound = False
                break
        result["operands_bound"] = bound
        if not bound:
            warnings.append("formula_operand_unbound")
    return result
