from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from confab_lib import load_config


def pct(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{100 * float(value):.1f}%"


def group_lookup(summary: dict[str, Any]) -> dict[tuple[str, str, str, str, str], dict[str, Any]]:
    return {
        (
            str(g.get("dataset")),
            str(g.get("system")),
            str(g.get("family")),
            str(g.get("threshold_profile") or "none"),
            str(g.get("evidence_regime") or "unknown"),
        ): g
        for g in summary.get("groups", [])
    }


def _max_confab_metric(summary: dict[str, Any], metric: str) -> float | None:
    vals = [
        float(g[metric])
        for g in summary.get("groups", [])
        if str(g.get("system")) == "confab" and g.get(metric) is not None
    ]
    return max(vals) if vals else None


def _cost_delta_vs_full(summary: dict[str, Any]) -> float | None:
    groups = summary.get("groups", [])
    deltas = []
    for confab in groups:
        if str(confab.get("system")) != "confab":
            continue
        for full in groups:
            if (
                str(full.get("system")) == "full_arbitration"
                and confab.get("dataset") == full.get("dataset")
                and confab.get("family") == full.get("family")
                and confab.get("evidence_regime") == full.get("evidence_regime")
            ):
                c = confab.get("cost_per_supported_correct")
                f = full.get("cost_per_supported_correct")
                if c is not None and f not in (None, 0):
                    deltas.append((float(c) - float(f)) / float(f))
    return max(deltas) if deltas else None


def _paired_metric(summary: dict[str, Any], baseline: str, field: str) -> float | None:
    vals = [
        float(row[field])
        for row in summary.get("paired_comparisons", [])
        if row.get("baseline") == baseline and row.get(field) is not None
    ]
    return min(vals) if vals else None


def _has_public_non_oracle_confab(summary: dict[str, Any]) -> bool:
    allowed = {"preselected_public", "retrieved_bm25", "retrieved_dense"}
    return any(
        str(g.get("system")) == "confab" and str(g.get("evidence_regime")) in allowed
        for g in summary.get("groups", [])
    )


def report_metrics(summary: dict[str, Any]) -> dict[str, Any]:
    manual = summary.get("manual_audit") or {}
    groups = summary.get("groups") or []
    confab_json_rates = [
        float(g.get("json_failure_rate") or 0.0)
        for g in groups
        if str(g.get("system")) == "confab"
    ]
    cost_delta = manual.get("cost_per_supported_correct_delta_vs_full_arbitration")
    if cost_delta is None:
        cost_delta = _cost_delta_vs_full(summary)
    return {
        "manual_audit_n": int(manual.get("labeled_n") or 0),
        "manual_audit_queued_n": int(manual.get("n") or 0),
        "manual_final_accuracy_delta_vs_single": manual.get("manual_final_accuracy_delta_vs_single"),
        "manual_final_accuracy_delta_vs_self_check": manual.get("manual_final_accuracy_delta_vs_self_check"),
        "manual_final_accuracy_delta_vs_random_budget_matched": manual.get("manual_final_accuracy_delta_vs_random_budget_matched"),
        "manual_harm_rate": manual.get("manual_harm_rate"),
        "manual_rescue_rate": manual.get("manual_rescue_rate"),
        "evidence_supported_rate": manual.get("evidence_supported_rate"),
        "cohen_kappa_final_correct": manual.get("cohen_kappa_final_correct"),
        "cohen_kappa_evidence_supported": manual.get("cohen_kappa_evidence_supported"),
        "json_failure_rate": max(confab_json_rates) if confab_json_rates else None,
        "stale_output_rate": _max_confab_metric(summary, "stale_output_rate"),
        "cost_per_supported_correct_delta_vs_full_arbitration": cost_delta,
        "paired_delta_vs_self_check": _paired_metric(summary, "self_check", "supported_accuracy_delta"),
        "paired_ci_low_vs_self_check": _paired_metric(summary, "self_check", "ci_low"),
        "paired_delta_vs_random_budget_matched": _paired_metric(summary, "random_budget_matched", "supported_accuracy_delta"),
        "paired_ci_low_vs_random_budget_matched": _paired_metric(summary, "random_budget_matched", "ci_low"),
        "has_public_non_oracle_confab": _has_public_non_oracle_confab(summary),
    }


def go_no_go(metrics: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, Any]:
    thresholds = (config or {}).get("go_no_go", {})
    min_audit_n = int(thresholds.get("manual_audit_min_n", 100))
    min_manual_gain = float(
        thresholds.get(
            "manual_final_accuracy_delta_vs_single_min",
            thresholds.get("provenance_or_correctness_gain_vs_single_rag_min", 0.05),
        )
    )
    max_harm = float(thresholds.get("manual_harm_rate_max", 0.02))
    min_rescue = float(thresholds.get("manual_rescue_rate_min", 0.0))
    min_supported = float(thresholds.get("evidence_supported_rate_min", 0.90))
    min_kappa_final = float(thresholds.get("cohen_kappa_final_correct_min", 0.0))
    min_kappa_evidence = float(thresholds.get("cohen_kappa_evidence_supported_min", 0.0))
    max_json_fail = float(thresholds.get("json_failure_rate_max", 0.05))
    max_cost_delta = float(thresholds.get("cost_per_supported_correct_delta_vs_full_arbitration_max", 0.0))
    max_stale = float(thresholds.get("stale_output_rate_max", 0.0))

    failures: list[str] = []
    safety_failures: list[str] = []
    quality_failures: list[str] = []
    cost_failures: list[str] = []
    if int(metrics.get("manual_audit_n") or 0) < min_audit_n:
        msg = f"manual_audit_n < {min_audit_n}"
        failures.append(msg)
        safety_failures.append(msg)
    manual_gain = metrics.get("manual_final_accuracy_delta_vs_single")
    if manual_gain is None:
        msg = "manual_final_accuracy_delta_vs_single missing"
        failures.append(msg)
        quality_failures.append(msg)
    elif float(manual_gain) < min_manual_gain:
        msg = f"manual_final_accuracy_delta_vs_single < {min_manual_gain}"
        failures.append(msg)
        quality_failures.append(msg)
    harm_rate = metrics.get("manual_harm_rate")
    if harm_rate is None:
        msg = "manual_harm_rate missing"
        failures.append(msg)
        safety_failures.append(msg)
    elif float(harm_rate) > max_harm:
        msg = f"manual_harm_rate > {max_harm}"
        failures.append(msg)
        safety_failures.append(msg)
    rescue_rate = metrics.get("manual_rescue_rate")
    if rescue_rate is None:
        msg = "manual_rescue_rate missing"
        failures.append(msg)
        quality_failures.append(msg)
    elif float(rescue_rate) < min_rescue:
        msg = f"manual_rescue_rate < {min_rescue}"
        failures.append(msg)
        quality_failures.append(msg)
    supported_rate = metrics.get("evidence_supported_rate")
    if supported_rate is None:
        msg = "evidence_supported_rate missing"
        failures.append(msg)
        safety_failures.append(msg)
    elif float(supported_rate) < min_supported:
        msg = f"evidence_supported_rate < {min_supported}"
        failures.append(msg)
        safety_failures.append(msg)
    kappa_final = metrics.get("cohen_kappa_final_correct")
    if kappa_final is None:
        msg = "cohen_kappa_final_correct missing"
        failures.append(msg)
        safety_failures.append(msg)
    elif float(kappa_final) < min_kappa_final:
        msg = f"cohen_kappa_final_correct < {min_kappa_final}"
        failures.append(msg)
        safety_failures.append(msg)
    kappa_evidence = metrics.get("cohen_kappa_evidence_supported")
    if kappa_evidence is None:
        msg = "cohen_kappa_evidence_supported missing"
        failures.append(msg)
        safety_failures.append(msg)
    elif float(kappa_evidence) < min_kappa_evidence:
        msg = f"cohen_kappa_evidence_supported < {min_kappa_evidence}"
        failures.append(msg)
        safety_failures.append(msg)
    json_failure = metrics.get("json_failure_rate")
    if json_failure is None:
        msg = "json_failure_rate missing"
        failures.append(msg)
        safety_failures.append(msg)
    elif float(json_failure) > max_json_fail:
        msg = f"json_failure_rate > {max_json_fail}"
        failures.append(msg)
        safety_failures.append(msg)
    stale_rate = metrics.get("stale_output_rate")
    if stale_rate is None:
        msg = "stale_output_rate missing"
        failures.append(msg)
        safety_failures.append(msg)
    elif float(stale_rate) > max_stale:
        msg = f"stale_output_rate > {max_stale}"
        failures.append(msg)
        safety_failures.append(msg)
    if not metrics.get("has_public_non_oracle_confab"):
        msg = "no public non-oracle CONFAB evidence regime"
        failures.append(msg)
        safety_failures.append(msg)
    cost_delta = metrics.get("cost_per_supported_correct_delta_vs_full_arbitration")
    if cost_delta is None:
        msg = "cost_per_supported_correct_delta_vs_full_arbitration missing"
        failures.append(msg)
        cost_failures.append(msg)
    elif float(cost_delta) > max_cost_delta:
        msg = f"cost_per_supported_correct_delta_vs_full_arbitration > {max_cost_delta}"
        failures.append(msg)
        cost_failures.append(msg)

    if "paired_delta_vs_self_check_min" in thresholds:
        min_self = float(thresholds["paired_delta_vs_self_check_min"])
        paired = metrics.get("paired_delta_vs_self_check")
        ci_low = metrics.get("paired_ci_low_vs_self_check")
        if paired is None:
            msg = "paired_delta_vs_self_check missing"
            failures.append(msg)
            quality_failures.append(msg)
        elif float(paired) <= min_self:
            msg = "CONFAB does not beat self-check on paired supported accuracy"
            failures.append(msg)
            quality_failures.append(msg)
        if ci_low is None or float(ci_low) <= 0:
            msg = "paired_ci_low_vs_self_check <= 0"
            failures.append(msg)
            quality_failures.append(msg)

    if "paired_delta_vs_random_budget_matched_min" in thresholds:
        min_random = float(thresholds["paired_delta_vs_random_budget_matched_min"])
        paired = metrics.get("paired_delta_vs_random_budget_matched")
        ci_low = metrics.get("paired_ci_low_vs_random_budget_matched")
        if paired is None:
            msg = "paired_delta_vs_random_budget_matched missing"
            failures.append(msg)
            quality_failures.append(msg)
        elif float(paired) <= min_random:
            msg = "CONFAB does not beat random budget-matched arbitration"
            failures.append(msg)
            quality_failures.append(msg)
        if ci_low is None or float(ci_low) <= 0:
            msg = "paired_ci_low_vs_random_budget_matched <= 0"
            failures.append(msg)
            quality_failures.append(msg)

    if "paired_delta_vs_confidence_only_routing_min" in thresholds:
        # v7: the 13-feature gate must beat the confidence-only cascade baseline
        # (FrugalGPT-style) or the paper demotes to the pre-committed negative
        # framing - "finance-aware gating does not beat confidence routing".
        min_conf_routing = float(thresholds["paired_delta_vs_confidence_only_routing_min"])
        paired = metrics.get("paired_delta_vs_confidence_only_routing")
        if paired is None:
            msg = "paired_delta_vs_confidence_only_routing missing"
            failures.append(msg)
            quality_failures.append(msg)
        elif float(paired) <= min_conf_routing:
            msg = (
                "CONFAB does not beat confidence-only routing - pre-committed "
                "demotion framing applies (v7 section 11)"
            )
            failures.append(msg)
            quality_failures.append(msg)

    if not failures:
        decision = "GO"
    elif metrics.get("same_family_passed") and metrics.get("cross_family_failed") and not safety_failures and not cost_failures:
        decision = "GO-SAME-FAMILY-ONLY"
    elif quality_failures and not safety_failures and not cost_failures:
        decision = "GO-COST-ONLY"
    else:
        decision = "NO-GO"
    return {
        "decision": decision,
        "failures": failures,
        "warnings": [],
        "metrics": metrics,
        "failure_groups": {
            "safety": safety_failures,
            "quality": quality_failures,
            "cost": cost_failures,
        },
    }


def evaluate(summary: dict[str, Any], config: dict[str, Any] | None = None) -> tuple[str, list[str]]:
    thresholds = (config or {}).get("go_no_go", {})
    min_savings = float(thresholds.get("token_savings_vs_full_arbitration_min", 0.35))
    max_gap = float(thresholds.get("quality_gap_vs_full_arbitration_max", 0.02))
    lookup = group_lookup(summary)
    metrics = report_metrics(summary)
    decision = go_no_go(metrics, config)
    reasons = ["- decision rule: GO requires manual labels, IAA, non-stale outputs, public non-oracle evidence, and cost no worse than full arbitration."]

    for (dataset, system, family, threshold_profile, evidence_regime), confab in lookup.items():
        if system != "confab":
            continue
        full = lookup.get((dataset, "full_arbitration", family, threshold_profile, evidence_regime)) or lookup.get(
            (dataset, "full_arbitration", family, "none", evidence_regime)
        )
        if full:
            confab_acc = confab.get("supported_accuracy") or confab.get("accuracy") or 0.0
            full_acc = full.get("supported_accuracy") or full.get("accuracy") or 0.0
            confab_tokens = confab.get("avg_total_tokens") or 0.0
            full_tokens = full.get("avg_total_tokens") or 0.0
            savings = 1.0 - (confab_tokens / full_tokens) if full_tokens else 0.0
            gap = full_acc - confab_acc
            ok = savings >= min_savings and gap <= max_gap
            reasons.append(
                f"- diagnostic only: {dataset}/{family}/{threshold_profile}/{evidence_regime}: CONFAB vs full arbitration savings={pct(savings)}, quality_gap={pct(gap)} -> {'passes automatic screen' if ok else 'fails automatic screen'}"
            )

    for failure in decision["failures"]:
        reasons.append(f"- required check failed: {failure}")
    if not decision["failures"]:
        reasons.append("- all manual-audit-gated criteria passed")
    arbitration = summary.get("arbitration", {})
    outcome_counts = arbitration.get("arbitration_outcome_counts")
    if outcome_counts:
        reasons.append(f"- arbitration outcome counts: {json.dumps(outcome_counts, sort_keys=True)}")
    reasons.append("- metrics: " + json.dumps(metrics, sort_keys=True))
    return str(decision["decision"]), reasons


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--config", default=None)
    args = parser.parse_args()

    with Path(args.summary).open("r", encoding="utf-8") as f:
        summary = json.load(f)
    config = load_config(args.config) if args.config else None
    decision, reasons = evaluate(summary, config)
    text = [
        "# CONFAB Pilot Go/No-Go Report",
        "",
        f"Decision: **{decision}**",
        "",
        "## Checks",
        *reasons,
        "",
        "## Reminder",
        "",
        "Automatic correctness is only a screening signal. Final paper claims require manual supported-correctness and provenance audit.",
        "",
    ]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text), encoding="utf-8")
    print(f"{decision}: wrote {out}")


if __name__ == "__main__":
    main()
