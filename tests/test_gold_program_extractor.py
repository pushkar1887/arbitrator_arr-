"""E0 tests: FinQA gold-program DSL parsing and the re-normalization payload."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from confab.finance import extract_gold_operands, parse_gold_program

FINQA_TEST_JSON = (
    ROOT / "artifacts" / "pilot_v1" / "results_zip_eval_run" / "official_data" / "finqa_test.json"
)


class GoldProgramExtractorTests(unittest.TestCase):
    def test_simple_subtract(self) -> None:
        result = extract_gold_operands("subtract(5829, 5735)")
        self.assertEqual(result["operands"], [5829.0, 5735.0])
        self.assertEqual(result["ops"], ["subtract"])
        self.assertTrue(result["all_ops_known"])

    def test_step_refs_excluded(self) -> None:
        result = extract_gold_operands("subtract(5829, 606), divide(#0, 606)")
        self.assertEqual(result["operands"], [5829.0, 606.0])
        self.assertEqual(result["step_refs"], ["#0"])

    def test_consts_excluded(self) -> None:
        result = extract_gold_operands("divide(606, const_100)")
        self.assertEqual(result["operands"], [606.0])
        self.assertEqual(result["const_args"], ["const_100"])

    def test_table_op_row_labels_excluded(self) -> None:
        result = extract_gold_operands("table_average(net sales, none)")
        self.assertEqual(result["operands"], [])
        self.assertIn("net sales", result["row_labels"])
        self.assertTrue(result["has_table_op"])

    def test_percent_and_negative_literals(self) -> None:
        result = extract_gold_operands("subtract(23.5%, -4.9)")
        self.assertEqual(result["operands"], [23.5, -4.9])

    def test_greater_and_exp(self) -> None:
        result = extract_gold_operands("greater(43.9, 5.754)")
        self.assertEqual(result["operands"], [43.9, 5.754])
        result = extract_gold_operands("exp(1.05, const_5)")
        self.assertEqual(result["operands"], [1.05])

    def test_duplicate_literals_deduplicated(self) -> None:
        result = extract_gold_operands("add(5.6, 5.6), add(#0, 0.0)")
        self.assertEqual(result["operands"], [5.6, 0.0])

    def test_multi_step_chain(self) -> None:
        program = "multiply(2.5, const_1000), subtract(#0, 145), divide(#1, 145)"
        result = extract_gold_operands(program)
        self.assertEqual(result["operands"], [2.5, 145.0])
        self.assertEqual(len(parse_gold_program(program)), 3)

    def test_empty_and_garbage(self) -> None:
        self.assertEqual(extract_gold_operands(None)["operands"], [])
        self.assertEqual(extract_gold_operands("")["operands"], [])
        self.assertEqual(parse_gold_program("not a program"), [])


@unittest.skipUnless(FINQA_TEST_JSON.exists(), "official FinQA test data not present")
class FinqaNormalizationPayloadTests(unittest.TestCase):
    """E0 acceptance: gold payload present on >=99% of rows, line ids resolve."""

    @classmethod
    def setUpClass(cls) -> None:
        from prepare_public_data import normalize_finqa

        with FINQA_TEST_JSON.open("r", encoding="utf-8") as f:
            raw = json.load(f)
        cls.raw = raw
        cls.rows = normalize_finqa(raw, "finqa", "test")

    def test_row_count_and_gold_program_coverage(self) -> None:
        self.assertEqual(len(self.rows), len(self.raw))
        with_program = sum(1 for r in self.rows if r.get("gold_program"))
        self.assertGreaterEqual(with_program / len(self.rows), 0.99)

    def test_gold_payload_fields(self) -> None:
        row = self.rows[0]
        self.assertEqual(row["gold_program"], "subtract(5829, 5735)")
        self.assertEqual(row["gold_answer_numeric"], 94.0)
        self.assertEqual(row["gold_answer_string"], "94")
        self.assertEqual(row["gold_operands"]["operands"], [5829.0, 5735.0])
        self.assertTrue(row["gold_evidence"])
        self.assertEqual(row["gold_evidence"][0]["source"], "finqa_gold_inds")

    def test_gold_inds_resolve_against_line_index(self) -> None:
        rates = [
            r["evidence_diagnostics"]["gold_inds_resolution_rate"]
            for r in self.rows
            if r["evidence_diagnostics"]["gold_inds_resolution_rate"] is not None
        ]
        self.assertTrue(rates)
        mean_rate = sum(rates) / len(rates)
        self.assertGreaterEqual(mean_rate, 0.99, f"gold_inds keys must resolve; got {mean_rate:.3f}")

    def test_documents_carry_stable_line_ids(self) -> None:
        row = self.rows[0]
        line_ids = [line["line_id"] for line in row["documents"]]
        self.assertIn("text_0", line_ids)
        self.assertTrue(any(lid.startswith("table_") for lid in line_ids))
        # context is exactly the joined non-empty lines - index stays stable.
        joined = "\n".join(line["text"] for line in row["documents"] if line["text"])
        self.assertEqual(row["context"], joined)

    def test_gold_fields_never_in_preselected_evidence(self) -> None:
        for row in self.rows[:50]:
            for item in row["preselected_evidence"]:
                self.assertFalse(str(item.get("evidence_id", "")).startswith("gold"))


def _tatqa_context() -> dict:
    """A synthetic TAT-QA context in the official layout (no download needed)."""
    return {
        "table": {"uid": "t-1", "table": [["", "2019", "2018"], ["Other", "44.1", "56.7"],
                                          ["Total sales", "$1,496.5", "$1,202.9"]]},
        "paragraphs": [{"uid": "p2", "order": 2, "text": "Sales are fixed-price contracts."},
                       {"uid": "p1", "order": 1, "text": "Amounts are in millions."}],
        "questions": [
            {"uid": "q-arith", "order": 1, "question": "What is the change in Other in 2019 from 2018?",
             "answer": -12.6, "answer_type": "arithmetic", "scale": "million", "derivation": "44.1-56.7",
             "answer_from": "table", "rel_paragraphs": [], "req_comparison": False},
            {"uid": "q-pct", "order": 2, "question": "What is the percentage change in Other?",
             "answer": -22.22, "answer_type": "arithmetic", "scale": "percent", "derivation": "(44.1-56.7)/56.7",
             "answer_from": "table", "rel_paragraphs": [], "req_comparison": False},
            {"uid": "q-avg", "order": 3, "question": "What is the average Other?",
             "answer": 50.4, "answer_type": "arithmetic", "scale": "million", "derivation": "(44.1+56.7)/2",
             "answer_from": "table-text", "rel_paragraphs": ["1"], "req_comparison": False},
            {"uid": "q-span", "order": 4, "question": "What is the amount of total sales in 2019?",
             "answer": ["$1,496.5"], "answer_type": "span", "scale": "million", "derivation": "",
             "answer_from": "table-text", "rel_paragraphs": ["1"], "req_comparison": False},
            {"uid": "q-year", "order": 5, "question": "In which year were total sales larger?",
             "answer": ["2019"], "answer_type": "span", "scale": "", "derivation": "1,496.5>1,202.9",
             "answer_from": "table", "rel_paragraphs": [], "req_comparison": True},
            {"uid": "q-text", "order": 6, "question": "What type are the contracts?",
             "answer": ["fixed-price"], "answer_type": "span", "scale": "", "derivation": "",
             "answer_from": "text", "rel_paragraphs": ["2"], "req_comparison": False},
            {"uid": "q-multi", "order": 7, "question": "Which years are shown?",
             "answer": ["2019", "2018"], "answer_type": "multi-span", "scale": "", "derivation": "",
             "answer_from": "table", "rel_paragraphs": [], "req_comparison": False},
        ],
    }


class TatqaAdapterTests(unittest.TestCase):
    """Master section 8, item 10: TAT-QA rows in the FinQA layout the frozen grader was certified on."""

    @classmethod
    def setUpClass(cls) -> None:
        from prepare_public_data import normalize_tatqa

        cls.rows = {r["metadata"]["question_uid"]: r for r in normalize_tatqa([_tatqa_context()], "dev")}

    def test_number_parsing(self) -> None:
        from prepare_public_data import tatqa_number

        self.assertEqual(tatqa_number("$1,496.5"), (1496.5, "1496.5"))
        self.assertEqual(tatqa_number("(2,085)"), (-2085.0, "-2085"))
        self.assertEqual(tatqa_number("$(31.5)"), (-31.5, "-31.5"))
        self.assertEqual(tatqa_number("−9"), (-9.0, "-9"))
        self.assertEqual(tatqa_number("12.50%"), (12.5, "12.50"))
        for text in ("$85.1 million", "2.5 years", "fixed-price", "January 1, 2018"):
            self.assertIsNone(tatqa_number(text), text)

    def test_scopes(self) -> None:
        scope = {uid: r["metadata"]["confab_scope"] for uid, r in self.rows.items()}
        self.assertEqual(scope, {"q-arith": "numeric", "q-pct": "numeric", "q-avg": "numeric", "q-span": "numeric",
                                 "q-year": "year_span", "q-text": "text_span", "q-multi": "multi_span"})
        from prepare_public_data import tatqa_scope

        money = {"answer": ["$1,949"], "answer_type": "span", "scale": "thousand"}
        self.assertEqual(tatqa_scope(money)[0], "numeric")  # money that looks like a year is not a year

    def test_gold_is_bare_number_with_scale_kept_apart(self) -> None:
        arith, pct, span = self.rows["q-arith"], self.rows["q-pct"], self.rows["q-span"]
        self.assertEqual((arith["gold_answer"], arith["gold_scale"], arith["gold_answer_numeric"]),
                         ("-12.6", "million", -12.6))
        self.assertEqual(pct["gold_answer"], "-22.22%")
        self.assertEqual(span["gold_answer"], "1496.5")
        self.assertEqual(span["gold_answer_raw"], ["$1,496.5"])
        for r in self.rows.values():
            self.assertNotRegex(r["gold_answer"], r"thousand|million|billion")

    def test_missing_fields_are_masked_not_filled(self) -> None:
        for r in self.rows.values():
            self.assertIsNone(r["gold_program"])
            self.assertIsNone(r["metadata"]["company"])
        self.assertIsNone(self.rows["q-text"]["gold_answer_numeric"])
        self.assertIsNone(self.rows["q-year"]["gold_answer_numeric"])
        self.assertIsNone(self.rows["q-text"]["gold_scale"])
        self.assertIsNone(self.rows["q-span"]["gold_operands"])

    def test_ids_layout_and_evidence(self) -> None:
        row = self.rows["q-avg"]
        self.assertEqual(row["instance_id"], "tatqa/t-1/q-avg")
        self.assertEqual("/".join(row["instance_id"].split("/")[:2]), "tatqa/t-1")  # analysis cluster = context
        self.assertEqual([d["line_id"] for d in row["documents"]],
                         ["table_0", "table_1", "table_2", "para_1", "para_2"])
        self.assertEqual([e["evidence_id"] for e in row["gold_evidence"]], ["para_1", "table"])
        self.assertEqual(row["gold_operands"]["operands"], [44.1, 56.7])
        self.assertEqual(row["gold_operands"]["constants"], [2.0])
        self.assertTrue(row["retrieval_allowed"])

    def test_bare_gold_avoids_the_scale_word_categorical_match(self) -> None:
        # The frozen grader routes "how much more ... compared to" questions to its
        # categorical matcher, which ignores numbers; a scale word in the gold would let
        # any number with the same scale word pass. The adapter's bare gold must not.
        from confab.evaluators import evaluate_financial_answer
        from confab.finance import classify_answer_type

        q = "How much more cloud revenue came from the Americas as compared to EMEA?"
        self.assertEqual(classify_answer_type(q, {"answer": "13182", "normalized_value": 13182}),
                         "comparison_direction")
        wrong = {"answer": "14105.7 million", "normalized_value": 14105.7, "scale": "million"}
        right = {"answer": "13182 million", "normalized_value": 13182, "scale": "million"}
        self.assertFalse(evaluate_financial_answer(wrong, "13182", q, []).value_correct)
        self.assertTrue(evaluate_financial_answer(right, "13182", q, []).value_correct)

    def test_self_check_accepts_rendered_golds(self) -> None:
        from prepare_public_data import tatqa_gold_self_check

        checks = tatqa_gold_self_check(list(self.rows.values()))
        golds = [c for c in checks if c["variant"].startswith("gold_")]
        self.assertTrue(golds and all(c["accepted"] for c in golds))
        wrong = [c for c in checks if c["variant"] == "wrong_7pct_plus_1"]
        self.assertTrue(wrong and not any(c["accepted"] for c in wrong))
        self.assertEqual({c["scope"] for c in checks}, {"numeric", "year_span"})

    def test_refuses_to_overwrite_outputs(self) -> None:
        import subprocess
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d) / "dev.json", Path(d) / "out.jsonl"
            src.write_text(json.dumps([_tatqa_context()]), encoding="utf-8")
            out.write_text("keep\n", encoding="utf-8")
            proc = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "prepare_public_data.py"),
                                   "--dataset", "tatqa", "--split", "dev", "--input", str(src), "--out", str(out)],
                                  capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(out.read_text(encoding="utf-8"), "keep\n")


def _finqa_raw(qid: str, answer: str, exe: float | None, program: str = "subtract(5829, 5735)") -> dict:
    """A synthetic FinQA row in the official layout (no download needed)."""
    return {"id": qid, "filename": qid.split("-")[0], "pre_text": ["net revenue grew .", ""],
            "post_text": ["amounts are in millions ."],
            "table": [["", "2015", "2014"], ["net revenue", "$ 5829", "$ 5735"]],
            "qa": {"question": "what is the net change in net revenue during 2015?", "answer": answer,
                   "exe_ans": exe, "program": program, "steps": [],
                   "gold_inds": {"table_1": "the 2015 net revenue of amount is $ 5829 ;"}}}


class GoldAuditTests(unittest.TestCase):
    """confab/targets.py gold_audit: how the frozen grader treats an item's own gold."""

    def test_cases(self) -> None:
        from confab.targets import gold_audit

        q = "what is the percent change in net revenue?"
        cases = [  # gold, executed -> (self accepted, program consistent, mismatch class)
            ("94", 94.0, (True, True, None)),
            ("27.3%", 0.27273, (True, True, None)),
            ("-11.9%", -0.11825, (True, True, None)),
            ("$ 1723732.78", 1723732.78, (True, True, None)),  # the gold's currency unit is passed on
            ("29%", 0.27273, (True, False, "different_value")),
            ("11.9%", -0.11825, (True, False, "sign_flip")),
            ("189625", 0.18962, (True, False, "power_of_ten")),
            ("", 1.0, (False, None, None)),  # empty gold: nothing can be graded correct
            ("yes", None, (True, None, None)),
            # The frozen grader reads ".385" as 385: the gold matches itself, but "0.385" fails.
            (".385", 0.38537, (False, False, "unit_or_format")),
            (".9%", 0.009, (False, False, "unit_or_format")),
            ("1,234.5", 1234.5, (True, True, None)),
        ]
        for gold, exe, want in cases:
            a = gold_audit(q, gold, exe)
            self.assertEqual((a["gold_self_accepted"], a["program_consistent"], a["mismatch_class"]), want, gold)
        self.assertEqual(gold_audit(q, "", 1.0)["self_accept_failure"], "empty_gold")
        self.assertEqual(gold_audit(q, ".385", None)["self_accept_failure"], "canonical_form_rejected")
        self.assertIsNone(gold_audit(q, "94", 94.0)["self_accept_failure"])


class FinqaR1InputTests(unittest.TestCase):
    """Master D18: the R1 FinQA pool from the official test and dev files, minus used items."""

    def setUp(self) -> None:
        self.test_raw = [_finqa_raw("T/2015/p1.pdf-1", "94", 94.0), _finqa_raw("T/2015/p1.pdf-2", "", 94.0),
                         _finqa_raw("T/2015/p1.pdf-3", "29%", 0.27273, "divide(3, 11)")]
        self.dev_raw = [_finqa_raw("D/2014/p9.pdf-1", "94", 94.0), _finqa_raw("D/2014/p9.pdf-2", "94", 94.0)]

    def test_pool_scope_and_strata(self) -> None:
        from prepare_public_data import build_finqa_r1, normalize_finqa

        pool, strata, counts = build_finqa_r1(self.test_raw, self.dev_raw, {"T/2015/p1.pdf-1", "D/2014/p9.pdf-2"},
                                              {"T/2015/p1.pdf-3"})
        self.assertEqual([r["instance_id"] for r in pool], ["T/2015/p1.pdf-2", "T/2015/p1.pdf-3", "D/2014/p9.pdf-1"])
        self.assertEqual(pool[0], normalize_finqa(self.test_raw, "finqa", "test")[1])  # rows are not modified
        self.assertEqual([r["split"] for r in pool], ["test", "test", "dev"])
        s = {x["instance_id"]: x for x in strata}
        self.assertEqual((s["T/2015/p1.pdf-2"]["gold_kind"], s["T/2015/p1.pdf-2"]["in_scope"]), ("empty", False))
        self.assertEqual((s["T/2015/p1.pdf-3"]["program_consistent"], s["T/2015/p1.pdf-3"]["mismatch_class"],
                          s["T/2015/p1.pdf-3"]["retrieval_inspected"], s["T/2015/p1.pdf-3"]["in_scope"]),
                         (False, "different_value", True, True))
        self.assertEqual(s["D/2014/p9.pdf-1"]["program_consistent"], True)
        self.assertEqual(counts, {"test_rows": 3, "dev_rows": 2, "test_excluded": 1, "dev_excluded": 1,
                                  "pool": 3, "in_scope": 2})

    def test_refuses_id_overlap(self) -> None:
        from prepare_public_data import build_finqa_r1

        with self.assertRaises(SystemExit):
            build_finqa_r1(self.test_raw, [_finqa_raw("T/2015/p1.pdf-1", "94", 94.0)], set(), set())

    def test_cli_writes_once(self) -> None:
        import subprocess
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "test.json").write_text(json.dumps(self.test_raw), encoding="utf-8")
            (d / "dev.json").write_text(json.dumps(self.dev_raw), encoding="utf-8")
            (d / "used.csv").write_text("dataset,split,instance_id\nfinqa,test,T/2015/p1.pdf-1\n", encoding="utf-8")
            (d / "inspected.csv").write_text("instance_id\nT/2015/p1.pdf-3\n", encoding="utf-8")
            cmd = [sys.executable, "-I", str(ROOT / "scripts" / "prepare_public_data.py"), "--dataset", "finqa_r1",
                   "--input", str(d / "test.json"), "--dev_input", str(d / "dev.json"),
                   "--exclusion_list", str(d / "used.csv"), "--retrieval_inspected", str(d / "inspected.csv"),
                   "--out", str(d / "pool.jsonl"), "--out_in_scope", str(d / "in_scope.jsonl"),
                   "--strata_out", str(d / "strata.csv"), "--self_check_dir", str(d / "run")]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(len((d / "pool.jsonl").read_text(encoding="utf-8").splitlines()), 4)
            self.assertEqual(len((d / "in_scope.jsonl").read_text(encoding="utf-8").splitlines()), 3)
            self.assertEqual(sorted(p.name for p in (d / "run").iterdir()),
                             ["manifest.json", "program_inconsistent_golds.csv", "report.md", "summary.json"])
            before = (d / "pool.jsonl").read_bytes()
            again = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(again.returncode, 0)
            self.assertEqual((d / "pool.jsonl").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
