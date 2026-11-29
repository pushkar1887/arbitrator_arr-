from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from confab.keypool import KeyPool
from confab_lib import load_api_keys


class ApiKeyFileTests(unittest.TestCase):
    def test_load_api_keys_from_text_file_deduplicates_and_ignores_comments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            key_file = Path(tmp) / "nim_keys.txt"
            key_file.write_text(
                "\n".join(
                    [
                        "# one key per line",
                        "nvapi-key-a",
                        "",
                        "nvapi-key-b   # inline comments are allowed",
                        "nvapi-key-a",
                    ]
                ),
                encoding="utf-8",
            )

            keys = load_api_keys(key_file=key_file, include_environment=False)

        self.assertEqual(keys, [("keyfile_1", "nvapi-key-a"), ("keyfile_2", "nvapi-key-b")])

    def test_keypool_acquires_in_round_robin_order(self) -> None:
        pool = KeyPool(
            [("k1", "secret1"), ("k2", "secret2"), ("k3", "secret3")],
            requests_per_minute=6000,
        )

        acquired = [pool.acquire(timeout=1)[0] for _ in range(6)]

        self.assertEqual(acquired, ["k1", "k2", "k3", "k1", "k2", "k3"])


if __name__ == "__main__":
    unittest.main()
