from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from confab.evaluators import evaluate_financial_answer
from confab.provenance import evidence_support_score


class EvaluatorApplicabilityTests(unittest.TestCase):
    def test_unit_can_be_inherited_from_question_for_computed_answer(self) -> None:
        question = "What is the total amount in millions?"
        evidence = [{"evidence_id": "chunk_1", "text": "Pension: 7.4. Retiree medical: 3.8."}]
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
        }

        score = evidence_support_score(answer, evidence, question)

        self.assertTrue(score["evidence_supported"])
        self.assertNotIn("unit_not_supported", score["unsupported_reasons"])

    def test_lookup_does_not_require_formula_or_two_operands(self) -> None:
        question = "What was the pension obligation in millions?"
        evidence = [{"evidence_id": "chunk_1", "text": "Pension obligation: 729."}]
        answer = {
            "answer": "729 million",
            "normalized_value": 729,
            "unit": "million",
            "operation_type": "lookup",
            "formula": None,
            "operands": [{"name": "pension obligation", "value": 729, "unit": "million", "evidence_id": "chunk_1"}],
            "evidence_ids": ["chunk_1"],
        }

        score = evidence_support_score(answer, evidence, question)

        self.assertTrue(score["evidence_supported"])
        self.assertNotIn("formula_not_supported", score["unsupported_reasons"])

    def test_missing_period_does_not_fail_when_question_has_no_period(self) -> None:
        question = "What is the total amount in millions?"
        evidence = [{"evidence_id": "chunk_1", "text": "Pension: 7.4. Retiree medical: 3.8."}]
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
        }

        score = evidence_support_score(answer, evidence, question)

        self.assertTrue(score["evidence_supported"])
        self.assertNotIn("period_not_supported", score["unsupported_reasons"])

    def test_supplied_period_is_ignored_when_question_does_not_require_period(self) -> None:
        question = "What is the total amount expected to be paid in the next 12 months?"
        evidence = [{"evidence_id": "chunk_1", "text": "Pension: 729. Retiree medical and other: 170."}]
        answer = {
            "answer": "899 million",
            "normalized_value": 899,
            "unit": "million",
            "fiscal_period": "FY2014",
            "operation_type": "sum",
            "formula": "729 + 170",
            "operands": [
                {"name": "pension", "value": 729, "unit": "million", "evidence_id": "chunk_1"},
                {"name": "retiree medical and other", "value": 170, "unit": "million", "evidence_id": "chunk_1"},
            ],
            "evidence_ids": ["chunk_1"],
        }

        score = evidence_support_score(answer, evidence, question)

        self.assertTrue(score["evidence_supported"])
        self.assertNotIn("period_not_supported", score["unsupported_reasons"])

    def test_supplied_entity_is_ignored_when_question_does_not_require_entity(self) -> None:
        question = "What is the total amount expected to be paid in the next 12 months?"
        evidence = [{"evidence_id": "chunk_1", "text": "Pension: 729. Retiree medical and other: 170."}]
        answer = {
            "answer": "899 million",
            "normalized_value": 899,
            "unit": "million",
            "entity": "AAL",
            "operation_type": "sum",
            "formula": "729 + 170",
            "operands": [
                {"name": "pension", "value": 729, "unit": "million", "evidence_id": "chunk_1"},
                {"name": "retiree medical and other", "value": 170, "unit": "million", "evidence_id": "chunk_1"},
            ],
            "evidence_ids": ["chunk_1"],
        }

        score = evidence_support_score(answer, evidence, question)

        self.assertTrue(score["evidence_supported"])
        self.assertNotIn("entity_not_supported", score["unsupported_reasons"])

    def test_operand_support_matches_absolute_dollars_to_millions(self) -> None:
        question = "What is the total expected contingent payment in millions?"
        evidence = [{"evidence_id": "chunk_1", "text": "A payment of $ 5583333 and a payment of $ 5583333."}]
        answer = {
            "answer": "11.166666 million",
            "normalized_value": 11.166666,
            "unit": "million",
            "operation_type": "sum",
            "formula": "5.583333 + 5.583333",
            "operands": [
                {"name": "first payment", "value": 5.583333, "unit": "million", "evidence_id": "chunk_1"},
                {"name": "second payment", "value": 5.583333, "unit": "million", "evidence_id": "chunk_1"},
            ],
            "evidence_ids": ["chunk_1"],
        }

        score = evidence_support_score(answer, evidence, question)

        self.assertTrue(score["evidence_supported"])
        self.assertNotIn("operand_not_supported", score["unsupported_reasons"])

    def test_operand_support_matches_million_values_in_evidence(self) -> None:
        question = "What is the total balance of severance and lease termination costs in millions?"
        evidence = [{"evidence_id": "chunk_1", "text": "$ 0.3 million in severance and $ 0.1 million in lease termination costs."}]
        answer = {
            "answer": "0.4 million",
            "normalized_value": 0.4,
            "unit": "million",
            "operation_type": "sum",
            "formula": "0.3 + 0.1",
            "operands": [
                {"name": "severance", "value": 0.3, "unit": "million", "evidence_id": "chunk_1"},
                {"name": "lease termination costs", "value": 0.1, "unit": "million", "evidence_id": "chunk_1"},
            ],
            "evidence_ids": ["chunk_1"],
        }

        score = evidence_support_score(answer, evidence, question)

        self.assertTrue(score["evidence_supported"])
        self.assertNotIn("operand_not_supported", score["unsupported_reasons"])

    def test_evaluator_preserves_unsorted_retrieved_evidence_ids(self) -> None:
        question = "What is the total expected contingent payment in millions?"
        evidence = [
            {"evidence_id": "chunk_3", "text": "A payment of $ 5583333 and a payment of $ 5583333."},
            {"evidence_id": "chunk_1", "text": "Irrelevant table header only."},
        ]
        answer = {
            "answer": "11.166666 million",
            "normalized_value": 11.166666,
            "unit": "million",
            "operation_type": "sum",
            "formula": "5.583333 + 5.583333",
            "operands": [
                {"name": "first payment", "value": 5.583333, "unit": "million", "evidence_id": "chunk_3"},
                {"name": "second payment", "value": 5.583333, "unit": "million", "evidence_id": "chunk_3"},
            ],
            "evidence_ids": ["chunk_3"],
        }

        result = evaluate_financial_answer(answer, "11.2", question, evidence, {"chunk_1", "chunk_3"})

        self.assertTrue(result.evidence_supported)
        self.assertTrue(result.automatic_supported_correct)


if __name__ == "__main__":
    unittest.main()
