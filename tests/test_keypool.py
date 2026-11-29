"""Infra tests: key pool budgets/cooldowns and the response cache."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from confab.keypool import KeyPool, ResponseCache, cache_key


class KeyPoolTests(unittest.TestCase):
    def test_round_robin_over_keys(self) -> None:
        pool = KeyPool([("k1", "s1"), ("k2", "s2"), ("k3", "s3")], requests_per_minute=600)
        names = [pool.acquire()[0] for _ in range(6)]
        self.assertEqual(set(names), {"k1", "k2", "k3"})

    def test_cooldown_skips_unhealthy_key(self) -> None:
        pool = KeyPool([("k1", "s1"), ("k2", "s2")], requests_per_minute=600)
        pool.report("k1", ok=False, status=429)
        names = {pool.acquire()[0] for _ in range(4)}
        self.assertEqual(names, {"k2"})
        ledger = pool.ledger()
        self.assertTrue(ledger["k1"]["cooling_down"])
        self.assertFalse(ledger["k2"]["cooling_down"])

    def test_success_resets_error_streak(self) -> None:
        pool = KeyPool([("k1", "s1")], requests_per_minute=600)
        pool.report("k1", ok=False, status=500)
        pool.report("k1", ok=True)
        self.assertEqual(pool._state["k1"]["consecutive_errors"], 0)

    def test_budget_blocks_until_timeout(self) -> None:
        pool = KeyPool([("k1", "s1")], requests_per_minute=0.1)
        pool.acquire()  # consumes the single available token
        with self.assertRaises(TimeoutError):
            pool.acquire(timeout=0.3)


class ResponseCacheTests(unittest.TestCase):
    def test_cache_key_sensitive_to_decoding_and_messages(self) -> None:
        base = cache_key("m", [{"role": "user", "content": "q"}], {"temperature": 0.0, "top_p": 1.0, "max_tokens": 10})
        self.assertEqual(
            base,
            cache_key("m", [{"role": "user", "content": "q"}], {"temperature": 0.0, "top_p": 1.0, "max_tokens": 10}),
        )
        self.assertNotEqual(
            base,
            cache_key("m", [{"role": "user", "content": "q"}], {"temperature": 0.7, "top_p": 1.0, "max_tokens": 10}),
        )
        self.assertNotEqual(
            base,
            cache_key("m", [{"role": "user", "content": "other"}], {"temperature": 0.0, "top_p": 1.0, "max_tokens": 10}),
        )

    def test_put_get_and_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cache.jsonl"
            cache = ResponseCache(path)
            key = cache_key("m", [], {"temperature": 0.0, "top_p": 1.0, "max_tokens": 10})
            self.assertIsNone(cache.get(key))
            cache.put(key, {"ok": True, "model": "m", "response_text": "{}", "usage": {"total_tokens": 5}})
            hit = cache.get(key)
            self.assertIsNotNone(hit)
            self.assertTrue(hit["cache_hit"])
            # A fresh instance must reload from disk (crash recovery).
            reloaded = ResponseCache(path)
            self.assertIsNotNone(reloaded.get(key))
            stats = reloaded.stats()
            self.assertEqual(stats["entries"], 1)

    def test_failed_calls_never_cached(self) -> None:
        cache = ResponseCache(None)
        key = cache_key("m", [], {"temperature": 0.0, "top_p": 1.0, "max_tokens": 10})
        cache.put(key, {"ok": False, "error": "HTTP 500"})
        self.assertIsNone(cache.get(key))


if __name__ == "__main__":
    unittest.main()
