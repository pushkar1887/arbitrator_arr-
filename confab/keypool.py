"""Key pool + response cache for NIM calls (plan section 13, uses K11's 20 keys).

KeyPool   - per-key token-bucket rate limiting (requests/min), round-robin over
            healthy keys, 429/5xx exponential cooldown with jitter, per-key
            health ledger. key_id is logged locally for debugging and must
            NEVER appear in paper artifacts.
ResponseCache - sha256(model_snapshot, decoding_params, messages) -> response,
            persisted as JSONL. Reruns, evaluator re-scoring, and crash recovery
            become free. The cache key deliberately EXCLUDES evaluator-relevant
            fields: evaluator changes must not invalidate the generation cache.

Both are thread-safe; the runner uses a bounded thread pool (~17k calls at a
pooled 40 req/min is ~7h wall-clock; Kaggle's 12h session cap makes
concurrency + cache + resume jointly necessary).
"""

from __future__ import annotations

import hashlib
import json
import random
import threading
import time
from pathlib import Path
from typing import Any


class KeyPool:
    """Round-robin over healthy keys with per-key budgets and cooldowns."""

    def __init__(
        self,
        keys: list[tuple[str, str]],
        *,
        requests_per_minute: float = 2.0,
        cooldown_base_s: float = 20.0,
        cooldown_max_s: float = 600.0,
        adaptive: bool = False,
        min_rpm: float = 2.0,
    ):
        """`requests_per_minute` is the per-key budget. With `adaptive=True` it is the
        ceiling of an AIMD controller (D22 iv): a 429 halves that key's rate, each success
        adds 1/rate, so independent processes sharing a key converge to a fair share of an
        unknown server limit instead of hammering it."""
        if not keys:
            raise ValueError("KeyPool requires at least one API key")
        self._lock = threading.Lock()
        self._keys = list(keys)
        self._rpm = max(0.1, float(requests_per_minute))
        self._cooldown_base = cooldown_base_s
        self._cooldown_max = cooldown_max_s
        self._adaptive = bool(adaptive)
        self._min_rpm = max(0.1, min(float(min_rpm), self._rpm))
        now = time.time()
        self._state: dict[str, dict[str, Any]] = {
            name: {
                "tokens": 1.0,
                "last_refill": now,
                "cooldown_until": 0.0,
                "consecutive_errors": 0,
                "requests": 0,
                "errors": 0,
                "disabled": False,
                "rpm": self._rpm,
                "rate_limited": 0,
            }
            for name, _ in keys
        }
        self._cursor = 0

    def _refill(self, state: dict[str, Any], now: float) -> None:
        rpm = state["rpm"]
        state["tokens"] = min(rpm / 6.0 + 1.0, state["tokens"] + (now - state["last_refill"]) * rpm / 60.0)
        state["last_refill"] = now

    def acquire(self, timeout: float = 300.0) -> tuple[str, str]:
        """Block until a key with budget is available; raise on timeout."""
        deadline = time.time() + timeout
        while True:
            with self._lock:
                now = time.time()
                n = len(self._keys)
                if all(st["disabled"] for st in self._state.values()):
                    raise RuntimeError("KeyPool: every key was rejected by the endpoint (HTTP 401/403)")
                for offset in range(n):
                    name, secret = self._keys[(self._cursor + offset) % n]
                    state = self._state[name]
                    if state["disabled"] or state["cooldown_until"] > now:
                        continue
                    self._refill(state, now)
                    if state["tokens"] >= 1.0:
                        state["tokens"] -= 1.0
                        state["requests"] += 1
                        self._cursor = (self._cursor + offset + 1) % n
                        return name, secret
            if time.time() >= deadline:
                raise TimeoutError("KeyPool: no key available within timeout")
            time.sleep(0.25)

    def report(self, key_name: str, *, ok: bool, status: int | None = None) -> None:
        with self._lock:
            state = self._state.get(key_name)
            if state is None:
                return
            if ok:
                state["consecutive_errors"] = 0
                if self._adaptive:
                    state["rpm"] = min(self._rpm, state["rpm"] + 1.0 / max(1.0, state["rpm"]))
                return
            state["errors"] += 1
            if status in (401, 403):
                # A rejected key (revoked or expired) never recovers within a run.
                state["disabled"] = True
                return
            if status == 429:
                state["rate_limited"] += 1
            now = time.time()
            if state["cooldown_until"] > now:
                # Requests already in flight on a cooling key report the same congestion
                # event; escalating once per response locked every key at the cap (D22 iv).
                return
            state["consecutive_errors"] += 1
            if status == 429 and self._adaptive:
                self._refill(state, now)
                state["rpm"] = max(self._min_rpm, state["rpm"] * 0.5)
                state["tokens"] = min(state["tokens"], 0.0)
            if status in (429, 500, 502, 503, 504) or status is None:
                backoff = min(
                    self._cooldown_max,
                    self._cooldown_base * (2 ** (state["consecutive_errors"] - 1)),
                )
                state["cooldown_until"] = now + backoff * (1.0 + random.random() * 0.25)

    def n_usable(self) -> int:
        with self._lock:
            return sum(1 for st in self._state.values() if not st["disabled"])

    def ledger(self) -> dict[str, dict[str, Any]]:
        """Per-key health snapshot. Local debugging only - never a paper artifact."""
        with self._lock:
            now = time.time()
            return {
                name: {
                    "requests": state["requests"],
                    "errors": state["errors"],
                    "cooling_down": state["cooldown_until"] > now,
                    "disabled": state["disabled"],
                    "rpm": round(state["rpm"], 2),
                    "rate_limited": state["rate_limited"],
                }
                for name, state in self._state.items()
            }


def cache_key(model: str, messages: list[dict[str, str]], decoding: dict[str, Any], extra: dict[str, Any] | None = None) -> str:
    """Deterministic key over exactly the fields that determine the completion."""
    payload = {
        "model": model,
        "messages": messages,
        "decoding": {
            "temperature": decoding.get("temperature"),
            "top_p": decoding.get("top_p"),
            "max_tokens": decoding.get("max_tokens"),
        },
        "extra": extra or {},
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class ResponseCache:
    """Append-only JSONL cache; loaded into memory at open, safe across runs.

    Failed calls are never cached. Stochastic sampling (temperature > 0) is
    cached per messages-payload too - self-consistency samples differ in their
    prompt suffix, so they key separately by construction.
    """

    def __init__(self, path: str | Path | None):
        self._lock = threading.Lock()
        self._path = Path(path) if path else None
        self._mem: dict[str, dict[str, Any]] = {}
        self.hits = 0
        self.misses = 0
        if self._path and self._path.exists():
            with self._path.open("r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    try:
                        row = json.loads(line)
                        self._mem[str(row["key"])] = row["response"]
                    except (json.JSONDecodeError, KeyError):
                        continue

    def get(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            response = self._mem.get(key)
            if response is not None:
                self.hits += 1
                cached = dict(response)
                cached["cache_hit"] = True
                return cached
            self.misses += 1
            return None

    def put(self, key: str, response: dict[str, Any]) -> None:
        if not response.get("ok"):
            return
        slim = {
            k: response.get(k)
            for k in (
                "ok",
                "model",
                "response_text",
                "reasoning_content",
                "finish_reason",
                "usage",
                "gen_mode",
            )
        }
        if response.get("logprobs") is not None:
            # Token log-probability summary (R1 amendment); absent from June caches.
            slim["logprobs"] = response["logprobs"]
        with self._lock:
            if key in self._mem:
                return
            self._mem[key] = slim
            if self._path:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with self._path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"key": key, "response": slim}, ensure_ascii=False) + "\n")

    def stats(self) -> dict[str, Any]:
        with self._lock:
            total = self.hits + self.misses
            return {
                "entries": len(self._mem),
                "hits": self.hits,
                "misses": self.misses,
                "hit_rate": self.hits / total if total else None,
            }
