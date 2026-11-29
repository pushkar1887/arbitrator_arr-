"""E3 contract v2 tests: contract<->evaluator convention parity, gen-mode
ladder, and the S8b deterministic tie-break.

The parity tests are the load-bearing ones: if the contract and the evaluator
disagree on conventions (unit/scale separation, two-period phrasing,
source_quote), the pipeline manufactures its own false negatives.
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from confab.evaluators import evaluate_financial_answer
from confab.schemas import validate_answer_schema
from confab_lib import (
    ANSWER_EXEMPLAR,
    ANSWER_SCHEMA_FIELDS,
    GEN_MODE_LADDER,
    answerer_prompt,
    chat_with_gen_modes,
    choose_non_arbitrated_answer,
)

EXEMPLAR_EVIDENCE = [
    {
        "evidence_id": "chunk_2",
        "text": "2014 net revenue | $ 5735 ... 2015 net revenue | $ 5829",
    }
]
EXEMPLAR_QUESTION = "What was the change in net revenue from 2014 to 2015, in millions?"


def exemplar_json() -> dict:
    start = ANSWER_EXEMPLAR.index("{")
    return json.loads(ANSWER_EXEMPLAR[start:])


class ContractEvaluatorParityTests(unittest.TestCase):
    def test_exemplar_parses_and_schema_validates(self) -> None:
        obj = exemplar_json()
        validation = validate_answer_schema(obj, {"chunk_2"})
        self.assertTrue(validation["schema_valid"], validation["schema_errors"])
        self.assertEqual(validation["operand_source_quote_rate"], 1.0)
        self.assertEqual([operand.get("role") for operand in obj["operands"]], ["current", "prior"])

    def test_exemplar_is_supported_correct_under_evaluator_v2(self) -> None:
        obj = exemplar_json()
        result = evaluate_financial_answer(
            obj, "94", EXEMPLAR_QUESTION, EXEMPLAR_EVIDENCE, {"chunk_2"}
        )
        self.assertTrue(result.value_correct)
        self.assertTrue(result.evidence_supported)
        self.assertTrue(result.supported_correct, result.unsupported_reasons)
        self.assertEqual(result.support_tier, "quote")

    def test_exemplar_two_period_convention_matches_evaluator(self) -> None:
        # Contract says: change questions -> fiscal_period = later year or Y1-Y2.
        obj = exemplar_json()
        self.assertEqual(obj["fiscal_period"], "2014-2015")
        for variant in ("2015", "2014-2015"):
            obj["fiscal_period"] = variant
            result = evaluate_financial_answer(
                obj, "94", EXEMPLAR_QUESTION, EXEMPLAR_EVIDENCE, {"chunk_2"}
            )
            self.assertTrue(result.supported_correct, f"period {variant} must be accepted")

    def test_no_compound_unit_tokens_in_contract(self) -> None:
        self.assertNotIn("usd_million", ANSWER_SCHEMA_FIELDS)
        self.assertNotIn("usd_billion", ANSWER_SCHEMA_FIELDS)
        unit_enum = re.search(r'\\"unit\\":\\"([^"]+)\\"', ANSWER_SCHEMA_FIELDS.replace('\\"', '\\"'))
        unit_line = re.search(r'"unit":"([^"]*)"', ANSWER_SCHEMA_FIELDS)
        self.assertIsNotNone(unit_line)
        self.assertNotIn("million", unit_line.group(1))
        self.assertNotIn("thousand", unit_line.group(1))

    def test_prompt_mentions_source_quote_and_abstention_triggers(self) -> None:
        messages = answerer_prompt(
            {"question": "q"}, EXEMPLAR_EVIDENCE, "forensic analyst"
        )
        system = messages[0]["content"]
        self.assertIn("source_quote", system)
        self.assertIn("role", system)
        self.assertIn("numerator/denominator", system)
        self.assertIn("Abstain", system)
        self.assertIn("percentage_point_change", system)

    def test_prompt_does_not_force_numeric_formula_for_qualitative_financebench_rows(self) -> None:
        messages = answerer_prompt(
            {"question": "Does the company describe material legal proceedings?"},
            [{"evidence_id": "chunk_1", "text": "The company is involved in material legal proceedings."}],
            "forensic analyst",
        )
        system = messages[0]["content"]
        self.assertIn("qualitative", system.lower())
        self.assertIn("normalized_value=null", system)
        self.assertNotIn("yes/no, or comparison questions: state the conclusion in answer, AND still set", system)


class GenModeLadderTests(unittest.TestCase):
    class FakeClient:
        def __init__(self, fail_modes: dict[str, str]):
            self.fail_modes = fail_modes
            self.calls: list[dict] = []

        def chat(self, *, model, messages, temperature, top_p, max_tokens, extra=None):
            mode = "prompt_only"
            if extra and "nvext" in extra:
                mode = "guided_json"
            elif extra and "response_format" in extra:
                mode = "json_object"
            self.calls.append({"mode": mode})
            if mode in self.fail_modes:
                return {"ok": False, "error": self.fail_modes[mode], "response_text": ""}
            return {"ok": True, "error": None, "response_text": "{}", "usage": {}}

    def test_falls_through_on_unsupported_param(self) -> None:
        client = self.FakeClient(
            {"guided_json": "HTTP 400: nvext.guided_json is not supported"}
        )
        call = chat_with_gen_modes(
            client, model="m", messages=[], temperature=0.0, top_p=1.0, max_tokens=10
        )
        self.assertTrue(call["ok"])
        self.assertEqual(call["gen_mode"], "json_object")
        self.assertEqual([c["mode"] for c in client.calls], ["guided_json", "json_object"])

    def test_does_not_fall_through_on_transient_error(self) -> None:
        client = self.FakeClient({"guided_json": "HTTP 500: upstream error"})
        call = chat_with_gen_modes(
            client, model="m", messages=[], temperature=0.0, top_p=1.0, max_tokens=10
        )
        self.assertFalse(call["ok"])
        self.assertEqual(call["gen_mode"], "guided_json")

    def test_ladder_order(self) -> None:
        self.assertEqual(GEN_MODE_LADDER, ("guided_json", "json_object", "prompt_only"))


class TieBreakTests(unittest.TestCase):
    def test_schema_valid_beats_confidence(self) -> None:
        a = {"answer": "x", "confidence": 0.9, "schema_valid": False}
        b = {"answer": "y", "confidence": 0.2, "schema_valid": True}
        chosen = choose_non_arbitrated_answer(a, b)
        self.assertEqual(chosen["answer"], "y")
        self.assertEqual(chosen["_selection_rule_fired"], "schema_valid")

    def test_evidence_supported_beats_confidence(self) -> None:
        evidence = [{"evidence_id": "e1", "text": "Revenue was $ 500 million in 2020."}]
        supported = {
            "answer": "500 million",
            "normalized_value": 500,
            "unit": "usd",
            "scale": "million",
            "operation_type": "lookup",
            "operands": [{"name": "revenue", "value": 500, "evidence_id": "e1"}],
            "evidence_ids": ["e1"],
            "confidence": 0.3,
            "schema_valid": True,
        }
        unsupported = {
            "answer": "999 million",
            "normalized_value": 999,
            "unit": "usd",
            "scale": "million",
            "operation_type": "lookup",
            "operands": [{"name": "revenue", "value": 999, "evidence_id": "e1"}],
            "evidence_ids": ["e1"],
            "confidence": 0.9,
            "schema_valid": True,
        }
        chosen = choose_non_arbitrated_answer(
            unsupported, supported, evidence=evidence, question="What was revenue?"
        )
        self.assertEqual(chosen["answer"], "500 million")
        self.assertEqual(chosen["_selection_rule_fired"], "evidence_supported")

    def test_confidence_is_last_resort_then_answer_a(self) -> None:
        a = {"answer": "x", "confidence": 0.8, "schema_valid": True}
        b = {"answer": "y", "confidence": 0.5, "schema_valid": True}
        self.assertEqual(choose_non_arbitrated_answer(a, b)["_selection_rule_fired"], "confidence")
        tie = choose_non_arbitrated_answer(
            {"answer": "x", "confidence": 0.5, "schema_valid": True},
            {"answer": "y", "confidence": 0.5, "schema_valid": True},
        )
        self.assertEqual(tie["_selection_rule_fired"], "answer_a_default")

    def test_non_abstaining_first(self) -> None:
        a = {"answer": "", "abstain": True, "confidence": 0.9, "schema_valid": True}
        b = {"answer": "y", "abstain": False, "confidence": 0.1, "schema_valid": True}
        chosen = choose_non_arbitrated_answer(a, b)
        self.assertEqual(chosen["_selection_rule_fired"], "non_abstaining")
        self.assertEqual(chosen["answer"], "y")


if __name__ == "__main__":
    unittest.main()
