from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from confab.finance import infer_unit, unit_correct


class UnitInferenceFromQuestionTests(unittest.TestCase):
    def test_gold_inherits_million_from_question(self) -> None:
        question = "What is the total amount in millions?"
        gold = "11.2"
        pred = "11.2 million"

        self.assertIsNone(infer_unit(gold))
        self.assertEqual(infer_unit(question), "million")
        self.assertTrue(unit_correct(pred, gold, question))


if __name__ == "__main__":
    unittest.main()
