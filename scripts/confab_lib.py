from __future__ import annotations

import csv
import json
import math
import os
import random
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PACKAGE_ROOT.parent
for import_root in (str(PACKAGE_ROOT), str(REPO_ROOT)):
    if import_root not in sys.path:
        sys.path.insert(0, import_root)

try:
    from confab.answer_validation import enrich_answer_with_acceptance
    from confab.evidence import evidence_items_to_dicts, gold_recall_at_k, operand_coverage_score, select_evidence as select_evidence_by_regime
    from confab.evaluators import automatic_value_correct
    from confab.finance import extract_amounts as finance_extract_amounts
    from confab.finance import infer_operation_type, infer_unit
    from confab.gating import compute_conflict as compute_conflict_features
    from confab.retrievers import BM25LikeRetriever, TableAwareBM25Retriever
    from confab.schemas import EvidenceRegime, to_dict, validate_answer_schema
except ImportError:  # pragma: no cover - supports package import from repo parent
    from confab_emnlp2026.confab.answer_validation import enrich_answer_with_acceptance
    from confab_emnlp2026.confab.evidence import evidence_items_to_dicts, gold_recall_at_k, operand_coverage_score, select_evidence as select_evidence_by_regime
    from confab_emnlp2026.confab.evaluators import automatic_value_correct
    from confab_emnlp2026.confab.finance import extract_amounts as finance_extract_amounts
    from confab_emnlp2026.confab.finance import infer_operation_type, infer_unit
    from confab_emnlp2026.confab.gating import compute_conflict as compute_conflict_features
    from confab_emnlp2026.confab.retrievers import BM25LikeRetriever, TableAwareBM25Retriever
    from confab_emnlp2026.confab.schemas import EvidenceRegime, to_dict, validate_answer_schema


def load_config(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    with path.open("r", encoding="utf-8") as f:
        config = json.load(f)
    inherits = config.get("inherits")
    if inherits:
        parent = load_config(path.parent / str(inherits))
        parent.update({k: v for k, v in config.items() if k != "inherits"})
        return parent
    return config


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with Path(path).open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSONL") from exc
    return rows


def append_jsonl(path: str | Path, row: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_json(path: str | Path, obj: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def write_jsonl(path: str | Path, rows: list[dict[str, Any]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_csv(path: str | Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = []
        seen: set[str] = set()
        for row in rows:
            for key in row:
                if key not in seen:
                    seen.add(key)
                    fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def load_any_table(path: str | Path) -> list[dict[str, Any]]:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".jsonl":
        return read_jsonl(path)
    if suffix == ".json":
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict):
            for key in ("data", "examples", "instances", "rows"):
                value = data.get(key)
                if isinstance(value, list):
                    return [x for x in value if isinstance(x, dict)]
            return [data]
        raise ValueError(f"Unsupported JSON root in {path}")
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    raise ValueError(f"Unsupported input format: {path}")


def first_present(row: dict[str, Any], keys: list[str], default: Any = "") -> Any:
    for key in keys:
        if key in row and row[key] not in (None, ""):
            return row[key]
    return default


def normalize_text(text: Any) -> str:
    text = "" if text is None else str(text)
    text = text.lower()
    text = re.sub(r"\\boxed\s*\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"[$,]", "", text)
    text = re.sub(r"[^a-z0-9.+\-/% ]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def compact(text: Any, max_chars: int = 1600) -> str:
    text = re.sub(r"\s+", " ", "" if text is None else str(text)).strip()
    return text[: max(0, max_chars)]


def token_estimate(text: Any) -> int:
    return max(1, math.ceil(len(str(text or "")) / 4))


def extract_numbers(text: Any) -> list[float]:
    raw = str(text or "").replace(",", "")
    nums: list[float] = []
    for match in re.finditer(r"[-+]?\d+(?:\.\d+)?\s*%?", raw):
        val = match.group(0).strip()
        pct = val.endswith("%")
        val = val.rstrip("%").strip()
        try:
            number = float(val)
            nums.append(number / 100.0 if pct else number)
        except ValueError:
            continue
    return nums


def relative_numeric_diff(a: Any, b: Any) -> float | None:
    nums_a = extract_numbers(a)
    nums_b = extract_numbers(b)
    if not nums_a or not nums_b:
        return None
    best = float("inf")
    for x in nums_a:
        for y in nums_b:
            denom = max(abs(x), abs(y), 1e-9)
            best = min(best, abs(x - y) / denom)
    return best


def text_similarity(a: Any, b: Any) -> float:
    return SequenceMatcher(None, normalize_text(a), normalize_text(b)).ratio()


def word_overlap(a: Any, b: Any) -> float:
    ta = set(normalize_text(a).split())
    tb = set(normalize_text(b).split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(1, len(ta | tb))


def strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text, flags=re.I).strip()
        text = re.sub(r"```$", "", text).strip()
    return text


def parse_json_object(text: Any) -> tuple[dict[str, Any], str | None]:
    raw = strip_code_fences(str(text or ""))
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            return data, None
    except Exception:
        pass
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", raw):
        try:
            data, _ = decoder.raw_decode(raw[match.start() :])
            if isinstance(data, dict):
                return data, "recovered_json_substring"
        except Exception:
            continue
    return {
        "answer": raw.strip(),
        "confidence": 0.0,
        "evidence_ids": [],
        "numeric_derivation": "",
        "abstain": False,
    }, "json_parse_failed"


def repair_answer_schema(
    answer_obj: dict[str, Any],
    question: Any = "",
    available_evidence_ids: set[str] | list[str] | None = None,
) -> dict[str, Any]:
    obj = dict(answer_obj or {})
    answer_text = json_answer_text(obj)
    amounts = finance_extract_amounts(answer_text)
    if obj.get("normalized_value") in (None, "") and amounts:
        obj["normalized_value"] = amounts[0].get("value")
    obj.setdefault("unit", infer_unit(answer_text) or infer_unit(question))
    obj.setdefault("scale", None)
    obj.setdefault("currency", "USD" if str(obj.get("unit") or "").startswith("usd") else None)
    obj.setdefault("fiscal_period", obj.get("period"))
    obj.setdefault("entity", None)
    obj.setdefault("operation_type", infer_operation_type(question) or "unknown")
    obj.setdefault("formula", None)
    operands = obj.get("operands")
    obj["operands"] = operands if isinstance(operands, list) else []
    risk_flags = obj.get("risk_flags")
    obj["risk_flags"] = risk_flags if isinstance(risk_flags, list) else []
    evidence = obj.get("evidence_ids") or obj.get("supporting_evidence") or []
    if isinstance(evidence, str):
        evidence = [v.strip() for v in re.split(r"[,;]\s*", evidence) if v.strip()]
    obj["evidence_ids"] = [str(v).strip() for v in evidence if str(v).strip()] if isinstance(evidence, list) else []
    try:
        obj["confidence"] = max(0.0, min(1.0, float(obj.get("confidence", 0.0))))
    except Exception:
        obj["confidence"] = 0.0
    obj["abstain"] = bool(obj.get("abstain"))
    obj.setdefault("numeric_derivation", obj.get("formula") or "")
    validation = validate_answer_schema(obj, set(available_evidence_ids or []))
    obj.update(validation)
    # Evidence text is unavailable in call_json, but formula/schema validation is
    # already enough to catch many all-candidate failures before selection.
    acceptance = enrich_answer_with_acceptance(obj, None, str(question))
    acceptance_errors = set(acceptance.get("acceptance_errors") or [])
    acceptance_errors.update(validation.get("schema_errors") or [])
    acceptance.update(validation)
    acceptance["acceptance_errors"] = sorted(acceptance_errors)
    acceptance["answer_valid_for_acceptance"] = not acceptance_errors
    acceptance["manual_required"] = bool(acceptance_errors)
    obj.update(acceptance)
    if not obj.get("answer_valid_for_acceptance", obj.get("schema_valid")):
        obj["manual_required"] = True
    return obj


def schema_repair_prompt(
    messages: list[dict[str, str]],
    previous_response: dict[str, Any],
    schema_errors: list[str],
) -> list[dict[str, str]]:
    repair_instruction = (
        "Your previous response did not satisfy the required JSON schema or deterministic validation.\n"
        "Return the same answer again, but include formula, operands, and evidence_id for each operand.\n"
        "Do not change the evidence source.\n"
        "If the formula result does not match normalized_value, recompute using only the cited operands.\n"
        "For lookup answers, cite the single source value as one operand and set formula to null unless a calculation is needed.\n"
        "For computed answers, every operand used in formula must include value, unit, and evidence_id.\n"
        f"Schema/validation errors: {json.dumps(schema_errors, ensure_ascii=False)}\n"
        f"Previous response JSON: {json.dumps(previous_response, ensure_ascii=False)}\n"
        "Return exactly one JSON object and no extra text."
    )
    return list(messages) + [{"role": "user", "content": repair_instruction}]


def json_answer_text(answer_obj: dict[str, Any]) -> str:
    for key in ("answer", "final_answer", "revised_answer"):
        value = answer_obj.get(key)
        if value not in (None, ""):
            return str(value)
    return ""


def answer_confidence(answer_obj: dict[str, Any]) -> float:
    try:
        return max(0.0, min(1.0, float(answer_obj.get("confidence", 0.0))))
    except Exception:
        return 0.0


def evidence_ids(answer_obj: dict[str, Any]) -> set[str]:
    value = answer_obj.get("evidence_ids") or answer_obj.get("supporting_evidence") or []
    if isinstance(value, str):
        return {v.strip() for v in re.split(r"[,;]\s*", value) if v.strip()}
    if isinstance(value, list):
        return {str(v).strip() for v in value if str(v).strip()}
    return set()


def chunk_words(text: str, chunk_words: int = 260, overlap_words: int = 40) -> list[str]:
    words = str(text or "").split()
    if not words:
        return []
    chunks: list[str] = []
    step = max(1, chunk_words - overlap_words)
    for start in range(0, len(words), step):
        chunk = " ".join(words[start : start + chunk_words]).strip()
        if chunk:
            chunks.append(chunk)
    return chunks


def select_evidence(
    instance: dict[str, Any],
    config: dict[str, Any],
    query: str | None = None,
    *,
    evidence_regime: str | EvidenceRegime | None = None,
    retriever_top_k: int | None = None,
) -> list[dict[str, Any]]:
    retrieval = config.get("retrieval", {})
    top_k = int(retriever_top_k or config.get("retriever_top_k") or retrieval.get("top_k", 6))
    regime = EvidenceRegime(evidence_regime or config.get("evidence_regime") or EvidenceRegime.ORACLE_GOLD.value)
    retriever = None
    if regime == EvidenceRegime.RETRIEVED_BM25:
        retriever = BM25LikeRetriever(
            chunk_size=int(retrieval.get("chunk_words", retrieval.get("chunk_size", 900))),
            overlap=int(retrieval.get("chunk_overlap_words", retrieval.get("overlap", 150))),
        )
    if regime == EvidenceRegime.RETRIEVED_BM25_TABLE:
        retriever = TableAwareBM25Retriever(
            chunk_size=int(retrieval.get("chunk_words", retrieval.get("chunk_size", 900))),
            overlap=int(retrieval.get("chunk_overlap_words", retrieval.get("overlap", 150))),
        )
    evidence, gold_used = select_evidence_by_regime(
        instance,
        regime,
        retriever=retriever,
        top_k=top_k,
        dynamic_top_k_max=int(retrieval.get("dynamic_top_k_max", 10)),
        dynamic_top_k_min_coverage=float(retrieval.get("dynamic_top_k_min_coverage", 0.55)),
    )
    rows = evidence_items_to_dicts(evidence)
    for row in rows:
        row["gold_evidence_used"] = gold_used
        row["evidence_regime"] = regime.value
    retriever_diagnostics = dict(getattr(retriever, "last_diagnostics", {}) or {})
    operand_coverage = operand_coverage_score(rows, instance)
    instance["_evidence_diagnostics"] = {
        "evidence_regime": regime.value,
        "gold_evidence_used": gold_used,
        "retriever": "bm25_like" if regime == EvidenceRegime.RETRIEVED_BM25 else "hybrid_safe_bm25" if regime == EvidenceRegime.RETRIEVED_BM25_TABLE else regime.value,
        "top_k": top_k,
        "retriever_top_k_requested": retriever_diagnostics.get("retriever_top_k_requested", top_k),
        "retriever_top_k_used": retriever_diagnostics.get("retriever_top_k_used", top_k),
        "dynamic_top_k_triggered": bool(retriever_diagnostics.get("dynamic_top_k_triggered", False)),
        "question_coverage_score": retriever_diagnostics.get("question_coverage_score"),
        "operand_coverage_score": operand_coverage.get("operand_coverage_score"),
        "operand_coverage": operand_coverage,
        "evidence_count": len(rows),
        "evidence_ids": [str(row.get("evidence_id")) for row in rows if row.get("evidence_id")],
        "public_context_available": bool(str(instance.get("context", "")).strip()),
        "retrieval_allowed": regime not in {EvidenceRegime.RETRIEVED_BM25, EvidenceRegime.RETRIEVED_BM25_TABLE} or bool(str(instance.get("context", "")).strip()),
        "gold_id_present_in_public_evidence": any(str(row.get("evidence_id", "")).startswith("gold_") and not row.get("gold_evidence_used") for row in rows),
        "offline_gold_recall": gold_recall_at_k(rows, list(instance.get("gold_evidence") or []), top_k),
    }
    instance["_evidence_diagnostics"].update({k: v for k, v in retriever_diagnostics.items() if k not in instance["_evidence_diagnostics"]})
    return rows


def format_evidence(evidence: list[dict[str, Any]], max_chars: int = 7000) -> str:
    lines: list[str] = []
    total = 0
    for item in evidence:
        line = f"[evidence_id: {item['evidence_id']}]\n{item['text']}"
        if total + len(line) > max_chars:
            break
        lines.append(line)
        total += len(line)
    return "\n".join(lines)


# Contract v2 (plan E3): unit carries dimension ONLY, scale carries magnitude ONLY
# (compound tokens like usd_million are deprecated); every operand carries a
# source_quote that the validator string-matches into the cited chunk, turning
# citation correctness from a model promise into a checkable property.
ANSWER_SCHEMA_FIELDS = (
    "{\"answer\":\"string\",\"normalized_value\":number|null,"
    "\"unit\":\"usd|eur|percent|bps|pp|shares|ratio|count|null\","
    "\"scale\":\"ones|thousand|million|billion|null\",\"currency\":\"USD|null\","
    "\"fiscal_period\":\"string|null\",\"entity\":\"string|null\","
    "\"operation_type\":\"lookup|sum|difference|ratio|margin|growth_rate|percentage_change|percentage_point_change|bps_change|average|comparison|return_rate|sum_or_lookup|qualitative|yes_no|unknown\","
    "\"formula\":\"string|null\","
    "\"operands\":[{\"name\":\"string\",\"role\":\"numerator|denominator|current|prior|addend|subtrahend|value|null\",\"value\":number|null,\"unit\":\"string|null\",\"scale\":\"string|null\",\"period\":\"string|null\",\"evidence_id\":\"string\",\"source_quote\":\"string\"}],"
    "\"evidence_ids\":[\"string\"],\"numeric_derivation\":\"short formula only, no hidden reasoning\","
    "\"confidence\":number,\"abstain\":boolean,\"risk_flags\":[\"string\"]}"
)

# One in-context exemplar of a schema-true computed answer including source_quote
# per operand - exemplars measurably raise format compliance (v6 section 5).
ANSWER_EXEMPLAR = (
    "Example (computed answer):\n"
    "Question: What was the change in net revenue from 2014 to 2015, in millions?\n"
    "Evidence: [evidence_id: chunk_2] 2014 net revenue | $ 5735 ... 2015 net revenue | $ 5829\n"
    "{\"answer\":\"$94 million increase\",\"normalized_value\":94,\"unit\":\"usd\",\"scale\":\"million\","
    "\"currency\":\"USD\",\"fiscal_period\":\"2014-2015\",\"entity\":null,\"operation_type\":\"difference\","
    "\"formula\":\"5829 - 5735\",\"operands\":["
    "{\"name\":\"2015 net revenue\",\"role\":\"current\",\"value\":5829,\"unit\":\"usd\",\"scale\":\"million\",\"period\":\"2015\",\"evidence_id\":\"chunk_2\",\"source_quote\":\"2015 net revenue | $ 5829\"},"
    "{\"name\":\"2014 net revenue\",\"role\":\"prior\",\"value\":5735,\"unit\":\"usd\",\"scale\":\"million\",\"period\":\"2014\",\"evidence_id\":\"chunk_2\",\"source_quote\":\"2014 net revenue | $ 5735\"}],"
    "\"evidence_ids\":[\"chunk_2\"],\"numeric_derivation\":\"5829 - 5735 = 94\",\"confidence\":0.93,"
    "\"abstain\":false,\"risk_flags\":[]}"
)

CONTRACT_RULES = (
    "Rules:\n"
    "- unit is the DIMENSION only (usd, percent, ratio, shares...); scale is the MAGNITUDE only "
    "(thousand, million, billion). Never combine them: for $5.8 million use unit=\"usd\", scale=\"million\". "
    "Never use \"usd_million\" or \"million\" as a unit.\n"
    "- Every operand must carry source_quote: the verbatim snippet (at most 15 tokens) copied from the "
    "cited evidence chunk that contains the operand value. Copy it exactly, including the number.\n"
    "- Every operand should carry role. Use numerator/denominator for ratio, margin, and return_rate; "
    "current/prior for growth or percentage_change; addend for sums; minuend/subtrahend for differences; "
    "value for lookup operands.\n"
    "- For change/growth/percentage_change questions spanning two years, set fiscal_period to the later "
    "year or \"Y1-Y2\", and give each operand its own period.\n"
    "- percentage_change is the relative change (a-b)/b expressed in percent; percentage_point_change is "
    "the arithmetic difference of two percentages. A margin moving from 30% to 32% is a 2 percentage_point_change "
    "and a 6.67 percentage_change - do not confuse them.\n"
    "- Abstain (abstain=true) if: any required operand value is absent from the evidence, the requested "
    "period is not present, or the unit/scale cannot be determined from the evidence.\n"
    "- evidence_ids and operand evidence_id values must reference only the supplied evidence IDs.\n"
    "- For qualitative or yes/no FinanceBench-style questions with no requested numeric calculation: set "
    "operation_type=\"qualitative\" or \"yes_no\", normalized_value=null, unit=null, scale=null, formula=null, "
    "operands=[], and cite evidence_ids for the supporting claim. Do not invent a numeric formula.\n"
    "- For numeric comparison questions: state the conclusion in answer, set normalized_value/unit/scale to "
    "the numeric metric that justifies the conclusion, and never use a year/date as normalized_value.\n"
    "- formula is REQUIRED whenever the answer is computed from more than one number. "
    "Qualitative/yes_no answers without a numeric calculation must use formula=null.\n"
    "- Set operation_type to the operation you actually performed to produce normalized_value, and set "
    "entity to the company exactly as the question names it.\n"
    "- Once you commit to an operation_type, compute with its canonical formula and do not improvise: "
    "sum=a+b+...; difference=minuend-subtrahend; percentage_change=(current-prior)/abs(prior)*100; "
    "percentage_point_change=current_percent-prior_percent; ratio/margin/return_rate=numerator/denominator; "
    "average=sum(values)/n. Pick the operation the QUESTION asks for, then bind operands to that formula's "
    "roles - a wrong operation choice cannot be repaired by correct arithmetic."
)


# JSON Schema used for NIM guided decoding (gen_mode=guided_json). Core fields
# typed and required; extra fields tolerated so the arbitrator/self-check
# variants can share it.
_OPERAND_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "value": {"type": ["number", "null"]},
        "unit": {"type": ["string", "null"]},
        "scale": {"type": ["string", "null"]},
        "period": {"type": ["string", "null"]},
        "role": {"type": ["string", "null"]},
        "evidence_id": {"type": "string"},
        "source_quote": {"type": "string"},
    },
    "required": ["value", "evidence_id", "source_quote"],
}

ANSWER_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "normalized_value": {"type": ["number", "null"]},
        "unit": {"type": ["string", "null"]},
        "scale": {"type": ["string", "null"]},
        "currency": {"type": ["string", "null"]},
        "fiscal_period": {"type": ["string", "null"]},
        "entity": {"type": ["string", "null"]},
        "operation_type": {"type": "string"},
        "formula": {"type": ["string", "null"]},
        "operands": {"type": "array", "items": _OPERAND_JSON_SCHEMA},
        "evidence_ids": {"type": "array", "items": {"type": "string"}},
        "numeric_derivation": {"type": ["string", "null"]},
        "confidence": {"type": "number"},
        "abstain": {"type": "boolean"},
        "risk_flags": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "answer",
        "normalized_value",
        "unit",
        "operation_type",
        "formula",
        "operands",
        "evidence_ids",
        "confidence",
        "abstain",
    ],
}

GEN_MODE_LADDER = ("guided_json", "json_object", "prompt_only")


def _gen_mode_extra(gen_mode: str) -> dict[str, Any] | None:
    if gen_mode == "guided_json":
        return {"nvext": {"guided_json": ANSWER_JSON_SCHEMA}}
    if gen_mode == "json_object":
        return {"response_format": {"type": "json_object"}}
    return None


def _gen_mode_unsupported(error: str | None) -> bool:
    """Heuristic: a 4xx mentioning the structured-output parameter means the
    endpoint does not support this gen mode - fall through the ladder."""
    if not error:
        return False
    text = str(error).lower()
    if "http 4" not in text:
        return False
    return any(
        token in text
        for token in ("nvext", "guided_json", "response_format", "unsupported", "unknown", "invalid")
    )


def chat_with_gen_modes(
    client: Any,
    *,
    model: str,
    messages: list[dict[str, str]],
    temperature: float,
    top_p: float,
    max_tokens: int,
    gen_modes: list[str] | tuple[str, ...] = GEN_MODE_LADDER,
    request_extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Guided-decoding ladder (plan E3): nvext.guided_json -> response_format
    json_object -> prompt-only. The mode that produced the row is logged as
    gen_mode; schema validity is reported per mode in evaluation.

    request_extra (R1 amendment, config key model_families.<f>.request_extra)
    adds fixed request fields such as chat_template_kwargs or logprobs. When it
    is None the payload, and so the response-cache key, is exactly as in June."""
    call: dict[str, Any] = {}
    for idx, gen_mode in enumerate(gen_modes):
        extra = _gen_mode_extra(gen_mode)
        if request_extra:
            extra = {**(extra or {}), **request_extra}
        call = client.chat(
            model=model,
            messages=messages,
            temperature=temperature,
            top_p=top_p,
            max_tokens=max_tokens,
            extra=extra,
        )
        call["gen_mode"] = gen_mode
        if request_extra:
            call["request_extra"] = request_extra
        if call.get("ok"):
            return call
        if idx + 1 < len(gen_modes) and _gen_mode_unsupported(call.get("error")):
            continue
        return call
    return call


def answerer_prompt(instance: dict[str, Any], evidence: list[dict[str, Any]], persona: str) -> list[dict[str, str]]:
    system = (
        "You are a financial document question-answering agent. Use ONLY the supplied evidence. "
        "Do not use outside knowledge. Do not invent missing values. "
        "For computed answers, cite the evidence for the operands; the final computed value does not need to appear verbatim if derived from cited operands. "
        "For lookup answers, cite the directly supported source value as one operand and set formula to null unless the question requires a calculation. "
        "Return exactly one JSON object and no extra text. Schema: "
        + ANSWER_SCHEMA_FIELDS
        + "\n\n"
        + CONTRACT_RULES
        + "\n\n"
        + ANSWER_EXEMPLAR
        + "\n\nConfidence must be between 0 and 1."
    )
    user = (
        f"Persona: {persona}\n\n"
        f"Question:\n{instance.get('question')}\n\n"
        f"Evidence:\n{format_evidence(evidence)}\n\n"
        "JSON only:"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def self_check_prompt(instance: dict[str, Any], evidence: list[dict[str, Any]], draft_answer: dict[str, Any]) -> list[dict[str, str]]:
    system = (
        "You are a financial QA verifier. Verify the draft against ONLY the supplied evidence. "
        "Do not use outside knowledge. Do not require the final computed value to appear in evidence if operands and formula are supported. "
        "For lookup answers, one cited operand/source value is sufficient. For computed answers, every formula operand must cite an evidence_id. "
        "Check value, unit/scale, fiscal period, entity, operation/formula, operand evidence support, cited evidence ID validity, and unsupported claims. "
        "Return exactly one JSON object: "
        "{\"value_check\":\"pass|fail|uncertain\",\"unit_check\":\"pass|fail|uncertain\",\"scale_check\":\"pass|fail|uncertain\","
        "\"period_check\":\"pass|fail|uncertain\",\"entity_check\":\"pass|fail|uncertain\",\"operation_check\":\"pass|fail|uncertain\","
        "\"operand_support_check\":\"pass|fail|uncertain\",\"evidence_check\":\"pass|fail|uncertain\",\"unsupported_claims\":[\"string\"],"
        "\"answer\":\"string\",\"normalized_value\":number|null,\"unit\":\"usd|eur|percent|bps|pp|shares|ratio|count|null\",\"scale\":\"ones|thousand|million|billion|null\",\"fiscal_period\":\"string|null\","
        "\"operation_type\":\"string|null\",\"formula\":\"string|null\",\"operands\":[{\"name\":\"string\",\"role\":\"numerator|denominator|current|prior|addend|subtrahend|value|null\",\"value\":number|null,\"unit\":\"string|null\",\"scale\":\"string|null\",\"period\":\"string|null\",\"evidence_id\":\"string\",\"source_quote\":\"string\"}],"
        "\"evidence_ids\":[\"string\"],\"numeric_derivation\":\"string|null\",\"confidence\":number,\"abstain\":boolean,\"revision_reason\":\"string\",\"risk_flags\":[\"string\"]}. "
        "unit is dimension only and scale is magnitude only; never use compound tokens like usd_million. "
        "Every operand must keep or gain a verbatim source_quote from its cited chunk. "
        "Use auditable fields only."
    )
    user = (
        f"Question:\n{instance.get('question')}\n\n"
        f"Evidence:\n{format_evidence(evidence)}\n\n"
        f"Draft answer JSON:\n{json.dumps(draft_answer, ensure_ascii=False)}\n\n"
        "JSON only:"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def arbitrator_prompt(
    instance: dict[str, Any],
    evidence: list[dict[str, Any]],
    answer_a: dict[str, Any],
    answer_b: dict[str, Any],
    conflict: dict[str, Any],
) -> list[dict[str, str]]:
    system = (
        "You are a financial QA arbitrator. You receive a question, supplied evidence, answer_a, and answer_b. "
        "Resolve using ONLY the supplied evidence. You may choose answer_a, choose answer_b, synthesize a corrected answer, or abstain. "
        "Re-verify the operands of BOTH answers against the evidence yourself; do not merely pick. "
        "Reject any answer whose operands you cannot locate in the evidence; if neither answer is supported, "
        "abstain or synthesize only from values you located. "
        "Do not reward the right number if units, period, operation, or operands are unsupported. "
        "For computed answers, evidence support means operands are supported and formula is valid. "
        "For lookup answers, one cited operand/source value is sufficient; do not invent a formula when no calculation is needed. "
        "Return exactly one JSON object: "
        "{\"selected_source\":\"answer_a|answer_b|synthesized|abstain\",\"answer\":\"string\",\"normalized_value\":number|null,"
        "\"unit\":\"usd|eur|percent|bps|pp|shares|ratio|count|null\","
        "\"scale\":\"ones|thousand|million|billion|null\",\"currency\":\"USD|null\",\"fiscal_period\":\"string|null\",\"entity\":\"string|null\","
        "\"operation_type\":\"lookup|sum|difference|ratio|margin|growth_rate|percentage_change|percentage_point_change|bps_change|average|comparison|return_rate|sum_or_lookup|qualitative|yes_no|unknown\","
        "\"formula\":\"string|null\",\"operands\":[{\"name\":\"string\",\"role\":\"numerator|denominator|current|prior|addend|subtrahend|value|null\",\"value\":number|null,\"unit\":\"string|null\",\"scale\":\"string|null\",\"period\":\"string|null\",\"evidence_id\":\"string\",\"source_quote\":\"string\"}],"
        "\"evidence_ids\":[\"string\"],\"numeric_derivation\":\"short formula only\",\"confidence\":number,\"abstain\":boolean,"
        "\"arbitration_reason\":\"string\",\"rejected_answer_reasons\":{\"answer_a\":[\"string\"],\"answer_b\":[\"string\"]},\"risk_flags\":[\"string\"]}. "
        "unit is dimension only and scale is magnitude only; never use compound tokens like usd_million. "
        "Use auditable fields only."
    )
    user = (
        f"Question:\n{instance.get('question')}\n\n"
        f"Evidence:\n{format_evidence(evidence)}\n\n"
        f"Answer A:\n{json.dumps(answer_a, ensure_ascii=False)}\n\n"
        f"Answer B:\n{json.dumps(answer_b, ensure_ascii=False)}\n\n"
        f"Conflict features:\n{json.dumps(conflict, ensure_ascii=False)}\n\n"
        "JSON only:"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def compute_conflict(
    answer_a: dict[str, Any],
    answer_b: dict[str, Any],
    thresholds: dict[str, float],
    evidence: list[dict[str, Any]] | None = None,
    question: str = "",
) -> dict[str, Any]:
    features = compute_conflict_features(
        answer_a, answer_b, thresholds, evidence=evidence, question=question
    )
    row = to_dict(features)
    row["decision"] = "major_conflict_arbitrate" if features.should_arbitrate else "no_conflict_accept"
    row["reasons"] = list(features.triggered_rules)
    return row


def choose_non_arbitrated_answer(
    answer_a: dict[str, Any],
    answer_b: dict[str, Any],
    evidence: list[dict[str, Any]] | None = None,
    question: str = "",
) -> dict[str, Any]:
    """S8b deterministic selection when not escalating (v6 section 3).

    Rule order: (0) non-abstaining beats abstaining; (1) schema-valid beats
    invalid; (2) automatic-evidence-supported beats unsupported; (3) higher
    verbalized confidence - LAST resort, it is poorly calibrated; (4) answer A.
    The rule that fired is recorded on the returned answer as
    _selection_rule_fired for per-row logging.
    """

    def _pick(answer: dict[str, Any], rule: str) -> dict[str, Any]:
        chosen = dict(answer)
        chosen["_selection_rule_fired"] = rule
        return chosen

    abstain_a = bool(answer_a.get("abstain"))
    abstain_b = bool(answer_b.get("abstain"))
    if abstain_a != abstain_b:
        return _pick(answer_b if abstain_a else answer_a, "non_abstaining")

    # NOTE (v7 freeze): the S8b non-arbitrated baseline deliberately does NOT
    # branch on answer_valid_for_acceptance. choose_non_arbitrated_answer is the
    # baseline that the counterfactual gate's RESCUE/HARM labels are measured
    # against, so it must use only the frozen, certified signals (abstention ->
    # schema validity -> operand-grounded support -> confidence). Acceptance
    # validity is an UNCERTIFIED deterministic-recompute heuristic; an
    # acceptance-"invalid" answer can still carry the correct value, so letting
    # it pick or force-abstain here would fabricate rescues and contaminate the
    # gate fit. Acceptance is still computed and logged as a diagnostic, and a
    # both-candidates-invalid pair still raises human_review_recommended in the
    # runner - it just does not alter the selection or the emitted answer.
    valid_a = answer_a.get("schema_valid")
    valid_b = answer_b.get("schema_valid")
    if valid_a is not None and valid_b is not None and bool(valid_a) != bool(valid_b):
        return _pick(answer_a if valid_a else answer_b, "schema_valid")

    if evidence:
        try:
            from confab.provenance import evidence_support_score

            supported_a = bool(
                evidence_support_score(answer_a, evidence, question)["evidence_supported"]
            )
            supported_b = bool(
                evidence_support_score(answer_b, evidence, question)["evidence_supported"]
            )
            if supported_a != supported_b:
                return _pick(answer_a if supported_a else answer_b, "evidence_supported")
        except Exception:  # noqa: BLE001 - selection must never crash a run
            pass

    conf_a = answer_confidence(answer_a)
    conf_b = answer_confidence(answer_b)
    if conf_a != conf_b:
        return _pick(answer_a if conf_a > conf_b else answer_b, "confidence")
    return _pick(answer_a, "answer_a_default")


def automatic_answer_correct(pred: Any, gold: Any, tolerance: float = 0.01) -> bool:
    return automatic_value_correct(pred, gold, tolerance=tolerance)


def automatic_numeric_correct(pred: Any, gold: Any, tolerance: float = 0.01) -> bool | None:
    nums_g = extract_numbers(gold)
    if not nums_g:
        return None
    nums_p = extract_numbers(pred)
    if not nums_p:
        return False
    for x in nums_p:
        for y in nums_g:
            denom = max(abs(y), 1e-9)
            if abs(x - y) / denom <= tolerance:
                return True
    return False


def aggregate_usage(calls: list[dict[str, Any]]) -> dict[str, Any]:
    prompt_tokens = 0
    completion_tokens = 0
    total_tokens = 0
    latency_s = 0.0
    for call in calls:
        usage = call.get("usage") or {}
        prompt = usage.get("prompt_tokens")
        completion = usage.get("completion_tokens")
        total = usage.get("total_tokens")
        if prompt is None or completion is None:
            prompt = token_estimate(call.get("prompt_text", ""))
            completion = token_estimate(call.get("response_text", ""))
            total = prompt + completion
        prompt_tokens += int(prompt or 0)
        completion_tokens += int(completion or 0)
        total_tokens += int(total or 0)
        latency_s += float(call.get("latency_s", 0.0) or 0.0)
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "latency_s": round(latency_s, 3),
        "num_calls": len(calls),
    }


def bootstrap_ci(values: list[float], reps: int = 1000, seed: int = 13) -> tuple[float | None, float | None]:
    if not values:
        return None, None
    if len(values) == 1:
        return values[0], values[0]
    rng = random.Random(seed)
    means = []
    for _ in range(reps):
        sample = [values[rng.randrange(len(values))] for _ in values]
        means.append(sum(sample) / len(sample))
    means.sort()
    lo = means[int(0.025 * (len(means) - 1))]
    hi = means[int(0.975 * (len(means) - 1))]
    return lo, hi


def mean(values: list[float]) -> float | None:
    return statistics.mean(values) if values else None


def _load_key_file(path: str | Path | None, seen: set[str]) -> list[tuple[str, str]]:
    if not path:
        return []
    key_path = Path(path)
    keys: list[tuple[str, str]] = []
    with key_path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            value = line.strip()
            if not value or value.startswith("#"):
                continue
            if "#" in value:
                value = value.split("#", 1)[0].strip()
            if value and value not in seen:
                seen.add(value)
                keys.append((f"keyfile_{len(keys) + 1}", value))
    return keys


def load_api_keys(
    extra_names: list[str] | None = None,
    *,
    key_file: str | Path | None = None,
    include_environment: bool = True,
) -> list[tuple[str, str]]:
    names: list[str] = []
    if extra_names:
        names.extend(extra_names)
    names.extend(["NVIDIA_API_KEY", "NVIDIA_API_KEY_1", "NVIDIA_API_KEY_2"])
    names.extend(f"NVIDIA_API_KEY_A{i}" for i in range(1, 11))
    names.extend(f"NVIDIA_API_KEY_B{i}" for i in range(1, 11))
    keys: list[tuple[str, str]] = []
    seen: set[str] = set()
    keys.extend(_load_key_file(key_file, seen))
    if not include_environment:
        return keys
    multi = os.environ.get("NVIDIA_API_KEYS", "")
    for idx, key in enumerate([k.strip() for k in multi.split(",") if k.strip()], start=1):
        if key not in seen:
            seen.add(key)
            keys.append((f"NVIDIA_API_KEYS_{idx}", key))
    for name in names:
        value = os.environ.get(name)
        if value and value not in seen:
            seen.add(value)
            keys.append((name, value))
    try:
        from kaggle_secrets import UserSecretsClient  # type: ignore
    except Exception:
        UserSecretsClient = None  # type: ignore
    if UserSecretsClient is not None:
        try:
            client = UserSecretsClient()
            for name in names:
                try:
                    value = client.get_secret(name)
                except Exception:
                    value = None
                if value and value not in seen:
                    seen.add(value)
                    keys.append((name, value))
        except Exception:
            pass
    return keys


_LOGPROB_FIELD_RES = {
    "answer": re.compile(r'"answer"\s*:\s*("(?:[^"\\]|\\.)*")'),
    "normalized_value": re.compile(r'"normalized_value"\s*:\s*(-?[0-9][0-9.eE+-]*|null)'),
}


def summarize_logprobs(logprobs: Any) -> dict[str, Any] | None:
    """Compact token log-probability summary of one completion (section 8 item 11).

    Only present when the request asked for logprobs and the endpoint returned
    them; June rows never did, so their records are unchanged. Spans are found
    on the concatenated token text, so offsets are consistent with the tokens.
    """
    items = logprobs.get("content") if isinstance(logprobs, dict) else None
    if not items:
        return None
    toks: list[tuple[str, float]] = []
    for item in items:
        if isinstance(item, dict) and item.get("logprob") is not None:
            try:
                toks.append((str(item.get("token") or ""), float(item["logprob"])))
            except (TypeError, ValueError):
                continue
    if not toks:
        return None
    lps = [lp for _, lp in toks]
    out: dict[str, Any] = {
        "n_tokens": len(lps),
        "mean": round(sum(lps) / len(lps), 6),
        "min": round(min(lps), 6),
        "sum": round(sum(lps), 6),
    }
    text = "".join(tok for tok, _ in toks)
    for field, pattern in _LOGPROB_FIELD_RES.items():
        match = pattern.search(text)
        if not match:
            continue
        start, end = match.span(1)
        span: list[float] = []
        pos = 0
        for tok, lp in toks:
            tok_end = pos + len(tok)
            if tok_end > start and pos < end:
                span.append(lp)
            pos = tok_end
        if span:
            out[f"{field}_n_tokens"] = len(span)
            out[f"{field}_mean"] = round(sum(span) / len(span), 6)
            out[f"{field}_min"] = round(min(span), 6)
            out[f"{field}_sum"] = round(sum(span), 6)
    return out


@dataclass
class NimClient:
    base_url: str
    keys: list[tuple[str, str]]
    timeout: int = 900
    retries: int = 2
    retry_sleep: float = 20.0
    cursor: int = 0
    pool: Any = None  # confab.keypool.KeyPool; optional, enables per-key budgets/cooldowns
    acquire_timeout_s: float = 3600.0  # a task waits for a free key rather than failing (D22 iv)
    cache: Any = None  # confab.keypool.ResponseCache; optional, sha256 response cache

    def _next_key(self) -> tuple[str, str]:
        if self.pool is not None:
            return self.pool.acquire(timeout=self.acquire_timeout_s)
        if not self.keys:
            raise RuntimeError("No NVIDIA API key found. Set NVIDIA_API_KEY or Kaggle secrets.")
        item = self.keys[self.cursor % len(self.keys)]
        self.cursor += 1
        return item

    def _report(self, key_name: str, *, ok: bool, status: int | None = None) -> None:
        if self.pool is not None:
            self.pool.report(key_name, ok=ok, status=status)

    def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float,
        top_p: float,
        max_tokens: int,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prompt_text = "\n\n".join(m.get("content", "") for m in messages)
        cache_id = None
        if self.cache is not None:
            from confab.keypool import cache_key as _cache_key

            cache_id = _cache_key(
                model,
                messages,
                {"temperature": temperature, "top_p": top_p, "max_tokens": max_tokens},
                extra,
            )
            cached = self.cache.get(cache_id)
            if cached is not None:
                cached.update(
                    {
                        "latency_s": 0.0,
                        "key_name": "cache",
                        "error": None,
                        "prompt_text": prompt_text,
                    }
                )
                return cached
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if extra:
            payload.update(extra)
        request_text = json.dumps(payload, ensure_ascii=False)
        started = time.time()
        retryable = {408, 409, 425, 429, 500, 502, 503, 504}
        last_error = None
        # With a key pool, a rejected key (401/403) is disabled and the request moves
        # to another key without spending the retry budget; capped by the pool size.
        auth_skips_left = len(self.keys) if self.pool is not None else 0
        # With a pool, a 429 cools the key down and KeyPool.acquire blocks until one is
        # free, so a rate-limited request waits instead of failing (capped).
        rate_limit_skips_left = 4 * len(self.keys) if self.pool is not None else 0
        attempt = 0
        while attempt < self.retries + 1:
            attempt += 1
            key_name, api_key = self._next_key()
            req = urllib.request.Request(
                f"{self.base_url.rstrip('/')}/chat/completions",
                data=request_text.encode("utf-8"),
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as response:
                    data = json.loads(response.read().decode("utf-8"))
                choice = (data.get("choices") or [{}])[0]
                msg = choice.get("message") or {}
                content = msg.get("content") or ""
                reasoning = msg.get("reasoning_content") or ""
                self._report(key_name, ok=True)
                result = {
                    "ok": True,
                    "model": data.get("model", model),
                    "response_text": str(content).strip(),
                    "reasoning_content": str(reasoning).strip(),
                    "finish_reason": choice.get("finish_reason"),
                    "usage": data.get("usage", {}),
                    "latency_s": round(time.time() - started, 3),
                    "key_name": key_name,
                    "error": None,
                    "prompt_text": prompt_text,
                }
                lp_summary = summarize_logprobs(choice.get("logprobs"))
                if lp_summary is not None:
                    result["logprobs"] = lp_summary
                if self.cache is not None and cache_id is not None:
                    self.cache.put(cache_id, result)
                return result
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")
                last_error = f"HTTP {exc.code}: {body[:1000]}"
                self._report(key_name, ok=False, status=exc.code)
                if exc.code in (401, 403) and auth_skips_left > 0:
                    auth_skips_left -= 1
                    attempt -= 1
                    continue
                if exc.code == 429 and rate_limit_skips_left > 0:
                    rate_limit_skips_left -= 1
                    attempt -= 1
                    continue
                if exc.code in retryable and attempt <= self.retries:
                    if self.pool is None:
                        time.sleep(self.retry_sleep * attempt)
                    continue
                break
            except Exception as exc:
                last_error = repr(exc)
                self._report(key_name, ok=False, status=None)
                if attempt <= self.retries:
                    if self.pool is None:
                        time.sleep(self.retry_sleep * attempt)
                    continue
                break
        return {
            "ok": False,
            "model": model,
            "response_text": "",
            "reasoning_content": "",
            "finish_reason": None,
            "usage": {},
            "latency_s": round(time.time() - started, 3),
            "key_name": None,
            "error": last_error,
            "prompt_text": prompt_text,
        }
