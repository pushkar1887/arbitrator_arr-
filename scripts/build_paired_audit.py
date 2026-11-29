"""Paired human audit sheet: blinded answer cards, stratified sample, known inclusion probabilities.

Each sampled unit is one item of one arm. Its distinct answers (persona A, persona B and
the arbitrated answer; identical answers are shown once) appear as numbered cards in a
seeded random order, without system names, automatic labels or the arbitrator's reasons.
The annotator labels every card; the hidden key maps cards back to answers, so one audit
gives human labels for the baseline under every tie-break and for the escalated answer.

Strata are mutually exclusive (first match wins), so stratified PPI applies
(CONFAB_MASTER.md section 4.7):

    harm               automatic HARM under the frozen target (supported grader, tie -> A)
    rescue_evidence    automatic RESCUE where only the evidence check flipped
    rescue             any other automatic RESCUE
    grader_sensitive   no frozen event, but an event under the value-only or strict grader
    tie_sensitive      tie row whose event changes when the tie goes to B
    identical_sanity   personas give the same answer: shown TWICE (consistency trap)
    neutral            everything else

Outputs (a new, write-once run folder):
    audit_sheet.csv              annotator 1: one row per card, blank label columns
    audit_sheet_annotator2.csv   the overlap subset for annotator 2 (same cards, own order)
    audit_key.csv                HIDDEN: card -> answer source, stratum, weights, automatic labels
    sampling_frame.csv           per stratum: N_k, n_k, sigma_k used, inclusion probability
    report.md, manifest.json

    python -I scripts/build_paired_audit.py --source D:\\emnlp_indus\\runs\\2026-09-06_stage_a_repair ^
        --n 30 --allocation equal --overlap 30 --out_dir D:\\emnlp_indus\\runs\\<date>_a1_audit_pilot_sheet

Never writes labels (rule 5): label columns are left blank for humans.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from confab import targets as T  # noqa: E402
from confab.counterfactuals import EXHAUSTIVE_SYSTEMS  # noqa: E402
from confab.fragility import neyman_allocation  # noqa: E402

STRATA = ("harm", "rescue_evidence", "rescue", "grader_sensitive", "tie_sensitive", "identical_sanity", "neutral")
# Prior SD of (human - automatic) event label per stratum, for Neyman allocation. Event strata
# carry fake shares of 0.1-0.5 (E0/E3), so sigma ~ 0.3-0.5; neutral items hide events rarely.
DEFAULT_SIGMA = {"harm": 0.5, "rescue_evidence": 0.45, "rescue": 0.4, "grader_sensitive": 0.5,
                 "tie_sensitive": 0.45, "identical_sanity": 0.1, "neutral": 0.15}
FAM_SHORT = {"llama": "llama", "qwen": "qwen", "llama+qwen|arb=llama": "cross"}
SHOWN_FIELDS = ("answer", "normalized_value", "unit", "scale", "fiscal_period", "entity", "operation_type",
                "formula", "evidence_ids", "abstain")
LABEL_COLUMNS = ("value_correct", "unit_period_ok", "evidence_supports", "overall_correct", "minutes", "notes")


def _content_key(ans: Any) -> str:
    if not isinstance(ans, dict):
        return ""
    shown = {k: ans.get(k) for k in SHOWN_FIELDS}
    shown["operands"] = _operands_text(ans)
    return hashlib.sha256(json.dumps(shown, sort_keys=True, default=str).encode()).hexdigest()


def _operands_text(ans: dict) -> str:
    parts = []
    for op in ans.get("operands") or []:
        if not isinstance(op, dict):
            continue
        quote = str(op.get("source_quote") or "")[:160]
        parts.append(f"{op.get('name')} = {op.get('value')} {op.get('unit') or ''} ({op.get('period') or '-'}) "
                     f"[{op.get('evidence_id') or '-'}] \"{quote}\"")
    return " | ".join(parts)


def _evidence_text(row: dict, limit_chunk: int = 1500, limit_total: int = 6000) -> str:
    out, total = [], 0
    for ev in row.get("evidence") or []:
        if not isinstance(ev, dict):
            continue
        t = " ".join(str(ev.get("text") or "").split())[:limit_chunk]
        piece = f"[{ev.get('evidence_id')}] {t}"
        if total + len(piece) > limit_total:
            out.append("[...truncated]")
            break
        out.append(piece)
        total += len(piece)
    return "\n".join(out)


def load_units(source: Path, fb_csv: Path | None) -> list[tuple[T.Item, dict]]:
    doc = {}
    if fb_csv and fb_csv.is_file():
        with open(fb_csv, encoding="utf-8") as f:
            doc = {r["financebench_id"]: r["doc_name"] for r in csv.DictReader(f)}
    files = sorted(source.glob("eval_*/rescored_results.jsonl")) or sorted(source.glob("**/rescored_results.jsonl"))
    if not files:
        raise SystemExit(f"no rescored_results.jsonl under {source}")
    units = []
    for path in files:
        with open(path, encoding="utf-8") as f:
            for line in f:
                row = json.loads(line)
                if row.get("system") not in EXHAUSTIVE_SYSTEMS:
                    continue
                iid = str(row.get("instance_id"))
                ds = str(row.get("dataset"))
                cluster = doc.get(iid, iid) if ds == "financebench" else "/".join(iid.split("/")[:2])
                arm = f"{ds}/{FAM_SHORT.get(str(row.get('family')), str(row.get('family')))}"
                units.append((T.item_from_output(row, arm, cluster), row))
    return units


def stratum_of(it: T.Item) -> str:
    e = T.event(it, "supported", "s8b_tieA")
    if e == -1:
        return "harm"
    if e == 1:
        flipped = T.mechanism(it.evals["v3.2"][it.frozen_source], it.evals["v3.2"]["final_answer"], "rescue")
        return "rescue_evidence" if T.mechanism_class(flipped) == "evidence_only" else "rescue"
    if T.event(it, "value", "s8b_tieA") != 0 or (
            "strict" in it.evals and T.event(it, "supported_strict", "s8b_tieA") != 0):
        return "grader_sensitive"
    if it.is_tie and T.event(it, "supported", "s8b_tieB") != 0:
        return "tie_sensitive"
    if _content_key(it.answers.get("answer_a")) == _content_key(it.answers.get("answer_b")):
        return "identical_sanity"
    return "neutral"


def cards_for(it: T.Item, stratum: str, rng: random.Random) -> list[tuple[str, list[str]]]:
    """(content_key, [sources]) per card, in random order; identical_sanity duplicates on purpose."""
    groups: dict[str, list[str]] = defaultdict(list)
    for key in T.ANSWER_KEYS:
        if isinstance(it.answers.get(key), dict):
            groups[_content_key(it.answers[key])].append(key)
    cards = list(groups.items())
    if stratum == "identical_sanity":
        cards = [(ck, [src]) for ck, srcs in groups.items() for src in srcs]
    rng.shuffle(cards)
    return cards


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, required=True, help="run folder with eval_*/rescored_results.jsonl")
    ap.add_argument("--out_dir", type=Path, required=True)
    ap.add_argument("--n", type=int, required=True, help="number of audit units (items x arm)")
    ap.add_argument("--allocation", choices=["neyman", "equal"], default="neyman")
    ap.add_argument("--overlap", type=int, default=0, help="units also given to annotator 2")
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--financebench_csv", type=Path, default=None)
    ap.add_argument("--no_strict", action="store_true", help="skip the strict re-grade (faster)")
    args = ap.parse_args()
    if args.out_dir.exists() and any(args.out_dir.iterdir()):
        raise SystemExit(f"{args.out_dir} is not empty; run folders are write-once")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    fb_csv = args.financebench_csv or (args.source.parents[1] / "data" / "derived" / "financebench_sample_150.csv")

    units = load_units(args.source, fb_csv)
    if not args.no_strict:
        for it, _ in units:
            it.evals["strict"] = T.regrade(it, "strict")
    by_stratum: dict[str, list[int]] = defaultdict(list)
    for idx, (it, _) in enumerate(units):
        by_stratum[stratum_of(it)].append(idx)
    present = [s for s in STRATA if by_stratum.get(s)]
    pop = {s: len(by_stratum[s]) for s in present}
    total = sum(pop.values())
    if args.allocation == "equal":
        base = [args.n // len(present)] * len(present)
        for i in range(args.n - sum(base)):
            base[i] += 1
        sizes = dict(zip(present, base))
    else:
        sizes = dict(zip(present, neyman_allocation([pop[s] / total for s in present],
                                                    [DEFAULT_SIGMA[s] for s in present], args.n)))
    sizes = {s: min(sizes[s], pop[s]) for s in present}  # cannot sample more than exist

    rng = random.Random(args.seed)
    chosen: list[tuple[int, str]] = []
    for s in present:
        pool = sorted(by_stratum[s], key=lambda i: (units[i][0].arm, units[i][0].item_id))
        chosen += [(i, s) for i in rng.sample(pool, sizes[s])]
    rng.shuffle(chosen)
    overlap_ids = set()
    if args.overlap:
        # proportional to the main sample's strata, so the overlap is itself a stratified sample
        per = defaultdict(list)
        for pos, (_, s) in enumerate(chosen):
            per[s].append(pos)
        take = neyman_allocation([len(per[s]) for s in per], [1.0] * len(per), min(args.overlap, len(chosen)),
                                 minimum=1 if min(args.overlap, len(chosen)) >= len(per) else 0)
        for (s, positions), k in zip(per.items(), take):
            overlap_ids.update(rng.sample(positions, min(k, len(positions))))

    sheet, sheet2, key_rows = [], [], []
    for pos, (idx, s) in enumerate(chosen):
        it, row = units[idx]
        audit_id = f"U{pos + 1:04d}"
        card_rng = random.Random(f"{args.seed}|{audit_id}")
        cards = cards_for(it, s, card_rng)
        cards2 = list(cards)
        random.Random(f"{args.seed}|{audit_id}|annotator2").shuffle(cards2)
        common = {"audit_id": audit_id, "question": row.get("question", ""), "gold_answer": row.get("gold_answer", ""),
                  "evidence": _evidence_text(row)}
        for target, deck in ((sheet, cards), (sheet2, cards2)):
            if target is sheet2 and pos not in overlap_ids:
                continue
            for c, (ckey, srcs) in enumerate(deck, start=1):
                ans = it.answers[srcs[0]]
                target.append({**common, "card": c, **{f"card_{k}": ans.get(k) for k in SHOWN_FIELDS},
                               "card_operands": _operands_text(ans), **{k: "" for k in LABEL_COLUMNS}})
        for c, (ckey, srcs) in enumerate(cards, start=1):
            for src in srcs:
                ev = it.evals["v3.2"].get(src) or {}
                key_rows.append({
                    "audit_id": audit_id, "card": c, "card_annotator2": 1 + [k for k, _ in cards2].index(ckey)
                    if pos in overlap_ids else "", "source": src, "arm": it.arm, "instance_id": it.item_id,
                    "cluster": it.cluster, "stratum": s, "N_stratum": pop[s], "n_stratum": sizes[s],
                    "inclusion_prob": round(sizes[s] / pop[s], 6), "overlap": pos in overlap_ids,
                    "frozen_source": it.frozen_source, "frozen_rule": it.frozen_rule,
                    "auto_supported": ev.get("supported_correct"), "auto_value": ev.get("value_correct"),
                    "auto_strict": (it.evals.get("strict", {}).get(src) or {}).get("supported_correct"),
                    "auto_event_frozen": T.event(it, "supported", "s8b_tieA"),
                    "auto_event_tieB": T.event(it, "supported", "s8b_tieB"),
                })

    def _write(name: str, rows: list[dict]) -> None:
        if not rows:
            return
        with open(args.out_dir / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    frame = [{"stratum": s, "N_k": pop[s], "n_k": sizes[s], "sigma_prior": DEFAULT_SIGMA[s],
              "inclusion_prob": round(sizes[s] / pop[s], 6), "weight_w_k": round(pop[s] / total, 6)} for s in present]
    _write("audit_sheet.csv", sheet)
    _write("audit_sheet_annotator2.csv", sheet2)
    _write("audit_key.csv", key_rows)
    _write("sampling_frame.csv", frame)
    lines = [f"# Paired audit sheet ({len(chosen)} units, {len(sheet)} cards)", "",
             f"Source: `{args.source}`. Allocation: {args.allocation}. Seed {args.seed}. "
             f"Overlap for annotator 2: {len(overlap_ids)} units ({len(sheet2)} cards). Population: {total} units.", "",
             "| Stratum | N_k | n_k | inclusion prob. |", "|---|---:|---:|---:|"]
    lines += [f"| {r['stratum']} | {r['N_k']} | {r['n_k']} | {r['inclusion_prob']:.4f} |" for r in frame]
    lines += ["", "## Annotator instructions (protocol v1)", "",
              "1. Open `audit_sheet.csv` (annotator 2: `audit_sheet_annotator2.csv`). Each row is one answer card; "
              "cards with the same `audit_id` answer the same question. Do not open `audit_key.csv`.",
              "2. For every card, read the question, the gold answer and the evidence, then fill:",
              "   - `value_correct`: yes / no / unsure. Is the stated value the gold value, allowing rounding "
              "to the gold's precision and equivalent units (0.081 = 8.1%)?",
              "   - `unit_period_ok`: yes / no / na. Right unit, scale and fiscal period?",
              "   - `evidence_supports`: yes / no. Do the cited evidence ids and quoted operands actually support the "
              "answer (numbers present in the cited chunks, formula consistent with them)?",
              "   - `overall_correct`: yes / no. Would you accept this answer as correct AND supported?",
              "   - `minutes` for the whole unit on its first card; `notes` for anything unclear.",
              "3. Judge each card on its own. Two cards may be identical; label them independently.",
              "4. Save the filled file to `audit/<date>_<batch>/` with your initials in the file name. Never edit this "
              "run folder."]
    (args.out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    manifest = {"command": " ".join(sys.argv), "api_calls": 0, "seed": args.seed, "n_units": len(chosen),
                "n_cards": len(sheet), "overlap_units": len(overlap_ids), "allocation": args.allocation,
                "inputs": {str(p): sha(p) for p in sorted(args.source.glob("eval_*/rescored_results.jsonl"))},
                "code": {f: sha(REPO / f) for f in ("scripts/build_paired_audit.py", "confab/targets.py")}}
    (args.out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"wrote {args.out_dir}: {len(chosen)} units, {len(sheet)} cards, overlap {len(overlap_ids)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
