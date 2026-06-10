from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for key in row:
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def final_correct(row: dict[str, Any]) -> bool | None:
    eval_obj = row.get("automatic_eval") if isinstance(row.get("automatic_eval"), dict) else {}
    if "automatic_supported_correct" in eval_obj:
        return bool(eval_obj.get("automatic_supported_correct"))
    if "supported_correct" in eval_obj:
        return bool(eval_obj.get("supported_correct"))
    return None


def summarize_sweep(path: Path) -> list[dict[str, Any]]:
    rows = [row for row in read_jsonl(path) if not row.get("error")]
    groups: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[
            (
                str(row.get("system")),
                str(row.get("family")),
                str(row.get("threshold_profile") or "none"),
                str(row.get("evidence_regime") or "unknown"),
            )
        ].append(row)
    out: list[dict[str, Any]] = []
    for (system, family, profile, evidence_regime), group in sorted(groups.items()):
        scores = [1.0 if final_correct(row) else 0.0 for row in group if final_correct(row) is not None]
        costs = [float((row.get("usage") or {}).get("total_tokens", 0.0) or 0.0) for row in group]
        escalated = [1.0 if row.get("escalated") else 0.0 for row in group]
        supported = sum(scores)
        out.append(
            {
                "system": system,
                "family": family,
                "threshold_profile": profile,
                "evidence_regime": evidence_regime,
                "n": len(group),
                "escalation_rate": sum(escalated) / len(escalated) if escalated else None,
                "supported_accuracy": sum(scores) / len(scores) if scores else None,
                "avg_tokens": sum(costs) / len(costs) if costs else None,
                "cost_per_supported_correct": sum(costs) / supported if supported else None,
                "screening_only": True,
            }
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--profiles", default="conservative,balanced,aggressive")
    parser.add_argument("--systems", default="confab,cross_family_confab")
    parser.add_argument("--families", default="llama,qwen")
    parser.add_argument("--cross_arbitrator_family", default="llama", choices=["llama", "qwen"])
    parser.add_argument("--evidence_regime", required=True, choices=["oracle_gold", "preselected_public", "retrieved_bm25", "retrieved_bm25_table", "retrieved_dense", "no_evidence"])
    parser.add_argument("--retriever_top_k", type=int, default=5)
    parser.add_argument("--protocol_version", required=True)
    parser.add_argument("--split", default="pilot")
    parser.add_argument("--sweep_split", default="dev")
    parser.add_argument("--forbid_test_sweep", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    if args.forbid_test_sweep and str(args.split).lower() in {"test", "main", "heldout", "held_out"}:
        raise SystemExit("Refusing threshold sweep on test/main split. Use a dev split or omit --forbid_test_sweep only for a documented diagnostic.")

    profiles = [p.strip().replace(" ", "") for p in args.profiles.split(",") if p.strip()]
    script = Path(__file__).resolve().parent / "run_confab_experiment.py"
    for profile in profiles:
        cmd = [
            sys.executable,
            str(script),
            "--config",
            args.config,
            "--input",
            args.input,
            "--out",
            args.out,
            "--systems",
            args.systems,
            "--families",
            args.families,
            "--threshold_profile",
            profile,
            "--cross_arbitrator_family",
            args.cross_arbitrator_family,
            "--evidence_regime",
            args.evidence_regime,
            "--retriever_top_k",
            str(args.retriever_top_k),
            "--protocol_version",
            args.protocol_version,
            "--split",
            args.split,
        ]
        if args.limit is not None:
            cmd.extend(["--limit", str(args.limit)])
        if args.mock:
            cmd.append("--mock")
        if args.resume:
            cmd.append("--resume")
        print("running", " ".join(cmd))
        subprocess.run(cmd, check=True)
    summary_path = Path(args.out).with_name("threshold_sweep_summary.csv")
    write_csv(summary_path, summarize_sweep(Path(args.out)))
    print(f"wrote threshold sweep summary to {summary_path}")


if __name__ == "__main__":
    main()
