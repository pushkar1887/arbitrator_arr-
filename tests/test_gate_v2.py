"""E4 tests: agree-but-both-unsupported hard rule, the L2 logistic gate, and
counterfactual labeling."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from confab.gating import (
    GATE_FEATURE_NAMES,
    LogisticGate,
    compute_conflict,
    fit_l2_logistic,
    gate_feature_vector,
)
from build_gate_counterfactuals import label_row

THRESHOLDS = {
    "answer_similarity_min": 0.72,
    "evidence_overlap_min": 0.34,
    "numeric_relative_diff_max": 0.01,
    "confidence_gap_major": 0.22,
    "conflict_score_threshold": 0.5,
}

EVIDENCE = [{"evidence_id": "e1", "text": "Net revenue was $ 500 million in 2020."}]


def _answer(value: float, *, conf: float = 0.8) -> dict:
    return {
        "answer": f"{value} million",
        "normalized_value": value,
        "unit": "usd",
        "scale": "million",
        "operation_type": "lookup",
        "operands": [{"name": "net revenue", "value": value, "evidence_id": "e1"}],
        "evidence_ids": ["e1"],
        "confidence": conf,
        "abstain": False,
    }


class AgreeButBothUnsupportedTests(unittest.TestCase):
    def test_identical_unsupported_answers_hard_escalate(self) -> None:
        # Both models hallucinate the same number that is nowhere in the evidence.
        a = _answer(999.0)
        b = _answer(999.0)
        features = compute_conflict(a, b, THRESHOLDS, evidence=EVIDENCE, question="What was net revenue?")
        self.assertIn("agree_but_both_unsupported", features.triggered_rules)
        self.assertTrue(features.should_arbitrate)

    def test_identical_supported_answers_do_not_escalate(self) -> None:
        a = _answer(500.0)
        b = _answer(500.0)
        features = compute_conflict(a, b, THRESHOLDS, evidence=EVIDENCE, question="What was net revenue?")
        self.assertNotIn("agree_but_both_unsupported", features.triggered_rules)
        self.assertFalse(features.should_arbitrate)

    def test_rule_inactive_without_evidence(self) -> None:
        a = _answer(999.0)
        b = _answer(999.0)
        features = compute_conflict(a, b, THRESHOLDS)
        self.assertNotIn("agree_but_both_unsupported", features.triggered_rules)

    def test_conflict_features_expose_auditable_gate_decision_fields(self) -> None:
        a = _answer(10.0, conf=0.9)
        b = _answer(20.0, conf=0.6)
        features = compute_conflict(a, b, THRESHOLDS)
        self.assertEqual(features.gate_score, features.conflict_score)
        self.assertEqual(features.gate_decision, "escalate")
        self.assertIn("numeric_mismatch", features.gate_reasons)
        self.assertTrue(features.numeric_mismatch)
        self.assertIsNotNone(features.calibrated_escalation_probability)


class LogisticGateTests(unittest.TestCase):
    def _training_data(self) -> tuple[list[list[float]], list[int]]:
        rows: list[list[float]] = []
        labels: list[int] = []
        for i in range(40):
            conflict = {
                "answer_similarity": 0.2 if i % 2 == 0 else 0.95,
                "numeric_relative_diff": 0.5 if i % 2 == 0 else 0.0,
                "evidence_overlap": 0.1 if i % 2 == 0 else 0.9,
                "confidence_gap": 0.4 if i % 2 == 0 else 0.02,
                "conflict_score": 0.8 if i % 2 == 0 else 0.05,
                "triggered_rules": ["numeric_mismatch"] if i % 2 == 0 else [],
            }
            rows.append(gate_feature_vector(conflict))
            labels.append(1 if i % 2 == 0 else 0)
        return rows, labels

    def test_fit_separates_synthetic_conflicts(self) -> None:
        rows, labels = self._training_data()
        model = fit_l2_logistic(rows, labels)
        from confab.gating import _predict_logistic

        high = _predict_logistic(model, rows[0])
        low = _predict_logistic(model, rows[1])
        self.assertGreater(high, 0.7)
        self.assertLess(low, 0.3)

    def test_gate_round_trip_and_hard_rule(self) -> None:
        rows, labels = self._training_data()
        rescue = fit_l2_logistic(rows, labels)
        harm = {
            "weights": [0.0] * len(GATE_FEATURE_NAMES),
            "bias": -10.0,
            "means": rescue["means"],
            "stds": rescue["stds"],
        }
        gate = LogisticGate(
            {
                "version": "gate_test",
                "feature_names": GATE_FEATURE_NAMES,
                "rescue_model": rescue,
                "harm_model": harm,
                "kappa": 1.5,
                "theta": 0.5,
                "hard_rules": ["agree_but_both_unsupported"],
            }
        )
        conflicted = {
            "answer_similarity": 0.2,
            "numeric_relative_diff": 0.5,
            "evidence_overlap": 0.1,
            "confidence_gap": 0.4,
            "conflict_score": 0.8,
            "triggered_rules": ["numeric_mismatch"],
        }
        decision = gate.decide(conflicted)
        self.assertTrue(decision["escalate"])
        calm = {
            "answer_similarity": 0.95,
            "numeric_relative_diff": 0.0,
            "evidence_overlap": 0.9,
            "confidence_gap": 0.02,
            "conflict_score": 0.05,
            "triggered_rules": [],
        }
        self.assertFalse(gate.decide(calm)["escalate"])
        hard = dict(calm, triggered_rules=["agree_but_both_unsupported"])
        decision = gate.decide(hard)
        self.assertTrue(decision["escalate"])
        self.assertTrue(decision["hard_rule_fired"])


class CounterfactualLabelTests(unittest.TestCase):
    def _row(self, answer_a: dict, answer_b: dict, final: dict) -> dict:
        return {
            "instance_id": "x",
            "dataset": "finqa",
            "family": "llama",
            "system": "full_arbitration",
            "question": "What was net revenue in 2020?",
            "gold_answer": "500",
            "evidence": EVIDENCE,
            "answer_a": answer_a,
            "answer_b": answer_b,
            "final_answer": final,
            "conflict": {
                "answer_similarity": 0.5,
                "numeric_relative_diff": 0.2,
                "evidence_overlap": 1.0,
                "confidence_gap": 0.1,
                "conflict_score": 0.4,
                "triggered_rules": ["numeric_mismatch"],
            },
            "escalated": True,
        }

    def test_rescue_label(self) -> None:
        # Baseline (S8b picks the supported-but-wrong-value loser? No - baseline
        # picks by support: both cite e1 but only 999 is unsupported) - construct
        # plainly: both answers wrong, arbitrator right.
        row = self._row(_answer(999.0, conf=0.9), _answer(998.0, conf=0.8), _answer(500.0))
        self.assertEqual(label_row(row)["label"], "RESCUE")

    def test_harm_label(self) -> None:
        row = self._row(_answer(500.0, conf=0.9), _answer(500.0, conf=0.8), _answer(999.0))
        self.assertEqual(label_row(row)["label"], "HARM")

    def test_neutral_label(self) -> None:
        row = self._row(_answer(500.0, conf=0.9), _answer(999.0, conf=0.2), _answer(500.0))
        record = label_row(row)
        self.assertEqual(record["label"], "NEUTRAL")
        self.assertTrue(record["baseline_supported_correct"])

    def test_feature_columns_present(self) -> None:
        row = self._row(_answer(500.0), _answer(500.0), _answer(500.0))
        record = label_row(row)
        for name in GATE_FEATURE_NAMES:
            self.assertIn(f"f_{name}", record)


if __name__ == "__main__":
    unittest.main()
