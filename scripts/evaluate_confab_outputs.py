from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
REPO_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(PACKAGE_ROOT))
sys.path.insert(0, str(REPO_ROOT))

try:
    from confab.audit import audit_item_key, audit_validity, cohen_kappa, load_manual_audit as validate_manual_audit, parse_bool
    from confab.calibration import calibration_table, stratified_calibration
    from confab.evaluators import classify_arbitration_outcome, evaluate_financial_answer
    from confab.schemas import to_dict, validate_answer_schema
    from confab.significance import holm_bonferroni, mcnemar_exact, paired_bootstrap_cost_delta, paired_bootstrap_delta
except ImportError:
    from confab_emnlp2026.confab.audit import audit_item_key, audit_validity, cohen_kappa, load_manual_audit as validate_manual_audit, parse_bool
    from confab_emnlp2026.confab.calibration import calibration_table, stratified_calibration
    from confab_emnlp2026.confab.evaluators import classify_arbitration_outcome, evaluate_financial_answer
    from confab_emnlp2026.confab.schemas import to_dict, validate_answer_schema
    from confab_emnlp2026.confab.significance import holm_bonferroni, mcnemar_exact, paired_bootstrap_cost_delta, paired_bootstrap_delta

from confab_lib import (
    automatic_answer_correct,
    automatic_numeric_correct,
    bootstrap_ci,
    json_answer_text,
    mean,
    read_jsonl,
    relative_numeric_diff,
    write_csv,
    write_json,
    write_jsonl,
)


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(ordered) - 1)
    frac = pos - lo
    return ordered[lo] * (1 - frac) + ordered[hi] * frac


def answerer_correct(row: dict[str, Any], key: str) -> bool | None:
    eval_key = f"{key}_eval"
    eval_obj = row.get(eval_key) if isinstance(row.get(eval_key), dict) else {}
    if "final_correct" in eval_obj:
        return bool(eval_obj.get("final_correct"))
    obj = row.get(key)
    if not isinstance(obj, dict):
        return None
    return automatic_answer_correct(json_answer_text(obj), row.get("gold_answer", ""))


def final_correct(row: dict[str, Any]) -> bool | None:
    eval_obj = row.get("final_eval") or row.get("automatic_eval") or {}
    if isinstance(eval_obj, dict) and "automatic_supported_correct" in eval_obj:
        return bool(eval_obj.get("automatic_supported_correct"))
    if isinstance(eval_obj, dict) and "supported_correct" in eval_obj:
        return bool(eval_obj.get("supported_correct"))
    if isinstance(eval_obj, dict) and "final_correct" in eval_obj:
        return bool(eval_obj.get("final_correct"))
    if "automatic_correct" in row:
        return bool(row.get("automatic_correct"))
    return None


def _auto_bool(row: dict[str, Any], key: str = "automatic_eval") -> bool | None:
    eval_obj = row.get(key) if isinstance(row.get(key), dict) else {}
    if "automatic_supported_correct" in eval_obj:
        return bool(eval_obj.get("automatic_supported_correct"))
    if "supported_correct" in eval_obj:
        return bool(eval_obj.get("supported_correct"))
    if "final_correct" in eval_obj:
        return bool(eval_obj.get("final_correct"))
    return None


def _available_evidence_ids(row: dict[str, Any]) -> set[str]:
    evidence = row.get("evidence") if isinstance(row.get("evidence"), list) else []
    return {
        str(item.get("evidence_id"))
        for item in evidence
        if isinstance(item, dict) and item.get("evidence_id") not in (None, "")
    }


def prompt_compliance(row: dict[str, Any], key: str = "final_answer") -> dict[str, Any]:
    answer = row.get(key) if isinstance(row.get(key), dict) else {}
    return validate_answer_schema(answer, _available_evidence_ids(row))


def summarize_group(rows: list[dict[str, Any]]) -> dict[str, Any]:
    correct = [1.0 if c else 0.0 for c in (final_correct(row) for row in rows) if c is not None]
    numeric = []
    supported = []
    unsupported_claim = []
    prompt_tokens = []
    completion_tokens = []
    total_tokens = []
    latency = []
    escalated = []
    parse_fail = []
    stale = []
    schema_valid = []
    computed_answer = []
    operand_presence = []
    formula_presence = []
    operand_evidence_id = []
    valid_citation = []
    calculation_consistency = []
    for row in rows:
        eval_obj = row.get("final_eval") or row.get("automatic_eval") or {}
        compliance = prompt_compliance(row)
        schema_valid.append(1.0 if compliance.get("schema_valid") else 0.0)
        computed_answer.append(1.0 if compliance.get("computed_answer") else 0.0)
        if compliance.get("computed_answer"):
            operand_presence.append(1.0 if compliance.get("operands_present") else 0.0)
            formula_presence.append(1.0 if compliance.get("formula_present") else 0.0)
            operand_evidence_id.append(float(compliance.get("operand_evidence_id_rate") or 0.0))
        if compliance.get("valid_citation") is not None:
            valid_citation.append(1.0 if compliance.get("valid_citation") else 0.0)
        if isinstance(eval_obj, dict) and "value_correct" in eval_obj:
            numeric.append(1.0 if eval_obj.get("value_correct") else 0.0)
        else:
            n = automatic_numeric_correct(row.get("final_answer_text", ""), row.get("gold_answer", ""))
            if n is not None:
                numeric.append(1.0 if n else 0.0)
        if isinstance(eval_obj, dict) and "evidence_supported" in eval_obj:
            supported.append(1.0 if eval_obj.get("evidence_supported") else 0.0)
        if isinstance(eval_obj, dict) and "unsupported_claim" in eval_obj:
            unsupported_claim.append(1.0 if eval_obj.get("unsupported_claim") else 0.0)
        if isinstance(eval_obj, dict) and eval_obj.get("calculation_consistent") is not None:
            calculation_consistency.append(1.0 if eval_obj.get("calculation_consistent") else 0.0)
        usage = row.get("usage") or {}
        if "prompt_tokens" in usage:
            prompt_tokens.append(float(usage["prompt_tokens"]))
        if "completion_tokens" in usage:
            completion_tokens.append(float(usage["completion_tokens"]))
        if "total_tokens" in usage:
            total_tokens.append(float(usage["total_tokens"]))
        if "latency_s" in usage:
            latency.append(float(usage["latency_s"]))
        if "escalated" in row:
            escalated.append(1.0 if row.get("escalated") else 0.0)
        parse_fail.append(1.0 if row.get("parse_warning") == "json_parse_failed" else 0.0)
        stale.append(1.0 if row.get("stale_output") else 0.0)
    lo, hi = bootstrap_ci(correct)
    supported_n = sum(correct)
    total_tokens_sum = sum(total_tokens)
    return {
        "n": len(rows),
        "accuracy": mean(correct),
        "supported_accuracy": mean(correct),
        "supported_accuracy_ci_low": lo,
        "supported_accuracy_ci_high": hi,
        "accuracy_ci_low": lo,
        "accuracy_ci_high": hi,
        "numeric_accuracy": mean(numeric),
        "numeric_n": len(numeric),
        "evidence_supported_rate": mean(supported),
        "unsupported_claim_rate": mean(unsupported_claim),
        "avg_prompt_tokens": mean(prompt_tokens),
        "avg_completion_tokens": mean(completion_tokens),
        "avg_total_tokens": mean(total_tokens),
        "avg_latency_s": mean(latency),
        "p95_latency_s": percentile(latency, 0.95),
        "escalation_rate": mean(escalated),
        "json_failure_rate": mean(parse_fail),
        "stale_output_rate": mean(stale),
        "cost_per_supported_correct": total_tokens_sum / supported_n if supported_n else None,
        "schema_valid_rate": mean(schema_valid),
        "computed_answer_rate": mean(computed_answer),
        "operand_presence_rate": mean(operand_presence),
        "formula_presence_rate": mean(formula_presence),
        "operand_evidence_id_rate": mean(operand_evidence_id),
        "valid_citation_rate": mean(valid_citation),
        "calculation_consistency_rate": mean(calculation_consistency),
    }


def arbitration_outcomes(rows: list[dict[str, Any]]) -> dict[str, Any]:
    candidates = [r for r in rows if r.get("answer_b") or r.get("escalated")]
    disagreements = 0
    counts: dict[str, int] = defaultdict(int)
    for row in candidates:
        answer_a = row.get("answer_a") if isinstance(row.get("answer_a"), dict) else {}
        answer_b = row.get("answer_b") if isinstance(row.get("answer_b"), dict) else {}
        diff = relative_numeric_diff(json_answer_text(answer_a), json_answer_text(answer_b))
        text_disagree = (row.get("conflict") or {}).get("decision") == "major_conflict_arbitrate"
        if text_disagree or (diff is not None and diff > 0.01):
            disagreements += 1
        counts[classify_arbitration_outcome(row)] += 1
    total = sum(counts.values())
    return {
        "cross_family_disagreements": disagreements,
        "arbitration_outcome_counts": dict(sorted(counts.items())),
        "arbitration_outcome_rates": {
            key: value / total for key, value in sorted(counts.items())
        } if total else {},
    }


def complementarity_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if not isinstance(row.get("answer_a_eval"), dict) or not isinstance(row.get("answer_b_eval"), dict):
            continue
        groups[group_key(row)].append(row)
    out: list[dict[str, Any]] = []
    for (dataset, system, family, threshold_profile, evidence_regime), group in sorted(groups.items()):
        both_correct = a_only = b_only = wrong_agreement = final_rescue = final_harm = compared = 0
        for row in group:
            a = _auto_bool(row, "answer_a_eval")
            b = _auto_bool(row, "answer_b_eval")
            final = _auto_bool(row, "automatic_eval")
            if a is None or b is None:
                continue
            compared += 1
            if a and b:
                both_correct += 1
            elif a and not b:
                a_only += 1
            elif b and not a:
                b_only += 1
            else:
                wrong_agreement += 1
            if final is True and (a is False or b is False):
                final_rescue += 1
            if final is False and (a is True or b is True):
                final_harm += 1
        if compared:
            out.append(
                {
                    "dataset": dataset,
                    "system": system,
                    "family": family,
                    "threshold_profile": threshold_profile,
                    "evidence_regime": evidence_regime,
                    "n": compared,
                    "both_correct": both_correct,
                    "a_only_correct": a_only,
                    "b_only_correct": b_only,
                    "wrong_agreement": wrong_agreement,
                    "wrong_agreement_rate": wrong_agreement / compared,
                    "complementarity_rate": (a_only + b_only) / compared,
                    "automatic_rescue_count": final_rescue,
                    "automatic_harm_count": final_harm,
                    "automatic_net_rescue": final_rescue - final_harm,
                }
            )
    return out


def row_threshold(row: dict[str, Any]) -> str:
    return str(row.get("threshold_profile") or "none")


def comparable_key(row: dict[str, Any], system: str | None = None) -> tuple[str, str, str, str, str]:
    return (
        str(row.get("instance_id")),
        system or str(row.get("system")),
        str(row.get("family")),
        row_threshold(row),
        str(row.get("evidence_regime") or "unknown"),
    )


def cost_per_corrected(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_instance_system: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for row in rows:
        key = comparable_key(row)
        by_instance_system[key] = row
    out: list[dict[str, Any]] = []
    grouped: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(str(row.get("dataset")), str(row.get("family")), row_threshold(row), str(row.get("evidence_regime") or "unknown"))].append(row)
    for (dataset, family, threshold_profile, evidence_regime), group in grouped.items():
        systems = sorted({str(r.get("system")) for r in group if r.get("system") != "single_rag"})
        for system in systems:
            fixed = 0
            extra_tokens = 0.0
            compared = 0
            for row in group:
                if row.get("system") != system:
                    continue
                row_ev = str(row.get("evidence_regime") or "unknown")
                base = by_instance_system.get((str(row.get("instance_id")), "single_rag", family, threshold_profile, row_ev))
                if not base:
                    base = by_instance_system.get((str(row.get("instance_id")), "single_rag", family, "none", row_ev))
                if not base:
                    continue
                compared += 1
                row_correct = bool(final_correct(row))
                base_correct = bool(final_correct(base))
                if row_correct and not base_correct:
                    fixed += 1
                extra_tokens += float((row.get("usage") or {}).get("total_tokens", 0)) - float((base.get("usage") or {}).get("total_tokens", 0))
            if compared:
                out.append(
                    {
                        "dataset": dataset,
                        "family": family,
                        "threshold_profile": threshold_profile,
                        "evidence_regime": evidence_regime,
                        "system": system,
                        "compared": compared,
                        "errors_fixed_vs_single_rag": fixed,
                        "avg_extra_tokens_vs_single_rag": extra_tokens / compared,
                        "tokens_per_corrected_answer": extra_tokens / fixed if fixed else None,
                    }
                )
    return out


def pairwise_tradeoffs(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lookup = {
        (row["dataset"], row["system"], row["family"], row["threshold_profile"], row.get("evidence_regime", "unknown")): row
        for row in summary_rows
    }
    out: list[dict[str, Any]] = []
    for row in summary_rows:
        if row["system"] != "confab":
            continue
        evreg = row.get("evidence_regime", "unknown")
        key_full = (row["dataset"], "full_arbitration", row["family"], "none", evreg)
        full = lookup.get(key_full) or lookup.get((row["dataset"], "full_arbitration", row["family"], row["threshold_profile"], evreg))
        single = lookup.get((row["dataset"], "single_rag", row["family"], "none", evreg))
        rec = {
            "dataset": row["dataset"],
            "family": row["family"],
            "threshold_profile": row["threshold_profile"],
            "evidence_regime": evreg,
            "confab_accuracy": row.get("accuracy"),
            "confab_avg_total_tokens": row.get("avg_total_tokens"),
        }
        if full:
            full_tokens = full.get("avg_total_tokens") or 0
            rec.update(
                {
                    "full_arbitration_accuracy": full.get("accuracy"),
                    "quality_gap_vs_full_arbitration": (full.get("accuracy") or 0) - (row.get("accuracy") or 0),
                    "token_savings_vs_full_arbitration": 1 - ((row.get("avg_total_tokens") or 0) / full_tokens) if full_tokens else None,
                }
            )
        if single:
            rec.update(
                {
                    "single_rag_accuracy": single.get("accuracy"),
                    "accuracy_gain_vs_single_rag": (row.get("accuracy") or 0) - (single.get("accuracy") or 0),
                    "token_multiplier_vs_single_rag": ((row.get("avg_total_tokens") or 0) / (single.get("avg_total_tokens") or 1)),
                }
            )
        out.append(rec)
    return out


def group_key(row: dict[str, Any]) -> tuple[str, str, str, str, str]:
    return (
        str(row.get("dataset")),
        str(row.get("system")),
        str(row.get("family")),
        row_threshold(row),
        str(row.get("evidence_regime") or "unknown"),
    )


def system_instance_scores(rows: list[dict[str, Any]]) -> dict[tuple[str, str, str, str, str], dict[str, int]]:
    out: dict[tuple[str, str, str, str, str], dict[str, int]] = defaultdict(dict)
    for row in rows:
        score = final_correct(row)
        if score is None:
            continue
        out[group_key(row)][str(row.get("instance_id"))] = 1 if score else 0
    return out


def paired_comparisons(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    scores = system_instance_scores(rows)
    out: list[dict[str, Any]] = []
    for key, confab_scores in scores.items():
        dataset, system, family, threshold, evidence_regime = key
        if system != "confab":
            continue
        for baseline in ["single_rag", "self_check", "random_budget_matched", "full_arbitration"]:
            base_thresholds = [threshold] if baseline == "random_budget_matched" else ["none", threshold]
            baseline_scores = None
            for base_threshold in base_thresholds:
                baseline_scores = scores.get((dataset, baseline, family, base_threshold, evidence_regime))
                if baseline_scores:
                    break
            if not baseline_scores:
                continue
            ids = sorted(set(confab_scores) & set(baseline_scores))
            if not ids:
                continue
            a = [confab_scores[item_id] for item_id in ids]
            b = [baseline_scores[item_id] for item_id in ids]
            confab_rows = [
                row for row in rows
                if group_key(row) == key and str(row.get("instance_id")) in ids
            ]
            baseline_rows = [
                row for row in rows
                if str(row.get("dataset")) == dataset
                and str(row.get("system")) == baseline
                and str(row.get("family")) == family
                and row_threshold(row) in base_thresholds
                and str(row.get("evidence_regime") or "unknown") == evidence_regime
                and str(row.get("instance_id")) in ids
            ]
            confab_cost_by_id = {str(row.get("instance_id")): float((row.get("usage") or {}).get("total_tokens", 0.0) or 0.0) for row in confab_rows}
            baseline_cost_by_id = {str(row.get("instance_id")): float((row.get("usage") or {}).get("total_tokens", 0.0) or 0.0) for row in baseline_rows}
            cost_ids = [item_id for item_id in ids if item_id in confab_cost_by_id and item_id in baseline_cost_by_id]
            boot = paired_bootstrap_delta([float(x) for x in a], [float(x) for x in b], n_boot=2000, seed=13)
            mc = mcnemar_exact(a, b)
            cost_boot = None
            if cost_ids:
                cost_boot = paired_bootstrap_cost_delta(
                    [confab_cost_by_id[item_id] for item_id in cost_ids],
                    [baseline_cost_by_id[item_id] for item_id in cost_ids],
                    n_boot=2000,
                    seed=13,
                )
            out.append(
                {
                    "dataset": dataset,
                    "family": family,
                    "threshold_profile": threshold,
                    "evidence_regime": evidence_regime,
                    "baseline": baseline,
                    "n_pairs": len(ids),
                    "supported_accuracy_delta": boot["delta_mean"],
                    "ci_low": boot["ci_low"],
                    "ci_high": boot["ci_high"],
                    "confab_wrong_baseline_right": mc["b01_a_wrong_b_right"],
                    "confab_right_baseline_wrong": mc["b10_a_right_b_wrong"],
                    "mcnemar_p": mc["p_value"],
                    "cost_delta_mean": None if cost_boot is None else cost_boot["delta_mean"],
                    "cost_delta_ci_low": None if cost_boot is None else cost_boot["ci_low"],
                    "cost_delta_ci_high": None if cost_boot is None else cost_boot["ci_high"],
                }
            )
    corrections = holm_bonferroni([float(row["mcnemar_p"]) for row in out]) if out else []
    for row, correction in zip(out, corrections):
        row["holm_adjusted_mcnemar_p"] = correction["holm_adjusted_p"]
        row["holm_reject_0_05"] = correction["holm_reject"]
    return out


def flag_stale(rows: list[dict[str, Any]], protocol_version: str | None, evidence_regime: str | None) -> None:
    for row in rows:
        stale = False
        if protocol_version and str(row.get("protocol_version")) != protocol_version:
            stale = True
        if evidence_regime and str(row.get("evidence_regime")) != evidence_regime:
            stale = True
        row["stale_output"] = stale


def _answer_for_eval(row: dict[str, Any], key: str) -> dict[str, Any] | None:
    answer = row.get(key)
    if not isinstance(answer, dict):
        return None
    answer = dict(answer)
    if row.get("parse_warning") == "json_parse_failed" and key == "final_answer":
        answer["_parse_error"] = True
    return answer


def _evidence_texts_and_ids(row: dict[str, Any]) -> tuple[list[dict[str, str]], set[str]]:
    evidence = row.get("evidence") if isinstance(row.get("evidence"), list) else []
    texts: list[dict[str, str]] = []
    ids: set[str] = set()
    for idx, item in enumerate(evidence, start=1):
        if not isinstance(item, dict):
            continue
        evidence_id = str(item.get("evidence_id") or item.get("id") or f"e{idx}")
        text = item.get("text")
        if evidence_id not in (None, ""):
            ids.add(str(evidence_id))
        texts.append({"evidence_id": str(evidence_id), "text": str(text or "")})
    return texts, ids


def recompute_automatic_evals(rows: list[dict[str, Any]]) -> dict[str, Any]:
    changed_final = 0
    changed_evidence = 0
    for row in rows:
        evidence_texts, available_evidence_ids = _evidence_texts_and_ids(row)
        question = str(row.get("question", ""))
        gold = str(row.get("gold_answer", ""))
        previous_eval = row.get("final_eval") if isinstance(row.get("final_eval"), dict) else {}
        final_answer = _answer_for_eval(row, "final_answer")
        if final_answer is not None:
            final_schema = validate_answer_schema(final_answer, available_evidence_ids)
            final_answer.update(final_schema)
            row["final_answer"] = final_answer
            final_eval = to_dict(evaluate_financial_answer(final_answer, gold, question, evidence_texts, available_evidence_ids))
            if previous_eval.get("automatic_supported_correct") != final_eval.get("automatic_supported_correct"):
                changed_final += 1
            if previous_eval.get("evidence_supported") != final_eval.get("evidence_supported"):
                changed_evidence += 1
            row["final_eval"] = final_eval
            row["automatic_eval"] = final_eval
            row["automatic_correct"] = bool(final_eval.get("automatic_supported_correct"))
            row["automatic_supported_correct"] = final_eval.get("automatic_supported_correct")
            row["automatic_screen_pass"] = final_eval.get("automatic_screen_pass", final_eval.get("automatic_supported_correct"))
            row["automatic_screening_only"] = True
            row["manual_required"] = True
        answer_a = _answer_for_eval(row, "answer_a")
        if answer_a is not None:
            answer_a.update(validate_answer_schema(answer_a, available_evidence_ids))
            row["answer_a"] = answer_a
            row["answer_a_eval"] = to_dict(evaluate_financial_answer(answer_a, gold, question, evidence_texts, available_evidence_ids))
        answer_b = _answer_for_eval(row, "answer_b")
        if answer_b is not None:
            answer_b.update(validate_answer_schema(answer_b, available_evidence_ids))
            row["answer_b"] = answer_b
            row["answer_b_eval"] = to_dict(evaluate_financial_answer(answer_b, gold, question, evidence_texts, available_evidence_ids))
    return {
        "recomputed_auto_eval": True,
        "auto_eval_version": "finqa_operand_support_v2",
        "rows_rescored": len(rows),
        "automatic_supported_correct_changed_rows": changed_final,
        "evidence_supported_changed_rows": changed_evidence,
    }


def load_manual_audit(path: str | None) -> list[dict[str, Any]]:
    if not path:
        return []
    return validate_manual_audit(path)


def parse_binary(value: Any) -> float | None:
    text = str(value or "").strip().lower()
    if text in {"1", "true", "yes", "y"}:
        return 1.0
    if text in {"0", "false", "no", "n"}:
        return 0.0
    return None


def manual_audit_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"n": 0}
    out: dict[str, Any] = {"n": len(rows)}
    for key in [
        "final_correct",
        "value_correct",
        "unit_correct",
        "entity_correct",
        "year_correct",
        "operation_correct",
        "evidence_supported",
        "unsupported_claim",
        "provenance_correct",
        "unsupported_claim_present",
    ]:
        vals = [v for v in (parse_binary(row.get(key)) for row in rows) if v is not None]
        out[f"{key}_rate"] = mean(vals)
        out[f"{key}_labeled_n"] = len(vals)
    out["labeled_n"] = min(
        int(out.get("final_correct_labeled_n") or 0),
        int(out.get("evidence_supported_labeled_n") or out.get("provenance_correct_labeled_n") or 0),
    )
    by_system: dict[str, list[float]] = defaultdict(list)
    by_pair_key: dict[tuple[str, str, str, str, str], dict[str, float]] = defaultdict(dict)
    for row in rows:
        value = parse_binary(row.get("final_correct"))
        if value is not None:
            system = str(row.get("system") or "unknown")
            by_system[system].append(value)
            pair_key = (
                str(row.get("instance_id")),
                str(row.get("dataset")),
                str(row.get("family")),
                str(row.get("threshold_profile") or "none"),
                str(row.get("evidence_regime") or "unknown"),
            )
            by_pair_key[pair_key][system] = value
    out["final_correct_rate_by_system"] = {
        system: mean(vals) for system, vals in sorted(by_system.items()) if vals
    }
    def paired_delta(baseline: str) -> float | None:
        deltas = [vals["confab"] - vals[baseline] for vals in by_pair_key.values() if "confab" in vals and baseline in vals]
        out[f"manual_paired_n_vs_{baseline}"] = len(deltas)
        return mean(deltas)

    out["manual_final_accuracy_delta_vs_single"] = paired_delta("single_rag")
    out["manual_final_accuracy_delta_vs_self_check"] = paired_delta("self_check")
    out["manual_final_accuracy_delta_vs_random_budget_matched"] = paired_delta("random_budget_matched")
    counts: dict[str, dict[str, int]] = {}
    for key in ["conflict_label", "arbitration_outcome", "error_category"]:
        bucket: dict[str, int] = defaultdict(int)
        for row in rows:
            value = str(row.get(key) or "").strip() or "unlabeled"
            bucket[value] += 1
        counts[key] = dict(sorted(bucket.items()))
    out["label_counts"] = counts
    arbitration = {
        key: value
        for key, value in counts.get("arbitration_outcome", {}).items()
        if key != "unlabeled"
    }
    arbitration_total = sum(arbitration.values())
    if arbitration_total:
        out["manual_harm_rate"] = arbitration.get("harm", 0) / arbitration_total
        out["manual_rescue_rate"] = arbitration.get("rescue", 0) / arbitration_total
    out["cohen_kappa_final_correct"] = cohen_kappa(rows, "final_correct")
    out["cohen_kappa_evidence_supported"] = cohen_kappa(rows, "evidence_supported")
    out["validity_final_correct"] = audit_validity(rows, "final_correct", min_double_labeled_items=1)
    out["validity_evidence_supported"] = audit_validity(rows, "evidence_supported", min_double_labeled_items=1)
    return out


def manual_auto_agreement_rows(auto_rows: list[dict[str, Any]], manual_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    auto_lookup: dict[tuple[str, str, str, str, str, str], dict[str, Any]] = {}
    for row in auto_rows:
        key = (
            str(row.get("instance_id")),
            str(row.get("dataset")),
            str(row.get("system")),
            str(row.get("family")),
            str(row.get("threshold_profile") or "none"),
            str(row.get("evidence_regime") or "unknown"),
        )
        auto_lookup[key] = row
    out: list[dict[str, Any]] = []
    for row in manual_rows:
        key = (
            str(row.get("instance_id")),
            str(row.get("dataset")),
            str(row.get("system")),
            str(row.get("family")),
            str(row.get("threshold_profile") or "none"),
            str(row.get("evidence_regime") or "unknown"),
        )
        auto = auto_lookup.get(key)
        if not auto:
            continue
        manual_final = parse_bool(row.get("final_correct"))
        manual_supported = parse_bool(row.get("evidence_supported"))
        auto_final = _auto_bool(auto, "automatic_eval")
        eval_obj = auto.get("automatic_eval") if isinstance(auto.get("automatic_eval"), dict) else {}
        auto_supported = eval_obj.get("evidence_supported")
        out.append(
            {
                "audit_key": audit_item_key(row),
                "instance_id": row.get("instance_id"),
                "dataset": row.get("dataset"),
                "system": row.get("system"),
                "family": row.get("family"),
                "threshold_profile": row.get("threshold_profile") or "none",
                "evidence_regime": row.get("evidence_regime") or "unknown",
                "manual_final_correct": manual_final,
                "automatic_supported_correct": 1 if auto_final else 0 if auto_final is not None else None,
                "manual_evidence_supported": manual_supported,
                "automatic_evidence_supported": 1 if auto_supported else 0 if auto_supported is not None else None,
                "final_agreement": None if manual_final is None or auto_final is None else int(bool(manual_final) == bool(auto_final)),
                "evidence_agreement": None if manual_supported is None or auto_supported is None else int(bool(manual_supported) == bool(auto_supported)),
            }
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--out_dir", required=True)
    parser.add_argument("--manual_audit", default=None)
    parser.add_argument("--protocol_version", default=None)
    parser.add_argument("--evidence_regime", default=None)
    parser.add_argument("--exclude_stale", action="store_true")
    parser.add_argument("--no_recompute_auto_eval", action="store_true")
    args = parser.parse_args()

    rows = [r for r in read_jsonl(args.input) if not r.get("error")]
    flag_stale(rows, args.protocol_version, args.evidence_regime)
    if args.exclude_stale:
        rows = [row for row in rows if not row.get("stale_output")]
    out_dir = Path(args.out_dir)
    recompute_summary = {"recomputed_auto_eval": False}
    if not args.no_recompute_auto_eval:
        recompute_summary = recompute_automatic_evals(rows)
    groups: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[
            (
                str(row.get("dataset")),
                str(row.get("system")),
                str(row.get("family")),
                row_threshold(row),
                str(row.get("evidence_regime") or "unknown"),
            )
        ].append(row)
    summary_rows: list[dict[str, Any]] = []
    for (dataset, system, family, threshold_profile, evidence_regime), group in sorted(groups.items()):
        rec = {
            "dataset": dataset,
            "system": system,
            "family": family,
            "threshold_profile": threshold_profile,
            "evidence_regime": evidence_regime,
        }
        rec.update(summarize_group(group))
        summary_rows.append(rec)
    tradeoffs = pairwise_tradeoffs(summary_rows)
    manual_rows = load_manual_audit(args.manual_audit)

    summary = {
        "input": args.input,
        "num_records": len(rows),
        "groups": summary_rows,
        "arbitration": arbitration_outcomes(rows),
        "cost_per_corrected": cost_per_corrected(rows),
        "tradeoffs": tradeoffs,
        "paired_comparisons": paired_comparisons(rows),
        "complementarity": complementarity_summary(rows),
        "calibration": calibration_table(rows),
        "stratified_calibration": stratified_calibration(rows),
        "manual_audit": manual_audit_summary(manual_rows),
        "recompute": recompute_summary,
    }
    manual_auto = manual_auto_agreement_rows(rows, manual_rows)
    write_json(out_dir / "summary.json", summary)
    write_csv(out_dir / "summary.csv", summary_rows)
    write_csv(out_dir / "cost_per_corrected.csv", summary["cost_per_corrected"])
    write_csv(out_dir / "tradeoffs.csv", tradeoffs)
    write_csv(out_dir / "paired_comparisons.csv", summary["paired_comparisons"])
    write_csv(out_dir / "complementarity.csv", summary["complementarity"])
    write_csv(out_dir / "manual_auto_agreement.csv", manual_auto)
    write_json(out_dir / "calibration.json", summary["calibration"])
    write_csv(out_dir / "stratified_calibration.csv", summary["stratified_calibration"])
    write_jsonl(out_dir / "rescored_results.jsonl", rows)
    print(json.dumps({"records": len(rows), "groups": len(summary_rows), "out_dir": str(out_dir)}, indent=2))


if __name__ == "__main__":
    main()
