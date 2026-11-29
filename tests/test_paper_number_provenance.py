from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from make_paper_artifacts import latex_number_macros, main  # noqa: E402


def summary_fixture() -> dict:
    return {
        "groups": [
            {
                "dataset": "finqa",
                "system": "confab",
                "family": "qwen",
                "threshold_profile": "balanced",
                "evidence_regime": "retrieved_bm25",
                "supported_accuracy": 0.686,
                "numeric_accuracy": 0.704,
                "evidence_supported_rate": 0.97,
                "avg_total_tokens": 7132.896,
                "avg_latency_s": 25.423336,
                "p95_latency_s": 60.42,
                "escalation_rate": 0.262,
                "cost_per_supported_correct": 10397.8,
            }
        ]
    }


class PaperNumberProvenanceTests(unittest.TestCase):
    def test_macro_manifest_preserves_source_identity_and_value(self) -> None:
        macros, manifest = latex_number_macros(summary_fixture())
        self.assertIn("\\newcommand{\\FinqaConfabQwenSupportedAccuracy}{0.686}", macros)
        supported = next(row for row in manifest if row["source_metric"] == "supported_accuracy")
        self.assertEqual(supported["dataset"], "finqa")
        self.assertEqual(supported["system"], "confab")
        self.assertEqual(supported["family"], "qwen")
        self.assertEqual(supported["raw_value"], 0.686)
        self.assertEqual(supported["formatted_value"], "0.686")

    def test_generator_rejects_duplicate_macro_identity(self) -> None:
        summary = summary_fixture()
        summary["groups"].append(dict(summary["groups"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate LaTeX macro"):
            latex_number_macros(summary)

    def test_main_writes_macro_and_manifest_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            summary = root / "summary.json"
            out = root / "out"
            summary.write_text(json.dumps(summary_fixture()), encoding="utf-8")
            original_argv = sys.argv
            try:
                sys.argv = ["make_paper_artifacts.py", "--summary", str(summary), "--out_dir", str(out)]
                main()
            finally:
                sys.argv = original_argv
            self.assertTrue((out / "paper_numbers.tex").exists())
            self.assertTrue((out / "paper_numbers_manifest.csv").exists())


if __name__ == "__main__":
    unittest.main()
