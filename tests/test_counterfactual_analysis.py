from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from confab.counterfactuals import (  # noqa: E402
    average_precision,
    counterfactual_record,
    counterfactual_rows,
    fit_isotonic,
    predict_isotonic,
    predictor_metrics,
    primitive_feature_groups,
    ranked_policy_at_token_budget,
    ranked_policy_curve,
    select_baseline_source,
    summarize_policy,
)


def exhaustive_row(
    *,
    instance_id: str = "i1",
    a_ok: bool = False,
    b_ok: bool = False,
    final_ok: bool = True,
    system: str = "full_arbitration",
) -> dict:
    return {
        "instance_id": instance_id,
        "dataset": "finqa",
        "system": system,
        "family": "qwen",
        "threshold_profile": "balanced",
        "evidence_regime": "retrieved_bm25",
        "answer_a": {
            "answer": "10 million",
            "confidence": 0.8,
            "abstain": False,
            "schema_valid": True,
        },
        "answer_b": {
            "answer": "11 million",
            "confidence": 0.7,
            "abstain": False,
            "schema_valid": True,
        },
        "final_answer": {"answer": "11 million", "confidence": 0.9},
        "answer_a_eval": {
            "automatic_supported_correct": a_ok,
            "evidence_supported": a_ok,
        },
        "answer_b_eval": {
            "automatic_supported_correct": b_ok,
            "evidence_supported": b_ok,
        },
        "final_eval": {"automatic_supported_correct": final_ok},
        "conflict": {
            "answer_similarity": 0.4,
            "numeric_relative_diff": 0.1,
            "evidence_overlap": 0.25,
            "confidence_gap": 0.1,
            "abstain_disagreement": False,
            "unit_mismatch": True,
            "period_mismatch": False,
            "entity_mismatch": False,
            "operation_mismatch": True,
            "polarity_mismatch": False,
            "evidence_support_mismatch": a_ok != b_ok,
            "agree_but_both_unsupported": False,
            "triggered_rules": ["unit_mismatch", "operation_mismatch"],
            "conflict_score": 0.9,
        },
        "calls": [
            {"role": "answerer_a", "usage": {"total_tokens": 100}, "latency_ms": 1000},
            {"role": "answerer_b", "usage": {"total_tokens": 120}, "latency_ms": 1200},
            {"role": "arbitrator", "usage": {"total_tokens": 80}, "latency_ms": 900},
        ],
        "usage": {"total_tokens": 300},
        "escalated": True,
    }


class CounterfactualReconstructionTests(unittest.TestCase):
    def test_selector_uses_non_abstaining_before_other_rules(self) -> None:
        row = exhaustive_row()
        row["answer_a"]["abstain"] = True
        row["answer_a"]["confidence"] = 0.99
        self.assertEqual(select_baseline_source(row), ("answer_b", "non_abstaining"))

    def test_selector_uses_schema_validity_before_support(self) -> None:
        row = exhaustive_row(a_ok=True, b_ok=False)
        row["answer_a"]["schema_valid"] = False
        row["answer_b"]["schema_valid"] = True
        self.assertEqual(select_baseline_source(row), ("answer_b", "schema_valid"))

    def test_selector_uses_evidence_support_before_confidence(self) -> None:
        row = exhaustive_row(a_ok=False, b_ok=True)
        row["answer_a"]["confidence"] = 0.99
        self.assertEqual(select_baseline_source(row), ("answer_b", "evidence_supported"))

    def test_selector_falls_back_to_confidence_then_answer_a(self) -> None:
        row = exhaustive_row(a_ok=False, b_ok=False)
        self.assertEqual(select_baseline_source(row), ("answer_a", "confidence"))
        row["answer_b"]["confidence"] = 0.8
        self.assertEqual(select_baseline_source(row), ("answer_a", "answer_a_default"))

    def test_counterfactual_record_labels_rescue_from_same_row(self) -> None:
        record = counterfactual_record(exhaustive_row(a_ok=False, b_ok=False, final_ok=True))
        self.assertIsNotNone(record)
        assert record is not None
        self.assertFalse(record["baseline_supported_correct"])
        self.assertTrue(record["arbitrated_supported_correct"])
        self.assertEqual(record["label"], "RESCUE")
        self.assertEqual(record["arbitrator_tokens"], 80)
        self.assertEqual(record["arbitrator_latency_ms"], 900)
        self.assertEqual(record["legacy_conflict_score"], 0.9)

    def test_counterfactual_record_labels_harm(self) -> None:
        record = counterfactual_record(exhaustive_row(a_ok=True, b_ok=False, final_ok=False))
        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record["baseline_source"], "answer_a")
        self.assertEqual(record["label"], "HARM")

    def test_non_exhaustive_system_is_rejected(self) -> None:
        row = exhaustive_row(system="confab")
        self.assertIsNone(counterfactual_record(row))
        self.assertEqual(counterfactual_rows([row]), [])

    def test_feature_groups_exclude_composite_conflict_score(self) -> None:
        record = counterfactual_record(exhaustive_row())
        assert record is not None
        groups = primitive_feature_groups(record)
        self.assertEqual(
            set(groups),
            {"confidence", "generic_conflict", "evidence", "contract", "combined"},
        )
        self.assertEqual(len(groups["confidence"]), 3)
        self.assertEqual(len(groups["generic_conflict"]), 3)
        self.assertEqual(len(groups["evidence"]), 3)
        self.assertEqual(len(groups["contract"]), 5)
        self.assertEqual(
            len(groups["combined"]),
            sum(len(groups[name]) for name in ("confidence", "generic_conflict", "evidence", "contract")),
        )
        self.assertNotIn(0.9, groups["combined"])


class CounterfactualMetricTests(unittest.TestCase):
    def test_isotonic_predictions_are_monotone_and_bounded(self) -> None:
        model = fit_isotonic([0.1, 0.2, 0.3, 0.4], [0, 1, 0, 1])
        predictions = [predict_isotonic(model, value) for value in [0.0, 0.1, 0.2, 0.3, 0.4, 1.0]]
        self.assertEqual(predictions, sorted(predictions))
        self.assertTrue(all(0.0 <= value <= 1.0 for value in predictions))

    def test_isotonic_pools_duplicate_predictor_values(self) -> None:
        model = fit_isotonic([0.5, 0.5], [0, 1])
        self.assertEqual(model, [(0.5, 0.5)])
        self.assertEqual(predict_isotonic(model, 0.5), 0.5)

    def test_average_precision_rewards_correct_ranking(self) -> None:
        self.assertEqual(average_precision([1, 0, 1], [0.9, 0.1, 0.8]), 1.0)
        self.assertAlmostEqual(average_precision([0, 1], [0.9, 0.1]), 0.5)
        self.assertIsNone(average_precision([0, 0], [0.9, 0.1]))

    def test_average_precision_is_invariant_to_order_with_tied_scores(self) -> None:
        first = average_precision([1, 0], [0.5, 0.5])
        second = average_precision([0, 1], [0.5, 0.5])
        self.assertEqual(first, second)
        self.assertEqual(first, 0.5)

    def test_predictor_metrics_reports_prevalence_brier_and_bins(self) -> None:
        metrics = predictor_metrics([1, 0], [0.8, 0.2], bins=2, min_events=2)
        self.assertEqual(metrics["n"], 2)
        self.assertEqual(metrics["positive_n"], 1)
        self.assertEqual(metrics["prevalence"], 0.5)
        self.assertAlmostEqual(metrics["brier_score"], 0.04)
        self.assertTrue(metrics["insufficient_events"])
        self.assertEqual(sum(row["n"] for row in metrics["reliability_bins"]), 2)

    def test_summarize_policy_uses_observed_same_row_outcomes(self) -> None:
        records = [
            {"label": "RESCUE", "baseline_supported_correct": False, "arbitrated_supported_correct": True, "arbitrator_tokens": 10},
            {"label": "HARM", "baseline_supported_correct": True, "arbitrated_supported_correct": False, "arbitrator_tokens": 20},
            {"label": "NEUTRAL", "baseline_supported_correct": True, "arbitrated_supported_correct": True, "arbitrator_tokens": 30},
        ]
        summary = summarize_policy(records, [True, False, False], kappa=1.5)
        self.assertEqual(summary["correct"], 3)
        self.assertEqual(summary["rescues"], 1)
        self.assertEqual(summary["harms"], 0)
        self.assertEqual(summary["arbitrator_tokens"], 10)
        self.assertEqual(summary["net_utility"], 1.0)

    def test_ranked_curve_selects_highest_score_with_stable_tie_break(self) -> None:
        records = [
            {"instance_id": "b", "label": "HARM", "baseline_supported_correct": True, "arbitrated_supported_correct": False, "arbitrator_tokens": 10},
            {"instance_id": "a", "label": "RESCUE", "baseline_supported_correct": False, "arbitrated_supported_correct": True, "arbitrator_tokens": 10},
        ]
        curve = ranked_policy_curve(records, [0.9, 0.9], kappa=1.5, budgets=[0, 1, 2])
        self.assertEqual(curve[0]["escalations"], 0)
        self.assertEqual(curve[1]["rescues"], 1)
        self.assertEqual(curve[1]["harms"], 0)
        self.assertEqual(curve[2]["harms"], 1)

    def test_token_budget_policy_never_exceeds_observed_budget(self) -> None:
        records = [
            {"instance_id": "r", "label": "RESCUE", "baseline_supported_correct": False, "arbitrated_supported_correct": True, "arbitrator_tokens": 10},
            {"instance_id": "h", "label": "HARM", "baseline_supported_correct": True, "arbitrated_supported_correct": False, "arbitrator_tokens": 20},
        ]
        summary = ranked_policy_at_token_budget(records, [0.9, 0.8], token_budget=10, kappa=1.5)
        self.assertEqual(summary["arbitrator_tokens"], 10)
        self.assertEqual(summary["rescues"], 1)
        self.assertEqual(summary["harms"], 0)
        self.assertEqual(summary["token_budget"], 10)


if __name__ == "__main__":
    unittest.main()
