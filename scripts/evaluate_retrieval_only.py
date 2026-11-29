"""E2 - offline retrieval adjudication (plan C14). Zero API cost.

Paired, per-instance comparison of retrieval variants on normalized FinQA rows
(E0 format: documents with stable line ids, gold_evidence from gold_inds,
gold_operands from the program DSL). Metrics, per variant at top-k:

  gold_inds_in_corpus_rate  - chunking loss: gold lines that survive intact into
                              the retrievable chunk inventory at all.
  gold_inds_retrieved@k     - ranking loss: gold lines present in the top-k pack.
  operand_recall@k          - gold program operands found in the pack.
  all_operands_present@k    - binary; the PRIMARY decision metric (a computed
                              answer needs all of its operands).
  unit_context_present@k    - question's unit/scale terms appear in the pack.
  period_present@k          - question's years appear in the pack.

Decision rule (v7 section 6): if all_operands_present@8 for old BM25 >= 0.85,
retrieval does not explain the numeric ceiling - freeze old BM25 and report the
hybrid as a measured ablation. If <= 0.70, retrieval is capping numeric accuracy
- implement the targeted v5-C3 components the loss decomposition indicts.

Usage:
  python scripts/evaluate_retrieval_only.py --input data/finqa_dev.jsonl \
      --out_dir outputs/retrieval_eval --top_k 8 [--limit 300]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
for import_root in (str(SCRIPT_DIR), str(PACKAGE_ROOT)):
    if import_root not in sys.path:
        sys.path.insert(0, import_root)

from confab_lib import read_jsonl, write_csv, write_json
from confab.finance import canon_period, extract_gold_operands
from confab.provenance import _numeric_value_supported
from confab.retrievers import (
    BM25LikeRetriever,
    TableAwareBM25Retriever,
    chunk_text,
    table_aware_chunks,
)
from confab.significance import paired_bootstrap_delta

VARIANTS = ("old_bm25", "hybrid_safe")

UNIT_TERMS = (
    "million",
    "millions",
    "billion",
    "billions",
    "thousand",
    "thousands",
    "percent",
    "percentage",
    "%",
    "bps",
    "basis points",
)


def _norm(text: Any) -> str:
    s = str(text or "").lower()
    s = s.replace("$", "").replace(",", "")
    return re.sub(r"\s+", " ", s).strip()


def _gold_lines(instance: dict[str, Any]) -> list[str]:
    """Gold evidence content, resolved through the stable line index when
    possible (table gold_inds values are templated sentences that never appear
    verbatim; the document line is what the retriever can actually see)."""
    by_id = {
        str(line.get("line_id")): str(line.get("text") or "")
        for line in instance.get("documents") or []
        if isinstance(line, dict)
    }
    lines: list[str] = []
    for item in instance.get("gold_evidence") or []:
        if not isinstance(item, dict):
            continue
        key = str(item.get("evidence_id") or "")
        text = by_id.get(key) or str(item.get("text") or "")
        if text.strip():
            lines.append(text)
    return lines


def _line_in_texts(line: str, texts: list[str]) -> bool:
    target = _norm(line)
    if not target:
        return False
    return any(target in _norm(text) for text in texts)


def _operands(instance: dict[str, Any]) -> list[float]:
    payload = instance.get("gold_operands")
    if not isinstance(payload, dict):
        program = instance.get("gold_program") or (instance.get("metadata") or {}).get("program")
        payload = extract_gold_operands(program) if program else {}
    return list(payload.get("operands") or [])


def _chunk_inventory(variant: str, context: str, chunk_words: int, overlap: int) -> list[str]:
    text_chunks = chunk_text(context, chunk_words, overlap)
    if variant == "old_bm25":
        return text_chunks
    # The hybrid retriever ranks over both the table-row candidates and the
    # plain text chunks, so its inventory is the union.
    table_chunks = [str(chunk.get("text") or "") for chunk in table_aware_chunks(context)]
    return text_chunks + table_chunks


def _retrieve(variant: str, question: str, context: str, top_k: int, chunk_words: int, overlap: int) -> list[str]:
    if variant == "old_bm25":
        retriever = BM25LikeRetriever(chunk_size=chunk_words, overlap=overlap)
        return [item.text for item in retriever.retrieve(question, context, top_k=top_k)]
    retriever = TableAwareBM25Retriever(chunk_size=chunk_words, overlap=overlap)
    evidence, _diag = retriever.retrieve_with_diagnostics(
        question, context, top_k=top_k, dynamic_top_k_max=top_k
    )
    return [item.text for item in evidence]


def evaluate_instance(
    instance: dict[str, Any],
    variant: str,
    *,
    top_k: int,
    chunk_words: int,
    overlap: int,
) -> dict[str, Any]:
    question = str(instance.get("question") or "")
    context = str(instance.get("context") or "")
    gold_lines = _gold_lines(instance)
    operands = _operands(instance)

    inventory = _chunk_inventory(variant, context, chunk_words, overlap)
    pack = _retrieve(variant, question, context, top_k, chunk_words, overlap)
    pack_text = " ".join(pack)

    in_corpus = [_line_in_texts(line, inventory) for line in gold_lines]
    retrieved = [_line_in_texts(line, pack) for line in gold_lines]
    operand_hits = [
        _numeric_value_supported(value, pack_text) for value in operands
    ]

    question_years = sorted(canon_period(question)["years"])
    q_lower = question.lower()
    unit_terms_in_question = [term for term in UNIT_TERMS if term in q_lower]
    pack_lower = pack_text.lower()

    return {
        "instance_id": instance.get("instance_id"),
        "variant": variant,
        "gold_inds_n": len(gold_lines),
        "gold_inds_in_corpus_rate": (sum(in_corpus) / len(in_corpus)) if in_corpus else None,
        "gold_inds_retrieved_at_k": (sum(retrieved) / len(retrieved)) if retrieved else None,
        "operand_n": len(operands),
        "operand_recall_at_k": (sum(operand_hits) / len(operand_hits)) if operand_hits else None,
        "all_operands_present_at_k": (all(operand_hits) if operand_hits else None),
        "unit_context_present_at_k": (
            any(term in pack_lower for term in unit_terms_in_question)
            if unit_terms_in_question
            else None
        ),
        "period_present_at_k": (
            all(year in pack_text for year in question_years) if question_years else None
        ),
        "pack_chunk_count": len(pack),
    }


METRICS = (
    "gold_inds_in_corpus_rate",
    "gold_inds_retrieved_at_k",
    "operand_recall_at_k",
    "all_operands_present_at_k",
    "unit_context_present_at_k",
    "period_present_at_k",
)


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def summarize(rows: list[dict[str, Any]], variants: list[str]) -> dict[str, Any]:
    summary: dict[str, Any] = {"n_instances": len({r["instance_id"] for r in rows}), "variants": {}}
    for variant in variants:
        variant_rows = [r for r in rows if r["variant"] == variant]
        block: dict[str, Any] = {"n": len(variant_rows)}
        for metric in METRICS:
            values = [float(r[metric]) for r in variant_rows if r[metric] is not None]
            block[metric] = _mean(values)
            block[f"{metric}_n"] = len(values)
        summary["variants"][variant] = block
    return summary


def paired_deltas(rows: list[dict[str, Any]], baseline: str, challenger: str) -> list[dict[str, Any]]:
    by_key: dict[tuple[str, str], dict[str, Any]] = {
        (str(r["instance_id"]), str(r["variant"])): r for r in rows
    }
    out: list[dict[str, Any]] = []
    for metric in METRICS:
        base_vals: list[float] = []
        chal_vals: list[float] = []
        for key, row in by_key.items():
            if key[1] != baseline:
                continue
            other = by_key.get((key[0], challenger))
            if other is None or row[metric] is None or other[metric] is None:
                continue
            base_vals.append(float(row[metric]))
            chal_vals.append(float(other[metric]))
        if not base_vals:
            continue
        boot = paired_bootstrap_delta(chal_vals, base_vals)
        out.append(
            {
                "metric": metric,
                "n_paired": len(base_vals),
                f"{baseline}_mean": _mean(base_vals),
                f"{challenger}_mean": _mean(chal_vals),
                "delta_challenger_minus_baseline": boot["delta_mean"],
                "ci_low": boot["ci_low"],
                "ci_high": boot["ci_high"],
                "ci_excludes_zero": boot["ci_low"] > 0 or boot["ci_high"] < 0,
            }
        )
    return out


def decision_block(summary: dict[str, Any], deltas: list[dict[str, Any]], baseline: str) -> dict[str, Any]:
    primary = summary["variants"].get(baseline, {}).get("all_operands_present_at_k")
    verdict = "indeterminate_zone_0.70_to_0.85"
    if primary is None:
        verdict = "no_operand_rows"
    elif primary >= 0.85:
        verdict = "freeze_old_bm25_retrieval_not_the_ceiling"
    elif primary <= 0.70:
        verdict = "retrieval_caps_numeric_accuracy_implement_targeted_c3"
    primary_delta = next(
        (d for d in deltas if d["metric"] == "all_operands_present_at_k"), None
    )
    return {
        "primary_metric": "all_operands_present_at_k",
        f"{baseline}_all_operands_present_at_k": primary,
        "verdict": verdict,
        "challenger_paired_delta": primary_delta,
        "rule": "v7 section 6: >=0.85 freeze old BM25; <=0.70 targeted C3 components; "
        "challenger replaces baseline only on paired CI excluding zero plus live non-inferiority",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="normalized FinQA JSONL (E0 format)")
    parser.add_argument("--out_dir", required=True)
    parser.add_argument("--top_k", type=int, default=8)
    parser.add_argument("--chunk_words", type=int, default=260)
    parser.add_argument("--chunk_overlap_words", type=int, default=40)
    parser.add_argument("--variants", default=",".join(VARIANTS))
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    variants = [v.strip() for v in args.variants.split(",") if v.strip()]
    instances = read_jsonl(args.input)
    if args.limit:
        instances = instances[: args.limit]

    rows: list[dict[str, Any]] = []
    for idx, instance in enumerate(instances, start=1):
        if not str(instance.get("context") or "").strip():
            continue
        for variant in variants:
            rows.append(
                evaluate_instance(
                    instance,
                    variant,
                    top_k=args.top_k,
                    chunk_words=args.chunk_words,
                    overlap=args.chunk_overlap_words,
                )
            )
        if idx % 50 == 0:
            print(f"evaluated {idx}/{len(instances)}")

    out_dir = Path(args.out_dir)
    summary = summarize(rows, variants)
    deltas = paired_deltas(rows, variants[0], variants[1]) if len(variants) >= 2 else []
    decision = decision_block(summary, deltas, variants[0])
    write_csv(out_dir / "retrieval_eval_per_instance.csv", rows)
    write_csv(out_dir / "retrieval_eval_paired_deltas.csv", deltas)
    write_json(
        out_dir / "retrieval_eval_summary.json",
        {"config": vars(args), "summary": summary, "paired_deltas": deltas, "decision": decision},
    )
    print(json.dumps({"summary": summary, "decision": decision}, indent=2))


if __name__ == "__main__":
    main()
