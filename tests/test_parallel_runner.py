from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ParallelRunnerTests(unittest.TestCase):
    def test_mock_parallel_runner_writes_unique_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            input_path = tmp_path / "input.jsonl"
            out_path = tmp_path / "results.jsonl"
            rows = [
                {
                    "instance_id": f"row_{idx}",
                    "dataset": "finqa",
                    "split": "test",
                    "question": "What is revenue in millions?",
                    "gold_answer": "10",
                    "context": "Revenue was $10 million.",
                    "preselected_evidence": [
                        {"evidence_id": "chunk_1", "text": "Revenue was $10 million."}
                    ],
                    "retrieval_allowed": True,
                }
                for idx in range(2)
            ]
            input_path.write_text(
                "\n".join(json.dumps(row) for row in rows) + "\n",
                encoding="utf-8",
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "run_confab_experiment.py"),
                    "--config",
                    str(ROOT / "configs" / "confab_pilot_config.json"),
                    "--input",
                    str(input_path),
                    "--out",
                    str(out_path),
                    "--systems",
                    "single_rag",
                    "--families",
                    "llama,qwen",
                    "--limit",
                    "2",
                    "--evidence_regime",
                    "preselected_public",
                    "--protocol_version",
                    "test_parallel",
                    "--split",
                    "test",
                    "--workers",
                    "2",
                    "--mock",
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                timeout=30,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            records = [
                json.loads(line)
                for line in out_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            run_keys = [row["run_key"] for row in records]
            self.assertEqual(len(records), 4)
            self.assertEqual(len(set(run_keys)), 4)
            self.assertIn("running 4 tasks with 2 workers", result.stdout)


class CrossFamilyTaskWiringTests(unittest.TestCase):
    """Lock the cross-family wiring. cross_family_full_arbitration was referenced
    in should_arbitrate but never paired in task-gen/dispatch, so it silently ran
    as same-family duplicates with empty model_ids (2026-06-13 v8 regen bug)."""

    def _build(self, systems):
        sys.path.insert(0, str(ROOT / "scripts"))
        from run_confab_experiment import build_run_tasks

        rows = [{"instance_id": "i1"}, {"instance_id": "i2"}]
        return build_run_tasks(
            rows,
            systems=systems,
            families=["llama", "qwen"],
            threshold_profile="balanced",
            protocol_version="t",
            evidence_regime="oracle_gold",
            split="dev",
            cross_arbitrator_family="llama",
            force_ab_order=None,
            config_hash="h",
            done=set(),
        )

    def test_cross_family_full_arbitration_pairs_one_task_per_instance(self) -> None:
        tasks = self._build(["cross_family_full_arbitration"])
        # One paired task per instance, NOT one per family.
        self.assertEqual(len(tasks), 2)
        self.assertTrue(all("llama+qwen|arb=llama" in t["family_label"] for t in tasks))

    def test_same_family_full_arbitration_is_per_family(self) -> None:
        tasks = self._build(["full_arbitration"])
        self.assertEqual(len(tasks), 4)  # 2 instances x 2 families
        self.assertEqual({t["family_label"] for t in tasks}, {"llama", "qwen"})


if __name__ == "__main__":
    unittest.main()
