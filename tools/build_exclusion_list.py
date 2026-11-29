"""Build the exclusion list of items that any earlier run has answered (master section 8, item 8).

Scans every JSON/JSONL/notebook file under runs/, archive/ and notebooks/ for
records that carry an ``instance_id`` together with a model answer (records whose
every call is a ``--mock`` call are skipped: no model saw the item), and writes

    data/derived/used_item_ids.csv            items some model has answered (the runner refuses them)
    data/derived/retrieval_inspected_ids.csv  items seen only by retrieval diagnostics (gold evidence,
                                              no model answer): usable, reported as a sensitivity split

FinQA split membership comes from the official dev file (data/raw/finqa/dataset/dev.json)
and the normalized official test file kept in runs/ (the raw test.json is not in the
workspace). Existing outputs are never overwritten (data/derived is add-only).

    python -I tools/build_exclusion_list.py --workspace D:\\emnlp_indus
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ID_PATTERN = re.compile(r'"instance_id"\s*:\s*"([^"]+)"')
MODEL_KEYS = ('"final_answer"', '"answer_a"', '"raw_response"', '"model_a"', '"prediction"', '"response"')
SCAN_ROOTS = ("runs", "archive", "notebooks")
FINQA_TEST_NORM = "runs/2026-06-07_pilot_phase_runs/e2_retrieval_offline_300/finqa_test_norm.jsonl"
RETRIEVAL_ONLY = "runs/2026-06-07_pilot_phase_runs/e2_retrieval_offline_300/eval_top8_n300/retrieval_eval_per_instance.csv"


def is_mock_record(line: str) -> bool:
    """True for a runner output row whose every call came from --mock (key_name "mock").

    A mock answer echoes the gold or a fixed abstention; no model saw the item, so it
    must not remove the item from the confirmation pool (added 2026-11-29 with the
    TAT-QA adapter's mock check).
    """
    if '"key_name"' not in line or '"mock"' not in line:
        return False
    try:
        record = json.loads(line)
    except ValueError:
        return False
    calls = record.get("calls") if isinstance(record, dict) else None
    return bool(calls) and all(isinstance(c, dict) and c.get("key_name") == "mock" for c in calls)


def scan(workspace: Path) -> tuple[dict[str, set[str]], int, int]:
    answered: dict[str, set[str]] = defaultdict(set)
    n_files = n_mock = 0
    for root in SCAN_ROOTS:
        for path in sorted((workspace / root).rglob("*")):
            if path.suffix.lower() not in (".jsonl", ".json", ".ipynb") or not path.is_file():
                continue
            n_files += 1
            rel = str(path.relative_to(workspace))
            for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                ids = ID_PATTERN.findall(line)
                if ids and any(k in line for k in MODEL_KEYS):
                    if is_mock_record(line):
                        n_mock += 1
                        continue
                    for iid in ids:
                        answered[iid].add(rel)
    return answered, n_files, n_mock


def tatqa_splits(workspace: Path) -> dict[str, str]:
    """question uid -> TAT-QA split, from the raw files when present."""
    out: dict[str, str] = {}
    for split, name in (("dev", "tatqa_dataset_dev.json"), ("test", "tatqa_dataset_test.json")):
        path = workspace / "data" / "raw" / "tatqa" / name
        if path.exists():
            for context in json.loads(path.read_text(encoding="utf-8")):
                for q in context.get("questions") or []:
                    out[str(q.get("uid"))] = split
    return out


def split_of(iid: str, dev: set[str], test: set[str], tatqa: dict[str, str] | None = None) -> tuple[str, str]:
    if iid.startswith("tatqa/"):
        return "tatqa", (tatqa or {}).get(iid.rsplit("/", 1)[-1], "unknown")
    if iid.startswith("financebench_id_"):
        return "financebench", "public150"
    if iid in dev:
        return "finqa", "dev"
    if iid in test:
        return "finqa", "test"
    return "other", "unknown"


def write_new(path: Path, rows: list[dict]) -> None:
    if path.exists():
        raise SystemExit(f"{path} exists; data/derived is add-only. Write a new dated file instead.")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", type=Path, required=True)
    ap.add_argument("--out_used", default="data/derived/used_item_ids.csv")
    ap.add_argument("--out_retrieval", default="data/derived/retrieval_inspected_ids.csv")
    args = ap.parse_args()
    ws = args.workspace
    dev = {d["id"] for d in json.loads((ws / "data/raw/finqa/dataset/dev.json").read_text(encoding="utf-8"))}
    test = {json.loads(line)["instance_id"] for line in (ws / FINQA_TEST_NORM).read_text(encoding="utf-8").splitlines()
            if line.strip()}
    answered, n_files, n_mock = scan(ws)
    tatqa = tatqa_splits(ws)
    used_rows = []
    for iid in sorted(answered):
        ds, split = split_of(iid, dev, test, tatqa)
        files = sorted(answered[iid])
        used_rows.append({"dataset": ds, "split": split, "instance_id": iid, "status": "model_answered",
                          "n_files": len(files), "example_file": files[0]})
    with open(ws / RETRIEVAL_ONLY, encoding="utf-8") as f:
        retrieval = {r["instance_id"] for r in csv.DictReader(f)}
    retr_rows = [{"dataset": "finqa", "split": split_of(i, dev, test)[1], "instance_id": i,
                  "status": "retrieval_inspected_only", "source": RETRIEVAL_ONLY}
                 for i in sorted(retrieval - set(answered))]
    write_new(ws / args.out_used, used_rows)
    write_new(ws / args.out_retrieval, retr_rows)
    fq_used = {r["instance_id"] for r in used_rows if r["dataset"] == "finqa"}
    print(f"scanned {n_files} files ({n_mock} mock records skipped); answered items: {len(used_rows)} "
          f"(FinQA dev {len(fq_used & dev)}/{len(dev)}, FinQA test {len(fq_used & test)}/{len(test)}, "
          f"FinanceBench {sum(r['dataset'] == 'financebench' for r in used_rows)}, "
          f"TAT-QA {sum(r['dataset'] == 'tatqa' for r in used_rows)}, "
          f"other {sum(r['dataset'] == 'other' for r in used_rows)})")
    print(f"untouched FinQA: dev {len(dev - fq_used)}, test {len(test - fq_used)} "
          f"(of which retrieval-inspected only: {len(retr_rows)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
