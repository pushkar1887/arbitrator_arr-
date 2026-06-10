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
    from confab.evidence import evidence_items_to_dicts, gold_recall_at_k, operand_coverage_score, select_evidence as select_evidence_by_regime
    from confab.evaluators import automatic_value_correct
    from confab.finance import extract_amounts as finance_extract_amounts
    from confab.finance import infer_operation_type, infer_unit
    from confab.gating import compute_conflict as compute_conflict_features
    from confab.retrievers import BM25LikeRetriever, TableAwareBM25Retriever
    from confab.schemas import EvidenceRegime, to_dict, validate_answer_schema
except ImportError:  # pragma: no cover - supports package import from repo parent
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
    if not obj["schema_valid"]:
        obj["manual_required"] = True
    return obj


def schema_repair_prompt(
    messages: list[dict[str, str]],
    previous_response: dict[str, Any],
    schema_errors: list[str],
) -> list[dict[str, str]]:
    repair_instruction = (
        "Your previous response did not satisfy the required JSON schema.\n"
        "Return the same answer again, but include formula, operands, and evidence_id for each operand.\n"
        "Do not change the evidence source.\n"
        "For lookup answers, cite the single source value as one operand and set formula to null unless a calculation is needed.\n"
        "For computed answers, every operand used in formula must include value, unit, and evidence_id.\n"
        f"Schema errors: {json.dumps(schema_errors, ensure_ascii=False)}\n"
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


def answerer_prompt(instance: dict[str, Any], evidence: list[dict[str, Any]], persona: str) -> list[dict[str, str]]:
    system = (
        "You are a financial document question-answering agent. Use ONLY the supplied evidence. "
        "Do not use outside knowledge. Do not invent missing values. If the evidence is insufficient, set abstain=true. "
        "For computed answers, cite the evidence for the operands; the final computed value does not need to appear verbatim if derived from cited operands. "
        "For lookup answers, cite the directly supported source value as one operand and set formula to null unless the question requires a calculation. "
        "For computed answers, every operand used in formula must include value, unit, and evidence_id. "
        "Return exactly one JSON object and no extra text. Schema: "
        "{\"answer\":\"string\",\"normalized_value\":number|null,\"unit\":\"usd|percent|bps|shares|ratio|million|billion|thousand|usd_million|usd_billion|null\","
        "\"scale\":\"ones|thousand|million|billion|null\",\"currency\":\"USD|null\",\"fiscal_period\":\"string|null\",\"entity\":\"string|null\","
        "\"operation_type\":\"lookup|sum|difference|ratio|margin|growth_rate|percentage_change|percentage_point_change|bps_change|average|comparison|return_rate|sum_or_lookup|unknown\","
        "\"formula\":\"string|null\",\"operands\":[{\"name\":\"string\",\"value\":number|null,\"unit\":\"string|null\",\"scale\":\"string|null\",\"evidence_id\":\"string\"}],"
        "\"evidence_ids\":[\"string\"],\"numeric_derivation\":\"short formula only, no hidden reasoning\",\"confidence\":number,\"abstain\":boolean,\"risk_flags\":[\"string\"]}. "
        "Confidence must be between 0 and 1. Evidence IDs must be from the supplied evidence IDs. Every operand used in formula must have an evidence_id. "
        "If the question asks in millions, use unit=\"million\" or \"usd_million\" as appropriate."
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
        "\"answer\":\"string\",\"normalized_value\":number|null,\"unit\":\"string|null\",\"scale\":\"string|null\",\"fiscal_period\":\"string|null\","
        "\"operation_type\":\"string|null\",\"formula\":\"string|null\",\"operands\":[{\"name\":\"string\",\"value\":number|null,\"unit\":\"string|null\",\"scale\":\"string|null\",\"evidence_id\":\"string\"}],"
        "\"evidence_ids\":[\"string\"],\"numeric_derivation\":\"string|null\",\"confidence\":number,\"abstain\":boolean,\"revision_reason\":\"string\",\"risk_flags\":[\"string\"]}. "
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
        "Do not reward the right number if units, period, operation, or operands are unsupported. "
        "For computed answers, evidence support means operands are supported and formula is valid. "
        "For lookup answers, one cited operand/source value is sufficient; do not invent a formula when no calculation is needed. "
        "For computed answers, every formula operand must cite an evidence_id. "
        "Return exactly one JSON object: "
        "{\"selected_source\":\"answer_a|answer_b|synthesized|abstain\",\"answer\":\"string\",\"normalized_value\":number|null,"
        "\"unit\":\"usd|percent|bps|shares|ratio|million|billion|thousand|usd_million|usd_billion|null\","
        "\"scale\":\"ones|thousand|million|billion|null\",\"currency\":\"USD|null\",\"fiscal_period\":\"string|null\",\"entity\":\"string|null\","
        "\"operation_type\":\"lookup|sum|difference|ratio|margin|growth_rate|percentage_change|percentage_point_change|bps_change|average|comparison|return_rate|sum_or_lookup|unknown\","
        "\"formula\":\"string|null\",\"operands\":[{\"name\":\"string\",\"value\":number|null,\"unit\":\"string|null\",\"scale\":\"string|null\",\"evidence_id\":\"string\"}],"
        "\"evidence_ids\":[\"string\"],\"numeric_derivation\":\"short formula only\",\"confidence\":number,\"abstain\":boolean,"
        "\"arbitration_reason\":\"string\",\"rejected_answer_reasons\":{\"answer_a\":[\"string\"],\"answer_b\":[\"string\"]},\"risk_flags\":[\"string\"]}. "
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


def compute_conflict(answer_a: dict[str, Any], answer_b: dict[str, Any], thresholds: dict[str, float]) -> dict[str, Any]:
    features = compute_conflict_features(answer_a, answer_b, thresholds)
    row = to_dict(features)
    row["decision"] = "major_conflict_arbitrate" if features.should_arbitrate else "no_conflict_accept"
    row["reasons"] = list(features.triggered_rules)
    return row


def choose_non_arbitrated_answer(answer_a: dict[str, Any], answer_b: dict[str, Any]) -> dict[str, Any]:
    if bool(answer_a.get("abstain")) and not bool(answer_b.get("abstain")):
        return dict(answer_b)
    if bool(answer_b.get("abstain")) and not bool(answer_a.get("abstain")):
        return dict(answer_a)
    return dict(answer_a if answer_confidence(answer_a) >= answer_confidence(answer_b) else answer_b)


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


def load_api_keys(extra_names: list[str] | None = None) -> list[tuple[str, str]]:
    names: list[str] = []
    if extra_names:
        names.extend(extra_names)
    names.extend(["NVIDIA_API_KEY", "NVIDIA_API_KEY_1", "NVIDIA_API_KEY_2"])
    names.extend(f"NVIDIA_API_KEY_A{i}" for i in range(1, 11))
    names.extend(f"NVIDIA_API_KEY_B{i}" for i in range(1, 11))
    keys: list[tuple[str, str]] = []
    seen: set[str] = set()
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


@dataclass
class NimClient:
    base_url: str
    keys: list[tuple[str, str]]
    timeout: int = 900
    retries: int = 2
    retry_sleep: float = 20.0
    cursor: int = 0

    def _next_key(self) -> tuple[str, str]:
        if not self.keys:
            raise RuntimeError("No NVIDIA API key found. Set NVIDIA_API_KEY or Kaggle secrets.")
        item = self.keys[self.cursor % len(self.keys)]
        self.cursor += 1
        return item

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
        for attempt in range(1, self.retries + 2):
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
                return {
                    "ok": True,
                    "model": data.get("model", model),
                    "response_text": str(content).strip(),
                    "reasoning_content": str(reasoning).strip(),
                    "finish_reason": choice.get("finish_reason"),
                    "usage": data.get("usage", {}),
                    "latency_s": round(time.time() - started, 3),
                    "key_name": key_name,
                    "error": None,
                    "prompt_text": "\n\n".join(m.get("content", "") for m in messages),
                }
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")
                last_error = f"HTTP {exc.code}: {body[:1000]}"
                if exc.code in retryable and attempt <= self.retries:
                    time.sleep(self.retry_sleep * attempt)
                    continue
                break
            except Exception as exc:
                last_error = repr(exc)
                if attempt <= self.retries:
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
            "prompt_text": "\n\n".join(m.get("content", "") for m in messages),
        }
