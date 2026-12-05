"""Collapse a resumed run to one row per run key (R1 repair pass, D22).

`--resume --retry_failed` appends a fresh row for every task whose earlier rows contain a
failed call, so a results file can hold several rows per run key. This tool writes
`<stem>.final.jsonl` next to it, keeping for each run key the latest row without a failure
(or, if every row failed, the latest row, flagged in the summary). The raw file is never
modified; the output is refused if it exists.

Usage: python -I tools/finalize_run.py <results.jsonl> [<results.jsonl> ...]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from run_confab_experiment import row_has_failure  # noqa: E402


def finalize(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    order: list[str] = []
    chosen: dict[str, dict[str, Any]] = {}
    clean: dict[str, bool] = {}
    n_rows_per_key: dict[str, int] = {}
    for row in rows:
        key = str(row.get("run_key"))
        if key not in chosen:
            order.append(key)
        n_rows_per_key[key] = n_rows_per_key.get(key, 0) + 1
        ok = not row_has_failure(row)
        if ok or not clean.get(key, False):
            chosen[key] = row
            clean[key] = ok
    out = [chosen[k] for k in order]
    summary = {
        "rows_in": len(rows),
        "run_keys": len(order),
        "keys_with_repeats": sum(1 for k in order if n_rows_per_key[k] > 1),
        "keys_still_failed": sorted(k for k in order if not clean[k]),
    }
    return out, summary


def main(paths: list[str]) -> int:
    for raw in paths:
        src = Path(raw)
        dst = src.with_name(src.stem + ".final.jsonl")
        if dst.exists():
            raise SystemExit(f"{dst} exists; refusing to overwrite")
        rows = [json.loads(line) for line in src.open(encoding="utf-8") if line.strip()]
        out, summary = finalize(rows)
        with dst.open("w", encoding="utf-8", newline="\n") as f:
            for row in out:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        summary_path = src.with_name(src.stem + ".final.summary.json")
        summary_path.write_text(json.dumps({"source": str(src), "output": str(dst), **summary}, indent=2),
                                encoding="utf-8")
        print(f"{dst}: {summary['run_keys']} keys from {summary['rows_in']} rows; "
              f"{summary['keys_with_repeats']} repeated; {len(summary['keys_still_failed'])} still failed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
