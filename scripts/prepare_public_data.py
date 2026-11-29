from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
for import_root in (str(SCRIPT_DIR), str(PACKAGE_ROOT)):
    if import_root not in sys.path:
        sys.path.insert(0, import_root)

from confab_lib import first_present, load_any_table, write_jsonl

from confab.finance import extract_gold_operands


def stringify_table(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        lines = []
        for row in value:
            if isinstance(row, list):
                lines.append(" | ".join(str(x) for x in row))
            elif isinstance(row, dict):
                lines.append(" | ".join(f"{k}: {v}" for k, v in row.items()))
            else:
                lines.append(str(row))
        return "\n".join(lines)
    if isinstance(value, dict):
        return "\n".join(f"{k}: {v}" for k, v in value.items())
    return str(value)


def flatten_text_parts(*parts: Any) -> str:
    out: list[str] = []
    for part in parts:
        if part is None or part == "":
            continue
        if isinstance(part, list):
            out.extend(str(x) for x in part if str(x).strip())
        else:
            out.append(str(part))
    return "\n\n".join(x.strip() for x in out if x.strip())


def evidence_list_from_text(value: Any, source: str) -> list[dict[str, Any]]:
    # FinanceBench open-source schema: evidence is a list of dicts carrying
    # evidence_text (the gold snippet) and evidence_text_full_page. The gold
    # snippet is the oracle evidence; mangling the dict through str() loses it.
    if isinstance(value, list) and value and all(isinstance(item, dict) for item in value):
        out = []
        for idx, item in enumerate(value, start=1):
            text = str(
                item.get("evidence_text")
                or item.get("text")
                or item.get("content")
                or ""
            ).strip()
            if text:
                out.append(
                    {
                        "evidence_id": f"gold_{idx}",
                        "text": text[:12000],
                        "source": source,
                        "doc_name": item.get("doc_name"),
                        "page": item.get("evidence_page_num"),
                    }
                )
        if out:
            return out
    text = flatten_text_parts(value)
    if not text:
        return []
    return [{"evidence_id": "gold_1", "text": text[:12000], "source": source}]


def _financebench_full_pages(value: Any) -> str:
    if isinstance(value, list):
        pages = [
            str(item.get("evidence_text_full_page") or "").strip()
            for item in value
            if isinstance(item, dict)
        ]
        return "\n\n".join(page for page in pages if page)
    return ""


def normalize_financebench(rows: list[dict[str, Any]], split: str) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for idx, row in enumerate(rows, start=1):
        question = first_present(row, ["question", "Question", "query", "prompt"])
        answer = first_present(row, ["answer", "Answer", "gold_answer", "expected_answer"])
        public_context = first_present(
            row,
            ["context", "document", "document_text", "filing_text", "text"],
        )
        gold_evidence_raw = first_present(row, ["evidence", "gold_evidence", "supporting_evidence", "rationale"], "")
        if not question:
            continue
        context_text = flatten_text_parts(public_context)
        if not context_text:
            # FinanceBench public release carries the evidence's full page, not the
            # whole filing - usable as preselected context; the run regime for
            # FinanceBench stays oracle_gold (no retrieval claims, v6 section 6).
            context_text = _financebench_full_pages(gold_evidence_raw)
        gold_evidence = evidence_list_from_text(gold_evidence_raw, "dataset_gold")
        normalized.append(
            {
                "instance_id": str(first_present(row, ["financebench_id", "id", "uid", "question_id"], f"financebench_{idx:06d}")),
                "dataset": "financebench",
                "split": split,
                "question": str(question),
                "gold_answer": str(answer),
                "context": context_text,
                "documents": [],
                "gold_evidence": gold_evidence,
                "preselected_evidence": (
                    [{"evidence_id": "public_context", "text": context_text[:12000], "source": "public_context"}]
                    if context_text
                    else []
                ),
                "retrieval_allowed": bool(context_text.strip()),
                "evidence_diagnostics": {
                    "public_context_available": bool(context_text.strip()),
                    "gold_evidence_present": bool(gold_evidence),
                    "gold_evidence_separated_from_context": bool(gold_evidence),
                    "retrieval_allowed": bool(context_text.strip()),
                    "oracle_gold_required_for_gold_evidence": bool(gold_evidence and not context_text.strip()),
                },
                "metadata": {
                    "company": first_present(row, ["company", "company_name"], None),
                    "year": first_present(row, ["year", "fiscal_year"], None),
                    "doc_type": first_present(row, ["doc_type", "filing_type", "question_type"], None),
                    "doc_name": first_present(row, ["doc_name"], None),
                    "raw_keys": sorted(row.keys()),
                    "gold_evidence_separated_from_context": bool(gold_evidence),
                },
            }
        )
    return normalized


def _as_text_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def _indexed_lines(pre_text: Any, post_text: Any, table: Any) -> list[dict[str, str]]:
    """Stable line index matching FinQA's gold_inds keys (plan E0).

    text_i indexes the pre_text + post_text concatenation (FinQA convention);
    table_j indexes table rows, linearized with ' | '. These line ids are what
    gold_inds keys resolve against, and what E2's chunking-loss metric needs.
    """
    lines: list[dict[str, str]] = []
    for idx, text in enumerate(_as_text_list(pre_text) + _as_text_list(post_text)):
        lines.append({"line_id": f"text_{idx}", "text": text.strip()})
    if isinstance(table, list):
        for idx, row in enumerate(table):
            if isinstance(row, list):
                text = " | ".join(str(cell) for cell in row)
            elif isinstance(row, dict):
                text = " | ".join(f"{k}: {v}" for k, v in row.items())
            else:
                text = str(row)
            lines.append({"line_id": f"table_{idx}", "text": text.strip()})
    return lines


def normalize_finqa(rows: list[dict[str, Any]], dataset_name: str, split: str) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for idx, row in enumerate(rows, start=1):
        qa = row.get("qa") if isinstance(row.get("qa"), dict) else {}
        annotation = row.get("annotation") if isinstance(row.get("annotation"), dict) else {}
        question = first_present(row, ["question", "query"], None) or qa.get("question") or annotation.get("question")
        answer = (
            first_present(row, ["answer", "gold_answer"], None)
            or qa.get("answer")
            or annotation.get("answer")
            or annotation.get("exe_ans")
        )
        pre_text = row.get("pre_text") or row.get("pre_texts") or row.get("pre")
        post_text = row.get("post_text") or row.get("post_texts") or row.get("post")
        table = row.get("table") or row.get("table_ori") or row.get("table_text")
        if not question:
            continue

        # E0: carry the full annotation payload that earlier normalizations dropped.
        gold_program = qa.get("program") or annotation.get("program") or row.get("program")
        gold_answer_numeric = qa.get("exe_ans", annotation.get("exe_ans"))
        try:
            gold_answer_numeric = None if gold_answer_numeric in (None, "") else float(gold_answer_numeric)
        except (TypeError, ValueError):
            gold_answer_numeric = None  # yes/no answers carry exe_ans like 'yes'
        gold_inds = qa.get("gold_inds") if isinstance(qa.get("gold_inds"), dict) else {}
        gold_steps = qa.get("steps") if isinstance(qa.get("steps"), list) else []
        gold_operands = extract_gold_operands(gold_program) if gold_program else None

        lines = _indexed_lines(pre_text, post_text, table)
        line_ids = {line["line_id"] for line in lines}
        gold_inds_resolved = {key: key in line_ids for key in gold_inds}
        context = "\n".join(line["text"] for line in lines if line["text"]) or flatten_text_parts(
            pre_text, stringify_table(table), post_text, row.get("context")
        )
        context_hash = hashlib.sha256(context.encode("utf-8")).hexdigest()[:16]

        normalized.append(
            {
                "instance_id": str(first_present(row, ["id", "uid", "example_id"], f"{dataset_name}_{idx:06d}")),
                "dataset": dataset_name,
                "split": split,
                "question": str(question),
                "gold_answer": "" if answer is None else str(answer),
                "gold_answer_string": None if qa.get("answer") in (None, "") else str(qa.get("answer")),
                "gold_answer_numeric": gold_answer_numeric,
                "gold_program": gold_program,
                "gold_steps": gold_steps,
                "gold_operands": gold_operands,
                "context": context,
                "documents": lines,
                "gold_evidence": [
                    {"evidence_id": str(key), "text": str(text), "source": "finqa_gold_inds"}
                    for key, text in gold_inds.items()
                ],
                "preselected_evidence": [{"evidence_id": "table_context", "text": context[:12000], "source": "public_context"}]
                if context
                else [],
                "retrieval_allowed": bool(context.strip()),
                "evidence_diagnostics": {
                    "public_context_available": bool(context.strip()),
                    "gold_evidence_present": bool(gold_inds),
                    "gold_evidence_separated_from_context": True,
                    "retrieval_allowed": bool(context.strip()),
                    "table_aware_context": bool(table),
                    "gold_inds_resolved": gold_inds_resolved,
                    "gold_inds_resolution_rate": (
                        sum(gold_inds_resolved.values()) / len(gold_inds_resolved)
                        if gold_inds_resolved
                        else None
                    ),
                    "context_line_count": len(lines),
                    "context_hash": context_hash,
                },
                "metadata": {
                    "program": gold_program,
                    "company": None,
                    "year": None,
                    "doc_type": None,
                    "raw_keys": sorted(row.keys()),
                },
            }
        )
    return normalized


# ----------------------------------------------------------------------------- TAT-QA
# Master section 8, item 10. TAT-QA (Zhu et al., 2021) pairs one table with its
# paragraphs; each question has answer_type span / multi-span / arithmetic / count and
# a scale ("", thousand, million, billion, percent). The frozen v3.2 grader was
# certified on FinQA-style golds (a bare number in table units, "%" for percents), so
# in-scope golds are rendered exactly that way and the scale is kept in its own field.
# Rendering the scale word into the gold ("13182 million") is NOT safe: for questions
# the grader classifies as comparison_direction, its categorical matcher compares the
# non-numeric tokens and accepts any number carrying the same scale word.
TATQA_SCOPES = ("numeric", "year_span", "text_span", "multi_span")
_TATQA_MINUS = "-−–"
_TATQA_NUMBER = re.compile(
    rf"^\(?\s*[+{_TATQA_MINUS}]?\s*[$€£¥]?\s*\(?\s*[+{_TATQA_MINUS}]?"
    r"\d[\d,]*(?:\.\d+)?\s*\)?\s*%?\s*\)?$"
)
_TATQA_LITERAL = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _plain_number(value: float) -> str:
    """Shortest exact text of a number, no exponent, no trailing '.0'."""
    text = repr(float(value))
    if "e" in text or "E" in text:
        text = format(float(value), "f").rstrip("0").rstrip(".")
    return text[:-2] if text.endswith(".0") else text


def tatqa_number(text: Any) -> tuple[float, str] | None:
    """(value, display) for a span that is only a number, else None.

    Currency symbols and thousands separators are dropped; accounting parentheses and
    Unicode minus signs mean negative; the given decimals are kept, because the grader
    reads its rounding tolerance from the display string.
    """
    s = str(text).strip()
    if not _TATQA_NUMBER.fullmatch(s):
        return None
    literal = _TATQA_LITERAL.search(s)
    if literal is None:
        return None
    digits = literal.group(0).replace(",", "")
    negative = ("(" in s and ")" in s) or any(ch in s for ch in _TATQA_MINUS)
    value = float(digits)
    return (-value if negative else value), ("-" + digits if negative else digits)


def _tatqa_lines(context: dict[str, Any]) -> list[dict[str, str]]:
    """Table rows first (table_j), then paragraphs in their given order (para_k)."""
    lines: list[dict[str, str]] = []
    for idx, row in enumerate((context.get("table") or {}).get("table") or []):
        cells = [str(cell).strip() for cell in row] if isinstance(row, list) else [str(row).strip()]
        lines.append({"line_id": f"table_{idx}", "text": " | ".join(cells).strip(" |")})
    paragraphs = sorted(context.get("paragraphs") or [], key=lambda p: int(p.get("order") or 0))
    for para in paragraphs:
        lines.append({"line_id": f"para_{para.get('order')}", "text": str(para.get("text") or "").strip()})
    return lines


def _tatqa_operands(derivation: str, context_text: str) -> dict[str, Any]:
    """Numbers in an arithmetic derivation, split into operands (they occur in the
    context) and constants (e.g. the 2 of an average, the 100 of a percent)."""
    in_context = {float(x.replace(",", "")) for x in _TATQA_LITERAL.findall(context_text)}
    operands, constants = [], []
    for literal in _TATQA_LITERAL.findall(derivation or ""):
        value = float(literal.replace(",", ""))
        (operands if any(abs(value - c) < 1e-9 for c in in_context) else constants).append(value)
    return {"operands": operands, "constants": constants, "expression": derivation,
            "source": "tatqa_derivation", "all_numbers_in_context": not constants}


def tatqa_scope(question: dict[str, Any]) -> tuple[str, float | None, str]:
    """(scope, gold value, gold display) for one TAT-QA question.

    numeric: arithmetic, count, or a span that is only a number. year_span: a span
    that is only a fiscal year; the frozen grader's 1% relative tolerance accepts any
    year within about 20 of the gold, so it cannot grade "which year" answers.
    text_span / multi_span: no certified text or set matcher exists. A span such as
    "$85.1 million" or "2.5 years" stays text_span: moving its scale out of free text
    would be a second annotation decision.
    """
    from confab.evaluators import _is_year_like

    kind = question.get("answer_type")
    answer = question.get("answer")
    items = answer if isinstance(answer, list) else [answer]
    percent = str(question.get("scale") or "") == "percent"
    if kind == "multi-span":
        return "multi_span", None, "; ".join(str(a) for a in items)
    if kind in ("arithmetic", "count"):
        try:
            value = float(answer)
        except (TypeError, ValueError):
            return "text_span", None, str(answer)
        return "numeric", value, _plain_number(value) + ("%" if percent else "")
    parsed = tatqa_number(items[0]) if len(items) == 1 else None
    if parsed is None:
        return "text_span", None, "; ".join(str(a) for a in items)
    value, display = parsed
    has_pct = percent or str(items[0]).strip().endswith("%")
    # A year is a bare 4-digit span; "$1,949" (a land value) is money, not a year.
    if re.fullmatch(r"\d{4}", str(items[0]).strip()) and _is_year_like(value) and not has_pct:
        return "year_span", value, display
    return "numeric", value, display + ("%" if has_pct else "")


def normalize_tatqa(contexts: list[dict[str, Any]], split: str) -> list[dict[str, Any]]:
    """One normalized row per TAT-QA question, in the FinQA row layout.

    instance_id = tatqa/<table uid>/<question uid>, so the analysis cluster rule
    (the first two '/' fields) resamples whole table contexts. Fields TAT-QA does not
    provide (company, year, a FinQA program) are None, never filled.
    """
    normalized: list[dict[str, Any]] = []
    for context in contexts:
        table_uid = str((context.get("table") or {}).get("uid"))
        lines = _tatqa_lines(context)
        text_of = {line["line_id"]: line["text"] for line in lines}
        context_text = "\n".join(line["text"] for line in lines if line["text"])
        table_text = "\n".join(line["text"] for line in lines if line["line_id"].startswith("table_") and line["text"])
        context_hash = hashlib.sha256(context_text.encode("utf-8")).hexdigest()[:16]
        for q in sorted(context.get("questions") or [], key=lambda x: int(x.get("order") or 0)):
            scope, value, display = tatqa_scope(q)
            scale = str(q.get("scale") or "") or None
            rel =[str(r) for r in (q.get("rel_paragraphs") or [])]
            rel_resolved = {r: f"para_{r}" in text_of for r in rel}
            gold_evidence = [{"evidence_id": f"para_{r}", "text": text_of[f"para_{r}"], "source": "tatqa_rel_paragraphs"}
                             for r in rel if rel_resolved[r]]
            if "table" in str(q.get("answer_from") or ""):
                gold_evidence.append({"evidence_id": "table", "text": table_text, "source": "tatqa_answer_from_table"})
            derivation = str(q.get("derivation") or "") or None
            normalized.append({
                "instance_id": f"tatqa/{table_uid}/{q.get('uid')}",
                "dataset": "tatqa",
                "split": split,
                "question": str(q.get("question") or ""),
                "gold_answer": display,
                "gold_answer_string": display,
                "gold_answer_numeric": value if scope == "numeric" else None,
                "gold_scale": scale,
                "gold_answer_raw": q.get("answer"),
                "gold_answer_type": q.get("answer_type"),
                "gold_derivation": derivation,
                "gold_program": None,
                "gold_steps": None,
                "gold_operands": (_tatqa_operands(derivation, context_text)
                                  if q.get("answer_type") == "arithmetic" and derivation else None),
                "context": context_text,
                "documents": lines,
                "gold_evidence": gold_evidence,
                "preselected_evidence": ([{"evidence_id": "table_context", "text": context_text[:12000],
                                           "source": "public_context"}] if context_text else []),
                "retrieval_allowed": bool(context_text.strip()),
                "evidence_diagnostics": {
                    "public_context_available": bool(context_text.strip()),
                    "gold_evidence_present": bool(gold_evidence),
                    "gold_evidence_separated_from_context": True,
                    "retrieval_allowed": bool(context_text.strip()),
                    "table_aware_context": bool(table_text),
                    "rel_paragraphs_resolved": rel_resolved,
                    "rel_paragraphs_resolution_rate": (sum(rel_resolved.values()) / len(rel_resolved)
                                                       if rel_resolved else None),
                    "context_line_count": len(lines),
                    "context_hash": context_hash,
                },
                "metadata": {
                    "program": None, "company": None, "year": None, "doc_type": None,
                    "context_uid": table_uid, "question_uid": q.get("uid"), "question_order": q.get("order"),
                    "answer_type": q.get("answer_type"), "answer_from": q.get("answer_from"),
                    "req_comparison": q.get("req_comparison"), "scale": scale,
                    "confab_scope": scope, "in_scope": scope == "numeric",
                    "gold_year_like_value": bool(scope == "numeric" and value is not None
                                                 and float(value).is_integer() and 1900 <= value <= 2099),
                    "raw_keys": sorted(q.keys()),
                },
            })
    return normalized


_SCALE_FACTOR = {"thousand": 1e3, "million": 1e6, "billion": 1e9}


def tatqa_gold_self_check(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Feed rendered golds (and controlled wrong answers) to the frozen grader.

    Acceptance = value_correct and unit_correct is not False and year_correct is not
    False: the `answer` grader of confab/targets.py (no evidence check). `expected` is
    None for diagnostics that measure a grader convention rather than test the adapter.
    """
    from confab.evaluators import evaluate_financial_answer

    out: list[dict[str, Any]] = []
    for row in rows:
        scope = row["metadata"]["confab_scope"]
        if scope not in ("numeric", "year_span"):
            continue
        gold, value, scale = row["gold_answer"], row["gold_answer_numeric"], row["gold_scale"]
        value = value if value is not None else float(gold.rstrip("%"))
        pct = gold.endswith("%")
        unit = "percent" if pct else None
        mag = scale if scale in _SCALE_FACTOR else None
        wrong = value * 1.07 + (1.0 if value >= 0 else -1.0)
        variants: list[tuple[str, dict[str, Any], bool | None]] = []
        if scope == "numeric":
            variants += [
                ("gold_text", {"answer": gold}, True),
                ("gold_structured", {"answer": gold, "normalized_value": value, "unit": unit, "scale": mag}, True),
                ("gold_with_scale_word", {"answer": gold + (f" {mag}" if mag else ""), "normalized_value": value,
                                          "unit": unit, "scale": mag}, True),
                ("wrong_7pct_plus_1", {"answer": _plain_number(wrong) + ("%" if pct else ""),
                                       "normalized_value": wrong, "unit": unit, "scale": mag}, False),
            ]
            if mag:
                base = value * _SCALE_FACTOR[mag]
                variants.append(("base_units", {"answer": f"{base:,.0f}", "normalized_value": base,
                                                "unit": None, "scale": None}, None))
            if pct:
                variants.append(("percent_sign_dropped", {"answer": _plain_number(value), "normalized_value": value,
                                                          "unit": None, "scale": None}, None))
        else:
            variants += [("gold_text", {"answer": gold}, True),
                         ("neighbour_year", {"answer": _plain_number(value - 1)}, None)]
        for name, answer, expected in variants:
            ev = evaluate_financial_answer(answer, gold, row["question"], [])
            accepted = bool(ev.value_correct) and ev.unit_correct is not False and ev.year_correct is not False
            out.append({"instance_id": row["instance_id"], "scope": scope, "answer_type": row["gold_answer_type"],
                        "scale": scale or "", "gold_answer": gold, "variant": name, "answer_text": answer["answer"],
                        "value_correct": ev.value_correct, "unit_correct": ev.unit_correct,
                        "year_correct": ev.year_correct, "accepted": accepted,
                        "expected": "" if expected is None else expected,
                        "as_expected": "" if expected is None else accepted == expected})
    return out


def _write_self_check(out_dir: Path, rows: list[dict[str, Any]], checks: list[dict[str, Any]],
                      inputs: list[Path], outputs: list[Path], argv: list[str]) -> None:
    import csv
    from collections import Counter

    out_dir.mkdir(parents=True, exist_ok=True)
    if any(out_dir.iterdir()):
        raise SystemExit(f"{out_dir} is not empty; runs/ is write-once")
    with open(out_dir / "self_check.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(checks[0]))
        writer.writeheader()
        writer.writerows(checks)
    by_variant: dict[str, dict[str, int]] = {}
    for c in checks:
        d = by_variant.setdefault(f"{c['scope']}:{c['variant']}", {"n": 0, "accepted": 0, "not_as_expected": 0})
        d["n"] += 1
        d["accepted"] += int(c["accepted"])
        d["not_as_expected"] += int(c["as_expected"] is False)
    scopes = Counter(r["metadata"]["confab_scope"] for r in rows)
    types = Counter((r["metadata"]["confab_scope"], r["gold_answer_type"]) for r in rows)
    wrong_ok = [c for c in checks if c["variant"] == "wrong_7pct_plus_1" and c["accepted"]]
    small_pct = sum(1 for r in rows if r["metadata"]["in_scope"] and r["gold_answer"].endswith("%")
                    and abs(r["gold_answer_numeric"]) < 1)
    summary = {"rows": len(rows), "scopes": dict(scopes),
               "scope_by_answer_type": {f"{s}:{t}": n for (s, t), n in sorted(types.items())},
               "checks": by_variant, "wrong_accepted_ids": [c["instance_id"] for c in wrong_ok],
               "in_scope_percent_golds_below_1pp": small_pct}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    manifest = _data_manifest(inputs, outputs, argv, ("confab/evaluators.py",))
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    lines = ["# TAT-QA adapter: gold self-check against the frozen grader (zero API calls)", "",
             "Each in-scope gold is rendered as a model answer and graded by the frozen v3.2 evaluator; "
             "acceptance is value, unit and period (the `answer` grader, no evidence check). "
             "`expected` is blank for diagnostics of grader conventions.", "",
             "| Scope | Rows |", "|---|---:|", *[f"| {s} | {scopes.get(s, 0):,} |" for s in TATQA_SCOPES], "",
             "| Check | n | accepted | not as expected |", "|---|---:|---:|---:|",
             *[f"| {k} | {v['n']:,} | {v['accepted']:,} | {v['not_as_expected']:,} |" for k, v in by_variant.items()],
             "", "Grader conventions these checks expose (frozen v3.2, shared with FinQA):", "",
             f"- Percent golds below 100% accept any answer within 0.5 percentage points: values are compared on the "
             f"ratio scale with an absolute floor of 0.005. For the {small_pct} in-scope golds below 1 point that is a "
             "relative error above 50%; this is what `wrong_7pct_plus_1` catches.",
             "- `base_units`: a correct value restated in base units (1,496,500,000 for 1,496.5 million) is rejected; "
             "the grader expects the number in the table's units, as on FinQA.",
             "- `percent_sign_dropped`: a percent answer with neither a % sign nor unit=percent fails the unit check.",
             "- `year_span:neighbour_year`: the 1% relative tolerance accepts the neighbouring year, which is why "
             "year-valued spans are out of scope.", ""]
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _data_manifest(inputs: list[Path], outputs: list[Path], argv: list[str], code: tuple[str, ...]) -> dict[str, Any]:
    """Command, input/output/code SHA-256 and git state of one data build."""
    import subprocess

    def git(*a: str) -> str:
        try:
            return subprocess.run(["git", "-C", str(PACKAGE_ROOT), *a], capture_output=True, text=True,
                                  check=False).stdout.strip()
        except OSError:
            return ""

    return {"command": " ".join(["python", "-I", "scripts/prepare_public_data.py", *argv]),
            "inputs": {str(p): _sha256(p) for p in inputs}, "outputs": {str(p): _sha256(p) for p in outputs},
            "code": {"scripts/prepare_public_data.py": _sha256(Path(__file__).resolve()),
                     **{c: _sha256(PACKAGE_ROOT / c) for c in code}},
            "git_commit": git("rev-parse", "HEAD"), "git_dirty": bool(git("status", "--porcelain"))}


# ----------------------------------------------------------------------------- FinQA R1
# Master section 9.5 (R1) and D18. Both official FinQA splits are normalized with
# normalize_finqa, the code the June runs used: test from the git-tracked copy of the
# official test.json, dev from data/raw/finqa/dataset/dev.json (both byte-identical to
# github.com/czyssrs/FinQA). Items that any earlier run answered (the exclusion list)
# are dropped. Rows are not modified; per-item flags go to a strata CSV.
FINQA_R1_STRATA_FIELDS = ("instance_id", "split", "retrieval_inspected", "gold_kind", "gold_unit",
                          "gold_self_accepted", "self_accept_failure", "program_consistent", "mismatch_class",
                          "in_scope")


def finqa_gold_kind(gold: str) -> str:
    g = str(gold or "").strip().lower()
    if not g:
        return "empty"
    if g in ("yes", "no"):
        return "yes_no"
    number = r"[-+$\s]*(?:\d[\d,]*\.?\d*|\.\d+)"
    if re.fullmatch(number + r"\s*%", g):
        return "percent"
    if re.fullmatch(number, g):
        return "number"
    return "other"


def build_finqa_r1(test_raw: list[dict[str, Any]], dev_raw: list[dict[str, Any]], excluded: set[str],
                   inspected: set[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    """(pool rows, strata, counts): official FinQA test + dev, minus every excluded id."""
    from confab.targets import gold_audit

    test_rows = normalize_finqa(test_raw, "finqa", "test")
    dev_rows = normalize_finqa(dev_raw, "finqa", "dev")
    t_ids, d_ids = [r["instance_id"] for r in test_rows], [r["instance_id"] for r in dev_rows]
    if len(set(t_ids)) != len(t_ids) or len(set(d_ids)) != len(d_ids) or set(t_ids) & set(d_ids):
        raise SystemExit("finqa_r1: duplicate instance ids within or across the test and dev splits")
    pool = [r for r in test_rows + dev_rows if r["instance_id"] not in excluded]
    strata: list[dict[str, Any]] = []
    for r in pool:
        audit = gold_audit(r["question"], r["gold_answer"], r["gold_answer_numeric"])
        consistent = audit["program_consistent"]
        strata.append({
            "instance_id": r["instance_id"], "split": r["split"],
            "retrieval_inspected": r["instance_id"] in inspected,
            "gold_kind": finqa_gold_kind(r["gold_answer"]), "gold_unit": audit["gold_unit"] or "",
            "gold_self_accepted": audit["gold_self_accepted"],
            "self_accept_failure": audit["self_accept_failure"] or "",
            "program_consistent": "" if consistent is None else consistent,
            "mismatch_class": audit["mismatch_class"] or "",
            "in_scope": audit["gold_self_accepted"],
        })
    counts = {"test_rows": len(test_rows), "dev_rows": len(dev_rows),
              "test_excluded": sum(i in excluded for i in t_ids), "dev_excluded": sum(i in excluded for i in d_ids),
              "pool": len(pool), "in_scope": sum(s["in_scope"] for s in strata)}
    return pool, strata, counts


def _write_finqa_r1_check(out_dir: Path, pool: list[dict[str, Any]], strata: list[dict[str, Any]],
                          counts: dict[str, int], inputs: list[Path], outputs: list[Path], argv: list[str]) -> None:
    import csv
    from collections import Counter

    out_dir.mkdir(parents=True, exist_ok=True)
    if any(out_dir.iterdir()):
        raise SystemExit(f"{out_dir} is not empty; runs/ is write-once")
    rows = {r["instance_id"]: r for r in pool}
    inconsistent = [{"instance_id": s["instance_id"], "split": s["split"], "gold_answer": rows[s["instance_id"]]["gold_answer"],
                     "executed_value": rows[s["instance_id"]]["gold_answer_numeric"],
                     "gold_program": rows[s["instance_id"]]["gold_program"], "mismatch_class": s["mismatch_class"],
                     "retrieval_inspected": s["retrieval_inspected"]}
                    for s in strata if s["program_consistent"] is False]
    with open(out_dir / "program_inconsistent_golds.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["instance_id", "split", "gold_answer", "executed_value", "gold_program",
                                               "mismatch_class", "retrieval_inspected"])
        writer.writeheader()
        writer.writerows(inconsistent)
    in_scope = [s for s in strata if s["in_scope"]]
    summary = {
        **counts,
        "in_scope_by_split": dict(Counter(s["split"] for s in in_scope)),
        "out_of_scope_reasons": dict(Counter(s["self_accept_failure"] for s in strata if not s["in_scope"])),
        "gold_kinds": dict(Counter(s["gold_kind"] for s in strata)),
        "gold_units": dict(Counter(s["gold_unit"] or "none" for s in strata)),
        "retrieval_inspected_in_scope": sum(s["retrieval_inspected"] for s in in_scope),
        "program_consistent_in_scope": dict(Counter(str(s["program_consistent"]) for s in in_scope)),
        "mismatch_classes": dict(Counter(s["mismatch_class"] for s in in_scope if s["mismatch_class"])),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    manifest = _data_manifest(inputs, outputs, argv, ("confab/evaluators.py", "confab/targets.py"))
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    n_inc = sum(s["program_consistent"] is False for s in in_scope)
    lines = ["# FinQA R1 input: untouched pool and gold audit (zero API calls)", "",
             "Built by `prepare_public_data.py --dataset finqa_r1` from the official FinQA test and dev files with "
             "`normalize_finqa`, the normalizer the June runs used. Rows are not modified; per-item flags are in the "
             "strata CSV. Input SHA-256 values are in `manifest.json`.", "",
             "| Split | Rows | Excluded (answered by an earlier run) | Untouched |", "|---|---:|---:|---:|",
             f"| test | {counts['test_rows']:,} | {counts['test_excluded']:,} | {counts['test_rows'] - counts['test_excluded']:,} |",
             f"| dev | {counts['dev_rows']:,} | {counts['dev_excluded']:,} | {counts['dev_rows'] - counts['dev_excluded']:,} |",
             f"| total | {counts['test_rows'] + counts['dev_rows']:,} | {counts['test_excluded'] + counts['dev_excluded']:,} "
             f"| {counts['pool']:,} |", "",
             f"- **In scope: {counts['in_scope']:,}.** An item is in scope when the frozen grader accepts its own gold "
             "as an answer, both as written and, for a gold that is only a number, in canonical form (no $ or commas, "
             "a leading zero, % kept). Otherwise the correct value, written normally, cannot be graded correct. "
             f"Out of scope: {counts['pool'] - counts['in_scope']} items {summary['out_of_scope_reasons']}. "
             "`canonical_form_rejected` items have golds such as \".385\", which the frozen grader reads as 385: it "
             "accepts \"385\" and rejects \"0.385\".",
             f"- Retrieval-inspected items in scope (June retrieval diagnostic only; sensitivity split): "
             f"{summary['retrieval_inspected_in_scope']}.",
             f"- **Gold string vs annotated program:** in {n_inc} in-scope items the value the gold program executes to "
             f"is graded wrong against the gold string ({summary['mismatch_classes']}). A model that runs the annotated "
             "program exactly is graded wrong on these items. They stay in scope (the frozen grader defines correct) and "
             "form a pre-registered sensitivity split; `program_inconsistent_golds.csv` lists them.",
             f"- Gold units: {summary['gold_units']}. A gold carrying a currency or share unit rejects a bare-number "
             "answer unless the answer's `unit` field is filled.", ""]
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")


def _read_ids(path: str | Path) -> set[str]:
    import csv

    with open(path, encoding="utf-8", newline="") as f:
        return {str(r.get("instance_id") or "").strip() for r in csv.DictReader(f)} - {""}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, choices=["financebench", "finqa", "convfinqa", "tatqa", "finqa_r1"])
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--sample_seed", type=int, default=13)
    parser.add_argument("--split", default="pilot")
    parser.add_argument(
        "--dev_n",
        type=int,
        default=None,
        help="seeded disjoint partition: first dev_n rows (after shuffle) go to "
        "--out_dev with split=dev, the rest to --out with split=<--split>",
    )
    parser.add_argument("--out_dev", default=None)
    parser.add_argument("--out_in_scope", default=None,
                        help="tatqa only: also write the in-scope (numeric) rows here")
    parser.add_argument("--self_check_dir", default=None,
                        help="tatqa / finqa_r1: empty run folder for the gold self-check against the frozen grader")
    parser.add_argument("--dev_input", default=None, help="finqa_r1: raw FinQA dev.json (--input is the raw test.json)")
    parser.add_argument("--exclusion_list", default=None, help="finqa_r1: data/derived/used_item_ids.csv")
    parser.add_argument("--retrieval_inspected", default=None, help="finqa_r1: data/derived/retrieval_inspected_ids.csv")
    parser.add_argument("--strata_out", default=None, help="finqa_r1: per-item flags (CSV)")
    args = parser.parse_args()

    rows = load_any_table(args.input)
    if args.dataset == "finqa_r1":
        need = {"--dev_input": args.dev_input, "--exclusion_list": args.exclusion_list,
                "--retrieval_inspected": args.retrieval_inspected, "--out_in_scope": args.out_in_scope,
                "--strata_out": args.strata_out, "--self_check_dir": args.self_check_dir}
        missing = [k for k, v in need.items() if not v]
        if missing:
            raise SystemExit(f"finqa_r1 needs {missing}")
        outs = [Path(p) for p in (args.out, args.out_in_scope, args.strata_out)]
        if any(p.exists() for p in outs):
            raise SystemExit(f"refusing to overwrite {[str(p) for p in outs if p.exists()]}")
        if args.limit or args.dev_n:
            raise SystemExit("finqa_r1: --limit/--dev_n are not supported; the R1 pool is every untouched item")
        dev_raw = load_any_table(args.dev_input)
        pool, strata, counts = build_finqa_r1(rows, dev_raw, _read_ids(args.exclusion_list),
                                              _read_ids(args.retrieval_inspected))
        in_scope_ids = {s["instance_id"] for s in strata if s["in_scope"]}
        write_jsonl(args.out, pool)
        write_jsonl(args.out_in_scope, [r for r in pool if r["instance_id"] in in_scope_ids])
        import csv

        with open(args.strata_out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(FINQA_R1_STRATA_FIELDS))
            writer.writeheader()
            writer.writerows(strata)
        inputs = [Path(p) for p in (args.input, args.dev_input, args.exclusion_list, args.retrieval_inspected)]
        _write_finqa_r1_check(Path(args.self_check_dir), pool, strata, counts, inputs, outs, sys.argv[1:])
        print(json.dumps({"dataset": "finqa_r1", **counts, "out": args.out, "out_in_scope": args.out_in_scope,
                          "strata_out": args.strata_out}, indent=2))
        return
    if args.dataset == "tatqa":
        # data/derived is add-only (master rule 6): never overwrite an output.
        outs = [Path(p) for p in (args.out, args.out_in_scope) if p]
        if any(p.exists() for p in outs):
            raise SystemExit(f"refusing to overwrite {[str(p) for p in outs if p.exists()]}")
        if args.limit or args.dev_n:
            raise SystemExit("tatqa: --limit/--dev_n are not supported; the R1 pool is the whole in-scope split")
        normalized = normalize_tatqa(rows, args.split)
        write_jsonl(args.out, normalized)
        in_scope = [r for r in normalized if r["metadata"]["in_scope"]]
        if args.out_in_scope:
            write_jsonl(args.out_in_scope, in_scope)
        if args.self_check_dir:
            _write_self_check(Path(args.self_check_dir), normalized, tatqa_gold_self_check(normalized),
                              [Path(args.input)], outs, sys.argv[1:])
        print(json.dumps({"dataset": "tatqa", "input_contexts": len(rows), "written": len(normalized),
                          "in_scope": len(in_scope), "out": args.out, "out_in_scope": args.out_in_scope}, indent=2))
        return
    if args.dataset == "financebench":
        normalized = normalize_financebench(rows, args.split)
    else:
        normalized = normalize_finqa(rows, args.dataset, args.split)

    if args.dev_n:
        if not args.out_dev:
            raise SystemExit("--dev_n requires --out_dev")
        rng = random.Random(args.sample_seed)
        order = sorted(normalized, key=lambda x: str(x["instance_id"]))
        rng.shuffle(order)
        dev_rows = sorted(order[: args.dev_n], key=lambda x: str(x["instance_id"]))
        test_rows = sorted(order[args.dev_n :], key=lambda x: str(x["instance_id"]))
        for row in dev_rows:
            row["split"] = "dev"
        if args.limit and len(test_rows) > args.limit:
            test_rows = rng.sample(test_rows, args.limit)
            test_rows.sort(key=lambda x: str(x["instance_id"]))
        write_jsonl(args.out_dev, dev_rows)
        write_jsonl(args.out, test_rows)
        print(
            json.dumps(
                {
                    "dataset": args.dataset,
                    "input_rows": len(rows),
                    "dev_written": len(dev_rows),
                    "out_dev": args.out_dev,
                    "written": len(test_rows),
                    "out": args.out,
                    "sample_seed": args.sample_seed,
                },
                indent=2,
            )
        )
        return

    if args.limit and len(normalized) > args.limit:
        rng = random.Random(args.sample_seed)
        normalized = rng.sample(normalized, args.limit)
        normalized.sort(key=lambda x: str(x["instance_id"]))

    write_jsonl(args.out, normalized)
    print(json.dumps({"dataset": args.dataset, "input_rows": len(rows), "written": len(normalized), "out": args.out}, indent=2))


if __name__ == "__main__":
    main()
