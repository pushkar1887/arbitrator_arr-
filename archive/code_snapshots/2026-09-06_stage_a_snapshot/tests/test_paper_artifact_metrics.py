from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from evaluate_confab_outputs import (  # noqa: E402
    attribution_metrics_rows,
    deterministic_recompute_ablation_rows,
    failure_taxonomy_rows,
    gate_ablation_rows,
    gate_calibration_rows,
    gate_calibration_svg,
    threshold_sweep_rows,
    wrong_agreement_rows,
)


def _row(
    *,
    instance_id: str = "i1",
    system: str = "confab",
    family: str = "llama",
    final_ok: bool = False,
    a_ok: bool = False,
    b_ok: bool = False,
    answer_a: str = "10",
    answer_b: str = "10",
    final_answer: dict | None = None,
    conflict: dict | None = None,
) -> dict:
    final = final_answer or {
        "answer": "10",
        "normalized_value": 10,
        "unit": "usd",
        "scale": "million",
        "operation_type": "lookup",
        "formula": None,
        "operands": [
            {
                "name": "revenue",
                "value": 10,
                "unit": "usd",
                "scale": "million",
                "evidence_id": "e1",
                "source_quote": "Revenue was $10 million",
            }
        ],
        "evidence_ids": ["e1", "e2"],
        "confidence": 0.8,
        "abstain": False,
    }
    return {
        "instance_id": instance_id,
        "dataset": "financebench",
        "system": system,
        "family": family,
        "threshold_profile": "balanced",
        "evidence_regime": "oracle_gold",
        "question": "What was revenue?",
        "gold_answer": "10",
        "answer_a": {"answer": answer_a, "confidence": 0.6},
        "answer_b": {"answer": answer_b, "confidence": 0.5},
        "final_answer": final,
        "answer_a_eval": {"automatic_supported_correct": a_ok},
        "answer_b_eval": {"automatic_supported_correct": b_ok},
        "final_eval": {
            "automatic_supported_correct": final_ok,
            "value_correct": True,
            "unit_correct": True,
            "year_correct": True,
            "operation_correct": True,
            "evidence_supported": final_ok,
            "unsupported_claim": False,
            "calculation_consistent": True,
        },
        "automatic_eval": {
            "automatic_supported_correct": final_ok,
            "value_correct": True,
            "evidence_supported": final_ok,
        },
        "conflict": conflict
        or {
            "conflict_score": 0.7,
            "confidence_gap": 0.1,
            "numeric_relative_diff": 0.0,
            "unit_mismatch": False,
            "period_mismatch": False,
            "operation_mismatch": False,
            "evidence_support_mismatch": False,
            "triggered_rules": [],
        },
        "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120, "latency_s": 2.0},
        "latency_ms": {"total": 2000},
        "evidence": [
            {"evidence_id": "e1", "text": "Revenue was $10 million."},
            {"evidence_id": "e2", "text": "Unrelated disclosure."},
        ],
        "escalated": True,
    }


class PaperArtifactMetricTests(unittest.TestCase):
    def test_attribution_metrics_measure_citation_precision_recall_and_unsupported_correct(self) -> None:
        rows = [_row(final_ok=False)]
        metrics = attribution_metrics_rows(rows)
        self.assertEqual(metrics[0]["citation_precision"], 0.5)
        self.assertEqual(metrics[0]["citation_recall"], 1.0)
        self.assertEqual(metrics[0]["source_quote_valid_rate"], 1.0)
        self.assertEqual(metrics[0]["unsupported_correct_rate"], 1.0)

    def test_wrong_agreement_rows_expose_agreement_but_wrong_and_rescue_possible(self) -> None:
        rows = [
            _row(instance_id="same_wrong", a_ok=False, b_ok=False, final_ok=False, answer_a="10", answer_b="10"),
            _row(instance_id="a_only", a_ok=True, b_ok=False, final_ok=True, answer_a="10", answer_b="11"),
        ]
        table = wrong_agreement_rows(rows)
        rec = table[0]
        self.assertEqual(rec["both_agree_wrong"], 1)
        self.assertEqual(rec["disagree_A_correct"], 1)
        self.assertEqual(rec["arbitration_rescue_possible"], 1)

    def test_failure_taxonomy_reports_finance_specific_buckets(self) -> None:
        bad = _row(final_ok=False)
        bad["final_eval"].update({"unit_correct": False, "operation_correct": False})
        bad["final_answer"]["acceptance_errors"] = ["operand_not_supported", "invalid_evidence_id"]
        bad["both_candidates_invalid"] = True
        table = failure_taxonomy_rows([bad])
        buckets = {row["failure_bucket"]: row["n"] for row in table}
        self.assertEqual(buckets["unit mismatch"], 1)
        self.assertEqual(buckets["operation mismatch"], 1)
        self.assertEqual(buckets["unsupported operand"], 1)
        self.assertEqual(buckets["invalid evidence ID"], 1)
        self.assertEqual(buckets["agreement-but-wrong"], 1)

    def test_gate_ablation_and_calibration_outputs_are_auditable(self) -> None:
        rows = [
            _row(instance_id="r", a_ok=False, b_ok=True, final_ok=True, conflict={"conflict_score": 0.8, "confidence_gap": 0.05, "numeric_relative_diff": 0.2, "triggered_rules": ["numeric_mismatch"]}),
            _row(instance_id="h", a_ok=True, b_ok=False, final_ok=False, conflict={"conflict_score": 0.9, "confidence_gap": 0.4, "numeric_relative_diff": 0.0, "triggered_rules": ["confidence_gap"]}),
        ]
        ablations = {row["gate_policy"]: row for row in gate_ablation_rows(rows)}
        self.assertIn("confidence_only", ablations)
        self.assertIn("numeric_only", ablations)
        self.assertIn("full_finance_gate", ablations)
        calibration = gate_calibration_rows(rows, bins=2)
        self.assertTrue(any(row["metric"] == "brier_score" for row in calibration))
        self.assertTrue(any(row["metric"] == "reliability_bin" for row in calibration))
        svg = gate_calibration_svg(calibration)
        self.assertIn("<svg", svg)
        self.assertIn("Gate calibration", svg)

    def test_threshold_sweep_and_deterministic_recompute_ablation(self) -> None:
        computed = _row(
            final_ok=False,
            final_answer={
                "answer": "30%",
                "normalized_value": 30,
                "unit": "percent",
                "scale": "ones",
                "operation_type": "ratio",
                "formula": "50 / 200 * 100",
                "operands": [
                    {"name": "goodwill", "value": 50, "evidence_id": "e1", "source_quote": "Revenue was $10 million"},
                    {"name": "assets", "value": 200, "evidence_id": "e1", "source_quote": "Revenue was $10 million"},
                ],
                "evidence_ids": ["e1"],
                "confidence": 0.8,
                "abstain": False,
            },
        )
        computed["gold_answer"] = "25%"
        sweep = threshold_sweep_rows([computed], thresholds=[0.0, 0.5, 1.0])
        self.assertEqual([row["threshold"] for row in sweep], [0.0, 0.5, 1.0])
        recompute = deterministic_recompute_ablation_rows([computed])
        self.assertEqual(recompute[0]["n_computed"], 1)
        self.assertEqual(recompute[0]["deterministic_value_accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
