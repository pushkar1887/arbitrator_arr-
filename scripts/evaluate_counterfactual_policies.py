from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Sequence

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(PACKAGE_ROOT))

from confab.counterfactuals import (  # noqa: E402
    EXHAUSTIVE_SYSTEMS,
    PRIMITIVE_FEATURE_NAMES,
    average_precision,
    counterfactual_rows,
    fit_isotonic,
    predict_isotonic,
    predictor_metrics,
    primitive_feature_groups,
    ranked_policy_at_token_budget,
    ranked_policy_curve,
    summarize_policy,
)
from confab.gating import LogisticGate, _predict_logistic, fit_l2_logistic  # noqa: E402
from evaluate_confab_outputs import recompute_automatic_evals  # noqa: E402


FEATURE_GROUPS = ("confidence", "generic_conflict", "evidence", "contract", "combined")


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_exhaustive(paths: Sequence[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for raw_path in paths:
        with Path(raw_path).open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"invalid JSONL at {raw_path}:{line_number}: {exc}") from exc
                if row.get("error") or str(row.get("system")) not in EXHAUSTIVE_SYSTEMS:
                    continue
                rows.append(row)
    return rows


def write_csv(path: Path, rows: Sequence[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: json.dumps(value, sort_keys=True) if isinstance(value, (dict, list)) else value
                    for key, value in row.items()
                }
            )


def _label(record: dict[str, Any], target: str) -> int:
    return int(str(record.get("label")) == target)


def fit_group_models(train: Sequence[dict[str, Any]], group: str) -> dict[str, Any]:
    matrix = [primitive_feature_groups(record)[group] for record in train]
    return {
        "rescue": fit_l2_logistic(matrix, [_label(record, "RESCUE") for record in train]),
        "harm": fit_l2_logistic(matrix, [_label(record, "HARM") for record in train]),
    }


def score_group_models(
    models: dict[str, Any],
    records: Sequence[dict[str, Any]],
    group: str,
    kappa: float,
) -> tuple[list[float], list[float], list[float]]:
    rescue: list[float] = []
    harm: list[float] = []
    for record in records:
        features = primitive_feature_groups(record)[group]
        rescue.append(_predict_logistic(models["rescue"], features))
        harm.append(_predict_logistic(models["harm"], features))
    utility = [p_rescue - kappa * p_harm for p_rescue, p_harm in zip(rescue, harm)]
    return rescue, harm, utility


def _legacy_conflict(record: dict[str, Any]) -> dict[str, Any]:
    triggered = list(record.get("triggered_rules") or [])
    return {
        "answer_similarity": record.get("answer_similarity"),
        "numeric_relative_diff": record.get("numeric_relative_diff"),
        "evidence_overlap": record.get("evidence_overlap"),
        "confidence_gap": record.get("confidence_gap"),
        "abstain_disagreement": record.get("abstain_disagreement"),
        "unit_mismatch": record.get("unit_mismatch"),
        "period_mismatch": record.get("period_mismatch"),
        "entity_mismatch": record.get("entity_mismatch"),
        "operation_mismatch": record.get("operation_mismatch"),
        "polarity_mismatch": record.get("polarity_mismatch"),
        "evidence_support_mismatch": record.get("evidence_support_mismatch"),
        "agree_but_both_unsupported": record.get("agree_but_both_unsupported"),
        "triggered_rules": triggered,
        "conflict_score": record.get("legacy_conflict_score", 0.0),
    }


def _stable_random_score(record: dict[str, Any]) -> float:
    text = "::".join(
        str(record.get(key) or "")
        for key in ("dataset", "instance_id", "system", "family", "evidence_regime")
    )
    value = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:16], 16)
    return value / float(0xFFFFFFFFFFFFFFFF)


def _default_budgets(n: int) -> list[int]:
    return sorted({0, n, *(round(n * step / 20) for step in range(1, 20))})


def _parse_budgets(value: str | None, n: int) -> list[int]:
    if not value:
        return _default_budgets(n)
    return sorted({max(0, min(n, int(item.strip()))) for item in value.split(",") if item.strip()})


def _group_records(records: Sequence[dict[str, Any]]) -> dict[tuple[str, str, str], list[dict[str, Any]]]:
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        grouped[(str(record["dataset"]), str(record["system"]), str(record["family"]))].append(record)
    return dict(grouped)


def _event_sufficiency(
    train: Sequence[dict[str, Any]],
    evaluation: Sequence[dict[str, Any]],
    *,
    min_events: int,
) -> dict[str, Any]:
    train_counts = Counter(str(record["label"]) for record in train)
    training = {
        target: {
            "count": train_counts.get(target, 0),
            "minimum": min_events,
            "sufficient": train_counts.get(target, 0) >= min_events,
        }
        for target in ("RESCUE", "HARM")
    }
    evaluation_groups = []
    for (dataset, system, family), records in sorted(_group_records(evaluation).items()):
        counts = Counter(str(record["label"]) for record in records)
        rescue_n = counts.get("RESCUE", 0)
        harm_n = counts.get("HARM", 0)
        evaluation_groups.append(
            {
                "dataset": dataset,
                "system": system,
                "family": family,
                "n": len(records),
                "rescue_n": rescue_n,
                "harm_n": harm_n,
                "minimum_per_target": min_events,
                "sufficient": rescue_n >= min_events and harm_n >= min_events,
            }
        )
    return {
        "training": training,
        "evaluation_groups": evaluation_groups,
        "overall_sufficient": all(value["sufficient"] for value in training.values())
        and bool(evaluation_groups)
        and all(group["sufficient"] for group in evaluation_groups),
    }


def _flatten_predictor_metrics(
    group_key: tuple[str, str, str],
    model_name: str,
    target: str,
    semantics: str,
    metrics: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    dataset, system, family = group_key
    row = {
        "dataset": dataset,
        "system": system,
        "family": family,
        "model": model_name,
        "target": target,
        "score_semantics": semantics,
        **{key: value for key, value in metrics.items() if key != "reliability_bins"},
    }
    bins = [
        {
            "dataset": dataset,
            "system": system,
            "family": family,
            "model": model_name,
            "target": target,
            "score_semantics": semantics,
            **bucket,
        }
        for bucket in metrics["reliability_bins"]
    ]
    return row, bins


def _ranking_metrics(
    labels: Sequence[int | bool],
    scores: Sequence[float],
    *,
    min_events: int,
) -> dict[str, Any]:
    """Report event ranking without pretending the score is an event probability."""

    if len(labels) != len(scores) or not labels:
        raise ValueError("ranking metrics require equal-length non-empty inputs")
    binary = [1 if bool(label) else 0 for label in labels]
    positive_n = sum(binary)
    return {
        "n": len(binary),
        "positive_n": positive_n,
        "prevalence": positive_n / len(binary),
        "average_precision": average_precision(binary, scores),
        "brier_score": None,
        "insufficient_events": positive_n < min_events,
        "min_events": min_events,
        "reliability_bins": [],
    }


def _policy_row(group_key: tuple[str, str, str], policy: str, summary: dict[str, Any]) -> dict[str, Any]:
    dataset, system, family = group_key
    return {"dataset": dataset, "system": system, "family": family, "policy": policy, **summary}


def _render_report(report: dict[str, Any], operating_points: Sequence[dict[str, Any]]) -> str:
    lines = [
        "# CONFAB Stage-A G1 Retrospective Diagnostic",
        "",
        f"- Confirmation status: **{report['confirmation_status']}**",
        f"- Diagnostic decision: **{report['diagnostic_decision']}**",
        f"- Directional result: **{report['directional_result']}**",
        f"- Train labels: `{json.dumps(report['train_label_counts'], sort_keys=True)}`",
        f"- Evaluation labels: `{json.dumps(report['eval_label_counts'], sort_keys=True)}`",
        "- This report cannot establish a confirmatory main-track claim because the evaluation logs have been inspected during redesign.",
        "",
        "## Exact Operating Points",
        "",
        "| Dataset | System | Family | Policy | Escalation | Accuracy | Rescue | Harm | Net utility |",
        "|---|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in operating_points:
        lines.append(
            "| {dataset} | {system} | {family} | {policy} | {escalation_rate:.3f} | "
            "{supported_accuracy:.3f} | {rescues} | {harms} | {net_utility:.3f} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Falsification Boundary",
            "",
            "A positive retrospective diagnostic still requires replication on untouched data. "
            "An insufficient-events result forbids a standalone harm-prediction or conformal guarantee.",
            "",
        ]
    )
    return "\n".join(lines)


def run(args: argparse.Namespace) -> dict[str, Any]:
    train_raw = read_exhaustive(args.train)
    eval_raw = read_exhaustive(args.eval)
    if not args.no_recompute_auto_eval:
        recompute_automatic_evals(train_raw)
        recompute_automatic_evals(eval_raw)
    train = counterfactual_rows(train_raw)
    evaluation = counterfactual_rows(eval_raw)
    if not train or not evaluation:
        raise ValueError("both train and evaluation inputs must contain exhaustive arbitration rows")

    gate = LogisticGate.load(args.gate_config)
    experiment_config = json.loads(Path(args.experiment_config).read_text(encoding="utf-8"))
    confidence_config = experiment_config.get("confidence_only_routing") or {}
    min_confidence = float(confidence_config.get("min_confidence", 0.6))
    confidence_gap = float(confidence_config.get("confidence_gap", 0.25))

    train_risk = [1.0 - float(record["confidence_min"]) for record in train]
    train_baseline_error = [not bool(record["baseline_supported_correct"]) for record in train]
    isotonic = fit_isotonic(train_risk, train_baseline_error)
    fitted = {group: fit_group_models(train, group) for group in FEATURE_GROUPS}

    predictor_rows: list[dict[str, Any]] = []
    reliability_rows: list[dict[str, Any]] = []
    operating_points: list[dict[str, Any]] = []
    curve_rows: list[dict[str, Any]] = []
    matched_rows: list[dict[str, Any]] = []

    for group_key, group_records in sorted(_group_records(evaluation).items()):
        n = len(group_records)
        budgets = _parse_budgets(args.budgets, n)
        labels_by_target = {
            "RESCUE": [_label(record, "RESCUE") for record in group_records],
            "HARM": [_label(record, "HARM") for record in group_records],
        }
        baseline_error_labels = [not bool(record["baseline_supported_correct"]) for record in group_records]
        scores_by_policy: dict[str, list[float]] = {
            "random_rank": [_stable_random_score(record) for record in group_records],
            "raw_confidence_rank": [1.0 - float(record["confidence_min"]) for record in group_records],
            "calibrated_confidence_rank": [
                predict_isotonic(isotonic, 1.0 - float(record["confidence_min"]))
                for record in group_records
            ],
        }
        for feature_group, models in fitted.items():
            rescue_scores, harm_scores, utility_scores = score_group_models(
                models, group_records, feature_group, args.kappa
            )
            scores_by_policy[f"{feature_group}_model"] = utility_scores
            for target, scores in (("RESCUE", rescue_scores), ("HARM", harm_scores)):
                metrics = predictor_metrics(
                    labels_by_target[target], scores, bins=args.bins, min_events=args.min_events
                )
                row, bin_rows = _flatten_predictor_metrics(
                    group_key,
                    feature_group,
                    target,
                    f"direct_p_{target.lower()}",
                    metrics,
                )
                predictor_rows.append(row)
                reliability_rows.extend(bin_rows)

        for policy, scores in (
            ("raw_confidence_rank", scores_by_policy["raw_confidence_rank"]),
            ("calibrated_confidence_rank", scores_by_policy["calibrated_confidence_rank"]),
        ):
            calibration_metrics = predictor_metrics(
                baseline_error_labels,
                scores,
                bins=args.bins,
                min_events=args.min_events,
            )
            row, bin_rows = _flatten_predictor_metrics(
                group_key,
                policy,
                "BASELINE_ERROR",
                "baseline_error_probability" if policy.startswith("calibrated") else "one_minus_min_confidence",
                calibration_metrics,
            )
            predictor_rows.append(row)
            reliability_rows.extend(bin_rows)
            for target in ("RESCUE", "HARM"):
                metrics = _ranking_metrics(
                    labels_by_target[target], scores, min_events=args.min_events
                )
                row, bin_rows = _flatten_predictor_metrics(
                    group_key,
                    policy,
                    target,
                    "baseline_error_ranking" if policy.startswith("calibrated") else "confidence_risk_ranking",
                    metrics,
                )
                predictor_rows.append(row)
                reliability_rows.extend(bin_rows)

        exact_decisions = {
            "never": [False] * n,
            "always": [True] * n,
            "historical_confidence": [
                float(record["confidence_min"]) < min_confidence
                or float(record["confidence_gap"]) > confidence_gap
                for record in group_records
            ],
            "hard_rules_only": [bool(record["hard_rule_fired"]) for record in group_records],
        }
        frozen_scores: list[float] = []
        frozen_model_decisions: list[bool] = []
        frozen_union_decisions: list[bool] = []
        for record in group_records:
            decision = gate.decide(_legacy_conflict(record))
            frozen_scores.append(float(decision["gate_score"]))
            frozen_model_decisions.append(float(decision["gate_score"]) > gate.theta)
            frozen_union_decisions.append(bool(decision["escalate"]))
        exact_decisions["legacy_learned_only"] = frozen_model_decisions
        exact_decisions["legacy_union"] = frozen_union_decisions

        for policy, decisions in exact_decisions.items():
            operating_points.append(
                _policy_row(group_key, policy, summarize_policy(group_records, decisions, kappa=args.kappa))
            )

        scores_by_policy["legacy_gate_rank"] = frozen_scores
        for policy, scores in scores_by_policy.items():
            for curve_point in ranked_policy_curve(
                group_records, scores, kappa=args.kappa, budgets=budgets
            ):
                curve_rows.append(_policy_row(group_key, policy, curve_point))

        hard_count = sum(exact_decisions["hard_rules_only"])
        hard_summary = summarize_policy(
            group_records, exact_decisions["hard_rules_only"], kappa=args.kappa
        )
        for policy in ("calibrated_confidence_rank", "contract_model", "combined_model"):
            count_point = ranked_policy_curve(
                group_records,
                scores_by_policy[policy],
                kappa=args.kappa,
                budgets=[hard_count],
            )[0]
            token_point = ranked_policy_at_token_budget(
                group_records,
                scores_by_policy[policy],
                token_budget=int(hard_summary["arbitrator_tokens"]),
                kappa=args.kappa,
            )
            for matching_basis, point in (
                ("escalation_count", count_point),
                ("arbitrator_tokens", token_point),
            ):
                matched_rows.append(
                    {
                        "dataset": group_key[0],
                        "system": group_key[1],
                        "family": group_key[2],
                        "matched_budget_policy": "hard_rules_only",
                        "matching_basis": matching_basis,
                        "matched_escalations": hard_count,
                        "matched_arbitrator_tokens": hard_summary["arbitrator_tokens"],
                        "policy": policy,
                        "policy_escalations": point["escalations"],
                        "policy_arbitrator_tokens": point["arbitrator_tokens"],
                        "policy_net_utility": point["net_utility"],
                        "hard_rules_net_utility": hard_summary["net_utility"],
                        "net_utility_delta": point["net_utility"] - hard_summary["net_utility"],
                        "policy_supported_accuracy": point["supported_accuracy"],
                        "hard_rules_supported_accuracy": hard_summary["supported_accuracy"],
                    }
                )

    train_counts = dict(sorted(Counter(str(record["label"]) for record in train).items()))
    eval_counts = dict(sorted(Counter(str(record["label"]) for record in evaluation).items()))
    event_sufficiency = _event_sufficiency(train, evaluation, min_events=args.min_events)
    combined = [row for row in matched_rows if row["policy"] == "combined_model"]
    confidence = {
        (row["dataset"], row["system"], row["family"], row["matching_basis"]): row
        for row in matched_rows
        if row["policy"] == "calibrated_confidence_rank"
    }
    directional_signal = bool(combined) and all(
        row["net_utility_delta"] > 0
        and row["policy_net_utility"]
        > confidence[
            (row["dataset"], row["system"], row["family"], row["matching_basis"])
        ]["policy_net_utility"]
        for row in combined
    )
    directional_result = "CONSISTENT_POSITIVE" if directional_signal else "NOT_CONSISTENT"
    insufficient = not event_sufficiency["overall_sufficient"]
    if insufficient:
        diagnostic_decision = "INSUFFICIENT_EVENTS"
    else:
        diagnostic_decision = "DIAGNOSTIC_SIGNAL" if directional_signal else "DIAGNOSTIC_FAIL"

    input_hashes = {
        str(Path(path).resolve()): sha256_file(path)
        for path in [*args.train, *args.eval, args.gate_config, args.experiment_config]
    }
    implementation_paths = [
        Path(__file__).resolve(),
        PACKAGE_ROOT / "confab" / "counterfactuals.py",
        SCRIPT_DIR / "evaluate_confab_outputs.py",
        PACKAGE_ROOT / "confab" / "gating.py",
    ]
    report = {
        "confirmation_status": "retrospective_diagnostic_only",
        "diagnostic_decision": diagnostic_decision,
        "directional_result": directional_result,
        "train_rows": len(train),
        "eval_rows": len(evaluation),
        "train_label_counts": train_counts,
        "eval_label_counts": eval_counts,
        "min_events": args.min_events,
        "event_sufficiency": event_sufficiency,
        "kappa": args.kappa,
        "feature_groups": list(FEATURE_GROUPS),
        "feature_names": {
            group: list(PRIMITIVE_FEATURE_NAMES[group])
            for group in FEATURE_GROUPS
        },
        "conflict_score_excluded_from_learned_groups": True,
        "input_hashes": input_hashes,
        "implementation_hashes": {
            str(path): sha256_file(path)
            for path in implementation_paths
        },
        "command_arguments": {
            "train": [str(Path(path).resolve()) for path in args.train],
            "eval": [str(Path(path).resolve()) for path in args.eval],
            "gate_config": str(Path(args.gate_config).resolve()),
            "experiment_config": str(Path(args.experiment_config).resolve()),
            "out_dir": str(Path(args.out_dir).resolve()),
            "kappa": args.kappa,
            "min_events": args.min_events,
            "bins": args.bins,
            "budgets": args.budgets,
            "no_recompute_auto_eval": args.no_recompute_auto_eval,
        },
        "evaluator_versions_train": dict(sorted(Counter(record["auto_eval_version"] for record in train).items())),
        "evaluator_versions_eval": dict(sorted(Counter(record["auto_eval_version"] for record in evaluation).items())),
        "matched_budget_comparisons": matched_rows,
        "warning": "Evaluation logs were inspected during redesign; positive results require untouched replication.",
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "counterfactual_train.csv", train)
    write_csv(out_dir / "counterfactual_eval.csv", evaluation)
    write_csv(out_dir / "predictor_metrics.csv", predictor_rows)
    write_csv(out_dir / "predictor_reliability.csv", reliability_rows)
    write_csv(out_dir / "policy_operating_points.csv", operating_points)
    write_csv(out_dir / "policy_curves.csv", curve_rows)
    write_csv(out_dir / "matched_budget_comparisons.csv", matched_rows)
    (out_dir / "g1_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (out_dir / "g1_report.md").write_text(_render_report(report, operating_points), encoding="utf-8")
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", action="append", required=True)
    parser.add_argument("--eval", action="append", required=True)
    parser.add_argument("--gate_config", required=True)
    parser.add_argument("--experiment_config", required=True)
    parser.add_argument("--out_dir", required=True)
    parser.add_argument("--kappa", type=float, default=1.5)
    parser.add_argument("--min_events", type=int, default=20)
    parser.add_argument("--bins", type=int, default=10)
    parser.add_argument("--budgets", default=None, help="comma-separated escalation counts")
    parser.add_argument("--no_recompute_auto_eval", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    report = run(args)
    print(json.dumps({"out_dir": args.out_dir, "diagnostic_decision": report["diagnostic_decision"]}, indent=2))


if __name__ == "__main__":
    main()
