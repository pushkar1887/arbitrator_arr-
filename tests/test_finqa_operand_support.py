from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from confab.provenance import evidence_support_score


class FinQAOperandSupportTests(unittest.TestCase):
    def test_computed_answer_supported_without_final_value_in_evidence(self) -> None:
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
        self.assertTrue(score["computed_answer_supported"])
        self.assertFalse(score["final_value_directly_supported"])


if __name__ == "__main__":
    unittest.main()
