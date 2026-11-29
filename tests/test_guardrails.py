from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from confab.audit import audit_validity
from confab.evaluators import evaluate_financial_answer
from confab.evidence import select_evidence
from confab.finance import extract_fiscal_period, infer_operation, normalize_amounts, validate_derivation
from confab.gating import compute_conflict
from confab.provenance import evidence_support_score
from confab.schemas import EvidenceRegime
from confab.significance import mcnemar_exact
from confab_lib import answerer_prompt, arbitrator_prompt
from evaluate_confab_outputs import complementarity_summary, manual_auto_agreement_rows
from make_go_no_go_report import go_no_go, report_metrics
from prepare_public_data import normalize_financebench
from run_confab_experiment import build_run_key


class GuardrailTests(unittest.TestCase):
    def test_financebench_evidence_is_not_public_context(self) -> None:
        rows = [
            {
                "id": "fb1",
                "question": "What was revenue?",
                "answer": "$10 million",
                "evidence": "Revenue was $10 million.",
            }
        ]
        [row] = normalize_financebench(rows, "pilot")
        self.assertEqual(row["context"], "")
        self.assertEqual(row["gold_evidence"][0]["text"], "Revenue was $10 million.")
        self.assertEqual(row["preselected_evidence"], [])

    def test_retrieved_bm25_requires_public_context(self) -> None:
        with self.assertRaisesRegex(ValueError, "non-empty public context"):
            select_evidence({"question": "Revenue?", "context": "", "gold_evidence": [{"text": "Revenue was $10."}]}, EvidenceRegime.RETRIEVED_BM25)

    def test_parse_error_cannot_score_correct(self) -> None:
        result = evaluate_financial_answer(
            {"answer": "$10 million", "confidence": 0.9, "evidence_ids": ["e1"], "_parse_error": True},
            "$10 million",
            "What was revenue?",
            ["Revenue was $10 million."],
            {"e1"},
        )
        self.assertFalse(result.final_correct)
        self.assertFalse(result.supported_correct)
        self.assertTrue(result.parse_error)

    def test_run_key_includes_protocol_evidence_and_split(self) -> None:
        key = build_run_key("x1", "confab", "llama", "balanced", "frozen_v2", "retrieved_bm25", "pilot")
        self.assertIn("frozen_v2::retrieved_bm25::pilot::x1::confab::llama::balanced", key)

    def test_mcnemar_labels_are_not_reversed(self) -> None:
        result = mcnemar_exact([0, 1, 1], [1, 0, 1])
        self.assertEqual(result["b01_a_wrong_b_right"], 1)
        self.assertEqual(result["b10_a_right_b_wrong"], 1)

    def test_go_no_go_rejects_oracle_only_claims(self) -> None:
        summary = {
            "groups": [
                {
                    "dataset": "financebench",
                    "system": "confab",
                    "family": "llama",
                    "threshold_profile": "balanced",
                    "evidence_regime": "oracle_gold",
                    "json_failure_rate": 0.0,
                    "stale_output_rate": 0.0,
                }
            ],
            "manual_audit": {
                "n": 100,
                "labeled_n": 100,
                "manual_final_accuracy_delta_vs_single": 0.1,
                "manual_harm_rate": 0.0,
                "evidence_supported_rate": 1.0,
                "cost_per_supported_correct_delta_vs_full_arbitration": -0.1,
            },
        }
        decision = go_no_go(report_metrics(summary), {"go_no_go": {"manual_audit_min_n": 100}})
        self.assertEqual(decision["decision"], "NO-GO")
        self.assertIn("no public non-oracle CONFAB evidence regime", decision["failures"])

    def test_finance_normalization_period_and_derivation(self) -> None:
        amounts = normalize_amounts("$8.7B revenue, also described as 8,700 million, plus 120 bps.")
        usd_values = [round(item["normalized_value"]) for item in amounts if str(item.get("unit", "")).startswith("usd")]
        self.assertIn(8_700_000_000, usd_values)
        bps = [item for item in amounts if item.get("unit") == "bps"][0]
        self.assertAlmostEqual(bps["normalized_value"], 0.012)
        self.assertEqual(extract_fiscal_period("FY2024 Q3 ended September")["canonical"], "FY2024Q3")
        self.assertEqual(infer_operation("What was year-over-year revenue growth?"), "growth_rate")
        self.assertTrue(validate_derivation("difference", [{"value": 10}, {"value": 4}], 6)["consistent"])

    def test_evidence_support_requires_ids_value_unit_period_and_entity(self) -> None:
        evidence = [{"evidence_id": "e1", "text": "Apple revenue in FY2024 was $8.7 billion."}]
        good = {
            "answer": "$8.7B",
            "evidence_ids": ["e1"],
            "unit": "usd_billion",
            "fiscal_period": "FY2024",
            "entity": "Apple",
        }
        score = evidence_support_score(good, evidence, "What was Apple revenue in FY2024?")
        self.assertTrue(score["evidence_supported"])
        self.assertGreaterEqual(score["claim_coverage"], 0.8)

        bad = {
            "answer": "8.7%",
            "evidence_ids": ["e2"],
            "unit": "percent",
            "fiscal_period": "FY2023",
            "entity": "Microsoft",
        }
        bad_score = evidence_support_score(bad, evidence, "What was Apple revenue in FY2024?")
        self.assertFalse(bad_score["evidence_supported"])
        self.assertIn("invalid_evidence_id", bad_score["unsupported_reasons"])
        # Evaluator v2: evidence-side unit inference is audit-routing, not a veto
        # (the manual audit showed it punishing correct answers); the dimension
        # mismatch is still surfaced as a warning.
        self.assertIn("unit_not_supported_by_evidence", bad_score["warnings"])
        self.assertIn("period_not_supported", bad_score["unsupported_reasons"])

    def test_weighted_gate_hard_escalates_finance_mismatch(self) -> None:
        thresholds = {
            "answer_similarity_min": 0.72,
            "evidence_overlap_min": 0.34,
            "numeric_relative_diff_max": 0.01,
            "confidence_gap_major": 0.22,
            "conflict_score_threshold": 0.45,
            "human_review_threshold": 0.70,
            "weights": {"unit_mismatch": 0.45, "numeric_mismatch": 0.35, "answer_dissimilarity": 0.20},
        }
        a = {"answer": "$8.7 billion", "confidence": 0.92, "evidence_ids": ["e1"], "unit": "usd_billion"}
        b = {"answer": "8.7%", "confidence": 0.90, "evidence_ids": ["e1"], "unit": "percent"}
        conflict = compute_conflict(a, b, thresholds)
        self.assertTrue(conflict.unit_mismatch)
        self.assertGreaterEqual(conflict.conflict_score, thresholds["conflict_score_threshold"])
        self.assertTrue(conflict.should_arbitrate)
        self.assertTrue(conflict.human_review_recommended)
        self.assertIn("unit_mismatch", conflict.triggered_rules)

    def test_strict_prompts_request_auditable_finance_json_not_cot(self) -> None:
        instance = {"question": "What was FY2024 revenue?"}
        evidence = [{"evidence_id": "e1", "text": "Revenue was $8.7 billion."}]
        answerer = "\n".join(m["content"] for m in answerer_prompt(instance, evidence, "auditor"))
        self.assertIn("normalized_value", answerer)
        self.assertIn("operands", answerer)
        self.assertIn("risk_flags", answerer)
        self.assertNotIn("chain-of-thought", answerer.lower())

        arbitrator = "\n".join(
            m["content"]
            for m in arbitrator_prompt(instance, evidence, {"answer": "$8.7B"}, {"answer": "8.7%"}, {"conflict_score": 0.8})
        )
        self.assertIn("selected_source", arbitrator)
        self.assertIn("rejected_answer_reasons", arbitrator)

    def test_audit_validity_requires_double_labels_and_adjudication(self) -> None:
        base = {
            "run_id": "r1",
            "instance_id": "i1",
            "dataset": "financebench",
            "system": "confab",
            "family": "llama",
            "threshold_profile": "balanced",
            "evidence_regime": "retrieved_bm25",
        }
        rows = [dict(base, auditor_id="a1", final_correct="1"), dict(base, auditor_id="a2", final_correct="0")]
        validity = audit_validity(rows, label_col="final_correct", min_double_labeled_items=1, min_kappa=0.6)
        self.assertEqual(validity["double_labeled_items"], 1)
        self.assertEqual(validity["needs_adjudication_items"], 1)
        self.assertFalse(validity["valid"])

    def test_complementarity_and_manual_auto_agreement_rows(self) -> None:
        rows = [
            {
                "instance_id": "i1",
                "dataset": "financebench",
                "system": "confab",
                "family": "llama",
                "threshold_profile": "balanced",
                "evidence_regime": "retrieved_bm25",
                "answer_a_eval": {"automatic_supported_correct": True},
                "answer_b_eval": {"automatic_supported_correct": False},
                "automatic_eval": {"automatic_supported_correct": True},
            },
            {
                "instance_id": "i2",
                "dataset": "financebench",
                "system": "confab",
                "family": "llama",
                "threshold_profile": "balanced",
                "evidence_regime": "retrieved_bm25",
                "answer_a_eval": {"automatic_supported_correct": False},
                "answer_b_eval": {"automatic_supported_correct": False},
                "automatic_eval": {"automatic_supported_correct": False},
            },
        ]
        [summary] = complementarity_summary(rows)
        self.assertEqual(summary["n"], 2)
        self.assertEqual(summary["a_only_correct"], 1)
        self.assertEqual(summary["wrong_agreement"], 1)

        manual_rows = [
            {
                "instance_id": "i1",
                "dataset": "financebench",
                "system": "confab",
                "family": "llama",
                "threshold_profile": "balanced",
                "evidence_regime": "retrieved_bm25",
                "final_correct": "1",
                "evidence_supported": "1",
            }
        ]
        [agreement] = manual_auto_agreement_rows(rows, manual_rows)
        self.assertEqual(agreement["manual_final_correct"], 1)
        self.assertEqual(agreement["automatic_supported_correct"], 1)


if __name__ == "__main__":
    unittest.main()


class ExclusionListAndManifestTests(unittest.TestCase):
    """Master section 8, items 8-9: confirmation runs refuse used items and record a manifest."""

    def _csv(self, tmp: Path, ids: list[str]) -> Path:
        path = tmp / "used.csv"
        path.write_text("dataset,instance_id\n" + "".join(f"finqa,{i}\n" for i in ids), encoding="utf-8")
        return path

    def test_overlap_is_reported(self) -> None:
        import tempfile

        from run_confab_experiment import check_exclusion_list

        with tempfile.TemporaryDirectory() as d:
            path = self._csv(Path(d), ["A/1/page_1.pdf-1"])
            rows = [{"instance_id": "A/1/page_1.pdf-1"}, {"instance_id": "B/2/page_2.pdf-2"}]
            self.assertEqual(check_exclusion_list(rows, str(path), live=True, allow=False), {"A/1/page_1.pdf-1"})
            self.assertEqual(check_exclusion_list(rows[1:], str(path), live=True, allow=False), set())

    def test_live_run_without_list_is_refused(self) -> None:
        from run_confab_experiment import check_exclusion_list

        with self.assertRaises(SystemExit):
            check_exclusion_list([{"instance_id": "x"}], None, live=True, allow=False)
        self.assertEqual(check_exclusion_list([{"instance_id": "x"}], None, live=True, allow=True), set())
        self.assertEqual(check_exclusion_list([{"instance_id": "x"}], None, live=False, allow=False), set())

    def test_manifest_records_inputs_and_never_overwrites(self) -> None:
        import argparse
        import json
        import tempfile

        from run_confab_experiment import write_run_manifest

        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp = tmp / "in.jsonl"
            inp.write_text('{"instance_id": "b"}\n{"instance_id": "a"}\n', encoding="utf-8")
            cfg = tmp / "cfg.json"
            cfg.write_text("{}", encoding="utf-8")
            args = argparse.Namespace(config=str(cfg), input=str(inp), mock=True, systems="confab", families="qwen",
                                      evidence_regime="oracle_gold", protocol_version="t", split="pilot",
                                      exclusion_list=None)
            config = {"model_families": {"qwen": {"answerer_model": "qwen/x", "note": "n"}},
                      "decoding": {"answerer": {"temperature": 0.0}}}
            rows = [{"instance_id": "b"}, {"instance_id": "a"}]
            first = write_run_manifest(args, config, "h", rows, tmp / "results.jsonl")
            second = write_run_manifest(args, config, "h", rows, tmp / "results.jsonl")
            self.assertNotEqual(first, second)
            m = json.loads(first.read_text(encoding="utf-8"))
            self.assertEqual(m["n_items"], 2)
            self.assertEqual(m["models"], {"qwen": {"answerer_model": "qwen/x"}})
            self.assertEqual(len(m["input_sha256"]), 64)
            self.assertTrue(m["mock"])

    @staticmethod
    def _builder():
        import importlib.util

        spec = importlib.util.spec_from_file_location("build_exclusion_list", ROOT / "tools" / "build_exclusion_list.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_mock_records_do_not_consume_items(self) -> None:
        import json

        b = self._builder()
        mock = {"instance_id": "tatqa/t/q", "final_answer": {"answer": "1"},
                "calls": [{"key_name": "mock", "model": "mock/llama/answer_a"}, {"key_name": "mock"}]}
        mixed = dict(mock, calls=[{"key_name": "mock"}, {"key_name": "NVIDIA_API_KEY_A1"}])
        self.assertTrue(b.is_mock_record(json.dumps(mock)))
        self.assertFalse(b.is_mock_record(json.dumps(mixed)))
        self.assertFalse(b.is_mock_record(json.dumps(dict(mock, calls=[]))))
        self.assertFalse(b.is_mock_record('{"instance_id": "x", "final_answer": "1", "key_name": "mock"'))

    def test_tatqa_ids_get_their_split(self) -> None:
        b = self._builder()
        self.assertEqual(b.split_of("tatqa/t-1/q-9", set(), set(), {"q-9": "dev"}), ("tatqa", "dev"))
        self.assertEqual(b.split_of("tatqa/t-1/q-0", set(), set(), {}), ("tatqa", "unknown"))
        self.assertEqual(b.split_of("A/2019/page_1.pdf-1", {"A/2019/page_1.pdf-1"}, set()), ("finqa", "dev"))
