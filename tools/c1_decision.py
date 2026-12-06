"""Apply the pre-registered C1 tests (section 6.1) and decision rule (section 6.3) to E-analysis outputs.

Written and committed before any confirmatory output on R1 rows existed; checked against the
Stage 1 outputs, whose values section 6.1 already states. It reads, never recomputes, the
E-analysis tables and applies the registered families and thresholds:

- H1: E2 `rescue_jaccard_matrix.csv`, value-only vs supported (tie -> A), below 0.8 in >= 2 of the 4 primary arms.
- H2: E1 `policy_bounds.csv`, grader supported, `jaccard_rescue_A_vs_B` below 0.8 in >= 2 of the 4 primary arms.
- H4: E4b `target_differences.csv`, contrast `definition` (value/tieA vs supported/tieA), the 6 comparisons
  x 4 primary arms = 24 cells, Holm at 5% over exactly those 24 (not the script's all-row Holm);
  holds if at least one cell is rejected.
- H6: E5 `selector_tests.csv`, grader supported, `calc_first - s8b_tieA`: discordant pairs pooled over the
  4 primary arms, exact two-sided McNemar at 5%; holds if p < 0.05 and wrong->right exceeds right->wrong.
- Decision: GO if H2 holds together with H1 or H4. H6 is reported; it does not enter the decision.
- Model check P4 (Prop. 2): the counts under tie -> A, tie -> B and the seeded random tie-break lie inside
  the reported rescue and harm bounds, for every arm and grader.

Primary arms are the same-family arms (label not ending in "/cross"); there must be exactly 4.
A Jaccard of two empty sets is 1.0 (`confab.fragility.jaccard`), so an arm without rescues never
counts as fragile.

Usage:
  python -I tools/c1_decision.py --e1 <dir> --e2 <dir> --e4b <dir> --e5 <dir> --out_dir <new dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from confab.significance import holm_bonferroni, mcnemar_exact  # noqa: E402

THRESHOLD = 0.8
MIN_ARMS = 2
ALPHA = 0.05
N_COMPARISONS = 6


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def primary_arms(rows: list[dict[str, str]]) -> list[str]:
    arms = sorted({r["arm"] for r in rows if not r["arm"].endswith("/cross")})
    if len(arms) != 4:
        raise SystemExit(f"expected 4 primary (same-family) arms, found {arms}")
    return arms


def h2(e1: Path) -> dict:
    rows = [r for r in read_csv(e1 / "policy_bounds.csv") if r["grader"] == "supported"]
    arms = primary_arms(rows)
    per = {r["arm"]: float(r["jaccard_rescue_A_vs_B"]) for r in rows if r["arm"] in arms}
    below = [a for a in arms if per[a] < THRESHOLD]
    return {"test": "rescue-set Jaccard, tie->A vs tie->B, supported grader", "per_arm": per,
            "arms_below_0.8": below, "holds": len(below) >= MIN_ARMS}


def h1(e2: Path) -> dict:
    rows = [r for r in read_csv(e2 / "rescue_jaccard_matrix.csv") if r["grader"] == "value"]
    arms = primary_arms(rows)
    per = {r["arm"]: float(r["supported"]) for r in rows if r["arm"] in arms}
    below = [a for a in arms if per[a] < THRESHOLD]
    return {"test": "rescue-set Jaccard, value-only vs supported, tie->A", "per_arm": per,
            "arms_below_0.8": below, "holds": len(below) >= MIN_ARMS}


def h4(e4b: Path) -> dict:
    rows = [r for r in read_csv(e4b / "target_differences.csv") if r["contrast"] == "definition"]
    arms = primary_arms(rows)
    cells = [r for r in rows if r["arm"] in arms]
    bad = [r for r in cells if (r["target_1"], r["target_2"]) != ("value/tieA", "supported/tieA")]
    if bad or len(cells) != N_COMPARISONS * len(arms):
        raise SystemExit(f"H4 family is not 6 comparisons x 4 arms of value/tieA vs supported/tieA: "
                         f"{len(cells)} cells, {len(bad)} with other targets")
    holm = holm_bonferroni([float(r["p"]) for r in cells], alpha=ALPHA)
    out = []
    for r, h in zip(cells, holm):
        out.append({"arm": r["arm"], "comparison": r["comparison"], "difference": float(r["difference"]),
                    "ci_low": float(r["ci_low"]), "ci_high": float(r["ci_high"]), "p": float(r["p"]),
                    "holm24_p": round(h["holm_adjusted_p"], 4), "holm24_reject": bool(h["holm_reject"])})
    out.sort(key=lambda c: c["holm24_p"])
    rejected = [c for c in out if c["holm24_reject"]]
    return {"test": "value/tieA minus supported/tieA, Holm over the 24 registered cells", "cells": out,
            "smallest_holm24_p": out[0]["holm24_p"], "n_rejected": len(rejected), "holds": bool(rejected)}


def h6(e5: Path) -> dict:
    rows = [r for r in read_csv(e5 / "selector_tests.csv")
            if r["grader"] == "supported" and r["comparison"] == "calc_first - s8b_tieA"]
    arms = primary_arms(rows)
    use = [r for r in rows if r["arm"] in arms]
    if len(use) != 4:
        raise SystemExit(f"H6 needs one calc_first row per primary arm, found {len(use)}")
    b = sum(int(r["frozen_wrong_new_right"]) for r in use)
    c = sum(int(r["frozen_right_new_wrong"]) for r in use)
    p = mcnemar_exact([0] * b + [1] * c, [1] * b + [0] * c)["p_value"]
    return {"test": "calc_first vs frozen S8b, supported grader, exact McNemar pooled over 4 arms",
            "per_arm": {r["arm"]: [int(r["frozen_wrong_new_right"]), int(r["frozen_right_new_wrong"])] for r in use},
            "wrong_to_right": b, "right_to_wrong": c, "p": p, "holds": p < ALPHA and b > c}


def p4(e1: Path) -> dict:
    fails = []
    for r in read_csv(e1 / "policy_bounds.csv"):
        lo, hi = int(r["rescue_lo"]), int(r["rescue_hi"])
        for k in ("rescue_frozen", "rescue_tieB", "rescue_random"):
            if not lo <= float(r[k]) <= hi:
                fails.append(f"{r['arm']}/{r['grader']}: {k}={r[k]} outside [{lo}, {hi}]")
        hlo, hhi = int(r["harm_lo"]), int(r["harm_hi"])
        for k in ("harm_frozen", "harm_tieB"):
            if not hlo <= float(r[k]) <= hhi:
                fails.append(f"{r['arm']}/{r['grader']}: {k}={r[k]} outside [{hlo}, {hhi}]")
    return {"check": "Prop. 2 bounds contain tie->A, tie->B and random counts", "violations": fails,
            "passes": not fails}


def descriptives(e1: Path) -> list[dict]:
    """Realized discordant (split) and tie counts per arm and grader, which Amendment 1 says R1 reports."""
    keep = ("arm", "grader", "n", "split", "tie_rows", "policy_sensitive_items", "rescue_frozen", "rescue_tieB",
            "harm_frozen", "harm_tieB", "rescue_lo", "rescue_hi", "sign_identified")
    arms = json.loads((e1 / "summary.json").read_text(encoding="utf-8"))["arms"]
    return [{k: rec.get(k) for k in keep} for by_grader in arms.values() for rec in by_grader.values()]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("e1", "e2", "e4b", "e5"):
        ap.add_argument(f"--{name}", type=Path, required=True)
    ap.add_argument("--out_dir", type=Path, required=True)
    args = ap.parse_args()
    if args.out_dir.exists() and any(args.out_dir.iterdir()):
        raise SystemExit(f"{args.out_dir} is not empty (runs/ is write-once)")
    res = {"H1": h1(args.e2), "H2": h2(args.e1), "H4": h4(args.e4b), "H6": h6(args.e5), "P4": p4(args.e1)}
    go = res["H2"]["holds"] and (res["H1"]["holds"] or res["H4"]["holds"])
    res["decision"] = "GO" if go else "NO-GO"
    res["rule"] = "GO if H2 holds together with H1 or H4 (section 6.3); H6 reported, outside the rule"
    res["inputs"] = {k: str(getattr(args, k).resolve()) for k in ("e1", "e2", "e4b", "e5")}
    res["descriptives_e1"] = descriptives(args.e1)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "decision.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    for h in ("H1", "H2", "H4", "H6"):
        extra = res[h].get("per_arm", "") if h != "H4" else f"smallest Holm-24 p {res['H4']['smallest_holm24_p']}"
        print(f"{h}: {'holds' if res[h]['holds'] else 'does not hold'}  {extra}")
    print(f"P4: {'passes' if res['P4']['passes'] else 'VIOLATED'}")
    print(f"decision: {res['decision']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
