from __future__ import annotations

import unittest

from confab.answer_validation import (
    validate_answer_for_acceptance,
    validate_answer_pair_for_acceptance,
)


EVIDENCE = [
    {
        "evidence_id": "chunk_1",
        "text": "Goodwill was $50 million and total assets were $200 million in 2017.",
    }
]


class TestAnswerAcceptanceValidation(unittest.TestCase):
    def test_ratio_answer_is_invalid_when_formula_result_disagrees_with_value(self) -> None:
        answer = {
            "answer": "30%",
            "normalized_value": 30.0,
            "unit": "percent",
            "operation_type": "ratio",
            "formula": "50 / 200 * 100",
            "operands": [
                {
                    "name": "goodwill",
                    "role": "numerator",
                    "value": 50.0,
                    "unit": "million",
                    "evidence_id": "chunk_1",
                },
                {
                    "name": "total assets",
                    "role": "denominator",
                    "value": 200.0,
                    "unit": "million",
                    "evidence_id": "chunk_1",
                },
            ],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.8,
            "abstain": False,
        }

        result = validate_answer_for_acceptance(
            answer,
            EVIDENCE,
            "What percentage of total assets is goodwill?",
        )

        self.assertFalse(result["answer_valid_for_acceptance"])
        self.assertTrue(result["manual_required"])
        self.assertIn("calculation_inconsistent", result["acceptance_errors"])
        self.assertEqual(result["computed_value"], 25.0)

    def test_ratio_answer_is_valid_when_code_recomputes_stated_value(self) -> None:
        answer = {
            "answer": "25%",
            "normalized_value": 25.0,
            "unit": "percent",
            "operation_type": "ratio",
            "formula": "50 / 200 * 100",
            "operands": [
                {
                    "name": "goodwill",
                    "role": "numerator",
                    "value": 50.0,
                    "unit": "million",
                    "evidence_id": "chunk_1",
                },
                {
                    "name": "total assets",
                    "role": "denominator",
                    "value": 200.0,
                    "unit": "million",
                    "evidence_id": "chunk_1",
                },
            ],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.8,
            "abstain": False,
        }

        result = validate_answer_for_acceptance(
            answer,
            EVIDENCE,
            "What percentage of total assets is goodwill?",
        )

        self.assertTrue(result["answer_valid_for_acceptance"])
        self.assertFalse(result["acceptance_errors"])
        self.assertEqual(result["operand_role_rate"], 1.0)
        self.assertEqual(result["computed_value"], 25.0)

    def test_qualitative_answer_is_not_forced_to_have_formula_or_operands(self) -> None:
        answer = {
            "answer": "Yes, the filing describes material legal proceedings.",
            "normalized_value": None,
            "unit": None,
            "operation_type": "qualitative",
            "formula": None,
            "operands": [],
            "evidence_ids": ["chunk_2"],
            "confidence": 0.7,
            "abstain": False,
        }
        evidence = [
            {
                "evidence_id": "chunk_2",
                "text": "The company is involved in several material legal proceedings.",
            }
        ]

        result = validate_answer_for_acceptance(
            answer,
            evidence,
            "Does the company have material legal proceedings?",
        )

        self.assertTrue(result["qualitative_answer"])
        self.assertTrue(result["answer_valid_for_acceptance"])
        self.assertNotIn("missing_formula_for_computed_answer", result["acceptance_errors"])

    def test_both_invalid_candidates_trigger_manual_review(self) -> None:
        answer_a = {
            "answer": "30%",
            "normalized_value": 30.0,
            "unit": "percent",
            "operation_type": "ratio",
            "formula": "50 / 200 * 100",
            "operands": [
                {"name": "goodwill", "value": 50.0, "unit": "million", "evidence_id": "chunk_1"},
                {"name": "total assets", "value": 200.0, "unit": "million", "evidence_id": "chunk_1"},
            ],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.9,
            "abstain": False,
        }
        answer_b = {
            "answer": "40%",
            "normalized_value": 40.0,
            "unit": "percent",
            "operation_type": "ratio",
            "formula": "50 / 200 * 100",
            "operands": [
                {"name": "goodwill", "value": 50.0, "unit": "million", "evidence_id": "chunk_1"},
                {"name": "total assets", "value": 200.0, "unit": "million", "evidence_id": "chunk_1"},
            ],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.6,
            "abstain": False,
        }

        result = validate_answer_pair_for_acceptance(
            answer_a,
            answer_b,
            EVIDENCE,
            "What percentage of total assets is goodwill?",
        )

        self.assertTrue(result["manual_required"])
        self.assertEqual(result["reason"], "both_candidates_invalid")


if __name__ == "__main__":
    unittest.main()
