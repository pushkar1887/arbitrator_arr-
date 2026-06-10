from __future__ import annotations

import re
import math
from collections import Counter
from typing import Any

from .finance import extract_amounts, extract_years
from .schemas import EvidenceItem


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9$%.]+", str(text or "").lower())


QUERY_EXPANSIONS = {
    "revenue": ["sales", "net sales", "total revenue"],
    "income": ["earnings", "profit"],
    "margin": ["percentage", "ratio"],
    "capex": ["capital expenditures", "capital expenditure"],
    "cash": ["cash equivalents", "liquidity"],
    "debt": ["borrowings", "notes payable"],
}

FINQA_QUERY_EXPANSIONS = {
    "total": ["sum", "combined", "aggregate"],
    "combined": ["sum", "total"],
    "contingent": ["contingent consideration", "contingent payments", "expected payments", "former shareholders", "fda approval"],
    "impella": ["former shareholders", "fda approval", "contingent payments"],
    "rent": ["rent expense", "lease", "lease expense"],
    "lease": ["rent", "lease termination", "lease expense"],
    "amortization": ["amortization rate", "trademarks", "intangible assets"],
    "severance": ["severance and related charges", "restructuring expense"],
    "termination": ["lease termination costs", "restructuring expense"],
    "pension": ["retiree medical", "benefit payments"],
    "percentage": ["percent", "ratio"],
    "percent": ["percentage", "ratio"],
    "million": ["millions", "in millions"],
    "millions": ["million", "in millions"],
}

STOP_TERMS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "be",
    "for",
    "from",
    "in",
    "is",
    "of",
    "on",
    "or",
    "the",
    "to",
    "was",
    "were",
    "what",
    "which",
}


def expand_query_terms(question: str, *, finance_aware: bool = False) -> list[str]:
    terms = tokenize(question)
    expanded = list(terms)
    text = " ".join(terms)
    for trigger, additions in QUERY_EXPANSIONS.items():
        if trigger in text:
            expanded.extend(tokenize(" ".join(additions)))
    if finance_aware:
        for trigger, additions in FINQA_QUERY_EXPANSIONS.items():
            if trigger in text:
                expanded.extend(tokenize(" ".join(additions)))
        if any(term in terms for term in {"total", "sum", "combined"}):
            expanded.extend(["sum", "combined", "total"])
        if any(term in terms for term in {"difference", "increase", "decrease"}):
            expanded.extend(["difference", "change"])
        if any(term in terms for term in {"ratio", "percentage", "percent"}):
            expanded.extend(["ratio", "percentage", "percent"])
        expanded.extend(re.findall(r"\b(?:20\d{2}|19\d{2})\b", str(question or "")))
    return expanded


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> list[str]:
    words = str(text or "").split()
    chunks: list[str] = []
    step = max(1, chunk_size - overlap)
    for start in range(0, len(words), step):
        chunk = " ".join(words[start : start + chunk_size]).strip()
        if chunk:
            chunks.append(chunk)
    return chunks


def _is_table_line(line: str) -> bool:
    return line.count("|") >= 2


def _split_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", cell.replace(" ", "")) for cell in cells if cell)


def _unit_from_text(text: str) -> str | None:
    match = re.search(r"\b(?:amounts?\s+)?(?:in|unit:)\s+(millions?|billions?|thousands?|percent|bps|basis points)\b", text, re.I)
    return match.group(1).lower() if match else None


def _nearest_section(lines: list[str], table_start: int) -> str:
    for idx in range(table_start - 1, max(-1, table_start - 6), -1):
        candidate = lines[idx].strip()
        if candidate and not _is_table_line(candidate) and not _unit_from_text(candidate):
            return candidate
    return "unknown"


def _nearby_text(lines: list[str], start: int, end: int, window: int = 3) -> str:
    nearby: list[str] = []
    for idx in range(max(0, start - window), min(len(lines), end + window)):
        line = lines[idx].strip()
        if line and not _is_table_line(line):
            nearby.append(line)
    return " ".join(nearby[:6])


def table_aware_chunks(text: str) -> list[dict[str, Any]]:
    lines = str(text or "").splitlines()
    chunks: list[dict[str, Any]] = []
    table_idx = 0
    idx = 0
    while idx < len(lines):
        if not _is_table_line(lines[idx]):
            idx += 1
            continue
        start = idx
        table_lines: list[str] = []
        while idx < len(lines) and _is_table_line(lines[idx]):
            table_lines.append(lines[idx])
            idx += 1
        rows = [_split_cells(line) for line in table_lines]
        rows = [row for row in rows if row and not _is_separator_row(row)]
        if len(rows) < 2:
            continue
        table_idx += 1
        header = rows[0]
        section = _nearest_section(lines, start)
        table_title = section
        unit_context = " ".join(lines[max(0, start - 5) : min(len(lines), idx + 2)])
        unit = _unit_from_text(unit_context)
        nearby = _nearby_text(lines, start, idx)
        for row_idx, row in enumerate(rows[1:], start=1):
            row_label = row[0] if row else ""
            values = row[1:] if len(row) > 1 else []
            chunk_lines = [
                "[table_row]",
                f"section: {section}",
                f"table_title: {table_title}",
                f"unit: {unit or 'unknown'}",
                f"columns: {' | '.join(header)}",
                f"row_label: {row_label}",
                f"row: {row_label}",
                f"values: {' | '.join(values)}",
                f"nearby_text: {nearby}",
            ]
            chunks.append(
                {
                    "evidence_id": f"table_{table_idx:03d}_row_{row_idx:03d}",
                    "text": "\n".join(chunk_lines),
                    "metadata": {
                        "chunk_type": "table_row",
                        "table_index": table_idx,
                        "row_index": row_idx,
                        "section": section,
                        "table_title": table_title,
                        "unit": unit,
                        "columns": header,
                        "row_label": row_label,
                        "values": values,
                        "nearby_text": nearby,
                    },
                }
            )
    return chunks


def _query_content_terms(question: str) -> list[str]:
    return [
        term
        for term in expand_query_terms(question, finance_aware=True)
        if len(term) > 2 and term not in STOP_TERMS and not re.fullmatch(r"\d+(?:\.\d+)?%?", term)
    ]


def question_coverage_score(question: str, evidence_texts: list[str]) -> float:
    unique_terms = sorted(set(_query_content_terms(question)))
    if not unique_terms:
        return 0.0
    selected_text = " ".join(evidence_texts).lower()
    matched = sum(1 for term in unique_terms if term in selected_text)
    return matched / len(unique_terms)


def retrieval_diagnostics(question: str, evidence_texts: list[str]) -> dict[str, Any]:
    selected_text = " ".join(evidence_texts).lower()
    terms = sorted(set(_query_content_terms(question)))
    line_terms = [term for term in terms if term not in {"sum", "total", "combined", "aggregate", "difference", "change", "ratio", "percent", "percentage"}]
    line_matches = sum(1 for term in line_terms if term in selected_text)
    years = re.findall(r"\b(?:20\d{2}|19\d{2})\b", str(question or ""))
    unit_terms = [term for term in {"million", "millions", "billion", "billions", "thousand", "thousands", "percent", "percentage", "bps"} if term in tokenize(question)]
    numeric_density = len(extract_amounts(selected_text))
    return {
        "line_item_coverage": (line_matches / len(line_terms)) if line_terms else 1.0,
        "unit_coverage": True if not unit_terms else any(term in selected_text for term in unit_terms),
        "year_coverage": True if not years else all(year in selected_text for year in years),
        "numeric_density": numeric_density,
        "operand_coverage_estimate": min(1.0, numeric_density / 2.0) if any(term in terms for term in {"sum", "total", "difference", "ratio", "percentage", "percent"}) else min(1.0, numeric_density),
        "question_coverage_score": question_coverage_score(question, evidence_texts),
    }


def _chunk_usefulness(question: str, text: str, *, table_component: bool) -> float:
    diag = retrieval_diagnostics(question, [text])
    score = 0.0
    score += 0.8 * float(diag["line_item_coverage"])
    score += 0.5 if diag["year_coverage"] else 0.0
    score += 0.5 if diag["unit_coverage"] else 0.0
    score += 0.4 * min(1.0, float(diag["numeric_density"]) / 4.0)
    score += 0.6 if table_component and "columns:" in text.lower() else 0.0
    if not extract_amounts(text):
        score -= 0.8
    if any(bad in text.lower() for bad in ["common stock", "executive", "forward-looking", "tax carry"]):
        score -= 0.2
    return score


def _table_specific_fit(question: str, table_items: list[EvidenceItem]) -> float:
    terms = sorted(set(_query_content_terms(question)))
    if not terms or not table_items:
        return 0.0
    best = 0.0
    for item in table_items:
        metadata = item.metadata or {}
        core = " ".join(
            [
                str(metadata.get("section") or ""),
                str(metadata.get("table_title") or ""),
                str(metadata.get("unit") or ""),
                " ".join(str(v) for v in metadata.get("columns") or []),
                str(metadata.get("row_label") or ""),
                " ".join(str(v) for v in metadata.get("values") or []),
            ]
        ).lower()
        matched = sum(1 for term in terms if term in core)
        best = max(best, matched / len(terms))
    return best


class BM25LikeRetriever:
    def __init__(self, chunk_size: int = 900, overlap: int = 150, k1: float = 1.2, b: float = 0.75):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.k1 = k1
        self.b = b

    def retrieve(self, question: str, context: str, top_k: int = 5) -> list[EvidenceItem]:
        chunks = chunk_text(context, self.chunk_size, self.overlap)
        if not chunks:
            return []
        doc_tokens = [tokenize(chunk) for chunk in chunks]
        avgdl = sum(len(tokens) for tokens in doc_tokens) / max(1, len(doc_tokens))
        df: Counter[str] = Counter()
        for tokens in doc_tokens:
            df.update(set(tokens))
        q_terms = expand_query_terms(question)
        scored: list[tuple[float, int, str]] = []
        for idx, tokens in enumerate(doc_tokens, start=1):
            tf = Counter(tokens)
            score = 0.0
            dl = len(tokens)
            for term in q_terms:
                if not tf[term]:
                    continue
                idf = math.log(1 + (len(chunks) - df[term] + 0.5) / (df[term] + 0.5))
                denom = tf[term] + self.k1 * (1 - self.b + self.b * dl / max(avgdl, 1e-9))
                score += idf * (tf[term] * (self.k1 + 1)) / denom
            chunk = chunks[idx - 1]
            scored.append((score, idx, chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            EvidenceItem(
                evidence_id=f"chunk_{idx}",
                text=chunk,
                source="retrieved_bm25",
                score=float(score),
                is_gold=False,
                metadata={
                    "chunk_index": idx,
                    "chunk_type": "table_or_text" if "|" in chunk or re.search(r"\b\d{4}\b", chunk) else "text",
                    "years": extract_years(chunk),
                    "amounts": extract_amounts(chunk)[:12],
                    "token_count": len(tokenize(chunk)),
                    "query_expansion_terms": q_terms,
                },
            )
            for score, idx, chunk in scored[:top_k]
        ]


class TableAwareBM25Retriever(BM25LikeRetriever):
    source = "retrieved_bm25_table"

    def __init__(self, chunk_size: int = 900, overlap: int = 150, k1: float = 1.2, b: float = 0.75):
        super().__init__(chunk_size=chunk_size, overlap=overlap, k1=k1, b=b)
        self.last_diagnostics: dict[str, Any] = {}

    def _candidate_chunks(self, context: str) -> list[dict[str, Any]]:
        table_chunks = table_aware_chunks(context)
        if table_chunks:
            return table_chunks
        return [
            {
                "evidence_id": f"chunk_{idx}",
                "text": chunk,
                "metadata": {"chunk_index": idx, "chunk_type": "text_fallback"},
            }
            for idx, chunk in enumerate(chunk_text(context, self.chunk_size, self.overlap), start=1)
        ]

    def _rank_table(self, question: str, candidates: list[dict[str, Any]], top_k: int) -> list[EvidenceItem]:
        if not candidates:
            return []
        doc_tokens = [tokenize(str(candidate["text"])) for candidate in candidates]
        avgdl = sum(len(tokens) for tokens in doc_tokens) / max(1, len(doc_tokens))
        df: Counter[str] = Counter()
        for tokens in doc_tokens:
            df.update(set(tokens))
        q_terms = expand_query_terms(question, finance_aware=True)
        scored: list[tuple[float, int, dict[str, Any]]] = []
        for idx, (candidate, tokens) in enumerate(zip(candidates, doc_tokens), start=1):
            tf = Counter(tokens)
            score = 0.0
            dl = len(tokens)
            for term in q_terms:
                if not tf[term]:
                    continue
                idf = math.log(1 + (len(candidates) - df[term] + 0.5) / (df[term] + 0.5))
                denom = tf[term] + self.k1 * (1 - self.b + self.b * dl / max(avgdl, 1e-9))
                score += idf * (tf[term] * (self.k1 + 1)) / denom
            scored.append((score, idx, candidate))
        scored.sort(key=lambda item: item[0], reverse=True)
        evidence: list[EvidenceItem] = []
        for score, _, candidate in scored[:top_k]:
            text = str(candidate["text"])
            metadata = dict(candidate.get("metadata") or {})
            metadata.update(
                {
                    "retrieval_component": "table_bm25",
                    "years": extract_years(text),
                    "amounts": extract_amounts(text)[:12],
                    "token_count": len(tokenize(text)),
                    "query_expansion_terms": q_terms,
                }
            )
            evidence.append(
                EvidenceItem(
                    evidence_id=str(candidate["evidence_id"]),
                    text=text,
                    source=self.source,
                    score=float(score),
                    is_gold=False,
                    metadata=metadata,
                )
            )
        return evidence

    def _old_rank(self, question: str, context: str, top_k: int) -> list[EvidenceItem]:
        old = BM25LikeRetriever(chunk_size=self.chunk_size, overlap=self.overlap, k1=self.k1, b=self.b)
        evidence = old.retrieve(question, context, top_k=top_k)
        out: list[EvidenceItem] = []
        for item in evidence:
            metadata = dict(item.metadata)
            metadata["retrieval_component"] = "old_bm25"
            metadata["original_source"] = item.source
            out.append(
                EvidenceItem(
                    evidence_id=item.evidence_id,
                    text=item.text,
                    source=self.source,
                    score=item.score,
                    is_gold=False,
                    doc_id=item.doc_id,
                    page=item.page,
                    metadata=metadata,
                )
            )
        return out

    def _fused_rank(self, question: str, old: list[EvidenceItem], table: list[EvidenceItem]) -> list[EvidenceItem]:
        by_key: dict[tuple[str, str], EvidenceItem] = {}
        scores: dict[tuple[str, str], float] = Counter()
        for rank, item in enumerate(old, start=1):
            key = (item.metadata.get("retrieval_component", "old_bm25"), item.evidence_id)
            by_key[key] = item
            scores[key] += 1.0 / (60.0 + rank)
        for rank, item in enumerate(table, start=1):
            key = (item.metadata.get("retrieval_component", "table_bm25"), item.evidence_id)
            by_key[key] = item
            scores[key] += 1.0 / (60.0 + rank)
        for key, item in by_key.items():
            component = str(item.metadata.get("retrieval_component"))
            scores[key] += _chunk_usefulness(question, item.text, table_component=component == "table_bm25")
        ranked = sorted(by_key, key=lambda key: scores[key], reverse=True)
        fused: list[EvidenceItem] = []
        for key in ranked:
            item = by_key[key]
            metadata = dict(item.metadata)
            metadata["rrf_usefulness_score"] = float(scores[key])
            fused.append(
                EvidenceItem(
                    evidence_id=item.evidence_id,
                    text=item.text,
                    source=self.source,
                    score=float(scores[key]),
                    is_gold=False,
                    doc_id=item.doc_id,
                    page=item.page,
                    metadata=metadata,
                )
            )
        return fused

    def _hybrid_select(self, question: str, old: list[EvidenceItem], table: list[EvidenceItem], top_k: int) -> tuple[list[EvidenceItem], str]:
        old_diag = retrieval_diagnostics(question, [item.text for item in old[:top_k]])
        table_diag = retrieval_diagnostics(question, [item.text for item in table[:top_k]])
        old_cov = float(old_diag["line_item_coverage"]) + float(old_diag["operand_coverage_estimate"]) + (0.5 if old_diag["unit_coverage"] else 0.0)
        table_cov = float(table_diag["line_item_coverage"]) + float(table_diag["operand_coverage_estimate"]) + (0.5 if table_diag["unit_coverage"] else 0.0)
        table_fit = _table_specific_fit(question, table[:top_k])
        if table and (table_cov + 0.25 < old_cov or (table_fit < 0.25 and int(old_diag["numeric_density"]) >= 2)):
            return old[:top_k], "old_bm25_fallback"
        fused = self._fused_rank(question, old, table)
        selected: list[EvidenceItem] = []
        # Force both evidence families into the packed context when both are viable.
        for item in old[:3] + table[:3] + fused:
            key = (item.metadata.get("retrieval_component"), item.evidence_id)
            if any((seen.metadata.get("retrieval_component"), seen.evidence_id) == key for seen in selected):
                continue
            selected.append(item)
            if len(selected) >= top_k:
                break
        selected.sort(key=lambda item: float(item.score or 0.0), reverse=True)
        return selected[:top_k], "hybrid_rrf"

    def retrieve(self, question: str, context: str, top_k: int = 5) -> list[EvidenceItem]:
        evidence, diagnostics = self.retrieve_with_diagnostics(question, context, top_k=top_k, dynamic_top_k_max=top_k)
        self.last_diagnostics = {
            **diagnostics,
            "dynamic_top_k_triggered": False,
        }
        return evidence

    def retrieve_with_diagnostics(
        self,
        question: str,
        context: str,
        top_k: int = 5,
        *,
        dynamic_top_k_max: int = 10,
        dynamic_top_k_min_coverage: float = 0.55,
    ) -> tuple[list[EvidenceItem], dict[str, Any]]:
        candidates = self._candidate_chunks(context)
        old_rank = self._old_rank(question, context, max(top_k, dynamic_top_k_max))
        table_rank = self._rank_table(question, candidates, max(top_k, dynamic_top_k_max))
        evidence, policy = self._hybrid_select(question, old_rank, table_rank, top_k)
        coverage = question_coverage_score(question, [item.text for item in evidence])
        top_k_used = top_k
        triggered = False
        diag = retrieval_diagnostics(question, [item.text for item in evidence])
        if (
            dynamic_top_k_max > top_k
            and (
                coverage < dynamic_top_k_min_coverage
                or float(diag["line_item_coverage"]) < 0.45
                or not bool(diag["unit_coverage"])
                or int(diag["numeric_density"]) < 2
            )
        ):
            evidence, policy = self._hybrid_select(question, old_rank, table_rank, dynamic_top_k_max)
            top_k_used = dynamic_top_k_max
            triggered = True
            coverage = question_coverage_score(question, [item.text for item in evidence])
            diag = retrieval_diagnostics(question, [item.text for item in evidence])
        diagnostics = {
            "retriever_top_k_requested": top_k,
            "retriever_top_k_used": top_k_used,
            "dynamic_top_k_triggered": triggered,
            "question_coverage_score": coverage,
            "line_item_coverage": diag["line_item_coverage"],
            "unit_coverage": diag["unit_coverage"],
            "year_coverage": diag["year_coverage"],
            "numeric_density": diag["numeric_density"],
            "operand_coverage_estimate": diag["operand_coverage_estimate"],
            "hybrid_selection_policy": policy,
            "old_bm25_coverage_score": retrieval_diagnostics(question, [item.text for item in old_rank[:top_k]])["question_coverage_score"],
            "table_bm25_coverage_score": retrieval_diagnostics(question, [item.text for item in table_rank[:top_k]])["question_coverage_score"],
            "candidate_chunk_count": len(candidates),
            "table_candidate_count": sum(1 for candidate in candidates if str((candidate.get("metadata") or {}).get("chunk_type")) == "table_row"),
        }
        self.last_diagnostics = diagnostics
        return evidence, diagnostics
