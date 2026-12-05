"""E4 - counterfactual gate labeling and fitting (plan C20, v6 section 8).

Input: a FULL-ARBITRATION run over the dev split (every row escalated, so every
row carries answer_a, answer_b, and the arbitrated final). For each row the
counterfactual is known:

  baseline = the S8b non-escalation selection of (answer_a, answer_b),
             re-scored with evaluator v2
  final    = the arbitrated answer, re-scored with evaluator v2

  label = RESCUE  if baseline 0 -> final 1   (escalation would have helped)
          HARM    if baseline 1 -> final 0   (escalation would have hurt)
          NEUTRAL otherwise

Outputs:
  gate_counterfactuals.csv   - per-row features + labels (the training table)
  gate_threshold_sweep.csv   - escalation-quality curve over theta, with the
                               oracle ceiling, random floor, and
                               confidence-only routing baseline
  gate_v7_frozen.json        - frozen gate (--fit): scaler, coefficients,
                               kappa, theta, hard rules, training metadata.
                               Freeze BEFORE any test-split call (v7 forbidden:
                               touching the gate after seeing any test row).

Usage:
  python scripts/build_gate_counterfactuals.py \
      --input outputs/dev_full_arbitration.jsonl \
      --out_dir outputs/gate_dev --fit \
      --gate_out configs/gate_v7_frozen.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
for import_root in (str(SCRIPT_DIR), str(PACKAGE_ROOT)):
    if import_root not in sys.path:
        sys.path.insert(0, import_root)

from confab_lib import choose_non_arbitrated_answer, read_jsonl, write_csv, write_json
from confab.evaluators import evaluate_financial_answer
from confab.gating import GATE_FEATURE_NAMES, fit_l2_logistic, gate_feature_vector
from confab.schemas import to_dict

HARD_RULES = [
    "numeric_mismatch",
    "unit_mismatch",
    "period_mismatch",
    "entity_mismatch",
    "operation_mismatch",
    "polarity_mismatch",
    "abstain_disagreement",
    "agree_but_both_unsupported",
]

KAPPA = 1.5  # harm-averse: a financial-QA harm outweighs a missed rescue


def _rescore(answer: dict[str, Any] | None, row: dict[str, Any]) -> bool:
    if not isinstance(answer, dict):
        return False
    evidence = row.get("evidence") or []
    available = {
        str(item.get("evidence_id"))
        for item in evidence
        if isinstance(item, dict) and item.get("evidence_id")
    }
    result = evaluate_financial_answer(
        answer,
        str(row.get("gold_answer", "")),
        str(row.get("question", "")),
        evidence,
        available,
        gold_answer_numeric=row.get("gold_answer_numeric"),
        gold_answer_string=row.get("gold_answer_string"),
    )
    return bool(result.supported_correct)


def label_row(row: dict[str, Any]) -> dict[str, Any] | None:
    answer_a = row.get("answer_a")
    answer_b = row.get("answer_b")
    final = row.get("final_answer")
    conflict = row.get("conflict") or row.get("conflict_features") or {}
    if not isinstance(answer_a, dict) or not isinstance(answer_b, dict) or not isinstance(final, dict):
        return None
    baseline_answer = choose_non_arbitrated_answer(
        answer_a,
        answer_b,
        evidence=row.get("evidence") or [],
        question=str(row.get("question", "")),
    )
    baseline_correct = _rescore(baseline_answer, row)
    final_correct = _rescore(final, row)
    if not baseline_correct and final_correct:
        label = "RESCUE"
    elif baseline_correct and not final_correct:
        label = "HARM"
    else:
        label = "NEUTRAL"
    features = gate_feature_vector(conflict if isinstance(conflict, dict) else to_dict(conflict))
    record: dict[str, Any] = {
        "instance_id": row.get("instance_id"),
        "dataset": row.get("dataset"),
        "family": row.get("family"),
        "system": row.get("system"),
        "baseline_supported_correct": baseline_correct,
        "arbitrated_supported_correct": final_correct,
        "label": label,
        "selection_rule_fired": baseline_answer.get("_selection_rule_fired"),
        "confidence_min": min(
            float(answer_a.get("confidence") or 0.0), float(answer_b.get("confidence") or 0.0)
        ),
        "confidence_gap_raw": abs(
            float(answer_a.get("confidence") or 0.0) - float(answer_b.get("confidence") or 0.0)
        ),
        "triggered_rules": ";".join(
            (conflict.get("triggered_rules") or conflict.get("reasons") or [])
            if isinstance(conflict, dict)
            else []
        ),
    }
    for name, value in zip(GATE_FEATURE_NAMES, features):
        record[f"f_{name}"] = value
    return record


def sweep_theta(
    records: list[dict[str, Any]],
    rescue_model: dict[str, Any],
    harm_model: dict[str, Any],
) -> list[dict[str, Any]]:
    from confab.gating import _predict_logistic  # local import: private but shared

    scored = []
    for record in records:
        features = [record[f"f_{name}"] for name in GATE_FEATURE_NAMES]
        p_rescue = _predict_logistic(rescue_model, features)
        p_harm = _predict_logistic(harm_model, features)
        hard = any(rule in str(record.get("triggered_rules") or "") for rule in HARD_RULES)
        scored.append(
            {
                "score": p_rescue - KAPPA * p_harm,
                "hard": hard,
                "label": record["label"],
                "confidence_min": record["confidence_min"],
            }
        )
    total_rescues = sum(1 for s in scored if s["label"] == "RESCUE")
    n = len(scored)
    out: list[dict[str, Any]] = []
    thetas = sorted({round(s["score"], 4) for s in scored} | {-1.0, 0.0, 1.0})
    for theta in thetas:
        escalated = [s for s in scored if s["hard"] or s["score"] > theta]
        captured = sum(1 for s in escalated if s["label"] == "RESCUE")
        harms = sum(1 for s in escalated if s["label"] == "HARM")
        out.append(
            {
                "theta": theta,
                "escalation_rate": len(escalated) / n if n else 0.0,
                "captured_rescues": captured,
                "total_rescues": total_rescues,
                "oracle_capture": captured / total_rescues if total_rescues else None,
                "triggered_harms": harms,
                "net_utility": captured - KAPPA * harms,
            }
        )
    return out


def confidence_only_curve(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The cascade baseline the gate must beat: escalate iff min(conf) < c."""
    total_rescues = sum(1 for r in records if r["label"] == "RESCUE")
    n = len(records)
    out: list[dict[str, Any]] = []
    for cutoff in [round(0.05 * i, 2) for i in range(0, 21)]:
        escalated = [r for r in records if r["confidence_min"] < cutoff]
        captured = sum(1 for r in escalated if r["label"] == "RESCUE")
        harms = sum(1 for r in escalated if r["label"] == "HARM")
        out.append(
            {
                "min_confidence_cutoff": cutoff,
                "escalation_rate": len(escalated) / n if n else 0.0,
                "captured_rescues": captured,
                "oracle_capture": captured / total_rescues if total_rescues else None,
                "triggered_harms": harms,
                "net_utility": captured - KAPPA * harms,
            }
        )
    return out


def choose_theta(sweep: list[dict[str, Any]], band: tuple[float, float] = (0.20, 0.45)) -> float:
    in_band = [s for s in sweep if band[0] <= s["escalation_rate"] <= band[1]]
    candidates = in_band or sweep
    best = max(candidates, key=lambda s: (s["net_utility"], -s["escalation_rate"]))
    return float(best["theta"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="full-arbitration dev run JSONL")
    parser.add_argument("--out_dir", required=True)
    parser.add_argument("--fit", action="store_true", help="fit + freeze the logistic gate")
    parser.add_argument("--gate_out", default="configs/gate_v7_frozen.json")
    parser.add_argument("--systems", default="full_arbitration")
    parser.add_argument("--theta", type=float, default=None, help="override swept theta")
    args = parser.parse_args()

    systems = {s.strip() for s in args.systems.split(",") if s.strip()}
    rows = [
        r
        for r in read_jsonl(args.input)
        if not r.get("error") and str(r.get("system")) in systems and r.get("escalated")
    ]
    records = [rec for rec in (label_row(row) for row in rows) if rec is not None]
    if not records:
        raise SystemExit("no full-arbitration rows with counterfactuals found")

    out_dir = Path(args.out_dir)
    write_csv(out_dir / "gate_counterfactuals.csv", records)
    counts = {
        label: sum(1 for r in records if r["label"] == label)
        for label in ("RESCUE", "HARM", "NEUTRAL")
    }
    print(json.dumps({"n": len(records), "labels": counts}, indent=2))

    if not args.fit:
        return
    X = [[r[f"f_{name}"] for name in GATE_FEATURE_NAMES] for r in records]
    rescue_labels = [1 if r["label"] == "RESCUE" else 0 for r in records]
    harm_labels = [1 if r["label"] == "HARM" else 0 for r in records]
    if not any(rescue_labels):
        raise SystemExit("no RESCUE labels on dev - the gate has nothing to learn; "
                         "fall back to the weighted score with a swept tau (v6 8.2)")
    rescue_model = fit_l2_logistic(X, rescue_labels)
    harm_model = (
        fit_l2_logistic(X, harm_labels)
        if any(harm_labels)
        else {"weights": [0.0] * len(GATE_FEATURE_NAMES), "bias": -10.0,
              "means": rescue_model["means"], "stds": rescue_model["stds"]}
    )
    sweep = sweep_theta(records, rescue_model, harm_model)
    write_csv(out_dir / "gate_threshold_sweep.csv", sweep)
    write_csv(out_dir / "confidence_only_curve.csv", confidence_only_curve(records))
    theta = args.theta if args.theta is not None else choose_theta(sweep)

    training_hash = hashlib.sha256(
        json.dumps(records, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()[:16]
    gate_config = {
        "version": "gate_v7_logistic",
        "feature_names": GATE_FEATURE_NAMES,
        "rescue_model": rescue_model,
        "harm_model": harm_model,
        "kappa": KAPPA,
        "theta": theta,
        "hard_rules": HARD_RULES,
        "training": {
            "input": str(args.input),
            "n": len(records),
            "labels": counts,
            "counterfactuals_hash": training_hash,
            "frozen_unix": time.time(),
        },
    }
    write_json(args.gate_out, gate_config)
    chosen = next((s for s in sweep if s["theta"] == theta), None)
    print(json.dumps({"gate_out": args.gate_out, "theta": theta, "operating_point": chosen}, indent=2))


if __name__ == "__main__":
    main()
