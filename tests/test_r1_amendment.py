"""R1 amendment (prereg-v1.1): per-family request extras, token log-probabilities,
the generalised cross-family pair and self_consistency_k5.

The invariant that matters most: with the June configs nothing changes, so June
payloads, response-cache keys and run keys are byte-identical.
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import confab_lib  # noqa: E402
import run_confab_experiment as runner  # noqa: E402
from confab_lib import chat_with_gen_modes, load_config, summarize_logprobs  # noqa: E402

PILOT = ROOT / "configs" / "confab_pilot_config.json"
R1 = ROOT / "configs" / "r1_v1_1_config.json"


def _lp(tokens: list[tuple[str, float]]) -> dict:
    return {"content": [{"token": t, "logprob": lp} for t, lp in tokens]}


class SummarizeLogprobsTests(unittest.TestCase):
    def test_none_and_empty(self) -> None:
        self.assertIsNone(summarize_logprobs(None))
        self.assertIsNone(summarize_logprobs({"content": []}))
        self.assertIsNone(summarize_logprobs({"content": [{"token": "a"}]}))

    def test_answer_and_value_spans(self) -> None:
        toks = [
            ('{"', -0.1), ("answer", -0.1), ('":', -0.1), (' "', -0.2), ("10", -1.0), (".33", -2.0),
            ('%",', -0.5), (' "normalized', -0.1), ('_value":', -0.1), (" 10", -0.4), (".33", -0.6), ("}", 0.0),
        ]
        out = summarize_logprobs(_lp(toks))
        self.assertEqual(out["n_tokens"], 12)
        self.assertAlmostEqual(out["min"], -2.0)
        # The quoted answer string spans ' "', '10', '.33', '%",' (the token holding the closing quote).
        self.assertEqual(out["answer_n_tokens"], 4)
        self.assertAlmostEqual(out["answer_min"], -2.0)
        self.assertAlmostEqual(out["answer_sum"], -3.7)
        self.assertEqual(out["normalized_value_n_tokens"], 2)
        self.assertAlmostEqual(out["normalized_value_mean"], -0.5)

    def test_missing_fields_give_only_totals(self) -> None:
        out = summarize_logprobs(_lp([("{", -0.1), ("}", -0.3)]))
        self.assertEqual(set(out), {"n_tokens", "mean", "min", "sum"})


class _RecordingClient:
    def __init__(self) -> None:
        self.extras: list = []

    def chat(self, **kwargs):
        self.extras.append(kwargs.get("extra"))
        return {"ok": True, "response_text": "{}"}


class RequestExtraTests(unittest.TestCase):
    def test_june_payload_unchanged_without_extra(self) -> None:
        client = _RecordingClient()
        call = chat_with_gen_modes(client, model="m", messages=[], temperature=0.0, top_p=1.0, max_tokens=8,
                                   gen_modes=("json_object",))
        self.assertEqual(client.extras, [{"response_format": {"type": "json_object"}}])
        self.assertNotIn("request_extra", call)
        client = _RecordingClient()
        chat_with_gen_modes(client, model="m", messages=[], temperature=0.0, top_p=1.0, max_tokens=8,
                            gen_modes=("prompt_only",))
        self.assertEqual(client.extras, [None])

    def test_extra_merged_over_gen_mode(self) -> None:
        client = _RecordingClient()
        extra = {"chat_template_kwargs": {"enable_thinking": False}, "logprobs": True}
        call = chat_with_gen_modes(client, model="m", messages=[], temperature=0.0, top_p=1.0, max_tokens=8,
                                   gen_modes=("json_object",), request_extra=extra)
        self.assertEqual(client.extras, [{"response_format": {"type": "json_object"}, **extra}])
        self.assertEqual(call["request_extra"], extra)

    def test_family_request_extra(self) -> None:
        june = load_config(PILOT)
        for fam in ("llama", "qwen"):
            for role in ("answerer", "arbitrator", "self_check", "self_consistency"):
                self.assertIsNone(runner.family_request_extra(june, fam, role))
        r1 = load_config(R1)
        self.assertEqual(runner.family_request_extra(r1, "w2s", "answerer")["chat_template_kwargs"], {"enable_thinking": False})
        self.assertEqual(runner.family_request_extra(r1, "w2s", "arbitrator")["chat_template_kwargs"], {"enable_thinking": True})
        self.assertTrue(runner.family_request_extra(r1, "w2s", "arbitrator")["logprobs"])

    def test_r1_config_inherits_everything_but_models(self) -> None:
        june, r1 = load_config(PILOT), load_config(R1)
        self.assertEqual(set(r1["model_families"]), {"nemotron", "minimax", "w2s", "ultra"})
        for key in june:
            if key in {"model_families", "experiment_name"}:
                continue
            self.assertEqual(r1[key], june[key], key)
        models = {v for fam in r1["model_families"].values() for k, v in fam.items() if k.endswith("_model")}
        self.assertFalse(any(m.startswith(("meta/", "qwen/")) for m in models))


class NimClientLogprobTests(unittest.TestCase):
    def test_summary_attached_when_returned(self) -> None:
        body = {
            "model": "m",
            "choices": [{"message": {"content": '{"answer": "5"}'}, "finish_reason": "stop",
                         "logprobs": _lp([('{"answer": "', -0.1), ("5", -0.7), ('"}', -0.2)])}],
            "usage": {},
        }

        class _Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        client = confab_lib.NimClient(base_url="http://x", keys=[("k", "secret")])
        with mock.patch.object(urllib.request, "urlopen", return_value=_Resp(json.dumps(body).encode())):
            out = client.chat(model="m", messages=[{"role": "user", "content": "q"}], temperature=0.0,
                              top_p=1.0, max_tokens=8, extra={"logprobs": True})
        self.assertTrue(out["ok"])
        self.assertEqual(out["logprobs"]["n_tokens"], 3)
        self.assertNotIn("secret", json.dumps(out))


class RejectedKeyTests(unittest.TestCase):
    def test_pool_disables_rejected_keys(self) -> None:
        from confab.keypool import KeyPool

        pool = KeyPool([("dead", "s1"), ("live", "s2")], requests_per_minute=6000)
        pool.report("dead", ok=False, status=403)
        self.assertEqual({pool.acquire()[0] for _ in range(4)}, {"live"})
        self.assertEqual(pool.n_usable(), 1)
        pool.report("live", ok=False, status=401)
        with self.assertRaises(RuntimeError):
            pool.acquire(timeout=1)

    def test_client_moves_past_dead_keys_without_spending_retries(self) -> None:
        import urllib.error

        from confab.keypool import KeyPool

        ok_body = json.dumps({"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}], "usage": {}}).encode()

        class _Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_urlopen(req, timeout=None):
            if req.headers.get("Authorization") != "Bearer good":
                raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(b'{"detail":"Authorization failed"}'))
            return _Resp(ok_body)

        keys = [(f"dead{i}", f"bad{i}") for i in range(5)] + [("live", "good")]
        pool = KeyPool(keys, requests_per_minute=6000)
        client = confab_lib.NimClient(base_url="http://x", keys=keys, pool=pool, retries=0, retry_sleep=0)
        with mock.patch.object(urllib.request, "urlopen", side_effect=fake_urlopen):
            out = client.chat(model="m", messages=[], temperature=0.0, top_p=1.0, max_tokens=4)
        self.assertTrue(out["ok"], out.get("error"))
        self.assertEqual(out["key_name"], "live")
        self.assertEqual(pool.n_usable(), 1)

    def test_single_key_without_pool_keeps_june_behaviour(self) -> None:
        import urllib.error

        calls = []

        def fake_urlopen(req, timeout=None):
            calls.append(1)
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(b"no"))

        client = confab_lib.NimClient(base_url="http://x", keys=[("k", "bad")], retries=2, retry_sleep=0)
        with mock.patch.object(urllib.request, "urlopen", side_effect=fake_urlopen):
            out = client.chat(model="m", messages=[], temperature=0.0, top_p=1.0, max_tokens=4)
        self.assertFalse(out["ok"])
        self.assertEqual(len(calls), 1)


class CacheLogprobTests(unittest.TestCase):
    def test_cache_keeps_logprobs_and_june_lines_unchanged(self) -> None:
        from confab.keypool import ResponseCache

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.jsonl"
            cache = ResponseCache(path)
            cache.put("a", {"ok": True, "response_text": "x", "logprobs": {"n_tokens": 3}})
            cache.put("b", {"ok": True, "response_text": "y"})
            reopened = ResponseCache(path)
            self.assertEqual(reopened.get("a")["logprobs"], {"n_tokens": 3})
            self.assertNotIn("logprobs", reopened.get("b"))


class CrossFamilyAndSelfConsistencyTests(unittest.TestCase):
    ROW = {"instance_id": "x1", "split": "dev", "question": "q"}

    def _labels(self, **kw) -> list[str]:
        tasks = runner.build_run_tasks(
            [self.ROW], systems=["cross_family_confab"], families=["llama", "qwen"], threshold_profile="balanced",
            protocol_version="p", evidence_regime="retrieved_bm25", split="dev", cross_arbitrator_family="llama",
            force_ab_order=None, config_hash="h", done=set(), **kw,
        )
        return [t["family_label"] for t in tasks]

    def test_default_pair_label_is_june(self) -> None:
        self.assertEqual(self._labels(), ["llama+qwen|arb=llama"])

    def test_custom_pair_label(self) -> None:
        self.assertEqual(self._labels(cross_family_pair=("nemotron", "minimax")), ["nemotron+minimax|arb=llama"])

    def test_mock_run_with_r1_config(self) -> None:
        src = ROOT / "data" / "smoke" / "smoke_financebench.jsonl"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.jsonl"
            cmd = [sys.executable, "-I", str(ROOT / "scripts" / "run_confab_experiment.py"), "--config", str(R1),
                   "--input", str(src), "--out", str(out), "--systems",
                   "single_rag,full_arbitration,self_consistency_k5,cross_family_full_arbitration",
                   "--families", "nemotron,minimax", "--cross_family_pair", "nemotron,minimax",
                   "--cross_arbitrator_family", "nemotron", "--evidence_regime", "oracle_gold",
                   "--protocol_version", "t", "--mock", "--limit", "2"]
            res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
            self.assertEqual(res.returncode, 0, res.stderr[-2000:])
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertTrue(all(r.get("ok", True) is not False for r in rows), [r.get("error") for r in rows])
        systems = {(r["system"], r["family"]) for r in rows}
        self.assertIn(("self_consistency_k5", "nemotron"), systems)
        self.assertIn(("cross_family_full_arbitration", "nemotron+minimax|arb=nemotron"), systems)
        sc = next(r for r in rows if r["system"] == "self_consistency_k5")
        self.assertEqual(sc["self_consistency"]["k"] if "k" in sc["self_consistency"] else len(sc["calls"]), 5)

    def test_unknown_family_refused(self) -> None:
        src = ROOT / "data" / "smoke" / "smoke_financebench.jsonl"
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, "-I", str(ROOT / "scripts" / "run_confab_experiment.py"), "--config", str(R1),
                   "--input", str(src), "--out", str(Path(tmp) / "r.jsonl"), "--systems", "single_rag",
                   "--families", "llama", "--cross_arbitrator_family", "nemotron", "--evidence_regime",
                   "oracle_gold", "--protocol_version", "t", "--mock", "--limit", "1"]
            res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("not in the config", res.stderr)


if __name__ == "__main__":
    unittest.main()


class S8bLogprobPolicyTests(unittest.TestCase):
    @staticmethod
    def _row(rule_conf_a: float, rule_conf_b: float, lp_a, lp_b) -> dict:
        def call(lp):
            return {"role": "answerer", "logprobs": None if lp is None else {"answer_mean": lp}}
        ans = lambda c: {"answer": "1", "abstain": False, "schema_valid": True, "confidence": c}
        return {"instance_id": "x", "answer_a": ans(rule_conf_a), "answer_b": ans(rule_conf_b),
                "answer_a_eval": {}, "answer_b_eval": {}, "final_eval": {},
                "calls": [call(lp_a), call(lp_b), {"role": "arbitrator"}]}

    def test_logprob_replaces_verbalized_confidence(self) -> None:
        from confab import targets as T

        it = T.item_from_output(self._row(0.9, 0.9, -0.5, -0.1), arm="a", cluster="c")
        self.assertTrue(it.is_tie)
        self.assertEqual(T.choose(it, "s8b_tieA", "supported"), "answer_a")
        self.assertEqual(T.choose(it, "s8b_logprob", "supported"), "answer_b")

    def test_missing_logprob_keeps_frozen_choice(self) -> None:
        from confab import targets as T

        it = T.item_from_output(self._row(0.9, 0.95, None, -0.1), arm="a", cluster="c")
        self.assertEqual(T.choose(it, "s8b_logprob", "supported"), it.frozen_source)
        self.assertEqual(it.features, {"lp_answer_a": None, "lp_answer_b": -0.1})

    def test_equal_logprobs_fall_to_a(self) -> None:
        from confab import targets as T

        it = T.item_from_output(self._row(0.5, 0.9, -0.2, -0.2), arm="a", cluster="c")
        self.assertEqual(T.choose(it, "s8b_logprob", "supported"), "answer_a")


class RateLimitAndRetryFailedTests(unittest.TestCase):
    def test_429_waits_instead_of_failing(self) -> None:
        import urllib.error

        from confab.keypool import KeyPool

        ok_body = json.dumps({"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}], "usage": {}}).encode()
        state = {"n": 0}

        class _Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_urlopen(req, timeout=None):
            state["n"] += 1
            if state["n"] <= 5:
                raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {}, io.BytesIO(b"{}"))
            return _Resp(ok_body)

        keys = [("k1", "a"), ("k2", "b")]
        pool = KeyPool(keys, requests_per_minute=6000, cooldown_base_s=0.01, cooldown_max_s=0.02)
        client = confab_lib.NimClient(base_url="http://x", keys=keys, pool=pool, retries=2, retry_sleep=0)
        with mock.patch.object(urllib.request, "urlopen", side_effect=fake_urlopen):
            out = client.chat(model="m", messages=[], temperature=0.0, top_p=1.0, max_tokens=4)
        self.assertTrue(out["ok"], out.get("error"))
        self.assertEqual(state["n"], 6)

    def test_retry_failed_reopens_only_failed_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.jsonl"
            rows = [
                {"run_key": "good", "calls": [{"ok": True}]},
                {"run_key": "bad", "calls": [{"ok": False}, {"ok": True}]},
                {"run_key": "crash", "error": "boom"},
                {"run_key": "fixed", "calls": [{"ok": False}]},
                {"run_key": "fixed", "calls": [{"ok": True}]},
            ]
            path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            self.assertEqual(runner.existing_run_keys(path), {"good", "bad", "crash", "fixed"})
            self.assertEqual(runner.existing_run_keys(path, retry_failed=True), {"good", "fixed"})


class TaskOrderTests(unittest.TestCase):
    def test_system_major_order_and_same_keys(self) -> None:
        rows = [{"instance_id": f"x{i}", "split": "dev"} for i in range(3)]
        kw = dict(systems=["full_arbitration", "single_rag"], families=["nemotron"], threshold_profile="balanced",
                  protocol_version="p", evidence_regime="r", split="dev", cross_arbitrator_family="nemotron",
                  force_ab_order=None, config_hash="h", done=set())
        inst = runner.build_run_tasks(rows, **kw)
        sysm = runner.build_run_tasks(rows, task_order="system_major", **kw)
        self.assertEqual([t["system"] for t in inst][:2], ["full_arbitration", "single_rag"])
        self.assertEqual([t["system"] for t in sysm][:3], ["full_arbitration"] * 3)
        self.assertEqual(sorted(t["run_key"] for t in inst), sorted(t["run_key"] for t in sysm))


class FinalizeRunTests(unittest.TestCase):
    def test_latest_clean_row_per_key(self) -> None:
        sys.path.insert(0, str(ROOT / "tools"))
        from finalize_run import finalize

        rows = [
            {"run_key": "a", "v": 1, "calls": [{"ok": False}]},
            {"run_key": "b", "v": 1, "calls": [{"ok": True}]},
            {"run_key": "a", "v": 2, "calls": [{"ok": True}]},
            {"run_key": "c", "v": 1, "error": "x"},
            {"run_key": "a", "v": 3, "calls": [{"ok": False}]},
        ]
        out, summary = finalize(rows)
        self.assertEqual([(r["run_key"], r["v"]) for r in out], [("a", 2), ("b", 1), ("c", 1)])
        self.assertEqual(summary["keys_with_repeats"], 1)
        self.assertEqual(summary["keys_still_failed"], ["c"])


class AdaptivePoolTests(unittest.TestCase):
    """D22 (iv): the 2026-12-05 R1 relaunch failed 64 rows per primary process because
    concurrent 429s compounded every key's cooldown to the cap and acquire() timed out."""

    def setUp(self) -> None:
        from confab.keypool import KeyPool

        self.KeyPool = KeyPool

    def test_concurrent_429s_do_not_compound(self) -> None:
        pool = self.KeyPool([("k1", "s")], requests_per_minute=600, cooldown_base_s=10.0)
        for _ in range(10):  # ten in-flight requests on one key return 429 together
            pool.report("k1", ok=False, status=429)
        state = pool._state["k1"]
        self.assertEqual(state["consecutive_errors"], 1)
        self.assertLessEqual(state["cooldown_until"] - __import__("time").time(), 10.0 * 1.25 + 0.5)
        self.assertEqual(pool.ledger()["k1"]["rate_limited"], 10)

    def test_aimd_halves_on_429_and_grows_to_ceiling(self) -> None:
        pool = self.KeyPool([("k1", "s")], requests_per_minute=40, cooldown_base_s=0.0, adaptive=True, min_rpm=4)
        pool.report("k1", ok=False, status=429)
        self.assertAlmostEqual(pool._state["k1"]["rpm"], 20.0)
        pool.report("k1", ok=False, status=429)
        pool.report("k1", ok=False, status=429)
        pool.report("k1", ok=False, status=429)
        self.assertAlmostEqual(pool._state["k1"]["rpm"], 4.0)  # floor
        for _ in range(5000):
            pool.report("k1", ok=True)
        self.assertAlmostEqual(pool._state["k1"]["rpm"], 40.0)  # ceiling

    def test_non_adaptive_pool_keeps_fixed_rate(self) -> None:
        pool = self.KeyPool([("k1", "s")], requests_per_minute=40, cooldown_base_s=0.0)
        pool.report("k1", ok=False, status=429)
        pool.report("k1", ok=True)
        self.assertEqual(pool._state["k1"]["rpm"], 40.0)

    def test_5xx_does_not_cut_rate(self) -> None:
        pool = self.KeyPool([("k1", "s")], requests_per_minute=40, cooldown_base_s=0.0, adaptive=True)
        pool.report("k1", ok=False, status=503)
        self.assertEqual(pool._state["k1"]["rpm"], 40.0)

    def test_client_waits_long_for_a_key(self) -> None:
        seen = {}

        class _Pool:
            def acquire(self, timeout=300.0):
                seen["timeout"] = timeout
                return "k1", "s"

        client = confab_lib.NimClient(base_url="http://x", keys=[("k1", "s")], pool=_Pool())
        client._next_key()
        self.assertGreaterEqual(seen["timeout"], 3600.0)

    def test_runner_exposes_pool_flags(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-I", str(ROOT / "scripts" / "run_confab_experiment.py"), "--help"],
            capture_output=True, text=True, cwd=str(ROOT),
        )
        self.assertIn("--key_adaptive", proc.stdout)
        self.assertIn("--key_cooldown_max_s", proc.stdout)


class R1LabelTests(unittest.TestCase):
    """C1 runs Stage 1 code on R1 rows: dataset and family names must not be
    hard-coded to Stage A (tatqa, nemotron, minimax, w2s, ultra)."""

    def test_arm_label_keeps_stage_a_and_maps_r1(self) -> None:
        import analyze_target_fragility as atf

        self.assertEqual(atf.arm_label("finqa", "llama"), "finqa/llama")
        self.assertEqual(atf.arm_label("financebench", "llama+qwen|arb=llama"), "financebench/cross")
        self.assertEqual(atf.arm_label("tatqa", "nemotron"), "tatqa/nemotron")
        self.assertEqual(atf.arm_label("finqa", "nemotron+minimax|arb=nemotron"), "finqa/cross")
        self.assertEqual(atf.arm_label("tatqa", "w2s"), "tatqa/w2s")

    def test_self_preference_uses_first_family_of_pair(self) -> None:
        import evaluate_confab_outputs as ev

        def row(family, selected):
            return {"system": "cross_family_confab", "escalated": True, "dataset": "d",
                    "arbitrator_model": "m", "family": family,
                    "final_answer": {"selected_source": selected},
                    "answer_a_eval": {"supported_correct": True},
                    "answer_b_eval": {"supported_correct": False}}

        cases = [("llama+qwen|arb=llama", "answer_a", 1.0), ("llama+qwen|arb=qwen", "answer_a", 0.0),
                 ("nemotron+minimax|arb=nemotron", "answer_a", 1.0),
                 ("nemotron+minimax|arb=nemotron", "answer_b", 0.0),
                 ("nemotron+minimax|arb=minimax", "answer_b", 1.0)]
        for family, selected, expected in cases:
            out = ev.arbitrator_preference_table([row(family, selected)])
            self.assertEqual(out[0]["p_selects_same_family"], expected, (family, selected))

    def test_eval_files_follow_present_datasets(self) -> None:
        import analyze_target_fragility as atf

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(SystemExit):
                atf._eval_files(root)
            for ds in ("tatqa", "finqa"):
                d = root / f"eval_{ds}_repaired"
                d.mkdir()
                (d / "rescored_results.jsonl").write_text("", encoding="utf-8")
            self.assertEqual([p.parent.name for p in atf._eval_files(root)],
                             ["eval_finqa_repaired", "eval_tatqa_repaired"])


class C1DecisionTests(unittest.TestCase):
    """tools/c1_decision.py applies the registered families; checked against the Stage 1 values of section 6.1."""

    RUNS = Path("D:/emnlp_indus/runs")

    def _load(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        import c1_decision

        return c1_decision

    @unittest.skipUnless(Path("D:/emnlp_indus/runs/2026-11-29_e4b_target_differences").exists(), "Stage 1 outputs absent")
    def test_reproduces_section_6_1_stage1_values(self) -> None:
        cd = self._load()
        r = self.RUNS
        h1 = cd.h1(r / "2026-11-29_e2_definitions")
        h2 = cd.h2(r / "2026-11-29_e1_policy_bounds")
        h4 = cd.h4(r / "2026-11-29_e4b_target_differences")
        self.assertEqual(len(h1["arms_below_0.8"]), 4)
        self.assertEqual(sorted(round(v, 2) for v in h2["per_arm"].values()), [0.28, 0.44, 0.64, 0.86])
        self.assertTrue(h2["holds"])
        self.assertEqual(len(h4["cells"]), 24)
        self.assertAlmostEqual(h4["smallest_holm24_p"], 0.288, places=3)
        self.assertEqual((h4["cells"][0]["arm"], h4["cells"][0]["comparison"]),
                         ("financebench/llama", "c6_arbitration_vs_best_single"))
        self.assertFalse(h4["holds"])

    def test_h6_pools_discordant_pairs_and_needs_direction(self) -> None:
        cd = self._load()
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            head = "grader,arm,comparison,delta_pts,ci_low,ci_high,frozen_wrong_new_right,frozen_right_new_wrong,p,holm_p,holm_reject\n"
            rows = [("finqa/a", 3, 0), ("finqa/b", 3, 0), ("tatqa/a", 2, 0), ("tatqa/b", 0, 0), ("finqa/cross", 0, 9)]
            body = "".join(f"supported,{a},calc_first - s8b_tieA,0,0,0,{b},{c},1,1,False\n" for a, b, c in rows)
            (d / "selector_tests.csv").write_text(head + body, encoding="utf-8")
            res = cd.h6(d)
            self.assertEqual((res["wrong_to_right"], res["right_to_wrong"]), (8, 0))  # cross arm excluded
            self.assertAlmostEqual(res["p"], 2 / 2**8)
            self.assertTrue(res["holds"])


class LogprobWiringTests(unittest.TestCase):
    """D23: the E-analysis loader must hand persona log-probabilities to `s8b_logprob`."""

    def test_item_features_carry_logprobs_to_the_policy(self) -> None:
        import analyze_target_fragility as atf
        from confab import targets as T

        calls = [{"role": "answerer", "logprobs": {"answer_mean": -0.9}},
                 {"role": "answerer", "logprobs": {"answer_mean": -0.1}},
                 {"role": "arbitrator", "logprobs": {"answer_mean": -0.01}}]
        feats = atf.item_features({"label": "NEUTRAL", "confidence_min": "0.9"}, {"calls": calls})
        self.assertEqual((feats["lp_answer_a"], feats["lp_answer_b"]), (-0.9, -0.1))
        self.assertEqual(feats["confidence_min"], "0.9")
        it = T.Item(item_id="x", arm="finqa/nemotron", cluster="c", answers={}, evals={"v3.2": {}},
                    frozen_source="answer_a", frozen_rule="answer_a_default", features=feats, context={})
        self.assertEqual(T.choose(it, "s8b_logprob", "supported"), "answer_b")

    def test_rows_without_calls_keep_the_frozen_choice(self) -> None:
        import analyze_target_fragility as atf
        from confab import targets as T

        feats = atf.item_features({"label": "NEUTRAL"}, {})
        self.assertIsNone(feats["lp_answer_a"])
        it = T.Item(item_id="x", arm="finqa/llama", cluster="c", answers={}, evals={"v3.2": {}},
                    frozen_source="answer_a", frozen_rule="answer_a_default", features=feats, context={})
        self.assertEqual(T.choose(it, "s8b_logprob", "supported"), "answer_a")


class StrongBaselineTests(unittest.TestCase):
    """Stage 4b helpers: budget-matched cascades and label mapping."""

    def test_budget_outcomes_escalates_lowest_signal_with_fractional_ties(self) -> None:
        import analyze_strong_baselines as sb

        base, esc = [1, 0, 0, 1], [0, 1, 1, 1]
        # k=1: the single lowest signal (item 1) is escalated
        self.assertEqual(sb.budget_outcomes([0.9, 0.1, 0.5, 0.8], base, esc, 1), [1.0, 1.0, 0.0, 1.0])
        # k=1 with items 1 and 2 tied at the cutoff: each gets half the switch
        self.assertEqual(sb.budget_outcomes([0.9, 0.2, 0.2, 0.8], base, esc, 1), [1.0, 0.5, 0.5, 1.0])
        # a missing signal is treated as the lowest
        self.assertEqual(sb.budget_outcomes([0.9, None, 0.1, 0.8], base, esc, 1), [1.0, 1.0, 0.0, 1.0])
        # k=0 changes nothing; k=n escalates everything
        self.assertEqual(sb.budget_outcomes([0.3, 0.2, 0.1, 0.0], base, esc, 0), [1.0, 0.0, 0.0, 1.0])
        self.assertEqual(sb.budget_outcomes([0.3, 0.2, 0.1, 0.0], base, esc, 4), [0.0, 1.0, 1.0, 1.0])

    def test_slot_and_label(self) -> None:
        import analyze_strong_baselines as sb

        self.assertEqual(sb.slot_and_label("single_rag", "ultra"), ("ultra", "ultra"))
        self.assertEqual(sb.slot_and_label("full_arbitration", "w2s"), ("w2s", "w2s_full_arbitration"))
        self.assertEqual(sb.slot_and_label("cross_family_confab", "nemotron+minimax|arb=nemotron"),
                         ("cross", "cross_family_confab"))
        self.assertEqual(sb.slot_and_label("confab", "minimax"), ("minimax", "confab"))
        self.assertEqual(sb.cluster_of("tatqa/tbl-1/q-9"), "tatqa/tbl-1")
