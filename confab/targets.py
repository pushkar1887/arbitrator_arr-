"""Escalation targets as functions of a grader g and a baseline policy pi.

An item has two persona answers (``answer_a``, ``answer_b``), the answer the
non-escalating baseline would emit, s = pi(a, b), and the escalated answer f
(``final_answer``). With Y_g the correctness judgment of grader g,

    R = (1 - Y_g(s)) * Y_g(f)      rescue
    H = Y_g(s) * (1 - Y_g(f))      harm

Everything in CONFAB_MASTER.md section 4.4 is computed here:

- ``event``, ``counts``: R/H for any (g, pi).
- ``policy_bounds``: Proposition 2. Sharp bounds on rescue, harm and net-value
  counts over every policy that agrees with a reference policy except on a set of
  admissible choices per item (by default: either answer on the S8b tie rows).
- ``decompose``: Proposition 3. Repair (both personas wrong, f right) and override
  (both right, f wrong) events are identical under every policy; all policy
  dependence lives in split items ("selection" events).
- ``headroom``: the identity measured gain = selection headroom + gain over the
  oracle selector.

Graders wrap the frozen evaluator (``confab/evaluators.py``, v3.2) without
modifying it: a grader is an evaluation *family* (the stored v3.2 judgments, or a
re-grade under a named variant) plus a *rule* that reads one eval dict.
Selectors read only gold-free fields (answer fields, plus the evidence-support
layer, which depends on answer, evidence and question but never on the gold).

Stdlib only and deterministic.
"""
from __future__ import annotations

import hashlib
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Iterator, Mapping, Sequence

ANSWER_KEYS = ("answer_a", "answer_b", "final_answer")
PERSONAS = ("answer_a", "answer_b")
TIE_RULE = "answer_a_default"
EVIDENCE_RULES = {"non_abstaining", "schema_valid", "evidence_supported"}


# --------------------------------------------------------------------------- items
@dataclass
class Item:
    """One exhaustive row: both persona answers, the escalated answer, all judged.

    ``evals[family][key]`` is the eval dict of answer ``key`` under evaluation
    family ``family`` ("v3.2" = the stored, frozen judgments). ``frozen_source`` and
    ``frozen_rule`` are the S8b selector's logged choice and the rule that fired.
    ``context`` keeps gold, question and evidence for re-grading; selectors never
    read it.
    """

    item_id: str
    arm: str
    cluster: str
    answers: Mapping[str, dict]
    evals: dict[str, dict[str, dict]]
    frozen_source: str
    frozen_rule: str
    features: Mapping[str, Any] = field(default_factory=dict)
    context: Mapping[str, Any] = field(default_factory=dict)

    @property
    def is_tie(self) -> bool:
        return self.frozen_rule == TIE_RULE


def item_from_output(row: Mapping[str, Any], arm: str, cluster: str) -> Item:
    """Build an Item from one exhaustive output row (any run, not only Stage A).

    The frozen choice is recomputed with the gold-free S8b reproduction used to build
    the Stage A counterfactual tables (``counterfactuals.select_baseline_source``).
    """
    from confab.counterfactuals import select_baseline_source

    source, rule = select_baseline_source(dict(row))
    return Item(
        item_id=str(row.get("instance_id")), arm=arm, cluster=cluster,
        answers={k: row.get(k) for k in ANSWER_KEYS},
        evals={"v3.2": {"answer_a": row.get("answer_a_eval"), "answer_b": row.get("answer_b_eval"),
                        "final_answer": row.get("final_eval")}},
        frozen_source=source, frozen_rule=rule,
        features=persona_logprobs(row),
        context={"gold": row.get("gold_answer", ""), "question": row.get("question", ""),
                 "evidence": evidence_items(row)},
    )


def persona_logprobs(row: Mapping[str, Any]) -> dict[str, float | None]:
    """Mean token log-probability over each persona's ``answer`` string (R1 amendment).

    The arbitrated runner logs the persona calls first, A then B, both with role
    ``answerer``. Rows without log-probabilities (all June and Stage A rows) give None.
    """
    calls = [c for c in (row.get("calls") or []) if isinstance(c, Mapping)]
    persona = [c for c in calls[:2] if c.get("role") == "answerer"]
    out: dict[str, float | None] = {"lp_answer_a": None, "lp_answer_b": None}
    if len(persona) != 2:
        return out
    for key, call in zip(("lp_answer_a", "lp_answer_b"), persona):
        lp = call.get("logprobs") if isinstance(call.get("logprobs"), Mapping) else None
        if lp and lp.get("answer_mean") is not None:
            out[key] = float(lp["answer_mean"])
    return out


# ------------------------------------------------------------------------- graders
def _flag_ok(value: Any) -> bool:
    """Unit/period checks veto only on an explicit False (None = not applicable)."""
    return value is not False


def _rule_value(ev: dict) -> bool | None:
    v = ev.get("value_correct")
    return None if v is None else bool(v)


def _rule_supported(ev: dict) -> bool | None:
    v = ev.get("supported_correct")
    return None if v is None else bool(v)


def _rule_answer(ev: dict) -> bool | None:
    """Value, unit and period right; no evidence requirement."""
    v = ev.get("value_correct")
    if v is None:
        return None
    return bool(v) and _flag_ok(ev.get("unit_correct")) and _flag_ok(ev.get("year_correct"))


@dataclass(frozen=True)
class Grader:
    name: str
    family: str
    rule: Callable[[dict], bool | None]
    description: str


GRADERS: dict[str, Grader] = {
    g.name: g
    for g in (
        Grader("value", "v3.2", _rule_value, "value only (v3.2 value check)"),
        Grader("answer", "v3.2", _rule_answer, "value + unit + period, no evidence requirement"),
        Grader("supported", "v3.2", _rule_supported, "frozen v3.2 supported correctness"),
        Grader("supported_no_fallback", "no_fallback", _rule_supported,
               "v3.2 supported, any-number fallback (evaluators.py:165) disabled"),
        Grader("supported_strict", "strict", _rule_supported,
               "v3.2 supported, value judged on the final reported number only"),
        Grader("value_strict", "strict", _rule_value, "value only, final reported number only"),
    )
}


def judge(item: Item, grader: Grader | str, key: str) -> bool | None:
    g = GRADERS[grader] if isinstance(grader, str) else grader
    family = item.evals.get(g.family)
    if family is None:
        raise KeyError(f"item {item.item_id} has no '{g.family}' evaluations; re-grade first")
    ev = family.get(key)
    return None if not isinstance(ev, dict) else g.rule(ev)


def check_vector(ev: dict) -> dict[str, bool]:
    """The five checks whose conjunction is v3.2 supported correctness.

    ``calc`` is recovered exactly: v3.2 blocks on a calculation inconsistency only
    when the other four checks pass, so calc fails iff those pass but supported does not.
    """
    value = bool(ev.get("value_correct"))
    unit = _flag_ok(ev.get("unit_correct"))
    period = _flag_ok(ev.get("year_correct"))
    evidence = bool(ev.get("evidence_supported"))
    calc = not (value and unit and period and evidence and not bool(ev.get("supported_correct")))
    return {"value": value, "unit": unit, "period": period, "evidence": evidence, "calc": calc}


# ------------------------------------------------------------------- re-grading
def evidence_items(row: Mapping[str, Any]) -> tuple[list[dict[str, str]], set[str]]:
    """Same evidence extraction as scripts/evaluate_confab_outputs.py (Stage A re-score)."""
    evidence = row.get("evidence") if isinstance(row.get("evidence"), list) else []
    texts: list[dict[str, str]] = []
    ids: set[str] = set()
    for idx, item in enumerate(evidence, start=1):
        if not isinstance(item, dict):
            continue
        evidence_id = str(item.get("evidence_id") or item.get("id") or f"e{idx}")
        ids.add(evidence_id)
        texts.append({"evidence_id": evidence_id, "text": str(item.get("text") or "")})
    return texts, ids


EVAL_VARIANTS = ("v3.2", "no_fallback", "strict")


@contextmanager
def evaluator_variant(variant: str) -> Iterator[None]:
    """Temporarily switch the frozen evaluator to a named variant (module is not edited).

    - ``v3.2``: unchanged.
    - ``no_fallback``: the any-number disjunct ``automatic_value_correct``
      (evaluators.py:165) never fires.
    - ``strict``: additionally, the legacy text match is off and the value is read
      from the declared ``normalized_value`` (with its unit/scale) only; when the
      answer declares none, only the first amount in the answer text counts.

    Not thread-safe: it patches module globals for the duration of the block.
    """
    if variant not in EVAL_VARIANTS:
        raise ValueError(f"unknown evaluator variant {variant!r}")
    import confab.evaluators as ev

    saved = (ev.automatic_value_correct, ev.best_numeric_match, ev._pred_value_candidates)
    original_candidates = saved[2]

    def _first_candidate_only(record: Any) -> list:
        cands = original_candidates(record)
        return cands[:1]

    try:
        if variant in ("no_fallback", "strict"):
            ev.automatic_value_correct = lambda *a, **k: False
        if variant == "strict":
            ev.best_numeric_match = lambda *a, **k: (False, None, None)
            ev._pred_value_candidates = _first_candidate_only
        yield
    finally:
        ev.automatic_value_correct, ev.best_numeric_match, ev._pred_value_candidates = saved


def regrade(item: Item, variant: str) -> dict[str, dict]:
    """Eval dicts of all three answers under an evaluator variant (same call as Stage A)."""
    from confab.evaluators import evaluate_financial_answer
    from confab.schemas import to_dict

    texts, ids = item.context["evidence"]
    gold, question = str(item.context["gold"]), str(item.context["question"])
    out: dict[str, dict] = {}
    with evaluator_variant(variant):
        for key in ANSWER_KEYS:
            answer = item.answers.get(key)
            if isinstance(answer, dict):
                out[key] = to_dict(evaluate_financial_answer(answer, gold, question, texts, ids))
    return out


# --------------------------------------------------------------------- gold audit
def _plain(x: float) -> str:
    """Fixed-point text of a number: no exponent, no trailing zeros."""
    text = format(float(x), "f").rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def gold_audit(question: str, gold: str, executed: float | None) -> dict[str, Any]:
    """How the frozen grader treats an item's own gold (zero API calls).

    - ``gold_self_accepted``: the gold string, given as the answer, passes the
      ``answer`` rule (value, unit and period), and so does its canonical form when
      the gold is only a number (no "$" or commas, a leading zero, "%" kept). When it
      does not, the correct value written normally cannot be graded correct. Example:
      the frozen grader reads the gold ".385" as 385, so it accepts "385" and rejects
      "0.385". ``self_accept_failure`` names the failing check: ``empty_gold``,
      ``gold_rejected_as_written`` or ``canonical_form_rejected``.
    - ``program_consistent``: the value the annotated program executes to (FinQA
      ``exe_ans``) passes the ``answer`` rule against the gold string in at least one
      rendering: plain, times 100 with "%", or with "%". A currency or share unit in
      the gold is passed as the answer's unit. ``None`` when there is no executed
      value or no gold string. ``False`` means that a model which runs the annotated
      program exactly is graded wrong: the gold string and the program disagree.
    - ``mismatch_class`` (only when ``program_consistent`` is False), descriptive:
      ``unit_or_format`` (same number, rejected on unit or format), ``sign_flip``,
      ``power_of_ten`` (the same digits at another scale), ``different_value``, or
      ``gold_not_a_number``.
    """
    from confab.evaluators import evaluate_financial_answer
    from confab.finance import infer_unit

    def accepted(answer: dict[str, Any]) -> bool:
        ev = evaluate_financial_answer(answer, gold, question, [])
        return bool(ev.value_correct) and _flag_ok(ev.unit_correct) and _flag_ok(ev.year_correct)

    gold = str(gold or "")
    unit = infer_unit(gold) if gold.strip() else None
    extra = {"unit": unit} if unit and unit != "percent" else {}
    canonical = _canonical_number(gold)
    if not gold.strip():
        failure = "empty_gold"
    elif not accepted({"answer": gold}):
        failure = "gold_rejected_as_written"
    elif canonical is not None and not accepted({"answer": canonical, **extra}):
        failure = "canonical_form_rejected"
    else:
        failure = None
    out: dict[str, Any] = {"gold_unit": unit, "gold_self_accepted": failure is None, "self_accept_failure": failure,
                           "program_consistent": None, "mismatch_class": None}
    if executed is not None and gold.strip():
        renders = (_plain(round(executed, 6)), _plain(round(executed * 100, 4)) + "%", _plain(round(executed, 4)) + "%")
        out["program_consistent"] = any(accepted({"answer": r, **extra}) for r in renders)
        if not out["program_consistent"]:
            out["mismatch_class"] = _mismatch_class(gold, float(executed))
    return out


def _canonical_number(gold: str) -> str | None:
    """'0.385' for '.385', '-11.9%' for '-11.9 %', '1723732.78' for '$ 1,723,732.78'; None if not only a number."""
    import re

    m = re.fullmatch(r"\s*(-?)\s*\$?\s*(-?)\s*(\d[\d,]*\.?\d*|\.\d+)\s*(%?)\s*", gold)
    if not m:
        return None
    sign = "-" if (m.group(1) or m.group(2)) else ""
    return sign + _plain(float(m.group(3).replace(",", ""))) + m.group(4)


def _mismatch_class(gold: str, executed: float) -> str:
    import re

    m = re.search(r"-?(?:\d[\d,]*\.?\d*|\.\d+)", gold.replace("$", "").replace(" ", ""))
    if not m:
        return "gold_not_a_number"
    g = float(m.group().replace(",", ""))

    def close(x: float) -> bool:
        return abs(g - x) <= 0.01 * max(abs(g), 1e-9)

    if close(executed) or close(executed * 100):
        return "unit_or_format"
    if close(-executed) or close(-executed * 100):
        return "sign_flip"
    if any(close(executed * 10 ** k) for k in range(-6, 7) if k not in (0, 2)):
        return "power_of_ten"
    return "different_value"


# ----------------------------------------------------------------------- policies
def _num(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _tie_choice(item: Item, seed: int) -> str:
    h = hashlib.sha256(f"{seed}|{item.arm}|{item.item_id}".encode()).digest()
    return "answer_a" if h[0] % 2 == 0 else "answer_b"


def _after_evidence_rules(item: Item, keyfn: Callable[[Item, str], tuple]) -> str:
    """S8b rules 0-2 as logged; then prefer the persona with the larger ``keyfn``.

    Rules 0-2 (non-abstaining, schema-valid, evidence-supported) are kept as the
    frozen selector applied them; the new key is inserted before the confidence
    rule, and the frozen choice (confidence, then answer A) breaks remaining ties.
    """
    if item.frozen_rule in EVIDENCE_RULES:
        return item.frozen_source
    ka, kb = keyfn(item, "answer_a"), keyfn(item, "answer_b")
    if ka != kb:
        return "answer_a" if ka > kb else "answer_b"
    return item.frozen_source


def _s8b_logprob(item: Item, g: "Grader") -> str:
    """Registered in Amendment 1 (prereg-v1.1): S8b with the persona's mean answer-span
    token log-probability in place of verbalized confidence.

    Rules 0-2 (non-abstaining, schema-valid, evidence-supported) as logged; then the
    higher log-probability; exact equality -> answer A. If either persona lacks a
    log-probability, the frozen choice stands (so June rows are unchanged).
    """
    if item.frozen_rule in EVIDENCE_RULES:
        return item.frozen_source
    la, lb = item.features.get("lp_answer_a"), item.features.get("lp_answer_b")
    if la is None or lb is None:
        return item.frozen_source
    if la != lb:
        return "answer_a" if la > lb else "answer_b"
    return "answer_a"


def _evidence_key(item: Item, src: str) -> tuple:
    ev = item.evals["v3.2"].get(src) or {}
    ans = item.answers.get(src) or {}
    # gold-free: claim coverage comes from the evidence-support layer
    return (round(_num(ev.get("evidence_claim_coverage")), 6), round(_num(ans.get("operand_source_quote_rate")), 6))


def _calc_key(item: Item, src: str) -> tuple:
    ans = item.answers.get(src) or {}
    consistent = ans.get("calculation_consistent")
    return (1 if consistent is True else 0, round(_num(ans.get("operand_source_quote_rate")), 6))


@dataclass(frozen=True)
class Policy:
    name: str
    choose: Callable[[Item, Grader], str]
    uses_truth: bool
    description: str


def _oracle(item: Item, g: Grader) -> str:
    ya, yb = judge(item, g, "answer_a"), judge(item, g, "answer_b")
    if ya is True and yb is not True:
        return "answer_a"
    if yb is True and ya is not True:
        return "answer_b"
    return item.frozen_source


def _anti_oracle(item: Item, g: Grader) -> str:
    ya, yb = judge(item, g, "answer_a"), judge(item, g, "answer_b")
    if ya is False and yb is not False:
        return "answer_a"
    if yb is False and ya is not False:
        return "answer_b"
    return item.frozen_source


POLICIES: dict[str, Policy] = {
    p.name: p
    for p in (
        Policy("s8b_tieA", lambda it, g: it.frozen_source, False, "frozen S8b, tie -> A (as logged)"),
        Policy("s8b_tieB", lambda it, g: "answer_b" if it.is_tie else it.frozen_source, False,
               "frozen S8b, tie -> B"),
        Policy("s8b_tie_random", lambda it, g: _tie_choice(it, 13) if it.is_tie else it.frozen_source, False,
               "frozen S8b, tie -> seeded coin (seed 13)"),
        Policy("evidence_first", lambda it, g: _after_evidence_rules(it, _evidence_key), False,
               "S8b rules 0-2, then higher evidence claim coverage, then operand quote rate"),
        Policy("calc_first", lambda it, g: _after_evidence_rules(it, _calc_key), False,
               "S8b rules 0-2, then calculation-consistent, then operand quote rate"),
        Policy("s8b_logprob", _s8b_logprob, False,
               "S8b rules 0-2, then higher answer-span mean token log-probability, then A (Amendment 1)"),
        Policy("oracle", _oracle, True, "a correct persona answer whenever one exists (upper bound)"),
        Policy("anti_oracle", _anti_oracle, True, "a wrong persona answer whenever one exists (lower bound)"),
    )
}


def choose(item: Item, policy: Policy | str, grader: Grader | str) -> str:
    p = POLICIES[policy] if isinstance(policy, str) else policy
    g = GRADERS[grader] if isinstance(grader, str) else grader
    return p.choose(item, g)


# ------------------------------------------------------------------------- events
def event_for_source(item: Item, grader: Grader | str, source: str) -> int | None:
    """+1 rescue, -1 harm, 0 neutral, None if a judgment is missing."""
    yb, yf = judge(item, grader, source), judge(item, grader, "final_answer")
    if yb is None or yf is None:
        return None
    return int(yf) - int(yb)


def event(item: Item, grader: Grader | str, policy: Policy | str) -> int | None:
    return event_for_source(item, grader, choose(item, policy, grader))


def counts(items: Sequence[Item], grader: Grader | str, policy: Policy | str) -> dict[str, Any]:
    rescues, harms, missing = set(), set(), 0
    correct_base = correct_final = n = 0
    for it in items:
        src = choose(it, policy, grader)
        yb, yf = judge(it, grader, src), judge(it, grader, "final_answer")
        if yb is None or yf is None:
            missing += 1
            continue
        n += 1
        correct_base += int(yb)
        correct_final += int(yf)
        if yf and not yb:
            rescues.add(it.item_id)
        elif yb and not yf:
            harms.add(it.item_id)
    return {"n": n, "missing": missing, "rescue": len(rescues), "harm": len(harms),
            "net": len(rescues) - len(harms), "rescue_ids": rescues, "harm_ids": harms,
            "acc_baseline": correct_base / n if n else float("nan"),
            "acc_final": correct_final / n if n else float("nan")}


# ------------------------------------------------------------------------- bounds
def tie_choices(item: Item) -> tuple[str, ...]:
    """Default admissible class (Prop. 2): either persona on tie rows, frozen elsewhere."""
    return PERSONAS if item.is_tie else (item.frozen_source,)


def policy_bounds(
    items: Sequence[Item],
    grader: Grader | str,
    admissible: Callable[[Item], Sequence[str]] = tie_choices,
) -> dict[str, Any]:
    """Proposition 2: sharp bounds over every policy choosing from ``admissible(item)``.

    Each bound is sharp on its own (rescue-min and harm-min need not be reached by
    the same policy). Every integer in between is attained by switching items one
    at a time. Also returns the exact distribution summary of a fair coin on every
    item with more than one admissible choice (two-choice items only).
    """
    r_lo = r_hi = h_lo = h_hi = d_lo = d_hi = 0
    coin_mean = coin_var = 0.0
    n_free = n_sensitive = 0
    for it in items:
        opts = list(dict.fromkeys(admissible(it)))
        evs = [event_for_source(it, grader, s) for s in opts]
        if any(e is None for e in evs):
            continue
        rs = [1 if e == 1 else 0 for e in evs]
        hs = [1 if e == -1 else 0 for e in evs]
        r_lo += min(rs); r_hi += max(rs)
        h_lo += min(hs); h_hi += max(hs)
        d_lo += min(evs); d_hi += max(evs)
        if len(opts) > 1:
            n_free += 1
            n_sensitive += int(len(set(evs)) > 1)
            m = sum(rs) / len(rs)
            coin_mean += m
            coin_var += m * (1 - m)
        else:
            coin_mean += rs[0]
    return {
        "rescue_lo": r_lo, "rescue_hi": r_hi, "harm_lo": h_lo, "harm_hi": h_hi,
        "net_lo": d_lo, "net_hi": d_hi,
        "sign_identified": d_lo > 0 or d_hi < 0,
        "free_items": n_free, "policy_sensitive_items": n_sensitive,
        "coin_rescue_mean": coin_mean, "coin_rescue_sd": coin_var ** 0.5,
    }


# ------------------------------------------------------------------ decomposition
def persona_state(item: Item, grader: Grader | str) -> str | None:
    ya, yb = judge(item, grader, "answer_a"), judge(item, grader, "answer_b")
    if ya is None or yb is None:
        return None
    if ya and yb:
        return "both_right"
    if not ya and not yb:
        return "both_wrong"
    return "split"


def decompose(items: Sequence[Item], grader: Grader | str, policy: Policy | str) -> dict[str, int]:
    """Proposition 3: repair / override events are policy-invariant; selection events are not."""
    c: Counter = Counter()
    for it in items:
        state = persona_state(it, grader)
        e = event(it, grader, policy)
        if state is None or e is None:
            c["missing"] += 1
            continue
        c[state] += 1
        if e == 1:
            c["repair" if state == "both_wrong" else "selection_rescue"] += 1
        elif e == -1:
            c["override" if state == "both_right" else "selection_harm"] += 1
    for k in ("both_wrong", "both_right", "split", "repair", "override", "selection_rescue", "selection_harm", "missing"):
        c.setdefault(k, 0)
    return dict(c)


def headroom(items: Sequence[Item], grader: Grader | str, policy: Policy | str) -> dict[str, float]:
    """measured gain = selection headroom + gain over the oracle selector (fractions of n)."""
    base = counts(items, grader, policy)
    orc = counts(items, grader, "oracle")
    n = base["n"]
    acc_f, acc_b, acc_o = base["acc_final"], base["acc_baseline"], orc["acc_baseline"]
    return {"n": n, "acc_final": acc_f, "acc_policy": acc_b, "acc_oracle": acc_o,
            "measured_gain": acc_f - acc_b, "selection_headroom": acc_o - acc_b,
            "gain_over_oracle": acc_f - acc_o}


def mechanism(base_eval: dict, final_eval: dict, kind: str) -> tuple[str, ...]:
    """Checks that flipped for a supported-grader event.

    For a rescue: the checks the baseline failed (the escalated answer passes all).
    For a harm: the checks the escalated answer failed.
    """
    failing = check_vector(base_eval if kind == "rescue" else final_eval)
    return tuple(k for k, ok in failing.items() if not ok)


def mechanism_class(flipped: Iterable[str]) -> str:
    f = set(flipped)
    if "value" in f:
        return "value"
    if f == {"evidence"}:
        return "evidence_only"
    if f <= {"unit", "period"} and f:
        return "unit_or_period"
    if f == {"calc"}:
        return "calc_only"
    return "other_non_value" if f else "none"
