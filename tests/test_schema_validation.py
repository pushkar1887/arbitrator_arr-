from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from confab.schemas import validate_answer_schema
from evaluate_confab_outputs import summarize_group
from run_confab_experiment import call_json


class DummyClient:
    def __init__(self, responses: list[dict]) -> None:
        self.responses = list(responses)
        self.calls: list[dict] = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        response_obj = self.responses.pop(0)
        prompt_text = "\n\n".join(m.get("content", "") for m in kwargs.get("messages", []))
        return {
            "ok": True,
            "model": kwargs.get("model", "dummy"),
            "response_text": json.dumps(response_obj),
            "reasoning_content": "",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            "latency_s": 0.01,
            "key_name": "dummy",
            "error": None,
            "prompt_text": prompt_text,
        }


class SchemaValidationTests(unittest.TestCase):
    def test_computed_answer_missing_operands_is_invalid(self) -> None:
        answer = {
            "answer": "11.2 million",
            "normalized_value": 11.2,
            "unit": "million",
            "operation_type": "sum",
            "formula": None,
            "operands": [],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.8,
            "abstain": False,
        }

        result = validate_answer_schema(answer, {"chunk_1"})

        self.assertFalse(result["schema_valid"])
        self.assertIn("missing_formula_for_computed_answer", result["schema_errors"])
        self.assertIn("missing_operands_for_computed_answer", result["schema_errors"])

    def test_computed_answer_with_operand_evidence_is_valid(self) -> None:
        answer = {
            "answer": "11.2 million",
            "normalized_value": 11.2,
            "unit": "million",
            "operation_type": "sum",
            "formula": "7.4 + 3.8",
            "operands": [
                {"name": "pension", "value": 7.4, "unit": "million", "evidence_id": "chunk_1"},
                {"name": "retiree medical", "value": 3.8, "unit": "million", "evidence_id": "chunk_1"},
            ],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.8,
            "abstain": False,
        }

        result = validate_answer_schema(answer, {"chunk_1"})

        self.assertTrue(result["schema_valid"])
        self.assertEqual(result["operand_evidence_id_rate"], 1.0)
        self.assertTrue(result["valid_citation"])

    def test_call_json_retries_once_and_returns_repaired_schema(self) -> None:
        invalid = {
            "answer": "11.2 million",
            "normalized_value": 11.2,
            "unit": "million",
            "operation_type": "sum",
            "formula": None,
            "operands": [],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.8,
            "abstain": False,
        }
        repaired = {
            "answer": "11.2 million",
            "normalized_value": 11.2,
            "unit": "million",
            "operation_type": "sum",
            "formula": "7.4 + 3.8",
            "operands": [
                {"name": "pension", "value": 7.4, "unit": "million", "evidence_id": "chunk_1"},
                {"name": "retiree medical", "value": 3.8, "unit": "million", "evidence_id": "chunk_1"},
            ],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.8,
            "abstain": False,
        }
        client = DummyClient([invalid, repaired])

        obj, call, warning = call_json(
            client,
            config={"decoding": {"answerer": {"temperature": 0.1, "top_p": 1.0, "max_tokens": 400}}},
            model="dummy",
            messages=[{"role": "user", "content": "Question with [evidence_id: chunk_1]"}],
            role="answerer",
            mock=False,
            instance={"question": "What is the total amount in millions?", "_active_evidence_ids": ["chunk_1"]},
            family="llama",
            system="single_rag",
        )

        self.assertEqual(len(client.calls), 2)
        self.assertTrue(obj["schema_valid"])
        self.assertEqual(warning, "schema_repaired")
        self.assertTrue(call["schema_repair_attempted"])

    def test_call_json_marks_persistent_invalid_schema(self) -> None:
        invalid = {
            "answer": "11.2 million",
            "normalized_value": 11.2,
            "unit": "million",
            "operation_type": "sum",
            "formula": None,
            "operands": [],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.8,
            "abstain": False,
        }
        client = DummyClient([invalid, invalid])

        obj, call, warning = call_json(
            client,
            config={"decoding": {"answerer": {"temperature": 0.1, "top_p": 1.0, "max_tokens": 400}}},
            model="dummy",
            messages=[{"role": "user", "content": "Question with [evidence_id: chunk_1]"}],
            role="answerer",
            mock=False,
            instance={"question": "What is the total amount in millions?", "_active_evidence_ids": ["chunk_1"]},
            family="llama",
            system="single_rag",
        )

        self.assertEqual(len(client.calls), 2)
        self.assertFalse(obj["schema_valid"])
        self.assertEqual(warning, "schema_missing_operands")
        self.assertTrue(obj["manual_required"])
        self.assertTrue(call["schema_repair_attempted"])

    def test_summarize_group_reports_prompt_compliance_metrics(self) -> None:
        rows = [
            {
                "final_answer": {
                    "schema_valid": True,
                    "answer": "11.2 million",
                    "normalized_value": 11.2,
                    "unit": "million",
                    "operation_type": "sum",
                    "formula": "7.4 + 3.8",
                    "operands": [
                        {"value": 7.4, "evidence_id": "chunk_1"},
                        {"value": 3.8, "evidence_id": "chunk_1"},
                    ],
                    "evidence_ids": ["chunk_1"],
                    "confidence": 0.8,
                    "abstain": False,
                },
                "final_eval": {"automatic_supported_correct": True, "evidence_supported": True, "calculation_consistent": True},
                "evidence": [{"evidence_id": "chunk_1", "text": "Pension 7.4 retiree medical 3.8"}],
                "usage": {"total_tokens": 10},
            },
            {
                "final_answer": {
                    "schema_valid": False,
                    "answer": "11.2 million",
                    "normalized_value": 11.2,
                    "unit": "million",
                    "operation_type": "sum",
                    "formula": None,
                    "operands": [],
                    "evidence_ids": ["chunk_9"],
                    "confidence": 0.8,
                    "abstain": False,
                },
                "final_eval": {"automatic_supported_correct": False, "evidence_supported": False, "calculation_consistent": False},
                "evidence": [{"evidence_id": "chunk_1", "text": "Pension 7.4 retiree medical 3.8"}],
                "usage": {"total_tokens": 10},
            },
        ]

        summary = summarize_group(rows)

        self.assertEqual(summary["schema_valid_rate"], 0.5)
        self.assertEqual(summary["operand_presence_rate"], 0.5)
        self.assertEqual(summary["formula_presence_rate"], 0.5)
        self.assertEqual(summary["operand_evidence_id_rate"], 0.5)
        self.assertEqual(summary["valid_citation_rate"], 0.5)
        self.assertEqual(summary["calculation_consistency_rate"], 0.5)


if __name__ == "__main__":
    unittest.main()
