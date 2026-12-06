"""Escalation-target fragility analyses on existing exhaustive rows (zero API calls).

--analysis e0 (default): the original retrospective diagnostic, described below.
--analysis e1: Prop. 2 policy bounds, Prop. 3 repair/selection/override split, headroom identity.
--analysis e2: definition axis: graders (incl. strict re-grades), check-flip mechanisms, fallback list.
--analysis e3: Monte Carlo check of Prop. 1 and Lemma 1 under two noise processes.
--analysis e5: selector headroom: accuracy of each selector and arbitration's gain over it.
--analysis e7: public gold noise: Stage A FinQA events on golds that disagree with their own program.
See CONFAB_MASTER.md section 9.3. Every new analysis refuses a non-empty --out_dir
(runs/ is write-once) and writes manifest.json with input and code hashes.

E0 - escalation-target fragility on existing exhaustive rows (zero API calls).

Question: how much do RESCUE/HARM routing labels depend on (a) the correctness
definition used by the grader and (b) the tie-break inside the no-arbitration
baseline policy, and does that change which escalation signal looks best?

Inputs : Stage A run folder (counterfactual/counterfactual_eval.csv and
         eval_*_repaired/rescored_results.jsonl).
Outputs: <out_dir>/label_sensitivity.csv, signal_lifts.csv, noise_amplification.csv,
         citation_only_events.csv, certification_intervals.csv, summary.json, report.md

    python -I scripts/analyze_target_fragility.py ^
        --stage_a_dir D:\\emnlp_indus\\runs\\2026-09-06_stage_a_repair ^
        --out_dir     D:\\emnlp_indus\\runs\\2026-11-29_e0_target_fragility

Status: retrospective diagnostic. These rows were inspected during redesign, so
E0 motivates and sizes the confirmatory study; it does not confirm anything.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from confab.counterfactuals import average_precision  # noqa: E402  tie-grouped AP
from confab.fragility import (  # noqa: E402
    JointOutcomes,
    bootstrap_metric_difference,
    jaccard,
    observed_event_rates,
    paired_event,
    wilson_interval,
)

GRADERS = ("supported", "value")
TIEBREAKS = ("A", "B")
KAPPA = 1.5
EPSILONS = (0.01, 0.025, 0.05, 0.10, 0.165)
# Evaluator agreement with the human audit, from STAGE_A_FINAL_REPORT.md (2026-09-06).
CERTIFICATION = (
    ("numeric_dev_audit_rescore", 38, 40),
    ("qualitative_final_verdict", 11, 15),
    ("qualitative_evidence", 13, 15),
)


def _bool(v: Any) -> bool:
    return str(v).strip().lower() in {"1", "true", "yes"}


def _num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


SIGNALS = {
    "low_confidence_min": lambda r: -_num(r["confidence_min"]),
    "hard_rule_fired": lambda r: 1.0 if _bool(r["hard_rule_fired"]) else 0.0,
    "legacy_conflict_score": lambda r: _num(r["legacy_conflict_score"]),
    "answer_dissimilarity": lambda r: -_num(r["answer_similarity"]),
    "numeric_relative_diff": lambda r: _num(r["numeric_relative_diff"]),
    "low_evidence_overlap": lambda r: -_num(r["evidence_overlap"]),
}


def correct(ev: Any, grader: str) -> bool | None:
    if not isinstance(ev, dict):
        return None
    v = ev.get("supported_correct" if grader == "supported" else "value_correct")
    return None if v is None else bool(v)


def value_key(ans: Any) -> tuple | None:
    """Identity of the answer VALUE (what a value-only grader sees)."""
    if not isinstance(ans, dict):
        return None
    nv = ans.get("normalized_value")
    if nv not in (None, ""):
        try:
            return ("num", round(float(nv), 6), str(ans.get("unit") or "").strip().lower())
        except (TypeError, ValueError):
            pass
    text = str(ans.get("answer") or ans.get("final_answer") or ans.get("revised_answer") or "")
    text = " ".join(text.lower().split())
    return ("text", text) if text else None


EVAL_DATASETS = ("finqa", "financebench", "tatqa")  # fixed order keeps Stage A manifests stable


def _eval_files(stage_a: Path) -> list[Path]:
    """`eval_<ds>_repaired/rescored_results.jsonl` for each dataset present: Stage A has
    finqa and financebench; a C1 folder built from R1 has finqa and tatqa."""
    paths = [stage_a / f"eval_{ds}_repaired" / "rescored_results.jsonl" for ds in EVAL_DATASETS]
    found = [p for p in paths if p.exists()]
    if not found:
        raise SystemExit(f"no eval_<dataset>_repaired/rescored_results.jsonl under {stage_a}")
    return found


def load(stage_a: Path) -> tuple[list[dict], dict]:
    rows = list(csv.DictReader(open(stage_a / "counterfactual" / "counterfactual_eval.csv", encoding="utf-8")))
    need = {(r["instance_id"], r["system"], r["family"]) for r in rows}
    outputs: dict = {}
    for path in _eval_files(stage_a):
        with open(path, encoding="utf-8") as f:
            for line in f:
                o = json.loads(line)
                key = (o.get("instance_id"), o.get("system"), o.get("family"))
                if key in need:
                    outputs[key] = o
    missing = len(need - set(outputs))
    if missing:
        raise SystemExit(f"{missing} counterfactual rows have no rescored output; refusing to continue")
    return rows, outputs


def baseline_answer(row: dict, out: dict, tiebreak: str) -> tuple[dict | None, dict | None]:
    src = row["baseline_source"]
    if row["selection_rule"] == "answer_a_default":
        src = "answer_a" if tiebreak == "A" else "answer_b"
    return out.get(src), out.get(f"{src}_eval")


def label_sets(sub: list[dict], outputs: dict, grader: str, tiebreak: str) -> tuple[set, set, dict]:
    rescue, harm = set(), set()
    states = Counter()
    for r in sub:
        o = outputs[(r["instance_id"], r["system"], r["family"])]
        _, base_eval = baseline_answer(r, o, tiebreak)
        ev = paired_event(correct(base_eval, grader), correct(o.get("final_eval"), grader))
        if ev == "RESCUE":
            rescue.add(r["instance_id"])
        elif ev == "HARM":
            harm.add(r["instance_id"])
        b, t = correct(base_eval, grader), correct(o.get("final_eval"), grader)
        if b is not None and t is not None:
            states[f"{int(b)}{int(t)}"] += 1
    return rescue, harm, dict(states)


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def run_e0(args: argparse.Namespace) -> int:
    args.out_dir.mkdir(parents=True, exist_ok=True)
    rows, outputs = load(args.stage_a_dir)
    arms = sorted({(r["dataset"], r["family"]) for r in rows})

    sens_rows, lift_rows, noise_rows, cite_rows = [], [], [], []
    summary: dict[str, Any] = {"n_rows": len(rows), "arms": {}}
    for arm in arms:
        sub = [r for r in rows if (r["dataset"], r["family"]) == arm]
        arm_name = f"{arm[0]}/{arm[1]}"
        sets = {(g, t): label_sets(sub, outputs, g, t) for g in GRADERS for t in TIEBREAKS}
        ref_r, ref_h, _ = sets[("supported", "A")]
        default_rows = sum(1 for r in sub if r["selection_rule"] == "answer_a_default")
        for (g, t), (rs, hs, _) in sets.items():
            sens_rows.append({
                "arm": arm_name, "n": len(sub), "grader": g, "tiebreak": t,
                "a_default_share": round(default_rows / len(sub), 3),
                "rescue": len(rs), "harm": len(hs),
                "jaccard_rescue_vs_ref": round(jaccard(rs, ref_r), 3),
                "jaccard_harm_vs_ref": round(jaccard(hs, ref_h), 3),
                "always_arbitrate_utility": round(len(rs) - KAPPA * len(hs), 1),
            })

        # citation-only events: supported-grader events whose answer VALUE did not change
        rs_sup, hs_sup, _ = sets[("supported", "A")]
        cite_r = cite_h = 0
        for r in sub:
            o = outputs[(r["instance_id"], r["system"], r["family"])]
            base_ans, _ = baseline_answer(r, o, "A")
            same_value = value_key(base_ans) is not None and value_key(base_ans) == value_key(o.get("final_answer"))
            cite_r += int(same_value and r["instance_id"] in rs_sup)
            cite_h += int(same_value and r["instance_id"] in hs_sup)
        cite_rows.append({"arm": arm_name, "rescue_supported": len(rs_sup), "rescue_value_unchanged": cite_r,
                          "harm_supported": len(hs_sup), "harm_value_unchanged": cite_h})

        # signal lifts under each grader (tie-break A), plus paired bootstrap when the best differs
        ids = [r["instance_id"] for r in sub]
        best: dict[str, str] = {}
        ys: dict[str, list[int]] = {}
        for g in GRADERS:
            rs = sets[(g, "A")][0]
            y = [1 if i in rs else 0 for i in ids]
            ys[g] = y
            prev = sum(y) / len(y)
            lifts = {}
            for name, fn in SIGNALS.items():
                apv = average_precision(y, [fn(r) for r in sub])
                lifts[name] = (apv / prev) if (apv is not None and prev > 0) else None
                lift_rows.append({"arm": arm_name, "grader": g, "signal": name, "prevalence": round(prev, 4),
                                  "ap_lift": None if lifts[name] is None else round(lifts[name], 3)})
            best[g] = max((v, k) for k, v in lifts.items() if v is not None)[1]
        boot = {}
        if best["supported"] != best["value"]:
            a_name, b_name = best["supported"], best["value"]
            sa = [SIGNALS[a_name](r) for r in sub]
            sb = [SIGNALS[b_name](r) for r in sub]
            for g in GRADERS:
                boot[g] = bootstrap_metric_difference(ys[g], sa, sb, average_precision, n_boot=args.n_boot)

        # analytic noise amplification, using this arm's observed joint outcomes (supported, tie A)
        states = sets[("supported", "A")][2]
        n00, n01, n10, n11 = (states.get(k, 0) for k in ("00", "01", "10", "11"))
        joint = JointOutcomes.from_counts(n00, n01, n10, n11)
        ident00 = ident11 = 0
        for r in sub:
            o = outputs[(r["instance_id"], r["system"], r["family"])]
            base_ans, base_eval = baseline_answer(r, o, "A")
            b, t = correct(base_eval, "supported"), correct(o.get("final_eval"), "supported")
            if value_key(base_ans) is not None and value_key(base_ans) == value_key(o.get("final_answer")):
                if b is False and t is False:
                    ident00 += 1
                elif b is True and t is True:
                    ident11 += 1
        n_tot = n00 + n01 + n10 + n11
        for eps in EPSILONS:
            pess = observed_event_rates(joint, eps, eps)
            opt = observed_event_rates(joint, eps, eps, identical_00=ident00 / n_tot, identical_11=ident11 / n_tot)
            noise_rows.append({
                "arm": arm_name, "epsilon": eps, "true_rescue_rate": round(joint.p01, 4),
                "spurious_rescue_share_independent": round(pess["spurious_rescue_share"], 3),
                "spurious_rescue_share_identical_protected": round(opt["spurious_rescue_share"], 3),
                "spurious_harm_share_independent": round(pess["spurious_harm_share"], 3),
                "spurious_harm_share_identical_protected": round(opt["spurious_harm_share"], 3),
                "identical_pair_share": round((ident00 + ident11) / n_tot, 3),
            })
        summary["arms"][arm_name] = {
            "n": len(sub), "a_default_share": round(default_rows / len(sub), 3),
            "best_signal": best, "best_signal_bootstrap": boot,
            "joint_counts": {"00": n00, "01": n01, "10": n10, "11": n11},
        }

    cert_rows = []
    for name, k, n in CERTIFICATION:
        lo, hi = wilson_interval(k, n)
        elo, ehi = wilson_interval(n - k, n)
        cert_rows.append({"audit": name, "agree": k, "n": n, "agreement": round(k / n, 3),
                          "agreement_ci_low": round(lo, 3), "agreement_ci_high": round(hi, 3),
                          "error_rate_ci_high": round(ehi, 3)})

    write_csv(args.out_dir / "label_sensitivity.csv", sens_rows)
    write_csv(args.out_dir / "signal_lifts.csv", lift_rows)
    write_csv(args.out_dir / "noise_amplification.csv", noise_rows)
    write_csv(args.out_dir / "citation_only_events.csv", cite_rows)
    write_csv(args.out_dir / "certification_intervals.csv", cert_rows)
    summary["status"] = "retrospective_diagnostic_only"
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # ---- report.md (generated artifact; lives with the run) ----
    L = ["# E0: escalation-target fragility (retrospective, zero API calls)", "",
         f"Rows: {len(rows)} exhaustive full-arbitration rows from Stage A. Status: diagnostic only.", "",
         "## Label sensitivity: grader x baseline tie-break (reference = supported, tie->A)", "",
         "| Arm | A-default share | Grader | Tie | Rescue | Harm | J(rescue) | J(harm) | U(1.5) |",
         "|---|---:|---|---|---:|---:|---:|---:|---:|"]
    for s in sens_rows:
        L.append(f"| {s['arm']} | {s['a_default_share']:.2f} | {s['grader']} | {s['tiebreak']} | {s['rescue']} | "
                 f"{s['harm']} | {s['jaccard_rescue_vs_ref']:.2f} | {s['jaccard_harm_vs_ref']:.2f} | "
                 f"{s['always_arbitrate_utility']:+.1f} |")
    L += ["", "## Events whose answer value did not change (supported grader, tie->A)", "",
          "| Arm | Rescues | of which value unchanged | Harms | of which value unchanged |", "|---|---:|---:|---:|---:|"]
    for c in cite_rows:
        L.append(f"| {c['arm']} | {c['rescue_supported']} | {c['rescue_value_unchanged']} | "
                 f"{c['harm_supported']} | {c['harm_value_unchanged']} |")
    L += ["", "## Best rescue signal by grader (tie-grouped AP lift)", "",
          "| Arm | Best (supported) | Best (value) | Bootstrap 95% CI of lift difference |", "|---|---|---|---|"]
    for arm_name, info in summary["arms"].items():
        b = info["best_signal"]
        if info["best_signal_bootstrap"]:
            ci = "; ".join(f"{g}: [{v['ci_low']:+.2f}, {v['ci_high']:+.2f}]" for g, v in info["best_signal_bootstrap"].items())
        else:
            ci = "same signal"
        L.append(f"| {arm_name} | {b['supported']} | {b['value']} | {ci} |")
    L += ["", "## Spurious share of observed rescues under symmetric per-answer grader error", "",
          "| Arm | true rescue rate | eps | spurious (independent) | spurious (identical pairs protected) |",
          "|---|---:|---:|---:|---:|"]
    for n_ in noise_rows:
        L.append(f"| {n_['arm']} | {n_['true_rescue_rate']:.3f} | {n_['epsilon']} | "
                 f"{n_['spurious_rescue_share_independent']:.2f} | {n_['spurious_rescue_share_identical_protected']:.2f} |")
    L += ["", "## Evaluator certification (Wilson 95% CI)", "",
          "| Audit | Agreement | 95% CI | Upper bound on error rate |", "|---|---:|---|---:|"]
    for c in cert_rows:
        L.append(f"| {c['audit']} | {c['agree']}/{c['n']} = {c['agreement']:.3f} | "
                 f"[{c['agreement_ci_low']:.3f}, {c['agreement_ci_high']:.3f}] | {c['error_rate_ci_high']:.3f} |")
    (args.out_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {args.out_dir}")
    return 0


# =============================================================================
# Stage 1 analyses (CONFAB_MASTER.md section 9.3). Shared infrastructure first.
# =============================================================================
import hashlib  # noqa: E402
import math  # noqa: E402
import platform  # noqa: E402
import random  # noqa: E402
import subprocess  # noqa: E402

from confab import targets as T  # noqa: E402
from confab.fragility import auroc, cluster_bootstrap, lemma1_attenuation  # noqa: E402
from confab.significance import holm_bonferroni, mcnemar_exact  # noqa: E402

DS_SHORT = {"finqa": "finqa", "financebench": "financebench"}
FAM_SHORT = {"llama": "llama", "qwen": "qwen", "llama+qwen|arb=llama": "cross"}


def arm_label(dataset: str, family: str) -> str:
    """`<dataset>/<family>`; any cross-family label `a+b|arb=x` is `cross` (R1 adds
    tatqa, nemotron, minimax, w2s, ultra; Stage A labels are unchanged)."""
    fam = FAM_SHORT.get(family, "cross" if "|arb=" in family else family)
    return f"{DS_SHORT.get(dataset, dataset)}/{fam}"
CODE_FILES = ("scripts/analyze_target_fragility.py", "confab/targets.py", "confab/fragility.py",
              "confab/evaluators.py", "confab/counterfactuals.py", "confab/significance.py")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _git(*cmd: str) -> str:
    try:
        return subprocess.run(["git", *cmd], cwd=REPO, capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def prepare_out_dir(out_dir: Path) -> None:
    """runs/ is write-once: refuse a non-empty output folder."""
    if out_dir.exists() and any(out_dir.iterdir()):
        raise SystemExit(f"{out_dir} exists and is not empty; runs are write-once, choose a new folder")
    out_dir.mkdir(parents=True, exist_ok=True)


def write_manifest(args: argparse.Namespace, inputs: list[Path], extra: dict | None = None) -> None:
    manifest = {
        "analysis": args.analysis,
        "command": " ".join(sys.argv),
        "api_calls": 0,
        "status": "exploratory (Stage A rows were inspected during the redesign)",
        "python": platform.python_version(),
        "seed": args.seed, "n_boot": args.n_boot, "n_sim": args.n_sim,
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": bool(_git("status", "--porcelain")),
        "inputs": {str(p): _sha256(p) for p in inputs},
        "code": {f: _sha256(REPO / f) for f in CODE_FILES},
    }
    manifest.update(extra or {})
    (args.out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def _fb_csv(args: argparse.Namespace) -> Path:
    return args.financebench_csv or (args.stage_a_dir.parents[1] / "data" / "derived" / "financebench_sample_150.csv")


def _input_files(args: argparse.Namespace) -> list[Path]:
    sa = args.stage_a_dir
    files = [sa / "counterfactual" / "counterfactual_eval.csv", *_eval_files(sa)]
    if (sa / "eval_financebench_repaired").exists():
        files.append(_fb_csv(args))
    return files


def item_features(cf_row: dict, output: dict) -> dict:
    """Counterfactual-row features plus each persona's answer log-probability from the rescored row's calls.

    D23: the counterfactual CSV carries no calls, so without this `s8b_logprob` saw no log-probability
    and silently fell back to the frozen choice. June and Stage A rows have none, so for them it adds
    `lp_answer_a = lp_answer_b = None` and every policy result is unchanged.
    """
    return {**cf_row, **T.persona_logprobs(output)}


def build_items(args: argparse.Namespace) -> list[T.Item]:
    """One Item per exhaustive Stage A row; checks that the frozen labels are reproduced."""
    rows, outputs = load(args.stage_a_dir)
    doc: dict[str, str] = {}
    if any(r["dataset"] == "financebench" for r in rows):
        with open(_fb_csv(args), encoding="utf-8") as f:
            doc = {r["financebench_id"]: r["doc_name"] for r in csv.DictReader(f)}
    items: list[T.Item] = []
    for r in rows:
        o = outputs[(r["instance_id"], r["system"], r["family"])]
        iid = r["instance_id"]
        if r["dataset"] == "financebench":
            cluster = doc.get(iid)
            if cluster is None:
                raise SystemExit(f"no doc_name for {iid} in {_fb_csv(args)}")
        else:
            cluster = "/".join(iid.split("/")[:2])  # FinQA filing: company/year
        it = T.Item(
            item_id=iid, arm=arm_label(r["dataset"], r["family"]), cluster=cluster,
            answers={k: o.get(k) for k in T.ANSWER_KEYS},
            evals={"v3.2": {"answer_a": o.get("answer_a_eval"), "answer_b": o.get("answer_b_eval"),
                            "final_answer": o.get("final_eval")}},
            frozen_source=r["baseline_source"], frozen_rule=r["selection_rule"], features=item_features(r, o),
            context={"gold": o.get("gold_answer", ""), "question": o.get("question", ""),
                     "evidence": T.evidence_items(o), "conflict": o.get("conflict") or {}},
        )
        e = T.event(it, "supported", "s8b_tieA")
        stored = {"RESCUE": 1, "HARM": -1, "NEUTRAL": 0}[r["label"]]
        if e != stored:
            raise SystemExit(f"frozen label not reproduced for {it.arm} {iid}: {e} vs {r['label']}")
        items.append(it)
    return items


def by_arm(items: list[T.Item]) -> dict[str, list[T.Item]]:
    out: dict[str, list[T.Item]] = {}
    for it in items:
        out.setdefault(it.arm, []).append(it)
    return dict(sorted(out.items()))


def _md_table(header: list[str], rows: list[list[Any]]) -> list[str]:
    align = "|" + "|".join("---" if i == 0 else "---:" for i in range(len(header))) + "|"
    return ["| " + " | ".join(header) + " |", align] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def _holm_annotate(tests: list[dict], key: str = "p") -> None:
    if not tests:
        return
    for t, h in zip(tests, holm_bonferroni([t[key] for t in tests])):
        t["holm_p"] = h["holm_adjusted_p"]
        t["holm_reject"] = h["holm_reject"]


# ----------------------------------------------------------------------------- E1
def run_e1(args: argparse.Namespace) -> int:
    prepare_out_dir(args.out_dir)
    items = build_items(args)
    arms = by_arm(items)
    out_rows, decomp_rows = [], []
    summary: dict[str, Any] = {"n_items": len(items), "frozen_labels_reproduced": len(items), "arms": {}}
    p3_ok = True
    for grader in ("supported", "value"):
        for arm, sub in arms.items():
            n = len(sub)
            ties = sum(it.is_tie for it in sub)
            c = {p: T.counts(sub, grader, p) for p in ("s8b_tieA", "s8b_tieB", "s8b_tie_random")}
            b = T.policy_bounds(sub, grader)
            for p, cc in c.items():  # P4
                assert b["rescue_lo"] <= cc["rescue"] <= b["rescue_hi"], (arm, grader, p)
                assert b["harm_lo"] <= cc["harm"] <= b["harm_hi"], (arm, grader, p)
                assert b["net_lo"] <= cc["net"] <= b["net_hi"], (arm, grader, p)
            parts = {p: T.decompose(sub, grader, p) for p in T.POLICIES}
            p3_ok &= len({(d["repair"], d["override"]) for d in parts.values()}) == 1
            dA = parts["s8b_tieA"]
            hr = T.headroom(sub, grader, "s8b_tieA")
            fz = c["s8b_tieA"]
            row = {
                "grader": grader, "arm": arm, "n": n, "tie_rows": ties, "tie_share": round(ties / n, 3),
                "rescue_frozen": fz["rescue"], "rescue_tieB": c["s8b_tieB"]["rescue"],
                "rescue_random": c["s8b_tie_random"]["rescue"], "rescue_lo": b["rescue_lo"], "rescue_hi": b["rescue_hi"],
                "harm_frozen": fz["harm"], "harm_tieB": c["s8b_tieB"]["harm"], "harm_lo": b["harm_lo"], "harm_hi": b["harm_hi"],
                "net_frozen": fz["net"], "net_lo": b["net_lo"], "net_hi": b["net_hi"],
                "sign_identified": b["sign_identified"],
                "net_width_pts": round(100 * (b["net_hi"] - b["net_lo"]) / n, 1),
                "coin_rescue_mean": round(b["coin_rescue_mean"], 1), "coin_rescue_sd": round(b["coin_rescue_sd"], 2),
                "policy_sensitive_items": b["policy_sensitive_items"],
                "jaccard_rescue_A_vs_B": round(jaccard(fz["rescue_ids"], c["s8b_tieB"]["rescue_ids"]), 3),
                "jaccard_harm_A_vs_B": round(jaccard(fz["harm_ids"], c["s8b_tieB"]["harm_ids"]), 3),
            }
            out_rows.append(row)
            drow = {
                "grader": grader, "arm": arm, "n": n,
                "both_wrong": dA["both_wrong"], "split": dA["split"], "both_right": dA["both_right"],
                "repair": dA["repair"], "selection_rescue": dA["selection_rescue"],
                "override": dA["override"], "selection_harm": dA["selection_harm"],
                "acc_frozen_selector": round(100 * hr["acc_policy"], 1), "acc_oracle_selector": round(100 * hr["acc_oracle"], 1),
                "acc_arbitrated": round(100 * hr["acc_final"], 1),
                "measured_gain_pts": round(100 * hr["measured_gain"], 1),
                "selection_headroom_pts": round(100 * hr["selection_headroom"], 1),
                "gain_over_oracle_pts": round(100 * hr["gain_over_oracle"], 1),
                "repair_minus_override_pts": round(100 * (dA["repair"] - dA["override"]) / n, 1),
            }
            decomp_rows.append(drow)
            summary["arms"].setdefault(arm, {})[grader] = {**row, **drow}
    summary["p3_repair_override_invariant_over_all_policies"] = p3_ok
    summary["p4_bounds_contain_tieA_tieB_random"] = True
    write_csv(args.out_dir / "policy_bounds.csv", out_rows)
    write_csv(args.out_dir / "decomposition.csv", decomp_rows)
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    L = ["# E1: policy bounds and the repair / selection / override split", "",
         f"Rows: {len(items)} exhaustive Stage A rows (FinanceBench N=100, FinQA N=500 per arm). Zero API calls. "
         "Exploratory: these rows were inspected during the redesign.", "",
         f"- Frozen RESCUE/HARM labels reproduced from the logs: {len(items)}/{len(items)}.",
         f"- P3 (repair and override identical under all {len(T.POLICIES)} registered policies): "
         f"{'pass' if p3_ok else 'FAIL'}.",
         "- P4 (bounds contain tie -> A, tie -> B and seeded random tie-breaks): pass (asserted).", "",
         "Admissible policies: the frozen S8b selector on every row it decides, and either persona on its "
         "`answer_a_default` (tie) rows. Each bound is sharp on its own (Prop. 2).", ""]
    for grader in ("supported", "value"):
        L += [f"## Bounds, {grader} grader (counts)", ""]
        L += _md_table(
            ["Arm", "Tie share", "Rescues: frozen [bounds]", "Harms: frozen [bounds]", "Net: frozen [bounds]",
             "Sign identified", "Width (pts of N)", "J(rescue) A vs B", "Coin-flip rescues (mean +/- sd)"],
            [[r["arm"], f"{r['tie_share']:.2f}", f"{r['rescue_frozen']} [{r['rescue_lo']}, {r['rescue_hi']}]",
              f"{r['harm_frozen']} [{r['harm_lo']}, {r['harm_hi']}]",
              f"{r['net_frozen']:+d} [{r['net_lo']:+d}, {r['net_hi']:+d}]",
              "yes" if r["sign_identified"] else "**no**", r["net_width_pts"], f"{r['jaccard_rescue_A_vs_B']:.2f}",
              f"{r['coin_rescue_mean']} +/- {r['coin_rescue_sd']}"] for r in out_rows if r["grader"] == grader])
        L += ["", f"## Decomposition and headroom, {grader} grader (tie -> A)", ""]
        dr = [r for r in decomp_rows if r["grader"] == grader]
        L += _md_table(
            ["Arm", "Rescues: repair + selection", "Harms: override + selection", "Measured gain (pts)",
             "Selection headroom (pts)", "Gain over oracle selector (pts)", "Repair - override (pts)"],
            [[r["arm"], f"{r['repair']} + {r['selection_rescue']}", f"{r['override']} + {r['selection_harm']}",
              f"{r['measured_gain_pts']:+.1f}", f"{r['selection_headroom_pts']:.1f}",
              f"{r['gain_over_oracle_pts']:+.1f}", f"{r['repair_minus_override_pts']:+.1f}"] for r in dr]
            + [["**All arms**", f"**{sum(r['repair'] for r in dr)} + {sum(r['selection_rescue'] for r in dr)}**",
                f"**{sum(r['override'] for r in dr)} + {sum(r['selection_harm'] for r in dr)}**", "", "", "", ""]])
        L.append("")
    L += ["Reading guide: a net-value interval that contains 0 means the logs do not identify the sign of "
          "arbitration's effect over the frozen baseline without an arbitrary tie-break. Selection events are "
          "rescues/harms on items where exactly one persona was right: a better selector could have produced "
          "the same outcome without escalating."]
    (args.out_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_manifest(args, _input_files(args))
    print(f"wrote {args.out_dir}")
    return 0


# ----------------------------------------------------------------------------- E5
SELECTORS = ("s8b_tieA", "s8b_tieB", "s8b_tie_random", "evidence_first", "calc_first", "oracle")
DETERMINISTIC_NEW = ("evidence_first", "calc_first")


def run_e5(args: argparse.Namespace) -> int:
    prepare_out_dir(args.out_dir)
    items = build_items(args)
    rows_out, test_rows = [], []
    summary: dict[str, Any] = {"arms": {}}
    for grader in ("supported", "value"):
        for arm, sub in by_arm(items).items():
            n = len(sub)
            y = {p: [int(bool(T.judge(it, grader, T.choose(it, p, grader)))) for it in sub] for p in SELECTORS}
            yf = [int(bool(T.judge(it, grader, "final_answer"))) for it in sub]
            acc = {p: 100 * sum(v) / n for p, v in y.items()}
            acc_f = 100 * sum(yf) / n
            changed = {p: sum(T.choose(it, p, grader) != it.frozen_source for it in sub) for p in DETERMINISTIC_NEW}
            best = max(DETERMINISTIC_NEW, key=lambda p: acc[p])
            head = acc["oracle"] - acc["s8b_tieA"]
            clusters = [it.cluster for it in sub]

            def diff_ci(u: list[int], v: list[int]) -> dict:
                return cluster_bootstrap(n, lambda idx: 100 * sum(u[i] - v[i] for i in idx) / len(idx),
                                         clusters=clusters, n_boot=args.n_boot, seed=args.seed)

            ci_frozen, ci_best = diff_ci(yf, y["s8b_tieA"]), diff_ci(yf, y[best])
            row = {"grader": grader, "arm": arm, "n": n, **{f"acc_{p}": round(acc[p], 1) for p in SELECTORS},
                   "acc_arbitrated": round(acc_f, 1), "best_deterministic": best,
                   "headroom_pts": round(head, 1),
                   "headroom_captured": None if head <= 0 else round((acc[best] - acc["s8b_tieA"]) / head, 2),
                   "gain_over_frozen_pts": round(acc_f - acc["s8b_tieA"], 1),
                   "gain_over_frozen_ci_low": round(ci_frozen["ci_low"], 1),
                   "gain_over_frozen_ci_high": round(ci_frozen["ci_high"], 1),
                   "gain_over_best_deterministic_pts": round(acc_f - acc[best], 1),
                   "gain_over_best_ci_low": round(ci_best["ci_low"], 1),
                   "gain_over_best_ci_high": round(ci_best["ci_high"], 1),
                   "n_clusters": int(ci_best["n_clusters"]),
                   **{f"changed_{p}": changed[p] for p in DETERMINISTIC_NEW}}
            rows_out.append(row)
            summary["arms"].setdefault(arm, {})[grader] = row
            for p in DETERMINISTIC_NEW:
                ci = diff_ci(y[p], y["s8b_tieA"])
                mc = mcnemar_exact(y["s8b_tieA"], y[p])
                test_rows.append({"grader": grader, "arm": arm, "comparison": f"{p} - s8b_tieA",
                                  "delta_pts": round(acc[p] - acc["s8b_tieA"], 1),
                                  "ci_low": round(ci["ci_low"], 1), "ci_high": round(ci["ci_high"], 1),
                                  "frozen_wrong_new_right": mc["b01_a_wrong_b_right"],
                                  "frozen_right_new_wrong": mc["b10_a_right_b_wrong"], "p": mc["p_value"]})
    _holm_annotate([t for t in test_rows if t["grader"] == "supported"])
    write_csv(args.out_dir / "selector_accuracy.csv", rows_out)
    write_csv(args.out_dir / "selector_tests.csv", test_rows)
    summary["tests"] = test_rows
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    L = ["# E5: selector headroom (zero API calls, exploratory)", "",
         "Accuracy (%) of the non-escalating answer under each selector, and of the arbitrated answer. "
         "`evidence_first` and `calc_first` keep S8b rules 0-2 and insert a gold-free key before the "
         "confidence rule (master section 8, item 4). `oracle` needs the truth: an upper bound, not a policy. "
         "Intervals: 95% bootstrap, resampling source filings (FinQA company/year; FinanceBench doc_name).", ""]
    for grader in ("supported", "value"):
        L += [f"## {grader} grader", ""]
        L += _md_table(["Arm", "tie -> A (frozen)", "tie -> B", "tie random", "evidence-first", "calc-first",
                        "oracle", "arbitrated", "Gain over frozen [CI]", "Gain over best deterministic [CI]",
                        "Headroom captured"],
                       [[r["arm"], f"{r['acc_s8b_tieA']:.1f}", f"{r['acc_s8b_tieB']:.1f}", f"{r['acc_s8b_tie_random']:.1f}",
                         f"{r['acc_evidence_first']:.1f}", f"{r['acc_calc_first']:.1f}", f"{r['acc_oracle']:.1f}",
                         f"{r['acc_arbitrated']:.1f}",
                         f"{r['gain_over_frozen_pts']:+.1f} [{r['gain_over_frozen_ci_low']:+.1f}, {r['gain_over_frozen_ci_high']:+.1f}]",
                         f"{r['gain_over_best_deterministic_pts']:+.1f} [{r['gain_over_best_ci_low']:+.1f}, {r['gain_over_best_ci_high']:+.1f}]",
                         "-" if r["headroom_captured"] is None else f"{r['headroom_captured']:.2f}"]
                        for r in rows_out if r["grader"] == grader])
        L.append("")
    L += ["## New selector vs frozen (supported grader): paired tests, Holm over the 12 comparisons", ""]
    L += _md_table(["Arm", "Comparison", "Delta (pts) [CI]", "frozen wrong, new right", "frozen right, new wrong",
                    "McNemar p", "Holm p"],
                   [[t["arm"], t["comparison"], f"{t['delta_pts']:+.1f} [{t['ci_low']:+.1f}, {t['ci_high']:+.1f}]",
                     t["frozen_wrong_new_right"], t["frozen_right_new_wrong"], f"{t['p']:.3f}", f"{t['holm_p']:.3f}"]
                    for t in test_rows if t["grader"] == "supported"])
    (args.out_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_manifest(args, _input_files(args))
    print(f"wrote {args.out_dir}")
    return 0


# ----------------------------------------------------------------------------- E2
E2_GRADERS = ("value", "value_strict", "answer", "supported", "supported_no_fallback", "supported_strict")


def regrade_all(items: list[T.Item], variants: Sequence[str]) -> dict[str, int]:
    """Attach re-graded evals; a v3.2 re-grade must reproduce the stored judgments exactly."""
    mismatches: Counter = Counter()
    fields = ("value_correct", "supported_correct", "evidence_supported", "unit_correct", "year_correct")
    for it in items:
        redo = T.regrade(it, "v3.2")
        for key in T.ANSWER_KEYS:
            for f in fields:
                if (redo.get(key) or {}).get(f) != (it.evals["v3.2"].get(key) or {}).get(f):
                    mismatches[f] += 1
        for v in variants:
            it.evals[v] = T.regrade(it, v)
    return dict(mismatches)


def run_e2(args: argparse.Namespace) -> int:
    prepare_out_dir(args.out_dir)
    items = build_items(args)
    mismatches = regrade_all(items, ("no_fallback", "strict"))
    if mismatches:
        raise SystemExit(f"v3.2 re-grade does not reproduce stored judgments: {mismatches}")
    arms = by_arm(items)

    # 1) event counts and overlap with the frozen (supported) target, tie -> A
    count_rows, matrix_rows = [], []
    sets: dict[tuple[str, str], dict] = {}
    for arm, sub in arms.items():
        for g in E2_GRADERS:
            sets[(arm, g)] = T.counts(sub, g, "s8b_tieA")
        ref = sets[(arm, "supported")]
        for g in E2_GRADERS:
            c = sets[(arm, g)]
            count_rows.append({"arm": arm, "grader": g, "n": c["n"], "acc_baseline": round(100 * c["acc_baseline"], 1),
                               "acc_arbitrated": round(100 * c["acc_final"], 1),
                               "rescue": c["rescue"], "harm": c["harm"], "net": c["net"],
                               "jaccard_rescue_vs_supported": round(jaccard(c["rescue_ids"], ref["rescue_ids"]), 3),
                               "jaccard_harm_vs_supported": round(jaccard(c["harm_ids"], ref["harm_ids"]), 3)})
        for g1 in E2_GRADERS:
            matrix_rows.append({"arm": arm, "grader": g1, **{g2: round(jaccard(sets[(arm, g1)]["rescue_ids"],
                                                                              sets[(arm, g2)]["rescue_ids"]), 3)
                                                             for g2 in E2_GRADERS}})

    # 2) judgments accepted only through the any-number fallback (evaluators.py:165), and strict losses
    fallback_rows = []
    pos_value = fb = strict_lost = 0
    for it in items:
        for key in T.ANSWER_KEYS:
            e32 = it.evals["v3.2"].get(key) or {}
            if not e32.get("value_correct"):
                continue
            pos_value += 1
            nf = (it.evals["no_fallback"].get(key) or {}).get("value_correct")
            st = (it.evals["strict"].get(key) or {}).get("value_correct")
            strict_lost += int(not st)
            if not nf:
                fb += 1
                ans = it.answers.get(key) or {}
                fallback_rows.append({
                    "arm": it.arm, "instance_id": it.item_id, "answer": key,
                    "answer_text": str(ans.get("answer", ""))[:200], "normalized_value": ans.get("normalized_value"),
                    "unit": ans.get("unit"), "scale": ans.get("scale"), "gold": str(it.context["gold"])[:120],
                    "supported_v32": e32.get("supported_correct"),
                    "supported_strict": (it.evals["strict"].get(key) or {}).get("supported_correct"),
                    "regrade_label": "",  # blank: to be filled by a human (rule 5), never by code
                })

    # 3) which events rest on the fallback / on non-final numbers
    ev_rows = []
    for arm, sub in arms.items():
        ref = sets[(arm, "supported")]
        for g in ("supported_no_fallback", "supported_strict"):
            c = sets[(arm, g)]
            ev_rows.append({"arm": arm, "grader": g,
                            "rescues_lost": len(ref["rescue_ids"] - c["rescue_ids"]),
                            "rescues_gained": len(c["rescue_ids"] - ref["rescue_ids"]),
                            "harms_lost": len(ref["harm_ids"] - c["harm_ids"]),
                            "harms_gained": len(c["harm_ids"] - ref["harm_ids"])})

    # 4) mechanism of each supported event (which of the five checks flipped), vs E0's "value unchanged"
    mech_rows, pattern_counts = [], Counter()
    for arm, sub in arms.items():
        cnt: Counter = Counter()
        for it in sub:
            e = T.event(it, "supported", "s8b_tieA")
            if e not in (1, -1):
                continue
            kind = "rescue" if e == 1 else "harm"
            src = it.frozen_source
            flipped = T.mechanism(it.evals["v3.2"][src], it.evals["v3.2"]["final_answer"], kind)
            cls = T.mechanism_class(flipped)
            base_ans = it.answers.get(src)
            same_value = value_key(base_ans) is not None and value_key(base_ans) == value_key(it.answers.get("final_answer"))
            cnt[(kind, cls)] += 1
            cnt[(kind, "value_unchanged")] += int(same_value)
            cnt[(kind, "value_unchanged_and_evidence_only")] += int(same_value and cls == "evidence_only")
            pattern_counts[(kind, "+".join(flipped) or "none")] += 1
        for kind in ("rescue", "harm"):
            total = sum(v for (k, c), v in cnt.items() if k == kind and c in
                        ("value", "evidence_only", "unit_or_period", "calc_only", "other_non_value", "none"))
            mech_rows.append({"arm": arm, "event": kind, "total": total,
                              **{c: cnt[(kind, c)] for c in ("value", "evidence_only", "unit_or_period", "calc_only",
                                                            "other_non_value")},
                              "value_unchanged_E0": cnt[(kind, "value_unchanged")],
                              "value_unchanged_and_evidence_only": cnt[(kind, "value_unchanged_and_evidence_only")]})
    pattern_rows = [{"event": k, "failing_checks": p, "count": v} for (k, p), v in sorted(pattern_counts.items())]

    write_csv(args.out_dir / "grader_counts.csv", count_rows)
    write_csv(args.out_dir / "rescue_jaccard_matrix.csv", matrix_rows)
    write_csv(args.out_dir / "fallback_acceptances.csv", fallback_rows)
    write_csv(args.out_dir / "fallback_event_changes.csv", ev_rows)
    write_csv(args.out_dir / "event_mechanisms.csv", mech_rows)
    write_csv(args.out_dir / "event_mechanism_patterns.csv", pattern_rows)
    summary = {"v32_regrade_mismatches": 0, "judgments": 3 * len(items), "positive_value_judgments": pos_value,
               "fallback_only_acceptances": fb, "strict_value_losses": strict_lost,
               "events_changed": ev_rows, "mechanisms": mech_rows}
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    L = ["# E2: the definition axis (zero API calls, exploratory)", "",
         f"- Graders: {', '.join(f'`{g}` ({T.GRADERS[g].description})' for g in E2_GRADERS)}.",
         f"- Harness check: re-running v3.2 on the stored answers reproduces all {3 * len(items)} stored judgments "
         "(0 mismatches), so each variant differs from the frozen grader only in the rule it switches off.",
         f"- Positive value judgments: {pos_value}. Accepted only by the any-number fallback (evaluators.py:165): "
         f"{fb} ({100 * fb / pos_value:.1f}%), listed in `fallback_acceptances.csv` with a blank `regrade_label` "
         "column for human review. Lost under the strict final-number rule: "
         f"{strict_lost} ({100 * strict_lost / pos_value:.1f}%).", "",
         "## Events under each grader (tie -> A)", ""]
    L += _md_table(["Arm", "Grader", "Rescue", "Harm", "Net", "J(rescue) vs supported", "J(harm) vs supported"],
                   [[r["arm"], r["grader"], r["rescue"], r["harm"], f"{r['net']:+d}",
                     f"{r['jaccard_rescue_vs_supported']:.2f}", f"{r['jaccard_harm_vs_supported']:.2f}"]
                    for r in count_rows])
    tot = {k: sum(r[k] for r in ev_rows if r["grader"] == "supported_no_fallback")
           for k in ("rescues_lost", "rescues_gained", "harms_lost", "harms_gained")}
    tot_s = {k: sum(r[k] for r in ev_rows if r["grader"] == "supported_strict")
             for k in ("rescues_lost", "rescues_gained", "harms_lost", "harms_gained")}
    L += ["", "## Events that rest on the fallback or on a non-final number (supported, tie -> A)", "",
          f"- Fallback off: {tot['rescues_lost']} rescues lost and {tot['rescues_gained']} gained; "
          f"{tot['harms_lost']} harms lost and {tot['harms_gained']} gained.",
          f"- Strict final number: {tot_s['rescues_lost']} rescues lost and {tot_s['rescues_gained']} gained; "
          f"{tot_s['harms_lost']} harms lost and {tot_s['harms_gained']} gained.", ""]
    L += _md_table(["Arm", "Grader", "Rescues lost", "Rescues gained", "Harms lost", "Harms gained"],
                   [[r["arm"], r["grader"], r["rescues_lost"], r["rescues_gained"], r["harms_lost"], r["harms_gained"]]
                    for r in ev_rows])
    L += ["", "## Which check flipped (supported events, tie -> A)", "",
          "For a rescue: the checks the baseline answer failed (the arbitrated answer passes all five). "
          "For a harm: the checks the arbitrated answer failed. `value` = the value check is among them.", ""]
    L += _md_table(["Arm", "Event", "Total", "Value", "Evidence only", "Unit/period", "Calc only", "Other",
                    "E0 'value unchanged'"],
                   [[r["arm"], r["event"], r["total"], r["value"], r["evidence_only"], r["unit_or_period"],
                     r["calc_only"], r["other_non_value"], r["value_unchanged_E0"]] for r in mech_rows])
    (args.out_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_manifest(args, _input_files(args))
    print(f"wrote {args.out_dir}")
    return 0


# ----------------------------------------------------------------------------- E3
class RankCache:
    """Fixed scores, many label vectors: AUROC and tie-grouped AP in O(positives + tie blocks).

    Matches ``fragility.auroc`` and ``counterfactuals.average_precision`` exactly.
    """

    def __init__(self, scores: Sequence[float]):
        n = len(scores)
        self.n = n
        order = sorted(range(n), key=lambda i: scores[i])
        self.midrank = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and scores[order[j + 1]] == scores[order[i]]:
                j += 1
            for k in range(i, j + 1):
                self.midrank[order[k]] = (i + j) / 2.0 + 1.0
            i = j + 1
        distinct = sorted(set(scores), reverse=True)
        pos = {s: b for b, s in enumerate(distinct)}
        self.block = [pos[s] for s in scores]
        sizes = Counter(self.block)
        self.cum_size = []
        run = 0
        for b in range(len(distinct)):
            run += sizes[b]
            self.cum_size.append(run)

    def auroc(self, pos_idx: Sequence[int]) -> float | None:
        p = len(pos_idx)
        if p == 0 or p == self.n:
            return None
        r = sum(self.midrank[i] for i in pos_idx)
        return (r - p * (p + 1) / 2.0) / (p * (self.n - p))

    def ap(self, pos_idx: Sequence[int]) -> float | None:
        p = len(pos_idx)
        if p == 0:
            return None
        per_block = Counter(self.block[i] for i in pos_idx)
        tp = 0
        out = 0.0
        for b in sorted(per_block):
            g = per_block[b]
            tp += g
            out += (tp / self.cum_size[b]) * (g / p)
        return out


def _rng(seed: int, *parts: Any) -> random.Random:
    h = hashlib.sha256("|".join(str(x) for x in (seed, *parts)).encode()).hexdigest()
    return random.Random(int(h[:16], 16))


def _truth(sub: list[T.Item]) -> tuple[list[int], list[int], list[bool]]:
    yb, yf, ident = [], [], []
    for it in sub:
        src = it.frozen_source
        yb.append(int(bool(T.judge(it, "supported", src))))
        yf.append(int(bool(T.judge(it, "supported", "final_answer"))))
        a, f = it.answers.get(src), it.answers.get("final_answer")
        ident.append(value_key(a) is not None and value_key(a) == value_key(f))
    return yb, yf, ident


def _judgment_noise(rng: random.Random, yb: list[int], yf: list[int], ident: list[bool], eps: float,
                    protected: bool) -> tuple[list[int], list[int]]:
    ob, of = [], []
    for b, f, same in zip(yb, yf, ident):
        if protected and same and b == f:
            flip = rng.random() < eps
            ob.append(b ^ flip)
            of.append(f ^ flip)
        else:
            ob.append(b ^ (rng.random() < eps))
            of.append(f ^ (rng.random() < eps))
    return ob, of


def run_e3(args: argparse.Namespace) -> int:
    prepare_out_dir(args.out_dir)
    items = build_items(args)
    eps_grid = (0.01, 0.025, 0.05, 0.10)
    rho_grid = (0.05, 0.10, 0.20)
    prop_rows, lemma_rows, floor_rows = [], [], []
    skipped: list[str] = []
    for arm, sub in by_arm(items).items():
        n = len(sub)
        yb, yf, ident = _truth(sub)
        true_r = [int(b == 0 and f == 1) for b, f in zip(yb, yf)]
        true_h = [int(b == 1 and f == 0) for b, f in zip(yb, yf)]
        tr_idx = [i for i in range(n) if true_r[i]]
        if not tr_idx:
            # AUROC and AP of a rescue predictor are undefined without rescues; on R1 an arm
            # with none is plausible (few split items, Prop. 3), so report it, do not crash.
            skipped.append(arm)
            continue
        caches = {name: RankCache([fn(it.features) for it in sub]) for name, fn in SIGNALS.items()}
        au_true = {s: c.auroc(tr_idx) for s, c in caches.items()}
        prev = len(tr_idx) / n
        ap_true = {s: (c.ap(tr_idx) or 0.0) / prev for s, c in caches.items()}
        n00 = sum(1 for b, f in zip(yb, yf) if (b, f) == (0, 0))
        n11 = sum(1 for b, f in zip(yb, yf) if (b, f) == (1, 1))
        i00 = sum(1 for b, f, s in zip(yb, yf, ident) if s and (b, f) == (0, 0))
        i11 = sum(1 for b, f, s in zip(yb, yf, ident) if s and (b, f) == (1, 1))
        joint = JointOutcomes.from_counts(n00, sum(true_r), sum(true_h), n11)

        settings: list[tuple[str, float]] = [(m, e) for e in eps_grid for m in ("judgment_independent", "judgment_protected")]
        settings += [("label_symmetric", r) for r in rho_grid]
        matched: dict[float, tuple[float, float]] = {}
        for proc, level in settings + [("label_matched", e) for e in eps_grid]:
            rng = _rng(args.seed, "e3", arm, proc, level)
            agg = Counter()
            au_obs = {s: [] for s in caches}
            ap_obs = {s: [] for s in caches}
            jac = []
            for _ in range(args.n_sim):
                if proc.startswith("judgment"):
                    protected = proc == "judgment_protected"
                    ob, of = _judgment_noise(rng, yb, yf, ident, level, protected)
                    obs_r = [int(b == 0 and f == 1) for b, f in zip(ob, of)]
                    obs_h = [int(b == 1 and f == 0) for b, f in zip(ob, of)]
                    if level == 0.025:  # a second, independent grader for the agreement noise floor
                        ob2, of2 = _judgment_noise(rng, yb, yf, ident, level, protected)
                        r1 = {i for i in range(n) if obs_r[i]}
                        r2 = {i for i in range(n) if ob2[i] == 0 and of2[i] == 1}
                        jac.append(jaccard(r1, r2))
                    agg["obs_h"] += sum(obs_h)
                    agg["fake_h"] += sum(1 for i in range(n) if obs_h[i] and not true_h[i])
                else:
                    if proc == "label_symmetric":
                        r1 = r0 = level
                    else:
                        r1, r0 = matched[level]
                    obs_r = [(1 - (rng.random() < r1)) if t else int(rng.random() < r0) for t in true_r]
                pos_idx = [i for i in range(n) if obs_r[i]]
                agg["obs_r"] += len(pos_idx)
                agg["fake_r"] += sum(1 for i in pos_idx if not true_r[i])
                agg["hidden_r"] += sum(1 for i in range(n) if true_r[i] and not obs_r[i])
                agg["obs_neg"] += n - len(pos_idx)
                agg["draws"] += 1
                for s, c in caches.items():
                    v = c.auroc(pos_idx)
                    if v is not None:
                        au_obs[s].append(v)
                    a_ = c.ap(pos_idx)
                    if a_ is not None:
                        ap_obs[s].append(a_ / (len(pos_idx) / n))
            a = agg["fake_r"] / agg["obs_r"] if agg["obs_r"] else float("nan")
            bh = agg["hidden_r"] / agg["obs_neg"] if agg["obs_neg"] else float("nan")
            if proc == "judgment_protected":
                neg = n - len(tr_idx)
                matched[level] = (agg["hidden_r"] / (agg["draws"] * len(tr_idx)), agg["fake_r"] / (agg["draws"] * neg))
            if proc.startswith("judgment"):
                cf = observed_event_rates(joint, level, level,
                                          identical_00=(i00 / n if proc == "judgment_protected" else 0.0),
                                          identical_11=(i11 / n if proc == "judgment_protected" else 0.0))
                prop_rows.append({
                    "arm": arm, "process": proc, "eps": level,
                    "obs_rescue_rate_closed": round(cf["observed_rescue_rate"], 5),
                    "obs_rescue_rate_mc": round(agg["obs_r"] / (agg["draws"] * n), 5),
                    "fake_rescue_share_closed": round(cf["spurious_rescue_share"], 4),
                    "fake_rescue_share_mc": round(a, 4),
                    "obs_harm_rate_closed": round(cf["observed_harm_rate"], 5),
                    "obs_harm_rate_mc": round(agg["obs_h"] / (agg["draws"] * n), 5),
                    "fake_harm_share_closed": round(cf["spurious_harm_share"], 4),
                    "fake_harm_share_mc": round(agg["fake_h"] / agg["obs_h"], 4) if agg["obs_h"] else None,
                    "cor1_harm_noisier_predicted": joint.p10 < joint.p01,
                    "cor1_harm_noisier_mc": (agg["fake_h"] / agg["obs_h"]) > a if agg["obs_h"] else None,
                })
                if jac:
                    rho, pi = cf["rescue_recall"], 1 - cf["spurious_rescue_share"]
                    floor_rows.append({"arm": arm, "process": proc, "eps": level,
                                       "jaccard_formula": round(rho / (2 / pi - rho), 3),
                                       "jaccard_mc_mean": round(sum(jac) / len(jac), 3)})
            factor = lemma1_attenuation(a, bh)
            for s in caches:
                vals = au_obs[s]
                if not vals or au_true[s] is None:
                    continue
                mean = sum(vals) / len(vals)
                sd = (sum((v - mean) ** 2 for v in vals) / max(len(vals) - 1, 1)) ** 0.5
                pred = 0.5 + factor * (au_true[s] - 0.5)
                lemma_rows.append({
                    "arm": arm, "process": proc, "level": level, "signal": s,
                    "auroc_true": round(au_true[s], 4), "fake_share_a": round(a, 4), "hidden_share_b": round(bh, 5),
                    "factor": round(factor, 4), "auroc_pred": round(pred, 4), "auroc_mc": round(mean, 4),
                    "mc_se": round(sd / len(vals) ** 0.5, 5),
                    "excess_ratio_mc_over_pred": round((mean - 0.5) / (pred - 0.5), 3) if abs(pred - 0.5) > 1e-9 else None,
                    "ap_lift_true": round(ap_true[s], 3),
                    "ap_lift_mc": round(sum(ap_obs[s]) / len(ap_obs[s]), 3) if ap_obs[s] else None,
                })
    write_csv(args.out_dir / "prop1_check.csv", prop_rows)
    write_csv(args.out_dir / "lemma1_check.csv", lemma_rows)
    write_csv(args.out_dir / "jaccard_noise_floor.csv", floor_rows)

    # summaries for the report
    max_dev = max((abs(r["fake_rescue_share_closed"] - r["fake_rescue_share_mc"]) for r in prop_rows),
                  default=None)
    max_dev_h = max((abs(r["fake_harm_share_closed"] - r["fake_harm_share_mc"]) for r in prop_rows
                     if r["fake_harm_share_mc"] is not None), default=None)
    cor1 = sum(1 for r in prop_rows if r["cor1_harm_noisier_predicted"] == r["cor1_harm_noisier_mc"])

    def excess(proc: str, level: float) -> dict[str, float]:
        out: dict[str, list[float]] = {}
        for r in lemma_rows:
            if r["process"] == proc and r["level"] == level and r["excess_ratio_mc_over_pred"] is not None \
                    and abs(r["auroc_true"] - 0.5) >= 0.05:
                out.setdefault(r["signal"], []).append(r["excess_ratio_mc_over_pred"])
        return {s: sum(v) / len(v) for s, v in out.items()}

    summary = {"n_sim": args.n_sim, "arms_skipped_no_true_rescues": skipped,
               "max_abs_dev_fake_rescue_share": max_dev, "max_abs_dev_fake_harm_share": max_dev_h,
               "cor1_agreement": f"{cor1}/{len(prop_rows)}",
               "lemma1_excess_ratio_by_signal": {f"{p}@{lv}": excess(p, lv) for p, lv in
                                                 (("judgment_independent", 0.025), ("judgment_protected", 0.025),
                                                  ("label_matched", 0.025), ("judgment_protected", 0.05),
                                                  ("label_matched", 0.05))}}
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    L = ["# E3: Monte Carlo check of the noise model (zero API calls)", "",
         f"Truth = the frozen target (supported grader, tie -> A) on the {len(items)} Stage A rows (100 or 500 per arm); "
         f"{args.n_sim} draws per setting. Processes:",
         "- `judgment_independent`: every judgment flips with probability eps (Assumption M1, no protection).",
         "- `judgment_protected`: as above, but value-identical baseline/final pairs with equal truth share one flip.",
         "- `label_matched`: class-conditional flips of the event label itself, with the hidden and fake rates "
         "matched to `judgment_protected` at the same eps (the setting where Lemma 1 holds by construction).",
         "- `label_symmetric`: symmetric event-label flips at rate rho (the PCCC-RL sweep).", "",
         "## Proposition 1 and Corollary 1", "",
         f"- Largest |closed form - Monte Carlo| fake-rescue share over all arms and settings: {max_dev:.4f}; "
         f"fake-harm share: {max_dev_h:.4f}.",
         f"- Corollary 1 (harm labels noisier iff harms are rarer) agrees with simulation in {cor1}/{len(prop_rows)} "
         "arm x setting cells.", ""]
    L += _md_table(["Arm", "Process", "eps", "Fake rescue share: closed / MC", "Fake harm share: closed / MC"],
                   [[r["arm"], r["process"], r["eps"], f"{r['fake_rescue_share_closed']:.3f} / {r['fake_rescue_share_mc']:.3f}",
                     f"{r['fake_harm_share_closed']:.3f} / {r['fake_harm_share_mc']:.3f}"] for r in prop_rows if r["eps"] == 0.025])
    L += ["", "## Lemma 1: is grader noise class-conditional?", "",
          "Ratio of the simulated AUROC excess (AUROC - 1/2) to the excess Lemma 1 predicts from the simulated fake "
          "and hidden shares, averaged over arms (signals with |AUROC_true - 1/2| >= 0.05). 1.00 = Lemma 1 holds; "
          "above 1 = the signal looks better on noisy labels than uniform attenuation predicts.", ""]
    sig_names = list(SIGNALS)
    cols = [("judgment_independent", 0.025), ("judgment_protected", 0.025), ("label_matched", 0.025),
            ("judgment_protected", 0.05), ("label_matched", 0.05)]
    ex = {c: excess(*c) for c in cols}
    L += _md_table(["Signal"] + [f"{p} @ {lv}" for p, lv in cols],
                   [[s] + [("-" if s not in ex[c] else f"{ex[c][s]:.2f}") for c in cols] for s in sig_names])
    L += ["", "## Agreement noise floor for two independent graders (eps = 0.025)", ""]
    L += _md_table(["Arm", "Process", "J formula", "J Monte Carlo"],
                   [[r["arm"], r["process"], r["jaccard_formula"], r["jaccard_mc_mean"]] for r in floor_rows])
    L += ["", "Per-signal detail (AUROC and AP lift, true and simulated) is in `lemma1_check.csv`."]
    (args.out_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_manifest(args, _input_files(args))
    print(f"wrote {args.out_dir}")
    return 0


# ----------------------------------------------------------------------------- E4
E4_TARGETS = (("value", "s8b_tieA"), ("value", "s8b_tieB"), ("supported", "s8b_tieA"), ("supported", "s8b_tieB"))
RATES = (0.10, 0.20, 0.30)
COMPARISONS = (
    ("c1_hard_rules_vs_learned_gate", "net value per 100 items: hard-rule set minus the learned gate's top-k at the same k"),
    ("c2_conflict_vs_confidence", "AUROC: legacy conflict score minus low minimum confidence"),
    ("c3_evidence_overlap_vs_confidence", "AUROC: low evidence overlap minus low minimum confidence"),
    ("c4_srr_vs_confab_gate", "net value per 100 items: SRR-style signed predictor minus the CONFAB gate, same rate"),
    ("c5_confab_gate_vs_random", "net value per 100 items: CONFAB gate minus random escalation, same rate"),
    ("c6_arbitration_vs_best_single", "accuracy points: arbitrated answer minus the better persona"),
)


def net_at_rate(pairs: Sequence[tuple[float, int]], k: float) -> float:
    """Net value of escalating the k highest-scoring items; the tie block at the cutoff counts fractionally."""
    if k <= 0:
        return 0.0
    blocks: dict[float, list[int]] = {}
    for s, v in pairs:
        blocks.setdefault(s, []).append(v)
    total, used = 0.0, 0.0
    for s in sorted(blocks, reverse=True):
        vs = blocks[s]
        if used + len(vs) <= k:
            total += sum(vs)
            used += len(vs)
        else:
            total += (k - used) / len(vs) * sum(vs)
            break
    return total


def _cross_fit_srr(sub: list[T.Item], v: list[int], seed: int, folds: int = 5) -> list[float]:
    """SRR-style signed predictor: two L2-logistic heads (rescue, harm) cross-fitted by cluster; score p_R - p_H."""
    from confab.gating import fit_l2_logistic, gate_feature_vector, _predict_logistic

    X = [gate_feature_vector(it.context.get("conflict") or {}) for it in sub]
    fold = [int(hashlib.sha256(f"{seed}|{it.cluster}".encode()).hexdigest(), 16) % folds for it in sub]
    out = [0.0] * len(sub)
    for f in range(folds):
        tr = [i for i in range(len(sub)) if fold[i] != f]
        te = [i for i in range(len(sub)) if fold[i] == f]
        if not te:
            continue
        preds = {}
        for head, lab in (("r", [int(v[i] == 1) for i in tr]), ("h", [int(v[i] == -1) for i in tr])):
            if sum(lab) == 0:
                preds[head] = [0.0] * len(te)
                continue
            model = fit_l2_logistic([X[i] for i in tr], lab, l2=1.0, lr=0.5, iters=250)
            preds[head] = [_predict_logistic(model, X[i]) for i in te]
        for j, i in enumerate(te):
            out[i] = preds["r"][j] - preds["h"][j]
    return out


def run_e4(args: argparse.Namespace) -> int:
    from confab.gating import LogisticGate, gate_feature_vector, _predict_logistic

    prepare_out_dir(args.out_dir)
    items = build_items(args)
    gate = LogisticGate.load(REPO / "configs" / "gate_v7_frozen.json")
    metric_rows, comp_rows = [], []
    for arm, sub in by_arm(items).items():
        n = len(sub)
        clusters = [it.cluster for it in sub]
        dec = [gate.decide(it.context.get("conflict") or {}) for it in sub]
        gate_set = [int(d["escalate"]) for d in dec]
        hard_set = [int(d["hard_rule_fired"]) for d in dec]
        gate_score = [_predict_logistic(gate.rescue_model, gate_feature_vector(it.context.get("conflict") or {}))
                      - gate.kappa * _predict_logistic(gate.harm_model, gate_feature_vector(it.context.get("conflict") or {}))
                      for it in sub]
        sig = {name: [fn(it.features) for it in sub] for name, fn in SIGNALS.items()}
        rep = []
        for it in sub:
            st = T.persona_state(it, "supported")
            yf = T.judge(it, "supported", "final_answer")
            rep.append(1 if st == "both_wrong" and yf else (-1 if st == "both_right" and not yf else 0))
        targets = {f"{g}/{p.replace('s8b_', '')}": [T.event(it, g, p) or 0 for it in sub] for g, p in E4_TARGETS}
        targets["repair_override"] = rep
        for tname, v in targets.items():
            srr = _cross_fit_srr(sub, v, args.seed)
            rankers = {**sig, "gate_v7_score": gate_score, "srr_signed": srr, "random": [0.0] * n}
            yr = [int(x == 1) for x in v]
            prev = sum(yr) / n
            for rname, s in rankers.items():
                au = auroc(yr, s)
                apv = average_precision(yr, s) if sum(yr) else None
                row = {"arm": arm, "target": tname, "ranker": rname, "rescues": sum(yr),
                       "harms": sum(1 for x in v if x == -1), "auroc_rescue": None if au is None else round(au, 3),
                       "ap_lift_rescue": None if (apv is None or prev == 0) else round(apv / prev, 2)}
                for rate in RATES:
                    row[f"net_per100_at_{int(rate * 100)}pct"] = round(100 * net_at_rate(list(zip(s, v)), rate * n) / n, 2)
                metric_rows.append(row)
            if tname == "repair_override":
                continue
            grader = tname.split("/")[0]
            ya = [int(bool(T.judge(it, grader, "answer_a"))) for it in sub]
            yb = [int(bool(T.judge(it, grader, "answer_b"))) for it in sub]
            yf = [int(bool(T.judge(it, grader, "final_answer"))) for it in sub]
            m_h, m_g = sum(hard_set), sum(gate_set)

            def per100(x: float, idx: Sequence[int]) -> float:
                return 100 * x / len(idx)

            stats = {
                "c1_hard_rules_vs_learned_gate": lambda idx: per100(
                    sum(v[i] for i in idx if hard_set[i])
                    - net_at_rate([(gate_score[i], v[i]) for i in idx], m_h / n * len(idx)), idx),
                "c2_conflict_vs_confidence": lambda idx: _auroc_diff(yr, sig["legacy_conflict_score"],
                                                                     sig["low_confidence_min"], idx),
                "c3_evidence_overlap_vs_confidence": lambda idx: _auroc_diff(yr, sig["low_evidence_overlap"],
                                                                             sig["low_confidence_min"], idx),
                "c4_srr_vs_confab_gate": lambda idx: per100(
                    net_at_rate([(srr[i], v[i]) for i in idx], m_g / n * len(idx))
                    - sum(v[i] for i in idx if gate_set[i]), idx),
                "c5_confab_gate_vs_random": lambda idx: per100(
                    sum(v[i] for i in idx if gate_set[i]) - m_g / n * sum(v[i] for i in idx), idx),
                "c6_arbitration_vs_best_single": lambda idx: 100 * (
                    sum(yf[i] for i in idx) - max(sum(ya[i] for i in idx), sum(yb[i] for i in idx))) / len(idx),
            }
            block = []
            full = list(range(n))
            for cname, _desc in COMPARISONS:
                est = stats[cname](full)
                if est is None:
                    continue
                bs = cluster_bootstrap(n, stats[cname], clusters=clusters, n_boot=args.n_boot, seed=args.seed)
                block.append({"arm": arm, "target": tname, "comparison": cname, "estimate": round(est, 3),
                              "ci_low": round(bs["ci_low"], 3), "ci_high": round(bs["ci_high"], 3),
                              "p": bs["p_two_sided"], "gate_rate": round(m_g / n, 3), "hard_rate": round(m_h / n, 3)})
            _holm_annotate(block)
            comp_rows += block

    # H4: does any comparison change sign or Holm significance across the 4 definitions?
    h4_rows = []
    for arm in sorted({r["arm"] for r in comp_rows}):
        for cname, _ in COMPARISONS:
            rs = [r for r in comp_rows if r["arm"] == arm and r["comparison"] == cname]
            if not rs:
                continue
            signs = {(r["estimate"] > 0) - (r["estimate"] < 0) for r in rs}
            sig_set = {bool(r["holm_reject"]) for r in rs}
            # a conclusion is significant-positive, significant-negative or not significant (Holm);
            # H4 counts a change of conclusion, not a sign flip between non-significant estimates
            concl = {("+" if r["estimate"] > 0 else "-") if r["holm_reject"] else "ns" for r in rs}
            h4_rows.append({"arm": arm, "comparison": cname, "signs": "".join(sorted("+" if s > 0 else "-" if s < 0 else "0"
                                                                                for s in signs)),
                            "conclusions": "/".join(sorted(concl)), "conclusion_changes": len(concl) > 1,
                            "sign_changes": len(signs - {0}) > 1, "significance_changes": len(sig_set) > 1,
                            "estimates": "; ".join(f"{r['target']}: {r['estimate']:+.2f} (Holm p {r['holm_p']:.3f})"
                                                   for r in rs)})
    write_csv(args.out_dir / "ranker_metrics.csv", metric_rows)
    write_csv(args.out_dir / "comparisons.csv", comp_rows)
    write_csv(args.out_dir / "h4_changes.csv", h4_rows)
    n_change = sum(1 for r in h4_rows if r["conclusion_changes"])
    n_sign = sum(1 for r in h4_rows if r["sign_changes"])
    summary = {"h4_cells_with_conclusion_change": n_change, "h4_cells": len(h4_rows),
               "cells_with_any_sign_flip_incl_nonsignificant": n_sign,
               "arms_with_a_conclusion_change": sorted({r["arm"] for r in h4_rows if r["conclusion_changes"]})}
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    L = ["# E4: signals and routers under every target (zero API calls, exploratory)", "",
         "Targets: value or supported grader x tie -> A or tie -> B, plus the policy-invariant repair/override "
         "target. Rankers: the six E0 signals, the frozen gate v7 score, an SRR-style signed predictor "
         "(two L2-logistic heads on the 14 gate features, cross-fitted over 5 filing-grouped folds, refitted for "
         "every target), and random. Intervals and p-values: 95% percentile bootstrap resampling filings; Holm "
         "over the six comparisons within each arm x target.", "",
         "## The six pre-specified comparisons", ""]
    L += [f"- `{c}`: {d}." for c, d in COMPARISONS]
    L += ["", f"## H4 check: {n_change} of {len(h4_rows)} arm x comparison cells change their conclusion across the "
          "4 definitions", "",
          "A conclusion is significant-positive, significant-negative or not significant after Holm. "
          f"For reference, {n_sign} cells flip the sign of the point estimate at least once, mostly between "
          "non-significant estimates; those flips are not counted.", ""]
    L += _md_table(["Arm", "Comparison", "Conclusions", "Conclusion changes", "Estimates by target"],
                   [[r["arm"], r["comparison"], r["conclusions"], "**yes**" if r["conclusion_changes"] else "no",
                     r["estimates"]] for r in h4_rows])
    L += ["", "## AUROC of each ranker for rescues, by target (mean over arms)", ""]
    tnames = [f"{g}/{p.replace('s8b_', '')}" for g, p in E4_TARGETS] + ["repair_override"]
    rnames = list(SIGNALS) + ["gate_v7_score", "srr_signed"]
    table = []
    for rn in rnames:
        cells = []
        for tn in tnames:
            vals = [r["auroc_rescue"] for r in metric_rows if r["ranker"] == rn and r["target"] == tn
                    and r["auroc_rescue"] is not None]
            cells.append("-" if not vals else f"{sum(vals) / len(vals):.3f}")
        table.append([rn] + cells)
    L += _md_table(["Ranker"] + tnames, table)
    L += ["", "Per-arm metrics (AUROC, AP lift, net value at 10/20/30% escalation) are in `ranker_metrics.csv`; "
          "every comparison with its interval is in `comparisons.csv`."]
    (args.out_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_manifest(args, _input_files(args) + [REPO / "configs" / "gate_v7_frozen.json"])
    print(f"wrote {args.out_dir}")
    return 0


def _auroc_diff(y: list[int], s1: list[float], s2: list[float], idx: Sequence[int]) -> float | None:
    yy = [y[i] for i in idx]
    a1 = auroc(yy, [s1[i] for i in idx])
    a2 = auroc(yy, [s2[i] for i in idx])
    return None if a1 is None or a2 is None else a1 - a2


# ----------------------------------------------------------------------------- E6
def _program_strata(dev_json: Path) -> dict[str, tuple[str, str]]:
    out = {}
    for d in json.loads(dev_json.read_text(encoding="utf-8")):
        prog = str(d.get("qa", {}).get("program") or "")
        ops = [p.strip().split("(")[0] for p in prog.split("),") if p.strip()]
        steps = len(ops)
        kind = "table_op" if any(o.startswith("table_") for o in ops) else (
            "compare" if any(o == "greater" for o in ops) else "arithmetic")
        out[d["id"]] = ("1 step" if steps == 1 else "2 steps" if steps == 2 else "3+ steps", kind)
    return out


def run_e6(args: argparse.Namespace) -> int:
    prepare_out_dir(args.out_dir)
    items = build_items(args)
    dev_json = args.stage_a_dir.parents[1] / "data" / "raw" / "finqa" / "dataset" / "dev.json"
    strata = _program_strata(dev_json)
    structural = ("unit_mismatch", "period_mismatch", "entity_mismatch", "operation_mismatch", "polarity_mismatch",
                  "agree_but_both_unsupported")
    slice_rows, strata_rows = [], []
    for grader in ("value", "supported"):
        for arm, sub in by_arm(items).items():
            agree_wrong = []
            for it in sub:
                a, b = it.answers.get("answer_a"), it.answers.get("answer_b")
                if value_key(a) is None or value_key(a) != value_key(b):
                    continue
                if T.judge(it, grader, "answer_a") is False and T.judge(it, grader, "answer_b") is False:
                    agree_wrong.append(it)
            k = len(agree_wrong)
            hard = sum(_bool(it.features.get("hard_rule_fired")) for it in agree_wrong)
            struct = sum(any(_bool(it.features.get(f)) for f in structural) for it in agree_wrong)
            probe = [it for it in agree_wrong
                     if any((it.answers.get(s) or {}).get("calculation_consistent") is False for s in T.PERSONAS)]
            repaired = [it for it in agree_wrong if T.judge(it, grader, "final_answer")]
            slice_rows.append({
                "grader": grader, "arm": arm, "n": len(sub), "agree_both_wrong": k,
                "share_of_items": round(k / len(sub), 3),
                "share_of_both_wrong": round(k / max(1, sum(T.persona_state(it, grader) == "both_wrong" for it in sub)), 3),
                "hard_rule_fired": hard, "structural_or_grounding_flag": struct,
                "arithmetic_probe_flag": len(probe), "repaired_by_arbitration": len(repaired),
                "repaired_and_probe_flagged": sum(1 for it in repaired if it in probe),
                "repaired_and_any_flag": sum(1 for it in repaired if _bool(it.features.get("hard_rule_fired"))
                                             or it in probe),
            })
        for arm, sub in by_arm(items).items():
            if not arm.startswith("finqa"):
                continue
            groups: dict[tuple[str, str], list[T.Item]] = {}
            for it in sub:
                st = strata.get(it.item_id)
                if st is None:
                    continue
                groups.setdefault(st, []).append(it)
            for (steps, kind), g in sorted(groups.items()):
                c = T.counts(g, grader, "s8b_tieA")
                b = T.policy_bounds(g, grader)
                d = T.decompose(g, grader, "s8b_tieA")
                strata_rows.append({"grader": grader, "arm": arm, "steps": steps, "kind": kind, "n": len(g),
                                    "acc_baseline": round(100 * c["acc_baseline"], 1),
                                    "acc_arbitrated": round(100 * c["acc_final"], 1),
                                    "rescue": c["rescue"], "harm": c["harm"], "repair": d["repair"],
                                    "tie_share": round(sum(it.is_tie for it in g) / len(g), 2),
                                    "net_lo": b["net_lo"], "net_hi": b["net_hi"]})
    write_csv(args.out_dir / "agree_both_wrong_slice.csv", slice_rows)
    write_csv(args.out_dir / "reasoning_strata.csv", strata_rows)
    (args.out_dir / "summary.json").write_text(json.dumps({"slice": slice_rows}, indent=2), encoding="utf-8")
    L = ["# E6: slices (zero API calls, exploratory)", "",
         "## Both personas give the same answer value and both are wrong", "",
         "Flags: `hard rule` = any of the 8 frozen hard rules; `structural/grounding` = a unit, period, entity, "
         "operation or polarity mismatch, or agree-but-both-unsupported; `arithmetic probe` = the formula engine "
         "recomputes a persona's stated formula from its own quoted operands and finds it inconsistent "
         "(gold-free).", ""]
    L += _md_table(["Grader", "Arm", "Agree & both wrong", "Share of both-wrong", "Hard rule", "Structural/grounding",
                    "Arithmetic probe", "Repaired", "Repaired & flagged"],
                   [[r["grader"], r["arm"], r["agree_both_wrong"], f"{r['share_of_both_wrong']:.2f}", r["hard_rule_fired"],
                     r["structural_or_grounding_flag"], r["arithmetic_probe_flag"], r["repaired_by_arbitration"],
                     r["repaired_and_any_flag"]] for r in slice_rows])
    L += ["", "## FinQA reasoning strata (gold program length and type; supported grader)", ""]
    L += _md_table(["Arm", "Steps", "Kind", "n", "Baseline acc", "Arbitrated acc", "Rescue", "Harm", "Repair",
                    "Tie share", "Net bounds"],
                   [[r["arm"], r["steps"], r["kind"], r["n"], r["acc_baseline"], r["acc_arbitrated"], r["rescue"],
                     r["harm"], r["repair"], r["tie_share"], f"[{r['net_lo']:+d}, {r['net_hi']:+d}]"]
                    for r in strata_rows if r["grader"] == "supported"])
    (args.out_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_manifest(args, _input_files(args) + [dev_json])
    print(f"wrote {args.out_dir}")
    return 0


# ----------------------------------------------------------------------------- E7
def _executed_values(dev_json: Path) -> dict[str, float | None]:
    out: dict[str, float | None] = {}
    for d in json.loads(dev_json.read_text(encoding="utf-8")):
        e = (d.get("qa") or {}).get("exe_ans")
        try:
            out[d["id"]] = None if e in (None, "") else float(e)
        except (TypeError, ValueError):
            out[d["id"]] = None  # yes/no programs execute to a word
    return out


def _matches_program(answer: Any, question: str, executed: float) -> bool:
    """A persona answer that the `answer` rule accepts against the program's own value."""
    from confab.evaluators import evaluate_financial_answer

    if not isinstance(answer, dict):
        return False
    for gold in (T._plain(round(executed, 6)), T._plain(round(executed * 100, 4)) + "%"):
        ev = evaluate_financial_answer(answer, gold, question, [])
        if bool(ev.value_correct) and ev.unit_correct is not False and ev.year_correct is not False:
            return True
    return False


def run_e7(args: argparse.Namespace) -> int:
    """Public gold noise: do Stage A events sit on FinQA items whose gold string
    disagrees with the value of its own annotated program? (``targets.gold_audit``)"""
    prepare_out_dir(args.out_dir)
    items = build_items(args)
    dev_json = args.stage_a_dir.parents[1] / "data" / "raw" / "finqa" / "dataset" / "dev.json"
    executed = _executed_values(dev_json)
    finqa = [it for it in items if it.arm.startswith("finqa")]
    audit = {it.item_id: T.gold_audit(str(it.context["question"]), str(it.context["gold"]), executed.get(it.item_id))
             for it in finqa}
    inconsistent = {i for i, a in audit.items() if a["program_consistent"] is False}
    arm_rows, item_rows = [], []
    for grader in ("value", "supported"):
        for arm, sub in by_arm(finqa).items():
            inc = [it for it in sub if it.item_id in inconsistent]
            ev_all = Counter(T.event(it, grader, "s8b_tieA") for it in sub)
            ev_inc = Counter(T.event(it, grader, "s8b_tieA") for it in inc)
            states = Counter(T.persona_state(it, grader) for it in inc)
            wrong_but_program = sum(
                1 for it in inc for k in T.PERSONAS
                if T.judge(it, grader, k) is False
                and _matches_program(it.answers.get(k), str(it.context["question"]), executed[it.item_id]))
            arm_rows.append({
                "grader": grader, "arm": arm, "n": len(sub), "inconsistent": len(inc),
                "inconsistent_share": round(len(inc) / len(sub), 3),
                "rescues": ev_all[1], "rescues_on_inconsistent": ev_inc[1],
                "harms": ev_all[-1], "harms_on_inconsistent": ev_inc[-1],
                "both_wrong_on_inconsistent": states.get("both_wrong", 0),
                "persona_answers_wrong_but_matching_program": wrong_but_program,
                "persona_answers_on_inconsistent": 2 * len(inc),
            })
    for iid in sorted(inconsistent):
        a = audit[iid]
        it0 = next(it for it in finqa if it.item_id == iid)
        row = {"instance_id": iid, "gold_answer": it0.context["gold"], "executed_value": executed[iid],
               "mismatch_class": a["mismatch_class"]}
        for it in (x for x in finqa if x.item_id == iid):
            row[f"{it.arm}_supported_event"] = T.event(it, "supported", "s8b_tieA")
            row[f"{it.arm}_supported_state"] = T.persona_state(it, "supported")
        item_rows.append(row)
    # Robustness: the headline fragility numbers with every gold-noise item removed.
    noisy = inconsistent | {i for i, a in audit.items() if not a["gold_self_accepted"]}

    def rescue_set(sub: list[T.Item], grader: str, policy: str) -> set[str]:
        return {it.item_id for it in sub if T.event(it, grader, policy) == 1}

    robust_rows = []
    for arm, sub in by_arm(finqa).items():
        for subset, s in (("all", sub), ("without_gold_noise", [it for it in sub if it.item_id not in noisy])):
            b = T.policy_bounds(s, "supported")
            r_a = rescue_set(s, "supported", "s8b_tieA")
            robust_rows.append({
                "arm": arm, "subset": subset, "n": len(s),
                "rescue_jaccard_tieA_vs_tieB": round(jaccard(r_a, rescue_set(s, "supported", "s8b_tieB")), 3),
                "rescue_jaccard_supported_vs_value": round(jaccard(r_a, rescue_set(s, "value", "s8b_tieA")), 3),
                "rescue_lo": b["rescue_lo"], "rescue_hi": b["rescue_hi"], "net_lo": b["net_lo"], "net_hi": b["net_hi"],
                "net_sign_identified": b["net_lo"] > 0 or b["net_hi"] < 0,
            })
    n_items = len(audit)
    classes = dict(sorted(Counter(audit[i]["mismatch_class"] for i in inconsistent).items()))
    summary = {"finqa_items": n_items, "inconsistent": len(inconsistent),
               "gold_not_self_accepted": sum(not a["gold_self_accepted"] for a in audit.values()),
               "no_executed_value": sum(a["program_consistent"] is None for a in audit.values()),
               "gold_noise_items": len(noisy),
               "mismatch_classes": dict(classes), "by_arm": arm_rows, "robustness": robust_rows}
    write_csv(args.out_dir / "gold_consistency_by_arm.csv", arm_rows)
    write_csv(args.out_dir / "inconsistent_items.csv", item_rows)
    write_csv(args.out_dir / "robustness_without_gold_noise.csv", robust_rows)
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    L = ["# E7: public gold noise on Stage A FinQA items (zero API calls, exploratory)", "",
         "An item's gold is *program-inconsistent* when the value its annotated FinQA program executes to is graded "
         "wrong against its gold string by the frozen grader (`confab/targets.py: gold_audit`; plain, x100 with %, "
         "or with %). A model that runs the annotated program exactly is graded wrong on such items.", "",
         f"- {len(inconsistent)} of {n_items} Stage A FinQA items ({len(inconsistent) / n_items:.1%}) are "
         f"program-inconsistent: {dict(classes)}.",
         f"- Gold not accepted as its own answer: {summary['gold_not_self_accepted']}; no executed value: "
         f"{summary['no_executed_value']}.", "",
         "Arms share the same items, so the rows below are not independent.", ""]
    L += _md_table(["Grader", "Arm", "Inconsistent", "Rescues (on inc.)", "Harms (on inc.)", "Both wrong on inc.",
                    "Persona answers wrong but = program"],
                   [[r["grader"], r["arm"], f"{r['inconsistent']} ({r['inconsistent_share']:.1%})",
                     f"{r['rescues']} ({r['rescues_on_inconsistent']})", f"{r['harms']} ({r['harms_on_inconsistent']})",
                     r["both_wrong_on_inconsistent"],
                     f"{r['persona_answers_wrong_but_matching_program']} / {r['persona_answers_on_inconsistent']}"]
                    for r in arm_rows])
    L += ["", f"## Fragility with the {len(noisy)} gold-noise items removed (program-inconsistent or not "
          "self-accepted; supported grader)", ""]
    L += _md_table(["Arm", "Subset", "n", "Rescue overlap tie A vs B", "Rescue overlap supported vs value",
                    "Rescue bounds", "Net bounds", "Net sign identified"],
                   [[r["arm"], r["subset"], r["n"], f"{r['rescue_jaccard_tieA_vs_tieB']:.2f}",
                     f"{r['rescue_jaccard_supported_vs_value']:.2f}", f"[{r['rescue_lo']}, {r['rescue_hi']}]",
                     f"[{r['net_lo']:+d}, {r['net_hi']:+d}]", "yes" if r["net_sign_identified"] else "no"]
                    for r in robust_rows])
    (args.out_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_manifest(args, _input_files(args) + [dev_json])
    print(f"wrote {args.out_dir}")
    return 0


# ---------------------------------------------------------------------------- E4b
E4B_CONTRASTS = (("definition", "value/tieA", "supported/tieA"),
                 ("policy", "supported/tieA", "supported/tieB"),
                 ("both", "value/tieA", "supported/tieB"))


def run_e4b(args: argparse.Namespace) -> int:
    """Does a comparison's estimate move between targets by more than its sampling error?

    For each arm and E4 comparison, the estimate is computed under two targets on the
    SAME filing-clustered resample; the interval of the difference is narrow because
    the targets share most items. A conclusion change (H4) near the significance
    threshold can be sampling noise; a difference interval that excludes 0 cannot.
    """
    from confab.gating import LogisticGate, gate_feature_vector, _predict_logistic

    prepare_out_dir(args.out_dir)
    items = build_items(args)
    gate = LogisticGate.load(REPO / "configs" / "gate_v7_frozen.json")
    out_rows = []
    for arm, sub in by_arm(items).items():
        n = len(sub)
        clusters = [it.cluster for it in sub]
        conf = [it.context.get("conflict") or {} for it in sub]
        dec = [gate.decide(c) for c in conf]
        gate_set = [int(d["escalate"]) for d in dec]
        hard_set = [int(d["hard_rule_fired"]) for d in dec]
        fv = [gate_feature_vector(c) for c in conf]
        gate_score = [_predict_logistic(gate.rescue_model, x) - gate.kappa * _predict_logistic(gate.harm_model, x)
                      for x in fv]
        sig = {name: [fn(it.features) for it in sub] for name, fn in SIGNALS.items()}
        m_h, m_g = sum(hard_set), sum(gate_set)
        per_target = {}
        for g, p in E4_TARGETS:
            tname = f"{g}/{p.replace('s8b_', '')}"
            v = [T.event(it, g, p) or 0 for it in sub]
            per_target[tname] = {
                "v": v, "yr": [int(x == 1) for x in v], "srr": _cross_fit_srr(sub, v, args.seed),
                "ya": [int(bool(T.judge(it, g, "answer_a"))) for it in sub],
                "yb": [int(bool(T.judge(it, g, "answer_b"))) for it in sub],
                "yf": [int(bool(T.judge(it, g, "final_answer"))) for it in sub],
            }

        def stat(cname: str, t: dict, idx: Sequence[int]) -> float | None:
            v, k = t["v"], len(idx)
            if cname == "c1_hard_rules_vs_learned_gate":
                return 100 * (sum(v[i] for i in idx if hard_set[i])
                              - net_at_rate([(gate_score[i], v[i]) for i in idx], m_h / n * k)) / k
            if cname == "c2_conflict_vs_confidence":
                return _auroc_diff(t["yr"], sig["legacy_conflict_score"], sig["low_confidence_min"], idx)
            if cname == "c3_evidence_overlap_vs_confidence":
                return _auroc_diff(t["yr"], sig["low_evidence_overlap"], sig["low_confidence_min"], idx)
            if cname == "c4_srr_vs_confab_gate":
                return 100 * (net_at_rate([(t["srr"][i], v[i]) for i in idx], m_g / n * k)
                              - sum(v[i] for i in idx if gate_set[i])) / k
            if cname == "c5_confab_gate_vs_random":
                return 100 * (sum(v[i] for i in idx if gate_set[i]) - m_g / n * sum(v[i] for i in idx)) / k
            return 100 * (sum(t["yf"][i] for i in idx)
                          - max(sum(t["ya"][i] for i in idx), sum(t["yb"][i] for i in idx))) / k

        for cname, _ in COMPARISONS:
            for label, t1, t2 in E4B_CONTRASTS:
                def diff(idx: Sequence[int], c=cname, a=t1, b=t2) -> float | None:
                    x, y = stat(c, per_target[a], idx), stat(c, per_target[b], idx)
                    return None if x is None or y is None else x - y
                full = list(range(n))
                est = diff(full)
                if est is None:
                    continue
                bs = cluster_bootstrap(n, diff, clusters=clusters, n_boot=args.n_boot, seed=args.seed)
                out_rows.append({"arm": arm, "comparison": cname, "contrast": label, "target_1": t1, "target_2": t2,
                                 "estimate_1": round(stat(cname, per_target[t1], full), 3),
                                 "estimate_2": round(stat(cname, per_target[t2], full), 3),
                                 "difference": round(est, 3), "ci_low": round(bs["ci_low"], 3),
                                 "ci_high": round(bs["ci_high"], 3), "p": bs["p_two_sided"],
                                 "excludes_zero": bs["ci_low"] > 0 or bs["ci_high"] < 0})
    _holm_annotate(out_rows)
    write_csv(args.out_dir / "target_differences.csv", out_rows)
    n_ex = sum(r["excludes_zero"] for r in out_rows)
    n_holm = sum(bool(r["holm_reject"]) for r in out_rows)
    by_contrast = {c: sum(1 for r in out_rows if r["contrast"] == c and r["holm_reject"]) for c, _, _ in E4B_CONTRASTS}
    summary = {"differences": len(out_rows), "ci_excludes_zero": n_ex, "holm_reject_all": n_holm,
               "holm_reject_by_contrast": by_contrast}
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    L = ["# E4b: do comparisons move between targets by more than sampling error? (zero API calls)", "",
         "Each row: one E4 comparison in one arm, estimated under two targets on the same filing-clustered "
         "bootstrap resample; the interval is for the difference. Holm is applied over all rows of the table. "
         "Contrasts: `definition` = value vs supported (tie -> A); `policy` = tie -> A vs tie -> B (supported); "
         "`both` = value/tie -> A vs supported/tie -> B.", "",
         f"- {n_ex} of {len(out_rows)} differences have a 95% interval that excludes 0; {n_holm} survive Holm "
         f"(definition {by_contrast['definition']}, policy {by_contrast['policy']}, both {by_contrast['both']}).", ""]
    L += _md_table(["Arm", "Comparison", "Contrast", "Estimates (target 1 / target 2)", "Difference [95% CI]", "Holm p"],
                   [[r["arm"], r["comparison"], r["contrast"], f"{r['estimate_1']:+.3f} / {r['estimate_2']:+.3f}",
                     f"{r['difference']:+.3f} [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]"
                     + (" **" if r["holm_reject"] else ""), f"{r['holm_p']:.3f}"] for r in out_rows])
    (args.out_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_manifest(args, _input_files(args) + [REPO / "configs" / "gate_v7_frozen.json"])
    print(f"wrote {args.out_dir}")
    return 0


ANALYSES: dict[str, Any] = {"e1": run_e1, "e2": run_e2, "e3": run_e3, "e4": run_e4, "e4b": run_e4b,
                            "e5": run_e5, "e6": run_e6, "e7": run_e7}



def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--analysis", default="e0", choices=["e0", *sorted(ANALYSES)])
    ap.add_argument("--stage_a_dir", type=Path, required=True)
    ap.add_argument("--out_dir", type=Path, required=True)
    ap.add_argument("--n_boot", type=int, default=2000)
    ap.add_argument("--n_sim", type=int, default=2000, help="Monte Carlo draws (e3)")
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--financebench_csv", type=Path, default=None,
                    help="doc_name per item for clustered bootstrap (default: <workspace>/data/derived/financebench_sample_150.csv)")
    args = ap.parse_args()
    if args.analysis == "e0":
        return run_e0(args)
    return ANALYSES[args.analysis](args)


if __name__ == "__main__":
    sys.exit(main())
