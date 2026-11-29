import copy
import itertools
import random
import unittest

from confab import targets as T
from confab.fragility import (
    auroc,
    cluster_bootstrap,
    matrix_correct_joint,
    neyman_allocation,
    rogan_gladen,
    sign_test_discordant_needed,
    sign_test_min_detectable_psi,
)


def _ev(correct, *, value=None, evidence=True, coverage=1.0):
    value = correct if value is None else value
    return {"value_correct": value, "supported_correct": correct, "unit_correct": True,
            "year_correct": None, "evidence_supported": evidence, "evidence_claim_coverage": coverage}


def _item(iid, ya, yb, yf, rule="answer_a_default", source="answer_a", **kw):
    answers = {k: {"confidence": 0.9, "calculation_consistent": kw.get(f"calc_{k}", None),
                   "operand_source_quote_rate": kw.get(f"quote_{k}", 1.0)} for k in T.ANSWER_KEYS}
    evals = {"answer_a": _ev(ya, coverage=kw.get("cov_a", 1.0)),
             "answer_b": _ev(yb, coverage=kw.get("cov_b", 1.0)),
             "final_answer": _ev(yf)}
    return T.Item(item_id=iid, arm="toy", cluster=kw.get("cluster", iid), answers=answers,
                  evals={"v3.2": evals}, frozen_source=source, frozen_rule=rule)


def _random_items(seed, n=300):
    rng = random.Random(seed)
    items = []
    for i in range(n):
        ya, yb, yf = (rng.random() < 0.6 for _ in range(3))
        tie = rng.random() < 0.7
        rule = "answer_a_default" if tie else rng.choice(["confidence", "evidence_supported"])
        source = "answer_a" if tie else rng.choice(["answer_a", "answer_b"])
        items.append(_item(f"i{i}", ya, yb, yf, rule=rule, source=source,
                           cov_a=rng.choice([0.5, 1.0]), cov_b=rng.choice([0.5, 1.0]),
                           calc_answer_a=rng.choice([True, False, None]),
                           calc_answer_b=rng.choice([True, False, None]),
                           cluster=f"d{i // 3}"))
    return items


NON_TRUTH_POLICIES = [p for p, pol in T.POLICIES.items() if not pol.uses_truth]


class BoundsTests(unittest.TestCase):
    def test_hand_example_is_sharp(self):
        items = [
            _item("t1", False, True, True),   # tie: A wrong -> rescue under A; B right -> neutral
            _item("t2", True, False, False),  # tie: harm under A, neutral under B
            _item("t3", False, False, True),  # tie, both wrong: repair under both
            _item("n1", False, True, True, rule="confidence", source="answer_b"),  # fixed neutral
        ]
        b = T.policy_bounds(items, "supported")
        self.assertEqual((b["rescue_lo"], b["rescue_hi"]), (1, 2))
        self.assertEqual((b["harm_lo"], b["harm_hi"]), (0, 1))
        self.assertEqual((b["net_lo"], b["net_hi"]), (0, 2))
        self.assertFalse(b["sign_identified"])
        self.assertEqual(b["policy_sensitive_items"], 2)
        self.assertAlmostEqual(b["coin_rescue_mean"], 1.5)

    def test_p4_bounds_contain_every_tie_policy(self):
        for seed in range(5):
            items = _random_items(seed)
            b = T.policy_bounds(items, "supported")
            for pol in ("s8b_tieA", "s8b_tieB", "s8b_tie_random"):
                c = T.counts(items, "supported", pol)
                self.assertTrue(b["rescue_lo"] <= c["rescue"] <= b["rescue_hi"], pol)
                self.assertTrue(b["harm_lo"] <= c["harm"] <= b["harm_hi"], pol)
                self.assertTrue(b["net_lo"] <= c["net"] <= b["net_hi"], pol)

    def test_bounds_equal_intersection_and_union(self):
        items = _random_items(7)
        a = T.counts(items, "supported", "s8b_tieA")
        bb = T.counts(items, "supported", "s8b_tieB")
        b = T.policy_bounds(items, "supported")
        self.assertEqual(b["rescue_lo"], len(a["rescue_ids"] & bb["rescue_ids"]))
        self.assertEqual(b["rescue_hi"], len(a["rescue_ids"] | bb["rescue_ids"]))
        self.assertEqual(b["harm_lo"], len(a["harm_ids"] & bb["harm_ids"]))
        self.assertEqual(b["harm_hi"], len(a["harm_ids"] | bb["harm_ids"]))

    def test_brute_force_attains_bounds_on_small_case(self):
        items = _random_items(3, n=12)
        free = [i for i, it in enumerate(items) if it.is_tie]
        nets = set()
        for bits in itertools.product((0, 1), repeat=len(free)):
            total = 0
            for i, it in enumerate(items):
                src = it.frozen_source
                if i in free:
                    src = "answer_b" if bits[free.index(i)] else "answer_a"
                total += T.event_for_source(it, "supported", src)
            nets.add(total)
        b = T.policy_bounds(items, "supported")
        self.assertEqual(min(nets), b["net_lo"])
        self.assertEqual(max(nets), b["net_hi"])
        self.assertEqual(nets, set(range(b["net_lo"], b["net_hi"] + 1)))


class DecompositionTests(unittest.TestCase):
    def test_p3_repair_and_override_are_policy_invariant(self):
        for seed in range(5):
            items = _random_items(seed)
            parts = {p: T.decompose(items, "supported", p) for p in T.POLICIES}
            repairs = {d["repair"] for d in parts.values()}
            overrides = {d["override"] for d in parts.values()}
            self.assertEqual(len(repairs), 1, parts)
            self.assertEqual(len(overrides), 1, parts)

    def test_decomposition_adds_up(self):
        items = _random_items(11)
        for p in T.POLICIES:
            d = T.decompose(items, "supported", p)
            c = T.counts(items, "supported", p)
            self.assertEqual(d["repair"] + d["selection_rescue"], c["rescue"])
            self.assertEqual(d["override"] + d["selection_harm"], c["harm"])

    def test_oracle_has_no_selection_rescue(self):
        d = T.decompose(_random_items(2), "supported", "oracle")
        self.assertEqual(d["selection_rescue"], 0)

    def test_headroom_identity(self):
        items = _random_items(5)
        h = T.headroom(items, "supported", "s8b_tieA")
        self.assertAlmostEqual(h["measured_gain"], h["selection_headroom"] + h["gain_over_oracle"])
        self.assertGreaterEqual(h["selection_headroom"], 0.0)


class SelectorTests(unittest.TestCase):
    def test_selectors_never_read_gold_dependent_fields(self):
        items = _random_items(9)
        before = {p: [T.choose(it, p, "supported") for it in items] for p in NON_TRUTH_POLICIES}
        scrambled = copy.deepcopy(items)
        rng = random.Random(1)
        for it in scrambled:
            for ev in it.evals["v3.2"].values():
                for k in ("value_correct", "supported_correct", "unit_correct", "year_correct"):
                    ev[k] = rng.choice([True, False, None])
        after = {p: [T.choose(it, p, "supported") for it in scrambled] for p in NON_TRUTH_POLICIES}
        self.assertEqual(before, after)

    def test_evidence_first_and_calc_first_keep_s8b_rules_0_to_2(self):
        it = _item("x", False, True, True, rule="evidence_supported", source="answer_a",
                   cov_b=1.0, cov_a=0.1, calc_answer_b=True)
        self.assertEqual(T.choose(it, "evidence_first", "supported"), "answer_a")
        self.assertEqual(T.choose(it, "calc_first", "supported"), "answer_a")

    def test_evidence_first_breaks_tie_on_coverage(self):
        it = _item("x", False, True, True, cov_a=0.5, cov_b=1.0)
        self.assertEqual(T.choose(it, "evidence_first", "supported"), "answer_b")
        self.assertEqual(T.choose(it, "s8b_tieA", "supported"), "answer_a")

    def test_calc_first_prefers_consistent(self):
        it = _item("x", False, True, True, calc_answer_a=False, calc_answer_b=True)
        self.assertEqual(T.choose(it, "calc_first", "supported"), "answer_b")

    def test_random_tie_is_deterministic(self):
        items = _random_items(4)
        a = [T.choose(it, "s8b_tie_random", "supported") for it in items]
        b = [T.choose(it, "s8b_tie_random", "supported") for it in items]
        self.assertEqual(a, b)
        self.assertIn("answer_b", a)


class GraderTests(unittest.TestCase):
    def test_check_vector_reproduces_supported(self):
        rng = random.Random(0)
        for _ in range(200):
            ev = {"value_correct": rng.choice([True, False]), "unit_correct": rng.choice([True, False, None]),
                  "year_correct": rng.choice([True, False, None]), "evidence_supported": rng.choice([True, False])}
            pre = ev["value_correct"] and ev["unit_correct"] is not False and ev["year_correct"] is not False \
                and ev["evidence_supported"]
            ev["supported_correct"] = pre and rng.random() < 0.8  # calc may block
            self.assertEqual(all(T.check_vector(ev).values()), ev["supported_correct"])

    def test_mechanism_classes(self):
        base = {"value_correct": True, "unit_correct": True, "year_correct": True,
                "evidence_supported": False, "supported_correct": False}
        final = dict(base, evidence_supported=True, supported_correct=True)
        self.assertEqual(T.mechanism(base, final, "rescue"), ("evidence",))
        self.assertEqual(T.mechanism_class(("evidence",)), "evidence_only")
        self.assertEqual(T.mechanism_class(("value", "evidence")), "value")

    def test_evaluator_variant_patches_and_restores(self):
        import confab.evaluators as ev
        self.assertTrue(ev.automatic_value_correct("7", "7"))
        with T.evaluator_variant("no_fallback"):
            self.assertFalse(ev.automatic_value_correct("7", "7"))
        self.assertTrue(ev.automatic_value_correct("7", "7"))
        with self.assertRaises(RuntimeError):
            with T.evaluator_variant("strict"):
                raise RuntimeError("boom")
        self.assertTrue(ev.automatic_value_correct("7", "7"))
        self.assertEqual(ev.best_numeric_match("7", "7")[0], True)
        with self.assertRaises(ValueError):
            with T.evaluator_variant("nope"):
                pass

    def test_missing_family_raises(self):
        it = _item("x", True, True, True)
        with self.assertRaises(KeyError):
            T.judge(it, "supported_strict", "answer_a")


class FragilityAdditionTests(unittest.TestCase):
    def test_auroc_matches_pairwise_definition(self):
        rng = random.Random(3)
        y = [rng.random() < 0.3 for _ in range(60)]
        s = [rng.choice([0.0, 0.5, 1.0, 2.0]) for _ in range(60)]
        pos = [s[i] for i in range(60) if y[i]]
        neg = [s[i] for i in range(60) if not y[i]]
        brute = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg) / (len(pos) * len(neg))
        self.assertAlmostEqual(auroc(y, s), brute)
        self.assertIsNone(auroc([0, 0], [1, 2]))

    def test_matrix_correction_inverts_forward_model(self):
        true = {"00": 0.30, "01": 0.06, "10": 0.02, "11": 0.62}
        a, b = 0.03, 0.05
        m = {(0, 0): 1 - a, (0, 1): b, (1, 0): a, (1, 1): 1 - b}
        obs = {f"{i}{j}": sum(m[(i, u)] * m[(j, v)] * true[f"{u}{v}"] for u in (0, 1) for v in (0, 1))
               for i in (0, 1) for j in (0, 1)}
        back = matrix_correct_joint(obs, a, b)
        for k in true:
            self.assertAlmostEqual(back[k], true[k], places=12)
        self.assertAlmostEqual(rogan_gladen(0.3 * 0.95 + 0.7 * 0.03, 0.03, 0.05), 0.3, places=12)

    def test_neyman_allocation(self):
        sizes = neyman_allocation([0.07, 0.93], [0.46, 0.07], 160)
        self.assertEqual(sum(sizes), 160)
        self.assertGreater(sizes[1], sizes[0])
        self.assertEqual(sum(neyman_allocation([0.5, 0.5], [0.0, 0.0], 10)), 10)

    def test_power_table_of_section_4_8(self):
        import math
        got = [math.ceil(sign_test_discordant_needed(p)) for p in (0.60, 0.63, 0.67, 0.70, 0.80)]
        self.assertEqual(got, [194, 114, 66, 47, 20])
        self.assertAlmostEqual(sign_test_min_detectable_psi(114), 0.63, places=2)

    def test_cluster_bootstrap_singletons_equal_item_bootstrap(self):
        data = [random.Random(5).random() for _ in range(40)]
        stat = lambda idx: sum(data[i] for i in idx) / len(idx)  # noqa: E731
        a = cluster_bootstrap(40, stat, n_boot=300)
        b = cluster_bootstrap(40, stat, clusters=list(range(40)), n_boot=300)
        self.assertAlmostEqual(a["ci_low"], b["ci_low"])
        self.assertAlmostEqual(a["ci_high"], b["ci_high"])

    def test_cluster_bootstrap_is_wider_with_correlated_clusters(self):
        data = [float(i // 10) for i in range(100)]  # ten perfectly correlated blocks
        stat = lambda idx: sum(data[i] for i in idx) / len(idx)  # noqa: E731
        item = cluster_bootstrap(100, stat, n_boot=500)
        clus = cluster_bootstrap(100, stat, clusters=[i // 10 for i in range(100)], n_boot=500)
        self.assertGreater(clus["ci_high"] - clus["ci_low"], 2 * (item["ci_high"] - item["ci_low"]))


if __name__ == "__main__":
    unittest.main()


class PairedAuditBuilderTests(unittest.TestCase):
    def setUp(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import build_paired_audit
        self.B = build_paired_audit

    def test_stratum_priority(self):
        harm = _item("h", True, True, False, rule="confidence", source="answer_a")
        rescue = _item("r", False, False, True)
        tie_sens = _item("t", False, True, False)  # tie: neutral under A (wrong->wrong), harm under B
        self.assertEqual(self.B.stratum_of(harm), "harm")
        self.assertEqual(self.B.stratum_of(rescue), "rescue")
        self.assertEqual(self.B.stratum_of(tie_sens), "tie_sensitive")

    def test_cards_dedupe_identical_answers_except_sanity_stratum(self):
        import random as _r
        it = _item("x", True, True, True)
        for k in T.ANSWER_KEYS:
            it.answers[k].update({"answer": "5", "normalized_value": 5})
        self.assertEqual(len(self.B.cards_for(it, "neutral", _r.Random(0))), 1)
        self.assertEqual(len(self.B.cards_for(it, "identical_sanity", _r.Random(0))), 3)

    def test_shown_fields_hide_sources_and_reasons(self):
        for hidden in ("selected_source", "arbitration_reason", "rejected_answer_reasons", "confidence"):
            self.assertNotIn(hidden, self.B.SHOWN_FIELDS)
