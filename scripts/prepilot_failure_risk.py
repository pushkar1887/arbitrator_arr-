"""Zero-API pre-pilot failure prediction report.

This script does not change prompts, gates, retrieval, or evaluation. It reads
existing generation/evaluation artifacts and candidate normalized rows, then
writes risk tables that should be inspected before a live pilot spend.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
for import_root in (str(SCRIPT_DIR), str(PACKAGE_ROOT)):
    if import_root not in sys.path:
        sys.path.insert(0, import_root)

from confab.schemas import validate_answer_schema
from confab_lib import read_jsonl, write_csv, write_json
from evaluate_retrieval_only import evaluate_instance


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _bool_eval(row: dict[str, Any], eval_key: str) -> bool | None:
    obj = row.get(eval_key) if isinstance(row.get(eval_key), dict) else {}
    for key in ("automatic_supported_correct", "supported_correct", "final_correct"):
        if key in obj:
            return bool(obj.get(key))
    return None


def _group_key(row: dict[str, Any]) -> tuple[str, str, str]:
    return (
        str(row.get("dataset") or "unknown"),
        str(row.get("system") or "unknown"),
        str(row.get("family") or "unknown"),
    )


def infer_dataset_from_path(path: Path) -> str:
    text = str(path).lower()
    if "financebench" in text:
        return "financebench"
    if "finqa" in text:
        return "finqa"
    return "unknown"


def _available_evidence_ids(row: dict[str, Any]) -> set[str]:
    evidence = row.get("evidence") if isinstance(row.get("evidence"), list) else []
    return {
        str(item.get("evidence_id"))
        for item in evidence
        if isinstance(item, dict) and item.get("evidence_id") not in (None, "")
    }


def summarize_ab_confound(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compare answer A, answer B, and final arbitration on the same traces."""
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if isinstance(row.get("answer_a_eval"), dict) and isinstance(row.get("answer_b_eval"), dict):
            groups[_group_key(row)].append(row)

    out: list[dict[str, Any]] = []
    for (dataset, system, family), group in sorted(groups.items()):
        a_vals: list[float] = []
        b_vals: list[float] = []
        final_vals: list[float] = []
        a_only = b_only = both = neither = final_rescue = final_harm = 0
        for row in group:
            a = _bool_eval(row, "answer_a_eval")
            b = _bool_eval(row, "answer_b_eval")
            final = _bool_eval(row, "final_eval")
            if a is None or b is None or final is None:
                continue
            a_vals.append(1.0 if a else 0.0)
            b_vals.append(1.0 if b else 0.0)
            final_vals.append(1.0 if final else 0.0)
            if a and b:
                both += 1
            elif a and not b:
                a_only += 1
            elif b and not a:
                b_only += 1
            else:
                neither += 1
            if final and not (a or b):
                final_rescue += 1
            if not final and (a or b):
                final_harm += 1
        n = len(final_vals)
        a_acc = _mean(a_vals)
        b_acc = _mean(b_vals)
        out.append(
            {
                "dataset": dataset,
                "system": system,
                "family": family,
                "n": n,
                "answer_a_supported_accuracy": a_acc,
                "answer_b_supported_accuracy": b_acc,
                "final_supported_accuracy": _mean(final_vals),
                "b_minus_a_supported_accuracy": (b_acc - a_acc) if a_acc is not None and b_acc is not None else None,
                "a_only_correct": a_only,
                "b_only_correct": b_only,
                "both_correct": both,
                "both_wrong": neither,
                "final_rescue_from_both_wrong": final_rescue,
                "final_harm_from_correct_candidate": final_harm,
                "prompt_confound_risk": bool(
                    n >= 20
                    and a_acc is not None
                    and b_acc is not None
                    and abs(b_acc - a_acc) >= 0.05
                ),
            }
        )
    return out


def summarize_prompt_schema(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[_group_key(row)].append(row)

    out: list[dict[str, Any]] = []
    for (dataset, system, family), group in sorted(groups.items()):
        schema_valid: list[float] = []
        computed = 0
        formula: list[float] = []
        operands: list[float] = []
        operand_evidence: list[float] = []
        valid_citations: list[float] = []
        source_quotes: list[float] = []
        parse_warnings = Counter()
        row_errors = 0
        for row in group:
            if row.get("error") or row.get("errors"):
                row_errors += 1
            warning = row.get("parse_warning")
            if warning:
                parse_warnings[str(warning)] += 1
            validation = validate_answer_schema(row.get("final_answer"), _available_evidence_ids(row))
            schema_valid.append(1.0 if validation.get("schema_valid") else 0.0)
            if validation.get("valid_citation") is not None:
                valid_citations.append(1.0 if validation.get("valid_citation") else 0.0)
            if validation.get("computed_answer"):
                computed += 1
                formula.append(1.0 if validation.get("formula_present") else 0.0)
                operands.append(1.0 if validation.get("operands_present") else 0.0)
                operand_evidence.append(float(validation.get("operand_evidence_id_rate") or 0.0))
                source_quotes.append(float(validation.get("operand_source_quote_rate") or 0.0))
        out.append(
            {
                "dataset": dataset,
                "system": system,
                "family": family,
                "n": len(group),
                "schema_valid_rate": _mean(schema_valid),
                "computed_answer_n": computed,
                "formula_presence_rate": _mean(formula),
                "operand_presence_rate": _mean(operands),
                "operand_evidence_id_rate": _mean(operand_evidence),
                "operand_source_quote_rate": _mean(source_quotes),
                "valid_citation_rate": _mean(valid_citations),
                "row_error_count": row_errors,
                "parse_warning_counts": json.dumps(dict(parse_warnings), sort_keys=True),
            }
        )
    return out


def classify_failure_case(row: dict[str, Any]) -> dict[str, Any]:
    eval_obj = row.get("final_eval") if isinstance(row.get("final_eval"), dict) else {}
    validation = validate_answer_schema(row.get("final_answer"), _available_evidence_ids(row))
    supported = _bool_eval(row, "final_eval")
    value_correct = eval_obj.get("value_correct")
    evidence_supported = eval_obj.get("evidence_supported")
    unsupported_claim = eval_obj.get("unsupported_claim")
    failure_type = "supported_or_not_evaluable"
    if supported is False:
        if not validation.get("schema_valid"):
            failure_type = "schema_or_parse_error"
        elif eval_obj.get("operation_correct") is False:
            failure_type = "operation_error"
        elif eval_obj.get("unit_correct") is False or eval_obj.get("scale_correct") is False:
            failure_type = "unit_scale_error"
        elif eval_obj.get("year_correct") is False:
            failure_type = "year_period_error"
        elif unsupported_claim:
            failure_type = "unsupported_final_claim"
        elif value_correct is True and evidence_supported is False:
            failure_type = "evidence_support_gap"
        elif value_correct is False:
            failure_type = "numeric_error"
        elif evidence_supported is False:
            failure_type = "retrieval_or_citation_gap"
        else:
            failure_type = "unknown_final_failure"

    return {
        "instance_id": row.get("instance_id"),
        "dataset": row.get("dataset"),
        "system": row.get("system"),
        "family": row.get("family"),
        "failure_type": failure_type,
        "question": row.get("question"),
        "gold_answer": row.get("gold_answer"),
        "final_answer": (row.get("final_answer") or {}).get("answer") if isinstance(row.get("final_answer"), dict) else row.get("final_answer"),
        "value_correct": value_correct,
        "unit_correct": eval_obj.get("unit_correct"),
        "year_correct": eval_obj.get("year_correct"),
        "operation_correct": eval_obj.get("operation_correct"),
        "evidence_supported": evidence_supported,
        "unsupported_claim": unsupported_claim,
        "unsupported_reasons": ";".join(str(x) for x in (eval_obj.get("unsupported_reasons") or [])),
        "eval_warnings": ";".join(str(x) for x in (eval_obj.get("eval_warnings") or [])),
        "support_tier": eval_obj.get("support_tier"),
        "schema_errors": ";".join(validation.get("schema_errors") or []),
        "evidence_regime": row.get("evidence_regime"),
        "escalated": row.get("escalated"),
    }


def failure_case_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        case
        for case in (classify_failure_case(row) for row in rows)
        if case["failure_type"] != "supported_or_not_evaluable"
    ]


def summarize_failure_cases(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: Counter[tuple[str, str, str, str]] = Counter()
    for case in cases:
        counts[
            (
                str(case.get("dataset") or "unknown"),
                str(case.get("system") or "unknown"),
                str(case.get("family") or "unknown"),
                str(case.get("failure_type") or "unknown"),
            )
        ] += 1
    return [
        {
            "dataset": dataset,
            "system": system,
            "family": family,
            "failure_type": failure_type,
            "n": n,
        }
        for (dataset, system, family, failure_type), n in sorted(counts.items())
    ]


def retrieval_risk_for_instance(
    instance: dict[str, Any],
    *,
    top_ks: list[int] | None = None,
    chunk_words: int = 900,
    overlap: int = 150,
) -> list[dict[str, Any]]:
    top_ks = top_ks or [5, 8, 10]
    out: list[dict[str, Any]] = []
    if not instance.get("context"):
        for top_k in top_ks:
            out.append(
                {
                    "instance_id": instance.get("instance_id"),
                    "dataset": instance.get("dataset"),
                    "variant": "unavailable",
                    "top_k": top_k,
                    "retrieval_risk": "missing_context",
                }
            )
        return out
    for top_k in top_ks:
        for variant in ("old_bm25", "hybrid_safe"):
            row = evaluate_instance(
                instance,
                variant,
                top_k=top_k,
                chunk_words=chunk_words,
                overlap=overlap,
            )
            row["dataset"] = instance.get("dataset") or "unknown"
            risk_flags: list[str] = []
            if row.get("all_operands_present_at_k") is False:
                risk_flags.append("missing_all_operands")
            recall = row.get("operand_recall_at_k")
            if recall is not None and float(recall) < 0.8:
                risk_flags.append("low_operand_recall")
            if row.get("unit_context_present_at_k") is False:
                risk_flags.append("missing_unit_context")
            if row.get("period_present_at_k") is False:
                risk_flags.append("missing_period_context")
            if row.get("gold_inds_retrieved_at_k") is not None and float(row["gold_inds_retrieved_at_k"]) < 1.0:
                risk_flags.append("gold_line_not_retrieved")
            row["top_k"] = top_k
            row["retrieval_risk"] = ";".join(risk_flags) if risk_flags else "low"
            out.append(row)
    return out


def retrieval_risk_rows(instances: list[dict[str, Any]], *, top_ks: list[int], limit: int | None = None) -> list[dict[str, Any]]:
    selected = instances[:limit] if limit is not None else instances
    rows: list[dict[str, Any]] = []
    for instance in selected:
        rows.extend(retrieval_risk_for_instance(instance, top_ks=top_ks))
    return rows


def _bool_metric(row: dict[str, Any], key: str) -> float | None:
    value = row.get(key)
    if value is None or value == "":
        return None
    if isinstance(value, str):
        if value.lower() in {"true", "1"}:
            return 1.0
        if value.lower() in {"false", "0"}:
            return 0.0
    return 1.0 if bool(value) else 0.0


def summarize_retrieval_risk(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[
            (
                str(row.get("dataset") or "unknown"),
                str(row.get("variant") or "unknown"),
                int(row.get("top_k") or 0),
            )
        ].append(row)
    out: list[dict[str, Any]] = []
    for (dataset, variant, top_k), group in sorted(groups.items()):
        operand_recall = [
            float(row["operand_recall_at_k"])
            for row in group
            if row.get("operand_recall_at_k") not in (None, "")
        ]
        gold_retrieved = [
            float(row["gold_inds_retrieved_at_k"])
            for row in group
            if row.get("gold_inds_retrieved_at_k") not in (None, "")
        ]
        all_operands = [
            value
            for value in (_bool_metric(row, "all_operands_present_at_k") for row in group)
            if value is not None
        ]
        unit_context = [
            value
            for value in (_bool_metric(row, "unit_context_present_at_k") for row in group)
            if value is not None
        ]
        period_context = [
            value
            for value in (_bool_metric(row, "period_present_at_k") for row in group)
            if value is not None
        ]
        risk_count = sum(1 for row in group if row.get("retrieval_risk") not in (None, "", "low"))
        out.append(
            {
                "dataset": dataset,
                "variant": variant,
                "top_k": top_k,
                "n": len(group),
                "risk_row_rate": risk_count / len(group) if group else None,
                "all_operands_present_at_k": _mean(all_operands),
                "operand_recall_at_k": _mean(operand_recall),
                "gold_inds_retrieved_at_k": _mean(gold_retrieved),
                "unit_context_present_at_k": _mean(unit_context),
                "period_present_at_k": _mean(period_context),
            }
        )
    return out


def summarize_gate_tables(gate_counterfactuals: Path | None, gate_sweep: Path | None, confidence_curve: Path | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    summaries: list[dict[str, Any]] = []
    if gate_counterfactuals and gate_counterfactuals.exists():
        with gate_counterfactuals.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        by_group: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            by_group[(str(row.get("dataset") or "unknown"), str(row.get("family") or "unknown"))].append(row)
        for (dataset, family), group in sorted(by_group.items()):
            labels = Counter(row.get("label") for row in group)
            summaries.append(
                {
                    "dataset": dataset,
                    "family": family,
                    "n": len(group),
                    "rescue_n": labels.get("RESCUE", 0),
                    "harm_n": labels.get("HARM", 0),
                    "neutral_n": labels.get("NEUTRAL", 0),
                    "rescue_rate": labels.get("RESCUE", 0) / len(group) if group else None,
                    "harm_rate": labels.get("HARM", 0) / len(group) if group else None,
                }
            )
    curves: list[dict[str, Any]] = []
    for name, path in (("logistic_gate", gate_sweep), ("confidence_only", confidence_curve)):
        if not path or not path.exists():
            continue
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            net = float(row.get("net_utility") or 0.0)
            esc = float(row.get("escalation_rate") or 0.0)
            if 0.20 <= esc <= 0.45:
                curves.append(
                    {
                        "curve": name,
                        "threshold": row.get("theta") or row.get("min_confidence_cutoff"),
                        "escalation_rate": esc,
                        "captured_rescues": row.get("captured_rescues"),
                        "total_rescues": row.get("total_rescues"),
                        "oracle_capture": row.get("oracle_capture"),
                        "triggered_harms": row.get("triggered_harms"),
                        "net_utility": net,
                    }
                )
    curves.sort(key=lambda row: (str(row["curve"]), -float(row["net_utility"])))
    return summaries, curves


def write_markdown_report(
    path: Path,
    *,
    runs: list[Path],
    candidate_inputs: list[Path],
    ab_rows: list[dict[str, Any]],
    schema_rows: list[dict[str, Any]],
    failure_summary: list[dict[str, Any]],
    gate_summary: list[dict[str, Any]],
    gate_curves: list[dict[str, Any]],
    retrieval_rows: list[dict[str, Any]],
    retrieval_summary: list[dict[str, Any]],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    high_retrieval = [r for r in retrieval_rows if r.get("retrieval_risk") not in (None, "", "low")]
    lines = [
        "# Pre-Pilot Failure Risk Report",
        "",
        "This is a zero-API diagnostic. It predicts likely pilot failures from existing logs and candidate inputs; it is not a final evaluation.",
        "",
        "## Inputs",
        "",
        f"- Run JSONL files: {len(runs)}",
        f"- Candidate input files: {len(candidate_inputs)}",
        "",
        "## Hard Risks",
        "",
    ]
    if any((row.get("prompt_confound_risk") for row in ab_rows)):
        lines.append("- A/B prompt confound risk detected: answer A and answer B differ by at least 5 supported-accuracy points in a sufficiently large group.")
    if any(float(row.get("schema_valid_rate") or 1.0) < 0.95 for row in schema_rows):
        lines.append("- Schema risk detected: at least one group has schema_valid_rate below 0.95.")
    if high_retrieval:
        lines.append(f"- Retrieval risk detected: {len(high_retrieval)} variant/top-k rows have missing operands, gold lines, unit, or period context.")
    if not lines[-1].startswith("- "):
        lines.append("- No hard risk trigger fired under this script's conservative checks.")
    lines.extend(["", "## A/B Confound Summary", ""])
    for row in ab_rows[:12]:
        lines.append(
            f"- {row['dataset']} / {row['system']} / {row['family']}: "
            f"A={row['answer_a_supported_accuracy']}, B={row['answer_b_supported_accuracy']}, "
            f"final={row['final_supported_accuracy']}, B-A={row['b_minus_a_supported_accuracy']}"
        )
    lines.extend(["", "## Failure Counts", ""])
    for row in failure_summary[:20]:
        lines.append(f"- {row['dataset']} / {row['system']} / {row['family']} / {row['failure_type']}: {row['n']}")
    lines.extend(["", "## Gate Summary", ""])
    for row in gate_summary[:12]:
        lines.append(
            f"- {row['dataset']} / {row['family']}: rescue={row['rescue_n']}, harm={row['harm_n']}, neutral={row['neutral_n']}"
        )
    if gate_curves:
        best = max(gate_curves, key=lambda row: float(row["net_utility"]))
        lines.append(
            f"- Best in-band curve row: {best['curve']} threshold={best['threshold']} "
            f"esc={best['escalation_rate']} net={best['net_utility']}"
        )
    lines.extend(["", "## Retrieval Risk Summary", ""])
    for row in retrieval_summary[:18]:
        lines.append(
            f"- {row['dataset']} / {row['variant']} / top_k={row['top_k']}: "
            f"risk={row['risk_row_rate']}, all_operands={row['all_operands_present_at_k']}, "
            f"operand_recall={row['operand_recall_at_k']}, period={row['period_present_at_k']}"
        )
    lines.extend(["", "## Required Interpretation", ""])
    lines.append("Do not run the real pilot if a hard risk is present and the failure class is fixable without using pilot labels.")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run_jsonl", action="append", default=[], help="Existing run/eval JSONL. Repeatable.")
    parser.add_argument("--candidate_input", action="append", default=[], help="Normalized candidate JSONL for retrieval risk. Repeatable.")
    parser.add_argument("--gate_counterfactuals", default=None)
    parser.add_argument("--gate_sweep", default=None)
    parser.add_argument("--confidence_curve", default=None)
    parser.add_argument("--out_dir", required=True)
    parser.add_argument("--retrieval_limit", type=int, default=None)
    parser.add_argument("--top_ks", default="5,8,10")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    run_paths = [Path(p) for p in args.run_jsonl]
    candidate_paths = [Path(p) for p in args.candidate_input]
    top_ks = [int(x.strip()) for x in args.top_ks.split(",") if x.strip()]

    rows: list[dict[str, Any]] = []
    for path in run_paths:
        rows.extend(read_jsonl(path))
    candidates: list[dict[str, Any]] = []
    for path in candidate_paths:
        inferred_dataset = infer_dataset_from_path(path)
        for row in read_jsonl(path):
            if not row.get("dataset"):
                row["dataset"] = inferred_dataset
            candidates.append(row)

    ab_rows = summarize_ab_confound(rows)
    schema_rows = summarize_prompt_schema(rows)
    cases = failure_case_rows(rows)
    failure_summary = summarize_failure_cases(cases)
    retrieval_rows_out = retrieval_risk_rows(candidates, top_ks=top_ks, limit=args.retrieval_limit) if candidates else []
    retrieval_summary = summarize_retrieval_risk(retrieval_rows_out)
    gate_summary, gate_curves = summarize_gate_tables(
        Path(args.gate_counterfactuals) if args.gate_counterfactuals else None,
        Path(args.gate_sweep) if args.gate_sweep else None,
        Path(args.confidence_curve) if args.confidence_curve else None,
    )

    write_csv(out_dir / "ab_prompt_confound.csv", ab_rows)
    write_csv(out_dir / "prompt_schema_risk.csv", schema_rows)
    write_csv(out_dir / "failure_cases.csv", cases)
    write_csv(out_dir / "failure_case_summary.csv", failure_summary)
    write_csv(out_dir / "retrieval_coverage_by_topk.csv", retrieval_rows_out)
    write_csv(out_dir / "retrieval_coverage_summary.csv", retrieval_summary)
    write_csv(out_dir / "gate_risk_summary.csv", gate_summary)
    write_csv(out_dir / "gate_risk_by_threshold.csv", gate_curves)
    write_json(
        out_dir / "manifest.json",
        {
            "run_jsonl": [str(p) for p in run_paths],
            "candidate_input": [str(p) for p in candidate_paths],
            "top_ks": top_ks,
            "retrieval_limit": args.retrieval_limit,
            "rows_loaded": len(rows),
            "candidate_rows_loaded": len(candidates),
        },
    )
    write_markdown_report(
        out_dir / "prepilot_failure_risk_report.md",
        runs=run_paths,
        candidate_inputs=candidate_paths,
        ab_rows=ab_rows,
        schema_rows=schema_rows,
        failure_summary=failure_summary,
        gate_summary=gate_summary,
        gate_curves=gate_curves,
        retrieval_rows=retrieval_rows_out,
        retrieval_summary=retrieval_summary,
    )
    print(json.dumps({"rows": len(rows), "candidates": len(candidates), "out_dir": str(out_dir)}, indent=2))


if __name__ == "__main__":
    main()
