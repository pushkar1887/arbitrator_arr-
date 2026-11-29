import math
import random
import unittest

from confab.counterfactuals import average_precision
from confab.fragility import (
    JointOutcomes,
    bootstrap_metric_difference,
    dawid_skene_binary,
    jaccard,
    observed_event_rates,
    paired_event,
    stratified_difference_estimate,
    wilson_interval,
)
from confab.significance import holm_bonferroni, mcnemar_exact


class WilsonTests(unittest.TestCase):
    def test_known_values(self):
        lo, hi = wilson_interval(38, 40)
        self.assertAlmostEqual(lo, 0.8350, places=3)
        self.assertAlmostEqual(hi, 0.9862, places=3)
        lo, hi = wilson_interval(11, 15)
        self.assertAlmostEqual(lo, 0.4805, places=3)
        self.assertAlmostEqual(hi, 0.8910, places=3)

    def test_bounds(self):
        self.assertEqual(wilson_interval(0, 10)[0], 0.0)
        self.assertEqual(wilson_interval(10, 10)[1], 1.0)
        with self.assertRaises(ValueError):
            wilson_interval(3, 0)


class EventLabelTests(unittest.TestCase):
    def test_paired_event(self):
        self.assertEqual(paired_event(False, True), "RESCUE")
        self.assertEqual(paired_event(True, False), "HARM")
        self.assertEqual(paired_event(True, True), "NEUTRAL")
        self.assertIsNone(paired_event(None, True))

    def test_jaccard(self):
        self.assertEqual(jaccard([], []), 1.0)
        self.assertAlmostEqual(jaccard({1, 2, 3}, {2, 3, 4}), 0.5)

    def test_perfect_grader_gives_perfect_labels(self):
        joint = JointOutcomes(0.30, 0.05, 0.02, 0.63)
        out = observed_event_rates(joint, 0.0, 0.0)
        self.assertAlmostEqual(out["rescue_precision"], 1.0)
        self.assertAlmostEqual(out["observed_rescue_rate"], 0.05)
        self.assertAlmostEqual(out["harm_precision"], 1.0)

    def test_closed_form_symmetric_error(self):
        # precision = r(1-e)^2 / [r(1-e)^2 + e(1-e)(p00+p11) + e^2 h]
        joint = JointOutcomes(0.30, 0.05, 0.02, 0.63)
        e = 0.025
        out = observed_event_rates(joint, e, e)
        expected = 0.05 * (1 - e) ** 2 / (0.05 * (1 - e) ** 2 + e * (1 - e) * 0.93 + e * e * 0.02)
        self.assertAlmostEqual(out["rescue_precision"], expected, places=12)
        self.assertLess(out["rescue_precision"], 0.70)  # 2.5% answer error -> >30% spurious rescues
        self.assertAlmostEqual(out["answer_label_error"], e)

    def test_identical_pairs_cannot_create_spurious_events(self):
        joint = JointOutcomes(0.30, 0.05, 0.02, 0.63)
        loose = observed_event_rates(joint, 0.05, 0.05)
        tight = observed_event_rates(joint, 0.05, 0.05, identical_00=0.30, identical_11=0.63)
        self.assertGreater(tight["rescue_precision"], loose["rescue_precision"])
        with self.assertRaises(ValueError):
            observed_event_rates(joint, 0.05, 0.05, identical_11=0.70)


class StratifiedEstimatorTests(unittest.TestCase):
    def test_perfect_automatic_labels_recover_truth(self):
        rng = random.Random(0)
        y = [1 if rng.random() < 0.1 else 0 for _ in range(400)]
        strata = {"all": (y, [(v, v) for v in y[:40]])}
        out = stratified_difference_estimate(strata, finite_population=True)
        self.assertAlmostEqual(out["estimate"], sum(y) / len(y), places=12)
        self.assertAlmostEqual(out["se"], 0.0, places=12)

    def test_oversampled_stratum_is_reweighted(self):
        # Automatic label over-calls events: true rate 0.02 in a population of 1000.
        events = [1] * 50            # automatic RESCUE stratum, only 20 of them real
        neutral = [0] * 950          # automatic NEUTRAL stratum, 0 real
        gold_events = [1] * 20 + [0] * 30
        strata = {
            "auto_rescue": (events, list(zip(gold_events, events))),          # census of the stratum
            "auto_neutral": (neutral, [(0, 0)] * 50),                         # 50 of 950 sampled
        }
        out = stratified_difference_estimate(strata, finite_population=True)
        self.assertAlmostEqual(out["estimate"], 20 / 1000, places=12)
        self.assertLessEqual(out["ci_low"], 0.02 + 1e-12)
        self.assertGreaterEqual(out["ci_high"], 0.02 - 1e-12)
        # naive mean of the automatic labels would report 5% instead of 2%
        self.assertAlmostEqual(sum(events + neutral) / 1000, 0.05)

    def test_needs_two_labels_per_stratum(self):
        with self.assertRaises(ValueError):
            stratified_difference_estimate({"s": ([0, 1, 0], [(0, 0)])})


class DawidSkeneTests(unittest.TestCase):
    def test_recovers_grader_error_rates(self):
        rng = random.Random(7)
        truth = {i: 1 if rng.random() < 0.3 else 0 for i in range(1500)}
        params = {"value_only": (0.97, 0.90), "supported": (0.85, 0.97), "llm_judge": (0.92, 0.85)}
        labels = {}
        for i, t in truth.items():
            labels[i] = {}
            for g, (sens, spec) in params.items():
                p_one = sens if t == 1 else 1 - spec
                labels[i][g] = 1 if rng.random() < p_one else 0
        out = dawid_skene_binary(labels)
        positives = [i for i in truth if truth[i] == 1]
        negatives = [i for i in truth if truth[i] == 0]
        self.assertAlmostEqual(out["prevalence"], len(positives) / len(truth), delta=0.02)
        for g in params:
            emp_sens = sum(labels[i][g] for i in positives) / len(positives)
            emp_spec = sum(1 - labels[i][g] for i in negatives) / len(negatives)
            self.assertAlmostEqual(out["sensitivity"][g], emp_sens, delta=0.03)
            self.assertAlmostEqual(out["specificity"][g], emp_spec, delta=0.03)

    def test_two_graders_rejected(self):
        with self.assertRaises(ValueError):
            dawid_skene_binary({0: {"a": 1, "b": 0}})


class BootstrapDifferenceTests(unittest.TestCase):
    def test_identical_scores_give_zero_difference(self):
        y = [1, 0, 0, 1, 0, 0, 0, 1, 0, 0]
        s = [0.9, 0.1, 0.2, 0.8, 0.3, 0.1, 0.2, 0.7, 0.4, 0.1]
        out = bootstrap_metric_difference(y, s, s, average_precision, n_boot=200)
        self.assertEqual(out["ci_low"], 0.0)
        self.assertEqual(out["ci_high"], 0.0)


class SignificanceRegressionTests(unittest.TestCase):
    def test_holm_is_step_down(self):
        # Independent per-rank testing would wrongly reject the third hypothesis.
        out = holm_bonferroni([0.02, 0.03, 0.04])
        self.assertEqual([row["holm_reject"] for row in out], [False, False, False])
        for row in out:
            self.assertEqual(row["holm_reject"], row["holm_adjusted_p"] <= 0.05)

    def test_holm_rejects_clear_signal(self):
        out = holm_bonferroni([0.001, 0.2, 0.012])
        self.assertEqual([row["holm_reject"] for row in out], [True, False, True])

    def test_mcnemar_large_n_does_not_overflow(self):
        a = [0] * 1100 + [1] * 1100
        b = [1] * 1100 + [0] * 1100
        out = mcnemar_exact(a, b)
        self.assertAlmostEqual(out["p_value"], 1.0, places=6)
        a = [0] * 1300 + [1] * 900
        b = [1] * 1300 + [0] * 900
        self.assertLess(mcnemar_exact(a, b)["p_value"], 1e-10)

    def test_mcnemar_small_exact(self):
        # b01 = 1, b10 = 5 -> two-sided exact p = 2 * (1 + 6) / 64 = 0.21875
        a = [0] + [1] * 5
        b = [1] + [0] * 5
        self.assertAlmostEqual(mcnemar_exact(a, b)["p_value"], 0.21875, places=12)


if __name__ == "__main__":
    unittest.main()
