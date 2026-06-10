from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from confab_lib import first_present, load_any_table, write_jsonl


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
    text = flatten_text_parts(value)
    if not text:
        return []
    return [{"evidence_id": "gold_1", "text": text[:12000], "source": source}]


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
        gold_evidence = evidence_list_from_text(gold_evidence_raw, "dataset_gold")
        normalized.append(
            {
                "instance_id": str(first_present(row, ["id", "uid", "question_id"], f"financebench_{idx:06d}")),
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
                    "doc_type": first_present(row, ["doc_type", "filing_type"], None),
                    "raw_keys": sorted(row.keys()),
                    "gold_evidence_separated_from_context": bool(gold_evidence),
                },
            }
        )
    return normalized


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
        context = flatten_text_parts(pre_text, stringify_table(table), post_text, row.get("context"))
        if not question:
            continue
        normalized.append(
            {
                "instance_id": str(first_present(row, ["id", "uid", "example_id"], f"{dataset_name}_{idx:06d}")),
                "dataset": dataset_name,
                "split": split,
                "question": str(question),
                "gold_answer": "" if answer is None else str(answer),
                "context": context,
                "documents": [],
                "gold_evidence": [],
                "preselected_evidence": [{"evidence_id": "table_context", "text": context[:12000], "source": "public_context"}]
                if context
                else [],
                "retrieval_allowed": bool(context.strip()),
                "evidence_diagnostics": {
                    "public_context_available": bool(context.strip()),
                    "gold_evidence_present": False,
                    "gold_evidence_separated_from_context": True,
                    "retrieval_allowed": bool(context.strip()),
                    "table_aware_context": bool(table),
                },
                "metadata": {
                    "program": qa.get("program") or annotation.get("program") or row.get("program"),
                    "company": None,
                    "year": None,
                    "doc_type": None,
                    "raw_keys": sorted(row.keys()),
                },
            }
        )
    return normalized


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, choices=["financebench", "finqa", "convfinqa"])
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--sample_seed", type=int, default=13)
    parser.add_argument("--split", default="pilot")
    args = parser.parse_args()

    rows = load_any_table(args.input)
    if args.dataset == "financebench":
        normalized = normalize_financebench(rows, args.split)
    else:
        normalized = normalize_finqa(rows, args.dataset, args.split)

    if args.limit and len(normalized) > args.limit:
        rng = random.Random(args.sample_seed)
        normalized = rng.sample(normalized, args.limit)
        normalized.sort(key=lambda x: str(x["instance_id"]))

    write_jsonl(args.out, normalized)
    print(json.dumps({"dataset": args.dataset, "input_rows": len(rows), "written": len(normalized), "out": args.out}, indent=2))


if __name__ == "__main__":
    main()
