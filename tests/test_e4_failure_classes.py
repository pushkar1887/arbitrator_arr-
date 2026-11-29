from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from confab.evaluators import evaluate_financial_answer
from confab.finance import infer_operation_type, operation_compatible, period_assertion_ok
from confab.formula_engine import check_formula
from confab.provenance import evidence_support_score


class ElevenFailureClassRegressionTests(unittest.TestCase):
    def test_maturity_bucket_after_year_is_not_fiscal_period_mismatch(self) -> None:
        question = "what was the percent of the total long-term debt obligations that was due after 2011"
        self.assertTrue(
            period_assertion_ok(
                "2006",
                question,
                operation_type="ratio",
                operand_periods=["after 2011", "2006"],
            )
        )

    def test_cumulative_total_return_is_return_rate_compatible(self) -> None:
        question = "what was the percentage cumulative total return for the five year period ended 31-dec-2017 of citi common stock?"
        expected = infer_operation_type(question)
        self.assertIn(expected, {"return_rate", "percentage_change"})
        self.assertTrue(operation_compatible("percentage_change", expected))
        self.assertTrue(operation_compatible("return_rate", expected))

    def test_cumulative_return_answer_is_evidence_supported(self) -> None:
        question = "what was the percentage cumulative total return for the five year period ended 31-dec-2017 of citi common stock?"
        evidence = [
            {
                "evidence_id": "chunk_1",
                "text": "Citi common stock cumulative total return: 31-Dec-2012 100.0; 31-Dec-2017 193.5.",
            }
        ]
        answer = {
            "answer": "93.5%",
            "normalized_value": 93.5,
            "unit": "percent",
            "operation_type": "percentage_change",
            "formula": "(193.5 - 100) / 100",
            "operands": [
                {"name": "Citi common stock return", "value": 193.5, "period": "31-dec-2017", "evidence_id": "chunk_1", "source_quote": "193.5"},
                {"name": "initial investment", "value": 100, "period": "31-dec-2012", "evidence_id": "chunk_1", "source_quote": "100.0"},
            ],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.95,
        }
        result = evaluate_financial_answer(answer, "93.5%", question, evidence, {"chunk_1"})
        self.assertTrue(result.supported_correct, result)

    def test_ocr_possessive_noise_does_not_break_entity_support(self) -> None:
        question = "what was the percentage cumulative total return for the five year period ended 31-dec-2017 of citi common stock?"
        evidence = [
            {
                "evidence_id": "chunk_1",
                "text": "comparison of five-year cumulative total return on citi 2019s common stock. 31-dec-2012 | 100.0 31-dec-2017 | 193.5",
            }
        ]
        answer = {
            "answer": "93.5%",
            "normalized_value": 93.5,
            "unit": "percent",
            "entity": "Citi common stock",
            "operation_type": "percentage_change",
            "formula": "(193.5 - 100) / 100",
            "operands": [
                {"name": "Citi common stock return", "value": 193.5, "period": "31-dec-2017", "evidence_id": "chunk_1", "source_quote": "193.5"},
                {"name": "Initial investment", "value": 100, "period": "31-dec-2012", "evidence_id": "chunk_1", "source_quote": "100.0"},
            ],
            "evidence_ids": ["chunk_1"],
        }
        result = evaluate_financial_answer(answer, "93.5%", question, evidence, {"chunk_1"})
        self.assertTrue(result.supported_correct, result)

    def test_sum_operands_can_match_large_unscaled_gold(self) -> None:
        question = "what is the total value of net operating loss carryforwards?"
        evidence = [
            {
                "evidence_id": "chunk_4",
                "text": "Federal net operating loss carryforwards 2,157,503. State net operating loss carryforwards 2,418,012.",
            }
        ]
        answer = {
            "answer": "$4.58 billion",
            "normalized_value": 4576,
            "unit": "usd",
            "scale": "million",
            "operation_type": "sum",
            "formula": "2157503 + 2418012",
            "operands": [
                {"name": "federal net operating loss carryforwards", "value": 2157503, "scale": "thousand", "evidence_id": "chunk_4"},
                {"name": "state net operating loss carryforwards", "value": 2418012, "scale": "thousand", "evidence_id": "chunk_4"},
            ],
            "evidence_ids": ["chunk_4"],
        }
        result = evaluate_financial_answer(answer, "4575515", question, evidence, {"chunk_4"})
        self.assertTrue(result.value_correct)
        self.assertTrue(result.supported_correct, result)

    def test_formula_engine_matches_operand_scale_to_answer_scale(self) -> None:
        result = check_formula(
            "2157503 + 2418012",
            [
                {"name": "federal net operating loss carryforwards", "value": 2157503, "scale": "thousand"},
                {"name": "state net operating loss carryforwards", "value": 2418012, "scale": "thousand"},
            ],
            4576,
            unit="usd",
            scale="million",
            operation_type="sum",
            numeric_derivation="2157503 + 2418012 = 4575515, then 4575515 / 1000 = 4575.515, rounded to 4576",
        )
        self.assertTrue(result["calculation_consistent"], result)

    def test_not_available_is_not_supported_when_gold_has_numeric_answer(self) -> None:
        question = "what was jpmorgan chase & co's common equity tier 1 ( cet1 ) ratio in 2008?"
        evidence = [{"evidence_id": "chunk_4", "text": "Common Equity Tier 1 (CET1) ratio 2008 10.94%."}]
        answer = {
            "answer": "Not available",
            "normalized_value": None,
            "unit": None,
            "operation_type": "lookup",
            "formula": None,
            "operands": [{"name": "Common Equity Tier 1 ratio", "value": None, "period": "2008", "evidence_id": "chunk_4"}],
            "evidence_ids": ["chunk_4"],
        }
        result = evaluate_financial_answer(answer, "10.94%", question, evidence, {"chunk_4"})
        self.assertFalse(result.supported_correct)
        self.assertFalse(result.value_correct)

    def test_listing_components_is_not_total_answer(self) -> None:
        question = "in millions what was total residential mortgages balance for 2013 and 2012?"
        evidence = [{"evidence_id": "chunk_4", "text": "Residential mortgages 2013 1,356; 2012 2,220; total 3,576."}]
        answer = {
            "answer": "$1356 million and $2220 million",
            "normalized_value": 1356,
            "unit": "usd",
            "scale": "million",
            "operation_type": "lookup",
            "formula": None,
            "operands": [
                {"name": "2013 total residential mortgages", "value": 1356, "period": "2013", "evidence_id": "chunk_4"},
                {"name": "2012 total residential mortgages", "value": 2220, "period": "2012", "evidence_id": "chunk_4"},
            ],
            "evidence_ids": ["chunk_4"],
        }
        result = evaluate_financial_answer(answer, "3576", question, evidence, {"chunk_4"})
        self.assertFalse(result.supported_correct)
        self.assertFalse(result.value_correct)

    def test_sum_or_lookup_without_formula_does_not_get_operand_sum_rescue(self) -> None:
        question = "in millions what was total residential mortgages balance for 2013 and 2012?"
        evidence = [{"evidence_id": "chunk_4", "text": "total residential mortgages | 1356 | 2220"}]
        answer = {
            "answer": "$1356 million and $2220 million",
            "normalized_value": 1356,
            "unit": "usd",
            "scale": "million",
            "operation_type": "sum_or_lookup",
            "formula": None,
            "operands": [
                {"name": "2013 total residential mortgages", "value": 1356, "period": "2013", "evidence_id": "chunk_4"},
                {"name": "2012 total residential mortgages", "value": 2220, "period": "2012", "evidence_id": "chunk_4"},
            ],
            "evidence_ids": ["chunk_4"],
        }
        result = evaluate_financial_answer(answer, "3576", question, evidence, {"chunk_4"})
        self.assertFalse(result.supported_correct)
        self.assertFalse(result.value_correct)


if __name__ == "__main__":
    unittest.main()
