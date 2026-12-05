from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = ROOT / "confab_26"
sys.path.insert(0, str(PACKAGE_ROOT))
sys.path.insert(0, str(PACKAGE_ROOT / "scripts"))


class ScientificGuardrailTests(unittest.TestCase):
    def test_yes_no_polarity_mismatch_is_not_automatic_correct(self) -> None:
        from confab_lib import automatic_answer_correct

        gold = "No. The quick ratio was 0.96, below the 1x mark."
        pred = "Yes, the quick ratio was 0.96, so liquidity is healthy."

        self.assertFalse(automatic_answer_correct(pred, gold))

    def test_self_check_decoding_config_is_role_specific(self) -> None:
        from run_confab_experiment import get_decoding_config

        config = {
            "decoding": {
                "answerer": {"temperature": 0.7},
                "self_check": {"temperature": 0.0},
                "arbitrator": {"temperature": 0.1},
            }
        }

        self.assertEqual(get_decoding_config(config, "self_check"), {"temperature": 0.0})

    def test_retrieved_bm25_mode_never_returns_gold_evidence(self) -> None:
        from confab.evidence import select_evidence
        from confab.retrievers import BM25LikeRetriever
        from confab.schemas import EvidenceRegime

        instance = {
            "question": "What is net revenue?",
            "context": "Net revenue was $10 million. Operating income was $2 million.",
            "gold_evidence": [{"evidence_id": "gold_1", "text": "Net revenue was $10 million."}],
        }

        evidence, gold_used = select_evidence(
            instance,
            EvidenceRegime.RETRIEVED_BM25,
            retriever=BM25LikeRetriever(),
            top_k=2,
        )

        self.assertFalse(gold_used)
        self.assertTrue(evidence)
        self.assertTrue(all(not item.is_gold for item in evidence))
        self.assertTrue(all(not item.evidence_id.startswith("gold_") for item in evidence))

    def test_arbitration_harm_not_counted_as_useful_disagreement(self) -> None:
        from confab.evaluators import classify_arbitration_outcome

        row = {
            "answer_a_eval": {"final_correct": False},
            "answer_b_eval": {"final_correct": True},
            "final_eval": {"final_correct": False, "evidence_supported": False},
            "escalated": True,
        }

        self.assertEqual(classify_arbitration_outcome(row), "harm")

    def test_go_no_go_requires_manual_audit(self) -> None:
        from make_go_no_go_report import go_no_go

        metrics = {
            "manual_audit_n": 0,
            "manual_final_accuracy_delta_vs_single": 0.10,
            "manual_harm_rate": 0.0,
            "evidence_supported_rate": 1.0,
            "json_failure_rate": 0.0,
            "cost_per_supported_correct_delta_vs_full_arbitration": -0.2,
        }

        decision = go_no_go(metrics)

        self.assertEqual(decision["decision"], "NO-GO")
        self.assertIn("manual_audit_n < 100", decision["failures"])

    def test_random_budget_baseline_rate_is_configured_by_profile(self) -> None:
        from run_confab_experiment import random_budget_escalation_rate

        config = {
            "random_budget_matched": {
                "target_escalation_rate": 0.35,
                "escalation_rate_by_profile": {"balanced": 0.42},
            }
        }

        self.assertEqual(random_budget_escalation_rate(config, "balanced"), 0.42)
        self.assertEqual(random_budget_escalation_rate(config, "missing"), 0.35)
        self.assertEqual(random_budget_escalation_rate(config, "balanced", override=2.0), 1.0)

    def test_unlabeled_audit_rows_do_not_define_harm_rate(self) -> None:
        from evaluate_confab_outputs import manual_audit_summary

        summary = manual_audit_summary(
            [
                {
                    "system": "confab",
                    "final_correct": "",
                    "evidence_supported": "",
                    "arbitration_outcome": "",
                }
            ]
        )

        self.assertEqual(summary["labeled_n"], 0)
        self.assertNotIn("manual_harm_rate", summary)


if __name__ == "__main__":
    unittest.main()
