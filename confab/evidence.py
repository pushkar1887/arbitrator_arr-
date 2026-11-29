from __future__ import annotations

import re
from typing import Any

from .retrievers import BM25LikeRetriever, TableAwareBM25Retriever
from .schemas import EvidenceItem, EvidenceRegime


def _items(rows: list[dict[str, Any]], source: str, *, is_gold: bool) -> list[EvidenceItem]:
    out: list[EvidenceItem] = []
    for idx, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            row = {"text": str(row)}
        evidence_id = str(row.get("evidence_id") or row.get("id") or f"e{idx}")
        if not is_gold and evidence_id.startswith("gold_"):
            evidence_id = f"public_{idx}"
        out.append(
            EvidenceItem(
                evidence_id=evidence_id,
                text=str(row.get("text") or row.get("content") or row),
                source=source,
                score=row.get("score"),
                is_gold=is_gold,
                doc_id=row.get("doc_id"),
                page=row.get("page"),
                metadata={k: v for k, v in row.items() if k not in {"evidence_id", "id", "text", "content", "source", "score"}},
            )
        )
    return out


def select_evidence(
    instance: dict,
    regime: EvidenceRegime,
    retriever: BM25LikeRetriever | TableAwareBM25Retriever | None = None,
    top_k: int = 5,
    dynamic_top_k_max: int | None = None,
    dynamic_top_k_min_coverage: float = 0.55,
) -> tuple[list[EvidenceItem], bool]:
    if isinstance(regime, str):
        regime = EvidenceRegime(regime)

    if regime == EvidenceRegime.ORACLE_GOLD:
        evidence = _items(list(instance.get("gold_evidence") or instance.get("evidence") or []), "oracle_gold", is_gold=True)
        return evidence[:top_k], True

    if regime == EvidenceRegime.PRESELECTED_PUBLIC:
        evidence = _items(list(instance.get("preselected_evidence") or []), "preselected_public", is_gold=False)
        return evidence[:top_k], False

    if regime == EvidenceRegime.RETRIEVED_BM25:
        retriever = retriever or BM25LikeRetriever()
        context = str(instance.get("context", ""))
        if not context.strip():
            raise ValueError("retrieved_bm25 requires non-empty public context; do not use gold evidence as retrieval context")
        evidence = retriever.retrieve(
            question=str(instance.get("question", "")),
            context=context,
            top_k=top_k,
        )
        for item in evidence:
            if item.evidence_id.startswith("gold_") or item.is_gold:
                raise ValueError("Retrieved evidence cannot use gold evidence ids.")
            item.is_gold = False
        return evidence, False

    if regime == EvidenceRegime.RETRIEVED_BM25_TABLE:
        retriever = retriever or TableAwareBM25Retriever()
        context = str(instance.get("context", ""))
        if not context.strip():
            raise ValueError("retrieved_bm25_table requires non-empty public context; do not use gold evidence as retrieval context")
        if isinstance(retriever, TableAwareBM25Retriever):
            evidence, _diagnostics = retriever.retrieve_with_diagnostics(
                question=str(instance.get("question", "")),
                context=context,
                top_k=top_k,
                dynamic_top_k_max=int(dynamic_top_k_max or max(top_k, 10)),
                dynamic_top_k_min_coverage=dynamic_top_k_min_coverage,
            )
        else:
            evidence = retriever.retrieve(question=str(instance.get("question", "")), context=context, top_k=top_k)
        for item in evidence:
            if item.evidence_id.startswith("gold_") or item.is_gold:
                raise ValueError("Retrieved evidence cannot use gold evidence ids.")
            item.is_gold = False
        return evidence, False

    if regime == EvidenceRegime.RETRIEVED_DENSE:
        raise NotImplementedError("retrieved_dense requires a real embedding backend before paper use")

    if regime == EvidenceRegime.NO_EVIDENCE:
        return [], False

    raise ValueError(f"Unsupported evidence regime: {regime}")


def evidence_items_to_dicts(evidence: list[EvidenceItem]) -> list[dict]:
    return [
        {
            "evidence_id": item.evidence_id,
            "text": item.text,
            "source": item.source,
            "score": item.score,
            "is_gold": item.is_gold,
            "doc_id": item.doc_id,
            "page": item.page,
            "metadata": item.metadata,
        }
        for item in evidence
    ]


def gold_recall_at_k(selected: list[dict[str, Any]], gold_evidence: list[dict[str, Any]], k: int | None = None) -> dict[str, Any]:
    """Offline diagnostic only. It must not be used as an online retrieval feature."""
    if k is not None:
        selected = selected[:k]
    selected_text = " ".join(str(row.get("text", "")).lower() for row in selected if isinstance(row, dict))
    gold_rows = [row for row in gold_evidence if isinstance(row, dict) and str(row.get("text", "")).strip()]
    if not gold_rows:
        return {"gold_evidence_n": 0, "gold_recall_at_k": None, "matched_gold_n": 0}
    matched = 0
    for row in gold_rows:
        gold_text = str(row.get("text", "")).lower().strip()
        if gold_text and (gold_text in selected_text or selected_text in gold_text):
            matched += 1
    return {
        "gold_evidence_n": len(gold_rows),
        "gold_recall_at_k": matched / len(gold_rows),
        "matched_gold_n": matched,
        "offline_diagnostic_only": True,
    }


def _diagnostic_terms_from_instance(instance: dict[str, Any]) -> list[str]:
    terms: list[str] = []
    # E0 path: precise operand literals from the gold program DSL (exclude
    # const_* and #k by construction). Fixes the pre-E0 bug where this read
    # instance["program"], a key the normalizer never wrote, so the diagnostic
    # silently returned 0.0 for every FinQA row.
    gold_operands = instance.get("gold_operands")
    if isinstance(gold_operands, dict):
        terms.extend(f"{value:g}" for value in gold_operands.get("operands") or [])
    metadata = instance.get("metadata") if isinstance(instance.get("metadata"), dict) else {}
    for key_source in (instance, metadata):
        for key in ("gold_program", "program", "qa", "gold_answer", "answer"):
            value = key_source.get(key)
            if isinstance(value, dict):
                value = " ".join(str(v) for v in value.values())
            elif isinstance(value, list):
                value = " ".join(str(v) for v in value)
            terms.extend(re.findall(r"[-+]?\d[\d,]*(?:\.\d+)?%?", str(value or "")))
    for row in list(instance.get("gold_evidence") or []):
        if isinstance(row, dict):
            text = str(row.get("text") or "")
            terms.extend(re.findall(r"[-+]?\d[\d,]*(?:\.\d+)?%?", text))
            terms.extend(re.findall(r"\b[a-zA-Z][a-zA-Z ]{4,}\b", text)[:3])
    cleaned: list[str] = []
    for term in terms:
        term = str(term).strip().lower().replace(",", "")
        if term and term not in cleaned:
            cleaned.append(term)
    return cleaned


def operand_coverage_score(selected: list[dict[str, Any]], instance: dict[str, Any]) -> dict[str, Any]:
    """Offline diagnostic only. Must not influence retrieval ranking or selection."""
    required = _diagnostic_terms_from_instance(instance)
    selected_text = " ".join(str(row.get("text", "")).lower() for row in selected if isinstance(row, dict)).replace(",", "")
    if not required:
        return {
            "operand_coverage_score": 0.0,
            "matched_required_terms": 0,
            "required_terms": 0,
            "offline_diagnostic_only": True,
        }
    matched = sum(1 for term in required if term in selected_text)
    return {
        "operand_coverage_score": matched / len(required),
        "matched_required_terms": matched,
        "required_terms": len(required),
        "offline_diagnostic_only": True,
    }
