from __future__ import annotations

import json
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _row(instance_id: str, baseline_ok: bool, final_ok: bool, signal: float) -> dict:
    return {
        "instance_id": instance_id,
        "dataset": "finqa",
        "system": "full_arbitration",
        "family": "qwen",
        "threshold_profile": "balanced",
        "evidence_regime": "retrieved_bm25",
        "answer_a": {"answer": "10", "confidence": 1.0 - signal, "abstain": False, "schema_valid": True},
        "answer_b": {"answer": "10", "confidence": 1.0 - signal, "abstain": False, "schema_valid": True},
        "final_answer": {"answer": "10", "confidence": 0.8},
        "answer_a_eval": {"automatic_supported_correct": baseline_ok, "evidence_supported": baseline_ok},
        "answer_b_eval": {"automatic_supported_correct": baseline_ok, "evidence_supported": baseline_ok},
        "final_eval": {"automatic_supported_correct": final_ok, "auto_eval_version": "fixture_v1"},
        "conflict": {
            "answer_similarity": 1.0 - signal,
            "numeric_relative_diff": signal,
            "evidence_overlap": 1.0 - signal,
            "confidence_gap": 0.0,
            "abstain_disagreement": False,
            "unit_mismatch": signal > 0.7,
            "period_mismatch": False,
            "entity_mismatch": False,
            "operation_mismatch": signal > 0.8,
            "polarity_mismatch": False,
            "evidence_support_mismatch": False,
            "agree_but_both_unsupported": not baseline_ok,
            "triggered_rules": ["unit_mismatch"] if signal > 0.7 else [],
            "conflict_score": signal,
        },
        "calls": [
            {"usage": {"total_tokens": 10}, "latency_s": 0.1},
            {"usage": {"total_tokens": 10}, "latency_s": 0.1},
            {"usage": {"total_tokens": 5}, "latency_s": 0.05},
        ],
        "escalated": True,
    }


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


class CounterfactualCliTests(unittest.TestCase):
    def test_cli_emits_provenance_and_diagnostic_only_g1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            train = root / "train.jsonl"
            eval_path = root / "eval.jsonl"
            out = root / "out"
            rows = [
                _row("rescue", False, True, 0.9),
                _row("harm", True, False, 0.8),
                _row("stable_right", True, True, 0.1),
                _row("stable_wrong", False, False, 0.2),
            ]
            _write_jsonl(train, rows)
            _write_jsonl(eval_path, rows)
            command = [
                sys.executable,
                str(ROOT / "scripts" / "evaluate_counterfactual_policies.py"),
                "--train",
                str(train),
                "--eval",
                str(eval_path),
                "--gate_config",
                str(ROOT / "configs" / "gate_v7_frozen.json"),
                "--experiment_config",
                str(ROOT / "configs" / "confab_pilot_config.json"),
                "--out_dir",
                str(out),
                "--min_events",
                "1",
                "--budgets",
                "0,1,2,4",
                "--no_recompute_auto_eval",
            ]
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads((out / "g1_report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["confirmation_status"], "retrospective_diagnostic_only")
            self.assertEqual(report["train_label_counts"], {"HARM": 1, "NEUTRAL": 2, "RESCUE": 1})
            self.assertIn(report["directional_result"], {"CONSISTENT_POSITIVE", "NOT_CONSISTENT"})
            self.assertTrue(report["input_hashes"])
            self.assertEqual(report["command_arguments"]["kappa"], 1.5)
            self.assertEqual(report["command_arguments"]["min_events"], 1)
            self.assertEqual(report["command_arguments"]["budgets"], "0,1,2,4")
            self.assertTrue(report["event_sufficiency"]["training"]["RESCUE"]["sufficient"])
            self.assertTrue(report["event_sufficiency"]["training"]["HARM"]["sufficient"])
            self.assertEqual(len(report["event_sufficiency"]["evaluation_groups"]), 1)
            self.assertTrue(report["event_sufficiency"]["evaluation_groups"][0]["sufficient"])
            self.assertEqual(
                report["feature_names"]["contract"],
                [
                    "unit_mismatch",
                    "period_mismatch",
                    "entity_mismatch",
                    "operation_mismatch",
                    "polarity_mismatch",
                ],
            )
            self.assertTrue(report["implementation_hashes"])
            for name in [
                "counterfactual_train.csv",
                "counterfactual_eval.csv",
                "predictor_metrics.csv",
                "policy_operating_points.csv",
                "policy_curves.csv",
                "g1_report.md",
            ]:
                self.assertTrue((out / name).exists(), name)
            with (out / "matched_budget_comparisons.csv").open(encoding="utf-8") as handle:
                matched = list(csv.DictReader(handle))
            self.assertEqual(
                {row["matching_basis"] for row in matched},
                {"arbitrator_tokens", "escalation_count"},
            )
            with (out / "predictor_metrics.csv").open(encoding="utf-8") as handle:
                predictor_rows = list(csv.DictReader(handle))
            confidence_rows = [
                row
                for row in predictor_rows
                if row["model"] in {"raw_confidence_rank", "calibrated_confidence_rank"}
            ]
            self.assertEqual(
                {row["target"] for row in confidence_rows},
                {"BASELINE_ERROR", "RESCUE", "HARM"},
            )
            self.assertTrue(
                all(
                    row["brier_score"] == ""
                    for row in confidence_rows
                    if row["target"] in {"RESCUE", "HARM"}
                )
            )
            with (out / "predictor_reliability.csv").open(encoding="utf-8") as handle:
                reliability_rows = list(csv.DictReader(handle))
            self.assertFalse(
                any(
                    row["model"] in {"raw_confidence_rank", "calibrated_confidence_rank"}
                    and row["target"] in {"RESCUE", "HARM"}
                    for row in reliability_rows
                )
            )


if __name__ == "__main__":
    unittest.main()
