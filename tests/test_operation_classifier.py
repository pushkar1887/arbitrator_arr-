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


if __name__ == "__main__":
    unittest.main()
