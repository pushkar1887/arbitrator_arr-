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
    oracle_capture_rows,
    paired_comparisons,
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


class _FakeGate:
    theta = 0.5
    hard_rules = {"numeric_mismatch", "unit_mismatch"}

    def decide(self, conflict: dict) -> dict:
        p_rescue = float(conflict.get("conflict_score") or 0.0)
        p_harm = max(0.0, 1.0 - p_rescue)
        score = p_rescue - 1.5 * p_harm
        triggered = set(conflict.get("triggered_rules") or [])
        hard = bool(triggered & self.hard_rules)
        return {
            "p_rescue": p_rescue,
            "p_harm": p_harm,
            "gate_score": score,
            "hard_rule_fired": hard,
            "escalate": hard or score > self.theta,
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
            _row(instance_id="r", system="full_arbitration", a_ok=False, b_ok=False, final_ok=True, conflict={"conflict_score": 0.8, "confidence_gap": 0.05, "numeric_relative_diff": 0.2, "triggered_rules": ["numeric_mismatch"]}),
            _row(instance_id="h", system="full_arbitration", a_ok=True, b_ok=True, final_ok=False, conflict={"conflict_score": 0.9, "confidence_gap": 0.4, "numeric_relative_diff": 0.0, "triggered_rules": ["confidence_gap"]}),
        ]
        gate = _FakeGate()
        ablations = {row["gate_policy"]: row for row in gate_ablation_rows(rows, gate=gate)}
        self.assertIn("historical_confidence", ablations)
        self.assertIn("hard_rules_only", ablations)
        self.assertIn("legacy_learned_only", ablations)
        self.assertIn("legacy_union", ablations)
        self.assertTrue(all(row["validity_scope"] == "same_row_exhaustive_replay" for row in ablations.values()))
        calibration = gate_calibration_rows(rows, gate=gate, bins=2, min_events=1)
        self.assertEqual({row["target"] for row in calibration if row["metric"] == "brier_score"}, {"RESCUE", "HARM"})
        self.assertTrue(any(row["metric"] == "reliability_bin" for row in calibration))
        svg = gate_calibration_svg(calibration)
        self.assertIn("<svg", svg)
        self.assertIn("Gate calibration", svg)

        captures = oracle_capture_rows(rows, gate=gate)
        self.assertTrue(captures)
        self.assertTrue(all(row["validity_scope"] == "same_row_exhaustive_replay" for row in captures))

    def test_gate_artifacts_ignore_non_exhaustive_rows(self) -> None:
        rows = [_row(system="confab", final_ok=True, a_ok=False, b_ok=False)]
        self.assertEqual(gate_ablation_rows(rows, gate=_FakeGate()), [])
        self.assertEqual(gate_calibration_rows(rows, gate=_FakeGate()), [])
        self.assertEqual(oracle_capture_rows(rows, gate=_FakeGate()), [])

    def test_paired_comparisons_include_strong_internal_baselines(self) -> None:
        rows = []
        for instance_id in ("i1", "i2"):
            rows.append(_row(instance_id=instance_id, system="confab", family="qwen", final_ok=True))
            for system in (
                "single_rag",
                "self_check",
                "self_consistency_k3",
                "confidence_only_routing",
                "random_budget_matched",
                "full_arbitration",
            ):
                rows.append(_row(instance_id=instance_id, system=system, family="qwen", final_ok=False))
        comparisons = paired_comparisons(rows)
        self.assertEqual({row["target_system"] for row in comparisons}, {"confab"})
        self.assertEqual(
            {row["baseline"] for row in comparisons},
            {
                "single_rag",
                "self_check",
                "self_consistency_k3",
                "confidence_only_routing",
                "random_budget_matched",
                "full_arbitration",
            },
        )

    def test_cross_family_comparison_uses_cross_family_full_arbitration(self) -> None:
        rows = []
        for instance_id in ("i1", "i2"):
            rows.append(
                _row(
                    instance_id=instance_id,
                    system="cross_family_confab",
                    family="llama+qwen|arb=llama",
                    final_ok=True,
                )
            )
            rows.append(
                _row(
                    instance_id=instance_id,
                    system="cross_family_full_arbitration",
                    family="llama+qwen|arb=llama",
                    final_ok=False,
                )
            )
        [comparison] = paired_comparisons(rows)
        self.assertEqual(comparison["target_system"], "cross_family_confab")
        self.assertEqual(comparison["baseline"], "cross_family_full_arbitration")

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
