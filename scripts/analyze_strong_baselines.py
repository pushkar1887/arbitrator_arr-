"""Stage 4b: strong baselines on R1 (exploratory; zero API calls).

Steps (master section 9.6b), each written to its own write-once folder under --out_dir:

  b2  accuracy and cost of every system, both datasets
  b3  paired tests against CONFAB and against always-arbitrate (cluster bootstrap, McNemar, Holm)
  b4  offline cascades at CONFAB's arbitration budget (log-probability, confidence, 5-sample agreement,
      random in expectation, oracle upper bound)
  b5  the registered `s8b_logprob` selector: ties broken, accuracy, narrowing of the Prop. 2 bounds

Conventions, fixed before any result was computed:
- Grading: `analyze_target_fragility.correct` on the rescored rows (v3.2 supported = primary; value-only too).
  A missing judgment counts as wrong and is counted in `missing`.
- Clusters: FinQA filing (company/year), TAT-QA table (`tatqa/<table uid>`); 2,000 resamples, seed 13.
- Holm at 5% within each dataset and each reference (CONFAB; always-arbitrate; cascades vs CONFAB;
  `s8b_logprob` vs frozen S8b).
- Cascades answer with persona A alone (`single_rag`, 1 call) and replace that answer with the same arm's
  `full_arbitration` answer on the k items with the lowest signal, k = the number of items CONFAB escalated
  in that arm. A tie block at the cutoff contributes its expected value (as in E4). The threshold is fixed
  on the full sample (not re-tuned inside the bootstrap).

Usage:
  python -I scripts/analyze_strong_baselines.py --step b2 \
      --c1_dir D:/emnlp_indus/runs/2026-12-06_c1_confirmatory \
      --sb_dir D:/emnlp_indus/runs/2026-12-06_strong_baselines --out_dir D:/emnlp_indus/runs/2026-12-06_strong_baselines
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable, Sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_target_fragility as atf  # noqa: E402
from confab import targets as T  # noqa: E402
from confab.fragility import cluster_bootstrap  # noqa: E402
from confab.significance import holm_bonferroni, mcnemar_exact  # noqa: E402

DATASETS = ("finqa", "tatqa")
FAMILIES = ("nemotron", "minimax")
N_BOOT, SEED = 2000, 13
GRADERS = ("supported", "value")


# ----------------------------------------------------------------------------- loading
def slot_and_label(system: str, family: str) -> tuple[str, str]:
    """(family slot, system label): secondary arms get their own labels."""
    if family == "ultra":
        return "ultra", "ultra"
    if family == "w2s":
        return "w2s", f"w2s_{system}"
    if "|arb=" in family:
        return "cross", system
    return family, system


def cluster_of(instance_id: str) -> str:
    return "/".join(instance_id.split("/")[:2])


def _lp_first_call(row: dict) -> float | None:
    calls = row.get("calls") or []
    lp = calls[0].get("logprobs") if calls and isinstance(calls[0], dict) else None
    v = lp.get("answer_mean") if isinstance(lp, dict) else None
    return None if v is None else float(v)


def _agreement(row: dict) -> float | None:
    sc = row.get("self_consistency") or {}
    sizes = sc.get("vote_cluster_sizes") or []
    return max(sizes) / 5.0 if sizes else None


def compact(row: dict) -> dict:
    fe = row.get("final_eval")
    usage = row.get("usage") or {}
    rec = {g: atf.correct(fe, g) for g in GRADERS}
    rec.update(
        escalated=bool(row.get("escalated")),
        calls=int(usage.get("num_calls") or len(row.get("calls") or [])),
        tokens=float(usage.get("total_tokens") or 0.0),
        latency=float(usage.get("latency_s") or 0.0),
        conf=(row.get("final_answer") or {}).get("confidence"),
        lp=_lp_first_call(row),
        agree=_agreement(row) if row.get("system") == "self_consistency_k5" else None,
    )
    return rec


def eval_files(c1_dir: Path, sb_dir: Path, dataset: str) -> list[Path]:
    files = [c1_dir / f"eval_{dataset}_repaired" / "rescored_results.jsonl"]
    files += [sb_dir / f"eval_{dataset}_{arm}" / "rescored_results.jsonl" for arm in ("w2s", "ultra")]
    missing = [p for p in files if not p.exists()]
    if missing:
        raise SystemExit(f"missing inputs: {missing}")
    return files


def load(c1_dir: Path, sb_dir: Path) -> dict[str, dict[tuple[str, str], dict[str, dict]]]:
    """data[dataset][(label, slot)][instance_id] = compact record."""
    data: dict[str, dict[tuple[str, str], dict[str, dict]]] = {}
    for ds in DATASETS:
        by: dict[tuple[str, str], dict[str, dict]] = defaultdict(dict)
        for path in eval_files(c1_dir, sb_dir, ds):
            with path.open(encoding="utf-8") as f:
                for line in f:
                    row = json.loads(line)
                    slot, label = slot_and_label(str(row["system"]), str(row["family"]))
                    by[(label, slot)][str(row["instance_id"])] = compact(row)
        data[ds] = dict(by)
    return data


# ------------------------------------------------------------------------------ helpers
def as01(v: bool | None) -> int:
    return 1 if v else 0


def boot(values: Sequence[float], clusters: Sequence[str]) -> dict[str, float]:
    n = len(values)
    return cluster_bootstrap(n, lambda idx: sum(values[i] for i in idx) / len(idx), clusters=clusters,
                             n_boot=N_BOOT, seed=SEED)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 22):
            h.update(chunk)
    return h.hexdigest()


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def prepare(out: Path) -> None:
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty (runs/ is write-once)")
    out.mkdir(parents=True, exist_ok=True)


def manifest(out: Path, args: argparse.Namespace, inputs: list[Path]) -> None:
    code = [ROOT / "scripts" / "analyze_strong_baselines.py", ROOT / "scripts" / "analyze_target_fragility.py",
            ROOT / "confab" / "targets.py", ROOT / "confab" / "fragility.py", ROOT / "confab" / "significance.py"]
    m = {"command": " ".join(["scripts/analyze_strong_baselines.py", *sys.argv[1:]]),
         "inputs": {str(p): sha256(p) for p in inputs},
         "code": {str(p.relative_to(ROOT)): sha256(p) for p in code},
         "n_boot": N_BOOT, "seed": SEED, "status": "exploratory (Stage 4b)"}
    (out / "manifest.json").write_text(json.dumps(m, indent=2), encoding="utf-8")


def aligned(sys_a: dict[str, dict], sys_b: dict[str, dict]) -> list[str]:
    if set(sys_a) != set(sys_b):
        raise SystemExit(f"systems cover different items: {len(set(sys_a) ^ set(sys_b))} differ")
    return sorted(sys_a)


# ----------------------------------------------------------------------------------- b2
def step_b2(data, args) -> dict:
    rows = []
    for ds in DATASETS:
        summary_ref = {}
        for p in (args.c1_dir / f"eval_{ds}_repaired" / "summary.csv",
                  *(args.sb_dir / f"eval_{ds}_{a}" / "summary.csv" for a in ("w2s", "ultra"))):
            for r in csv.DictReader(p.open(encoding="utf-8")):
                summary_ref[slot_and_label(r["system"], r["family"])[::-1]] = float(r["supported_accuracy"])
        for (label, slot), recs in sorted(data[ds].items()):
            ids = sorted(recs)
            cl = [cluster_of(i) for i in ids]
            out = {"dataset": ds, "system": label, "family": slot, "n": len(ids)}
            for g in GRADERS:
                v = [as01(recs[i][g]) for i in ids]
                b = boot(v, cl)
                out[f"acc_{g}"] = round(100 * sum(v) / len(v), 2)
                out[f"acc_{g}_ci_low"] = round(100 * b["ci_low"], 2)
                out[f"acc_{g}_ci_high"] = round(100 * b["ci_high"], 2)
            out["missing_judgments"] = sum(recs[i]["supported"] is None for i in ids)
            out["mean_calls"] = round(sum(recs[i]["calls"] for i in ids) / len(ids), 3)
            out["mean_tokens"] = round(sum(recs[i]["tokens"] for i in ids) / len(ids), 1)
            out["mean_latency_s"] = round(sum(recs[i]["latency"] for i in ids) / len(ids), 2)
            out["escalation_rate"] = round(sum(recs[i]["escalated"] for i in ids) / len(ids), 4)
            ref = summary_ref.get((slot, label))
            if ref is None or abs(ref * (100 if ref <= 1 else 1) - 100 * sum(
                    as01(recs[i]["supported"]) for i in ids) / len(ids)) > 1e-6:
                raise SystemExit(f"{ds} {label}/{slot}: supported accuracy does not match the evaluator ({ref})")
            out["n_clusters"] = int(b["n_clusters"])
            rows.append(out)
    write_csv(args.step_dir / "accuracy_cost.csv", rows)
    return {"systems": len(rows), "evaluator_cross_check": "all supported accuracies match summary.csv"}


# ----------------------------------------------------------------------------------- b3
VS_CONFAB = [("single_rag", "F"), ("self_check", "F"), ("self_consistency_k5", "F"),
             ("confidence_only_routing", "F"), ("random_budget_matched", "F"), ("full_arbitration", "F"),
             ("cross_family_confab", "cross"), ("cross_family_full_arbitration", "cross"),
             ("ultra", "ultra"), ("w2s_single_rag", "w2s"), ("w2s_full_arbitration", "w2s")]
VS_FULL = [("single_rag", "F"), ("self_consistency_k5", "F"), ("ultra", "ultra"),
           ("w2s_full_arbitration", "w2s"), ("cross_family_full_arbitration", "cross")]


def paired(ds_data, a_key, b_key, grader="supported") -> dict:
    a, b = ds_data[a_key], ds_data[b_key]
    ids = aligned(a, b)
    ya = [as01(a[i][grader]) for i in ids]
    yb = [as01(b[i][grader]) for i in ids]
    d = [x - y for x, y in zip(ya, yb)]
    bt = boot(d, [cluster_of(i) for i in ids])
    mc = mcnemar_exact(yb, ya)  # b01 = reference wrong, system right
    return {"n": len(ids), "diff_pts": round(100 * sum(d) / len(d), 2), "ci_low": round(100 * bt["ci_low"], 2),
            "ci_high": round(100 * bt["ci_high"], 2), "p_boot": round(bt["p_two_sided"], 4),
            "wins": mc["b01_a_wrong_b_right"], "losses": mc["b10_a_right_b_wrong"],
            "p_mcnemar": round(mc["p_value"], 5)}


def step_b3(data, args) -> dict:
    rows = []
    for ds in DATASETS:
        for ref_name, plan in (("confab", VS_CONFAB), ("full_arbitration", VS_FULL)):
            block = []
            for fam in FAMILIES:
                for system, slot in plan:
                    if system == ref_name:
                        continue
                    s_slot = fam if slot == "F" else slot
                    r = paired(data[ds], (system, s_slot), (ref_name, fam))
                    block.append({"dataset": ds, "reference": f"{ref_name}/{fam}", "system": f"{system}/{s_slot}", **r})
            for row, h in zip(block, holm_bonferroni([r["p_boot"] for r in block])):
                row["holm_p"] = round(h["holm_adjusted_p"], 4)
                row["holm_reject"] = bool(h["holm_reject"])
            rows.extend(block)
    write_csv(args.step_dir / "paired_tests.csv", rows)
    return {"tests": len(rows), "holm_rejections": sum(r["holm_reject"] for r in rows),
            "holm_families": "dataset x reference (confab: 22 tests, full_arbitration: 10 tests)"}


# ----------------------------------------------------------------------------------- b4
def budget_outcomes(signal: list[float | None], base: list[int], esc: list[int], k: int) -> list[float]:
    """Per-item expected outcome when the k lowest-signal items are escalated (missing signal = lowest)."""
    n = len(base)
    key = [float("-inf") if s is None else float(s) for s in signal]
    order = sorted(range(n), key=lambda i: key[i])
    out = [float(b) for b in base]
    used = 0
    pos = 0
    while pos < n and used < k:
        j = pos
        while j < n and key[order[j]] == key[order[pos]]:
            j += 1
        block = order[pos:j]
        take = min(len(block), k - used)
        frac = take / len(block)
        for i in block:
            out[i] = (1 - frac) * base[i] + frac * esc[i]
        used += take
        pos = j
    return out


def step_b4(data, args) -> dict:
    rows, tests = [], []
    for ds in DATASETS:
        dd = data[ds]
        for fam in FAMILIES:
            single, full, conf, sc = (dd[("single_rag", fam)], dd[("full_arbitration", fam)],
                                      dd[("confab", fam)], dd[("self_consistency_k5", fam)])
            ids = aligned(single, full)
            aligned(single, conf), aligned(single, sc)
            n, cl = len(ids), [cluster_of(i) for i in ids]
            k = sum(conf[i]["escalated"] for i in ids)
            out = {}
            for g in GRADERS:
                base = [as01(single[i][g]) for i in ids]
                esc = [as01(full[i][g]) for i in ids]
                gain = [e - b for e, b in zip(esc, base)]
                cand = {
                    "cascade_logprob": budget_outcomes([single[i]["lp"] for i in ids], base, esc, k),
                    "cascade_confidence": budget_outcomes([single[i]["conf"] for i in ids], base, esc, k),
                    "cascade_agreement": budget_outcomes([sc[i]["agree"] for i in ids], base, esc, k),
                    "cascade_random": [b + (k / n) * (e - b) for b, e in zip(base, esc)],
                    "cascade_oracle": budget_outcomes([-g_ for g_ in gain], base, esc, k),
                }
                out[g] = (cand, [as01(conf[i][g]) for i in ids], base, esc)
            cand_s, conf_s, base_s, esc_s = out["supported"]
            cand_v, conf_v, base_v, esc_v = out["value"]
            calls = {"cascade_logprob": 1 + 2 * k / n, "cascade_confidence": 1 + 2 * k / n,
                     "cascade_agreement": 6 + 2 * k / n, "cascade_random": 1 + 2 * k / n,
                     "cascade_oracle": 1 + 2 * k / n}
            common = {"dataset": ds, "family": fam, "n": n, "budget_k": k, "budget_rate": round(k / n, 4)}
            for name, vals, vals_v, c in (
                    ("confab (actual)", conf_s, conf_v, sum(conf[i]["calls"] for i in ids) / n),
                    ("single_rag", base_s, base_v, 1.0), ("full_arbitration", esc_s, esc_v, 3.0)):
                rows.append({**common, "policy": name, "acc_supported": round(100 * sum(vals) / n, 2),
                             "acc_value": round(100 * sum(vals_v) / n, 2), "mean_calls": round(c, 3),
                             "diff_vs_confab_pts": "", "ci_low": "", "ci_high": "", "p_boot": ""})
            for name in cand_s:
                d = [x - y for x, y in zip(cand_s[name], conf_s)]
                bt = boot(d, cl)
                row = {**common, "policy": name, "acc_supported": round(100 * sum(cand_s[name]) / n, 2),
                       "acc_value": round(100 * sum(cand_v[name]) / n, 2), "mean_calls": round(calls[name], 3),
                       "diff_vs_confab_pts": round(100 * sum(d) / n, 2), "ci_low": round(100 * bt["ci_low"], 2),
                       "ci_high": round(100 * bt["ci_high"], 2), "p_boot": round(bt["p_two_sided"], 4)}
                rows.append(row)
                if name != "cascade_oracle":
                    tests.append(row)
    by_ds: dict[str, list[dict]] = defaultdict(list)
    for r in tests:
        by_ds[r["dataset"]].append(r)
    for block in by_ds.values():
        for row, h in zip(block, holm_bonferroni([r["p_boot"] for r in block])):
            row["holm_p"] = round(h["holm_adjusted_p"], 4)
            row["holm_reject"] = bool(h["holm_reject"])
    for r in rows:
        r.setdefault("holm_p", "")
        r.setdefault("holm_reject", "")
    write_csv(args.step_dir / "cascades.csv", rows)
    return {"rows": len(rows), "tests_vs_confab": len(tests), "holm_rejections": sum(bool(r["holm_reject"]) for r in tests)}


# ----------------------------------------------------------------------------------- b5
def logprob_resolves(it: T.Item) -> bool:
    la, lb = it.features.get("lp_answer_a"), it.features.get("lp_answer_b")
    return la is not None and lb is not None and la != lb


def step_b5(args) -> dict:
    ns = argparse.Namespace(stage_a_dir=args.c1_dir, financebench_csv=None)
    items = atf.build_items(ns)
    rows, tests = [], []
    for arm, its in atf.by_arm(items).items():
        ties = [it for it in its if it.is_tie]
        conf_rule = [it for it in its if not it.is_tie and it.frozen_rule not in T.EVIDENCE_RULES]
        changed = [it for it in its if T.choose(it, "s8b_logprob", "supported") != it.frozen_source]
        rec = {"arm": arm, "n": len(its), "tie_rows": len(ties),
               "ties_broken_by_logprob": sum(logprob_resolves(it) for it in ties),
               "confidence_rule_rows": len(conf_rule),
               "choices_changed_vs_frozen": len(changed),
               "missing_logprob": sum(it.features.get("lp_answer_a") is None or it.features.get("lp_answer_b") is None
                                      for it in its)}
        for g in GRADERS:
            fz = [as01(T.judge(it, g, it.frozen_source)) for it in its]
            lp = [as01(T.judge(it, g, T.choose(it, "s8b_logprob", g))) for it in its]
            rec[f"select_acc_frozen_{g}"] = round(100 * sum(fz) / len(its), 2)
            rec[f"select_acc_logprob_{g}"] = round(100 * sum(lp) / len(its), 2)
            if g == "supported":
                mc = mcnemar_exact(fz, lp)
                rec.update(logprob_wins=mc["b01_a_wrong_b_right"], logprob_losses=mc["b10_a_right_b_wrong"],
                           p_mcnemar=round(mc["p_value"], 5))
        b_all = T.policy_bounds(its, "supported")
        b_lp = T.policy_bounds(its, "supported", admissible=lambda it: (
            T.PERSONAS if (it.is_tie and not logprob_resolves(it) and it.frozen_rule not in T.EVIDENCE_RULES)
            else (T.choose(it, "s8b_logprob", "supported"),)))
        rec.update(rescue_lo_all=b_all["rescue_lo"], rescue_hi_all=b_all["rescue_hi"],
                   rescue_lo_logprob=b_lp["rescue_lo"], rescue_hi_logprob=b_lp["rescue_hi"],
                   net_lo_all=b_all["net_lo"], net_hi_all=b_all["net_hi"],
                   net_lo_logprob=b_lp["net_lo"], net_hi_logprob=b_lp["net_hi"],
                   sign_identified_all=b_all["sign_identified"], sign_identified_logprob=b_lp["sign_identified"])
        rows.append(rec)
        if not arm.endswith("/cross"):
            tests.append(rec)
    for row, h in zip(tests, holm_bonferroni([r["p_mcnemar"] for r in tests])):
        row["holm_p"] = round(h["holm_adjusted_p"], 5)
        row["holm_reject"] = bool(h["holm_reject"])
    for r in rows:
        r.setdefault("holm_p", "")
        r.setdefault("holm_reject", "")
    write_csv(args.step_dir / "logprob_selector.csv", rows)
    return {"arms": len(rows), "holm_family": "4 primary arms, McNemar of selected-persona accuracy"}


# --------------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step", required=True, choices=("b2", "b3", "b4", "b5"))
    ap.add_argument("--c1_dir", type=Path, required=True)
    ap.add_argument("--sb_dir", type=Path, required=True)
    ap.add_argument("--out_dir", type=Path, required=True)
    args = ap.parse_args()
    names = {"b2": "b2_accuracy_cost", "b3": "b3_paired_tests", "b4": "b4_cascades", "b5": "b5_logprob_selector"}
    args.step_dir = args.out_dir / names[args.step]
    prepare(args.step_dir)
    if args.step == "b5":
        summary = step_b5(args)
        inputs = [args.c1_dir / "counterfactual" / "counterfactual_eval.csv",
                  *(args.c1_dir / f"eval_{d}_repaired" / "rescored_results.jsonl" for d in DATASETS)]
    else:
        data = load(args.c1_dir, args.sb_dir)
        summary = {"b2": step_b2, "b3": step_b3, "b4": step_b4}[args.step](data, args)
        inputs = [p for d in DATASETS for p in eval_files(args.c1_dir, args.sb_dir, d)]
    (args.step_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    manifest(args.step_dir, args, inputs)
    print(json.dumps({"wrote": str(args.step_dir), **summary}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
