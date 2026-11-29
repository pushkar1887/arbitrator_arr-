import unittest

from confab.evaluators import evaluate_financial_answer
from confab.provenance import evidence_support_score


class QualitativeFinanceBenchEvaluatorTests(unittest.TestCase):
    def test_categorical_customer_answer_supported_without_numeric_value(self) -> None:
        question = "Who are the primary customers of Boeing as of FY2022?"
        gold = "Boeing's primary customers are commercial airlines and the U.S. government."
        evidence = [
            {
                "evidence_id": "gold_1",
                "text": (
                    "Boeing develops, produces and markets commercial jet aircraft for commercial airline "
                    "customers. Boeing also provides defense, space and security systems to the U.S. "
                    "government and its agencies."
                ),
            }
        ]
        answer = {
            "answer": "Boeing's primary customers are commercial airlines and the U.S. government.",
            "normalized_value": None,
            "unit": None,
            "scale": None,
            "fiscal_period": "FY2022",
            "entity": "Boeing",
            "operation_type": "qualitative",
            "formula": None,
            "operands": [],
            "evidence_ids": ["gold_1"],
            "confidence": 0.9,
            "abstain": False,
        }

        result = evaluate_financial_answer(answer, gold, question, evidence)

        self.assertTrue(result.value_correct)
        self.assertTrue(result.evidence_supported)
        self.assertTrue(result.supported_correct)
        self.assertNotIn("value_not_supported", result.unsupported_reasons)

    def test_comparison_winner_supported_by_table_values(self) -> None:
        question = "Which region had the Highest EBITDAR Contribution for MGM during FY2022?"
        gold = "Las Vegas resorts contributed the highest EBITDAR during FY2022."
        evidence = [
            {
                "evidence_id": "gold_1",
                "text": (
                    "Twelve months ended December 31, 2022: Las Vegas Strip Resorts $3,142,308; "
                    "Regional Operations $1,294,630; MGM China $(203,136); Management and other "
                    "operations $(11,934)."
                ),
            }
        ]
        answer = {
            "answer": "Las Vegas Strip Resorts",
            "normalized_value": None,
            "unit": None,
            "scale": None,
            "fiscal_period": "FY2022",
            "entity": "MGM",
            "operation_type": "lookup",
            "formula": None,
            "operands": [
                {
                    "name": "Las Vegas Strip Resorts EBITDAR Contribution",
                    "role": "value",
                    "value": 3142308,
                    "unit": "usd",
                    "scale": "thousand",
                    "period": "FY2022",
                    "evidence_id": "gold_1",
                    "source_quote": "Las Vegas Strip Resorts $3,142,308",
                }
            ],
            "evidence_ids": ["gold_1"],
            "confidence": 0.95,
            "abstain": False,
        }

        result = evaluate_financial_answer(answer, gold, question, evidence)

        self.assertTrue(result.value_correct)
        self.assertTrue(result.evidence_supported)
        self.assertTrue(result.supported_correct)

    def test_qualitative_driver_answer_uses_claim_support_not_value_support(self) -> None:
        question = (
            "What drove operating margin change as of the FY22 for AMD? If operating margin is not a useful "
            "metric for a company like this, then please state that and explain why."
        )
        evidence = [
            {
                "evidence_id": "gold_1",
                "text": (
                    "Operating income decreased in 2022 compared to 2021. The decrease was primarily due to "
                    "amortization of intangible assets associated with the Xilinx acquisition."
                ),
            }
        ]
        answer = {
            "answer": (
                "AMD's operating margin changed because operating income decreased, primarily due to "
                "amortization of intangible assets from the Xilinx acquisition."
            ),
            "normalized_value": None,
            "unit": None,
            "scale": None,
            "fiscal_period": "FY2022",
            "entity": "AMD",
            "operation_type": "qualitative",
            "formula": None,
            "operands": [],
            "evidence_ids": ["gold_1"],
            "confidence": 0.86,
            "abstain": False,
        }

        support = evidence_support_score(answer, evidence, question)

        self.assertTrue(support["evidence_supported"])
        self.assertNotIn("value_not_supported", support["unsupported_reasons"])

    def test_bare_yes_answer_supported_by_question_terms_and_affirming_evidence(self) -> None:
        question = "Does 3M maintain a stable trend of dividend distribution?"
        evidence = [
            {
                "evidence_id": "gold_1",
                "text": (
                    "3M marked the 65th consecutive year of dividend increases. "
                    "The company has paid dividends to shareholders without interruption."
                ),
            }
        ]
        answer = {
            "answer": "yes",
            "normalized_value": None,
            "unit": None,
            "scale": None,
            "fiscal_period": None,
            "entity": "3M",
            "operation_type": "yes_no",
            "formula": None,
            "operands": [],
            "evidence_ids": ["gold_1"],
            "confidence": 0.92,
            "abstain": False,
        }

        support = evidence_support_score(answer, evidence, question)

        self.assertTrue(support["evidence_supported"])
        self.assertNotIn("value_not_supported", support["unsupported_reasons"])

    def test_numeric_computation_with_inconsistent_formula_is_not_supported_correct(self) -> None:
        question = (
            "What is the FY2017 - FY2019 3 year average of capex as a % of revenue? "
            "Answer in units of percents and round to one decimal place."
        )
        gold = "1.9%"
        evidence = [
            {
                "evidence_id": "gold_1",
                "text": "2017 capex percent 1.8%; 2018 capex percent 2.0%; 2019 capex percent 1.9%.",
            }
        ]
        answer = {
            "answer": "2.1%",
            "normalized_value": 2.1,
            "unit": "percent",
            "scale": None,
            "fiscal_period": "FY2017-FY2019",
            "entity": None,
            "operation_type": "average",
            "formula": "(1.8 + 2.0 + 1.9) / 3",
            "operands": [
                {"name": "2017 capex percent", "role": "value", "value": 1.8, "unit": "percent", "period": "2017", "evidence_id": "gold_1", "source_quote": "2017 capex percent 1.8%"},
                {"name": "2018 capex percent", "role": "value", "value": 2.0, "unit": "percent", "period": "2018", "evidence_id": "gold_1", "source_quote": "2018 capex percent 2.0%"},
                {"name": "2019 capex percent", "role": "value", "value": 1.9, "unit": "percent", "period": "2019", "evidence_id": "gold_1", "source_quote": "2019 capex percent 1.9%"},
            ],
            "evidence_ids": ["gold_1"],
            "confidence": 0.9,
            "abstain": False,
        }

        result = evaluate_financial_answer(answer, gold, question, evidence)

        self.assertFalse(result.supported_correct)


if __name__ == "__main__":
    unittest.main()
