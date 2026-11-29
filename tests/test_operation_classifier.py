from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from confab.finance import infer_operation_type


class OperationClassifierTests(unittest.TestCase):
    def test_total_amount_not_percentage_change(self) -> None:
        q = "What is the total amount expected to be paid in the next 12 months?"

        self.assertIn(infer_operation_type(q), {"sum", "lookup", "sum_or_lookup"})

    def test_percent_of_total_is_ratio_not_sum(self) -> None:
        q = "What percent of total commitments expire in 1-3 years?"

        self.assertEqual(infer_operation_type(q), "ratio")

    def test_portion_of_total_is_ratio_not_sum(self) -> None:
        q = "What portion of the total investment is allocated to mutual funds in 2011?"

        self.assertEqual(infer_operation_type(q), "ratio")

    def test_roa_definition_is_return_rate_not_sum(self) -> None:
        q = (
            "What is AES's FY2022 return on assets (ROA)? "
            "ROA is defined as FY2022 net income / average total assets."
        )

        self.assertIn(infer_operation_type(q), {"return_rate", "ratio"})


if __name__ == "__main__":
    unittest.main()
