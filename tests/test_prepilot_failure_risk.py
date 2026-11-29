from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from prepilot_failure_risk import (
    classify_failure_case,
    infer_dataset_from_path,
    retrieval_risk_for_instance,
    summarize_retrieval_risk,
    summarize_ab_confound,
    summarize_prompt_schema,
)


def _answer(value: float, *, confidence: float = 0.8) -> dict:
    return {
        "answer": f"{value} million",
        "normalized_value": value,
        "unit": "usd",
        "scale": "million",
        "operation_type": "lookup",
        "formula": None,
        "operands": [{"name": "revenue", "value": value, "evidence_id": "chunk_1"}],
        "evidence_ids": ["chunk_1"],
        "confidence": confidence,
        "abstain": False,
    }


def _eval(*, supported: bool, value: bool = True, evidence: bool = True) -> dict:
    return {
        "automatic_supported_correct": supported,
        "value_correct": value,
        "evidence_supported": evidence,
        "unit_correct": True,
        "year_correct": True,
        "operation_correct": True,
        "unsupported_claim": False,
    }


class PrepilotFailureRiskTests(unittest.TestCase):
    def test_infer_dataset_from_path(self) -> None:
        self.assertEqual(infer_dataset_from_path(Path("outputs/finqa_dev_norm.jsonl")), "finqa")
        self.assertEqual(infer_dataset_from_path(Path("outputs/financebench_dev_norm.jsonl")), "financebench")

    def test_summarize_ab_confound_reports_a_b_and_final(self) -> None:
        rows = [
            {
                "dataset": "finqa",
                "system": "full_arbitration",
                "family": "llama",
                "answer_a": _answer(10, confidence=0.6),
                "answer_b": _answer(20, confidence=0.9),
                "final_answer": _answer(20),
                "answer_a_eval": _eval(supported=False, value=False),
                "answer_b_eval": _eval(supported=True),
                "final_eval": _eval(supported=True),
            },
            {
                "dataset": "finqa",
                "system": "full_arbitration",
                "family": "llama",
                "answer_a": _answer(10),
                "answer_b": _answer(20),
                "final_answer": _answer(10),
                "answer_a_eval": _eval(supported=True),
                "answer_b_eval": _eval(supported=False, value=False),
                "final_eval": _eval(supported=True),
            },
        ]

        summary = summarize_ab_confound(rows)

        self.assertEqual(summary[0]["n"], 2)
        self.assertEqual(summary[0]["answer_a_supported_accuracy"], 0.5)
        self.assertEqual(summary[0]["answer_b_supported_accuracy"], 0.5)
        self.assertEqual(summary[0]["final_supported_accuracy"], 1.0)
        self.assertEqual(summary[0]["a_only_correct"], 1)
        self.assertEqual(summary[0]["b_only_correct"], 1)

    def test_classify_failure_case_prioritizes_retrieval_and_operation_errors(self) -> None:
        retrieval_miss = {
            "instance_id": "x1",
            "dataset": "finqa",
            "system": "full_arbitration",
            "family": "qwen",
            "question": "What is total revenue?",
            "final_answer": _answer(10),
            "final_eval": _eval(supported=False, value=True, evidence=False),
        }
        operation_error = {
            "instance_id": "x2",
            "dataset": "finqa",
            "system": "full_arbitration",
            "family": "qwen",
            "question": "What is the percentage change?",
            "final_answer": _answer(10),
            "final_eval": {
                **_eval(supported=False, value=False),
                "operation_correct": False,
            },
        }

        self.assertEqual(classify_failure_case(retrieval_miss)["failure_type"], "evidence_support_gap")
        self.assertEqual(classify_failure_case(operation_error)["failure_type"], "operation_error")

    def test_schema_summary_counts_operand_and_formula_presence(self) -> None:
        rows = [
            {"dataset": "finqa", "system": "single_rag", "family": "llama", "final_answer": _answer(10)},
            {
                "dataset": "finqa",
                "system": "single_rag",
                "family": "llama",
                "final_answer": {**_answer(10), "operation_type": "sum", "formula": None, "operands": []},
            },
        ]

        summary = summarize_prompt_schema(rows)

        self.assertEqual(summary[0]["n"], 2)
        self.assertEqual(summary[0]["schema_valid_rate"], 0.5)
        self.assertEqual(summary[0]["computed_answer_n"], 1)
        self.assertEqual(summary[0]["formula_presence_rate"], 0.0)
        self.assertEqual(summary[0]["operand_presence_rate"], 0.0)

    def test_retrieval_risk_for_instance_reports_topk_coverage(self) -> None:
        instance = {
            "instance_id": "r1",
            "dataset": "finqa",
            "question": "What is the total revenue in 2020 in millions?",
            "context": "Revenue was 10 million in 2020. Other cost was 2 million.",
            "program": "add(10, 2)",
        }

        rows = retrieval_risk_for_instance(instance, top_ks=[1, 2])

        self.assertEqual([row["top_k"] for row in rows], [1, 1, 2, 2])
        self.assertEqual({row["dataset"] for row in rows}, {"finqa"})
        self.assertIn("old_bm25", {row["variant"] for row in rows})
        self.assertTrue(all("retrieval_risk" in row for row in rows))

    def test_summarize_retrieval_risk_groups_by_variant_and_topk(self) -> None:
        rows = [
            {
                "dataset": "finqa",
                "variant": "old_bm25",
                "top_k": 5,
                "all_operands_present_at_k": True,
                "operand_recall_at_k": 1.0,
                "unit_context_present_at_k": True,
                "period_present_at_k": True,
                "retrieval_risk": "low",
            },
            {
                "dataset": "finqa",
                "variant": "old_bm25",
                "top_k": 5,
                "all_operands_present_at_k": False,
                "operand_recall_at_k": 0.5,
                "unit_context_present_at_k": True,
                "period_present_at_k": False,
                "retrieval_risk": "missing_all_operands;missing_period_context",
            },
        ]

        summary = summarize_retrieval_risk(rows)

        self.assertEqual(summary[0]["n"], 2)
        self.assertEqual(summary[0]["risk_row_rate"], 0.5)
        self.assertEqual(summary[0]["all_operands_present_at_k"], 0.5)
        self.assertEqual(summary[0]["period_present_at_k"], 0.5)


if __name__ == "__main__":
    unittest.main()
