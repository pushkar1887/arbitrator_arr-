from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from confab.evidence import operand_coverage_score, select_evidence
from confab.retrievers import BM25LikeRetriever, TableAwareBM25Retriever, expand_query_terms
from confab.schemas import EvidenceRegime
from confab_lib import select_evidence as select_evidence_for_runner
from run_confab_experiment import finalize_record


TABLE_CONTEXT = """
Contingent consideration
Amounts in millions
| description | 2008 | 2009 | 2010 |
| expected contingent payments | 5.6 | 5.6 | 0.0 |
| unrelated tax payments | 1.0 | 2.0 | 3.0 |

Narrative text about unrelated revenue and cash balances.
"""

HYBRID_CONTEXT = """
Adobe Systems Incorporated page 64
Restructuring expense
Amounts in millions
The balance is comprised of $0.3 million in severance and related charges, $0.1 million in lease termination costs, and $0.4 million in canceled contracts.

Restructuring liability rollforward
| item | severance and related charges | lease termination costs | total |
| balance | 0.3 | 0.1 | 0.4 |
| cash payments | 0.7 | 3.6 | 0.4 |
"""


class PhaseCRetrievalTests(unittest.TestCase):
    def test_table_aware_chunk_preserves_section_unit_headers_row_and_values(self) -> None:
        retriever = TableAwareBM25Retriever()

        evidence = retriever.retrieve("total expected contingent payments in millions", TABLE_CONTEXT, top_k=3)

        self.assertTrue(evidence)
        top = evidence[0]
        self.assertRegex(top.evidence_id, r"^table_\d{3}_row_\d{3}$")
        self.assertIn("section: Contingent consideration", top.text)
        self.assertIn("unit: millions", top.text)
        self.assertIn("columns: description | 2008 | 2009 | 2010", top.text)
        self.assertIn("row: expected contingent payments", top.text)
        self.assertIn("values: 5.6 | 5.6 | 0.0", top.text)

    def test_query_expansion_adds_finqa_terms_years_units_and_operations(self) -> None:
        terms = set(expand_query_terms("What is the total rent expense in 2012, in millions?", finance_aware=True))

        self.assertIn("rent", terms)
        self.assertIn("lease", terms)
        self.assertIn("expense", terms)
        self.assertIn("2012", terms)
        self.assertIn("million", terms)
        self.assertIn("sum", terms)
        self.assertIn("combined", terms)

    def test_table_regime_uses_dynamic_top_k_and_logs_question_coverage(self) -> None:
        instance = {
            "question": "What is the total expected contingent payments in millions?",
            "context": TABLE_CONTEXT,
            "gold_answer": "11.2",
            "gold_evidence": [{"text": "expected contingent payments 5.6 5.6 0.0"}],
            "program": "add(5.6, 5.6)",
        }
        config = {
            "evidence_regime": EvidenceRegime.RETRIEVED_BM25_TABLE.value,
            "retriever_top_k": 1,
            "retrieval": {"top_k": 1, "dynamic_top_k_max": 10, "dynamic_top_k_min_coverage": 0.99},
        }

        rows = select_evidence_for_runner(instance, config)
        diagnostics = instance["_evidence_diagnostics"]

        self.assertTrue(rows)
        self.assertEqual(diagnostics["retriever_top_k_requested"], 1)
        self.assertEqual(diagnostics["retriever_top_k_used"], 10)
        self.assertTrue(diagnostics["dynamic_top_k_triggered"])
        self.assertIn("question_coverage_score", diagnostics)
        self.assertIn("operand_coverage_score", diagnostics)

    def test_runner_prefers_runtime_retriever_top_k_over_config_default(self) -> None:
        instance = {
            "question": "What is the total expected contingent payments in millions?",
            "context": TABLE_CONTEXT,
        }
        config = {
            "evidence_regime": EvidenceRegime.RETRIEVED_BM25_TABLE.value,
            "retriever_top_k": 2,
            "retrieval": {"top_k": 6, "dynamic_top_k_max": 10, "dynamic_top_k_min_coverage": 0.0},
        }

        rows = select_evidence_for_runner(instance, config)
        diagnostics = instance["_evidence_diagnostics"]

        self.assertEqual(len(rows), 2)
        self.assertEqual(diagnostics["retriever_top_k_requested"], 2)
        self.assertEqual(diagnostics["retriever_top_k_used"], 2)

    def test_table_regime_hybrid_includes_paragraph_and_table_evidence(self) -> None:
        instance = {
            "question": "for restructuring expense, what is the total balance of severance and related charges and lease termination costs in millions?",
            "context": HYBRID_CONTEXT,
        }
        config = {
            "evidence_regime": EvidenceRegime.RETRIEVED_BM25_TABLE.value,
            "retriever_top_k": 5,
            "retrieval": {"dynamic_top_k_max": 8, "dynamic_top_k_min_coverage": 0.0},
        }

        rows = select_evidence_for_runner(instance, config)
        diagnostics = instance["_evidence_diagnostics"]
        sources = {row["metadata"].get("retrieval_component") for row in rows}

        self.assertIn("old_bm25", sources)
        self.assertIn("table_bm25", sources)
        self.assertEqual(diagnostics["retriever"], "hybrid_safe_bm25")
        self.assertIn("line_item_coverage", diagnostics)
        self.assertTrue(diagnostics["unit_coverage"])
        self.assertGreaterEqual(diagnostics["numeric_density"], 2)

    def test_table_regime_falls_back_when_table_coverage_is_worse(self) -> None:
        context = (
            "Important paragraph: severance and related charges were $0.3 million and lease termination costs were $0.1 million. "
            "This restructuring expense paragraph has all operands.\n\n"
            "Unrelated table\n"
            "| item | 2008 | 2009 |\n"
            "| revenue | 10 | 11 |\n"
        )
        instance = {
            "question": "total restructuring expense severance and lease termination costs in millions",
            "context": context,
        }
        config = {
            "evidence_regime": EvidenceRegime.RETRIEVED_BM25_TABLE.value,
            "retriever_top_k": 3,
            "retrieval": {"dynamic_top_k_max": 3, "dynamic_top_k_min_coverage": 0.0},
        }

        rows = select_evidence_for_runner(instance, config)
        diagnostics = instance["_evidence_diagnostics"]

        self.assertEqual(diagnostics["hybrid_selection_policy"], "old_bm25_fallback")
        self.assertTrue(all(row["metadata"].get("retrieval_component") == "old_bm25" for row in rows))
        self.assertIn("severance", rows[0]["text"].lower())

    def test_final_record_exposes_retrieval_diagnostics_alias(self) -> None:
        instance = {
            "run_id": "run1",
            "protocol_version": "frozen_v3",
            "split": "pilot",
            "instance_id": "x1",
            "dataset": "finqa",
            "question": "What was revenue in millions?",
            "gold_answer": "10",
            "_evidence_diagnostics": {"retriever": "hybrid_safe_bm25", "numeric_density": 2},
        }
        evidence = [
            {
                "evidence_id": "chunk_1",
                "text": "Revenue was $10 million.",
                "evidence_regime": EvidenceRegime.RETRIEVED_BM25_TABLE.value,
            }
        ]
        answer = {
            "answer": "$10 million",
            "normalized_value": 10,
            "unit": "million",
            "operation_type": "lookup",
            "formula": None,
            "operands": [{"name": "revenue", "value": 10, "unit": "million", "evidence_id": "chunk_1"}],
            "evidence_ids": ["chunk_1"],
            "confidence": 0.9,
            "abstain": False,
        }

        record = finalize_record(instance, "single_rag", "llama", evidence, [], answer, False, None, None, {"answerer": "mock"})

        self.assertEqual(record["retrieval_diagnostics"], record["evidence_diagnostics"])
        self.assertEqual(record["retrieval_diagnostics"]["retriever"], "hybrid_safe_bm25")

    def test_operand_coverage_is_offline_diagnostic_only(self) -> None:
        selected = [{"text": "row: expected contingent payments\nvalues: 5.6 | 5.6 | 0.0"}]
        with_gold = operand_coverage_score(
            selected,
            {"question": "total payments", "program": "add(5.6, 5.6)", "gold_answer": "11.2"},
        )
        without_gold = operand_coverage_score(selected, {"question": "total payments"})

        self.assertGreater(with_gold["operand_coverage_score"], without_gold["operand_coverage_score"])
        self.assertTrue(with_gold["offline_diagnostic_only"])

    def test_old_bm25_regime_keeps_chunk_ids(self) -> None:
        instance = {"question": "What is revenue?", "context": "Revenue was $10 million. Net sales were $10 million."}

        evidence, gold_used = select_evidence(instance, EvidenceRegime.RETRIEVED_BM25, retriever=BM25LikeRetriever(), top_k=1)

        self.assertFalse(gold_used)
        self.assertTrue(evidence[0].evidence_id.startswith("chunk_"))
        self.assertEqual(evidence[0].source, EvidenceRegime.RETRIEVED_BM25.value)


if __name__ == "__main__":
    unittest.main()
