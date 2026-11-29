"""Escalation-target fragility.

Routing labels such as RESCUE (baseline wrong, treated right) and HARM (baseline
right, treated wrong) are products of TWO correctness judgments. This module
quantifies how grader error and the baseline-policy definition propagate into
those labels, and provides the estimators used to correct for it:

- ``observed_event_rates``: closed-form precision/recall of observed RESCUE/HARM
  labels under per-answer grader error (false-positive rate ``fpr``, false-negative
  rate ``fnr``), with identical answer pairs judged identically.
- ``stratified_difference_estimate``: prediction-powered / difference estimator of a
  population mean when human gold labels are sampled uniformly within strata
  (e.g. oversampled automatic RESCUE/HARM events).
- ``dawid_skene_binary``: EM estimate of each grader's sensitivity/specificity from
  three or more graders, without full human labels.

Stdlib only and deterministic, like the rest of ``confab``.

References: Lord (1956) and Cronbach & Furby (1970) on the low reliability of
difference scores; Angelopoulos et al. (2023) PPI; Sarndal, Swensson & Wretman
(1992) difference estimator; Dawid & Skene (1979); Northcutt et al. (2021) on test
label errors destabilising rankings.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Hashable, Iterable, Mapping, Sequence

Z95 = 1.959963984540054


def wilson_interval(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion k/n."""
    if n <= 0:
        raise ValueError("wilson_interval requires n > 0")
    if not 0 <= k <= n:
        raise ValueError("wilson_interval requires 0 <= k <= n")
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    lo = 0.0 if k == 0 else max(0.0, center - half)   # exact boundaries, no 1e-16 drift
    hi = 1.0 if k == n else min(1.0, center + half)
    return lo, hi


def jaccard(a: Iterable[Hashable], b: Iterable[Hashable]) -> float:
    """|A & B| / |A | B|; 1.0 when both are empty (identical, vacuously)."""
    sa, sb = set(a), set(b)
    union = sa | sb
    return 1.0 if not union else len(sa & sb) / len(union)


def paired_event(baseline_correct: bool | None, treated_correct: bool | None) -> str | None:
    """RESCUE / HARM / NEUTRAL from two correctness judgments; None if either is unknown."""
    if baseline_correct is None or treated_correct is None:
        return None
    if not baseline_correct and treated_correct:
        return "RESCUE"
    if baseline_correct and not treated_correct:
        return "HARM"
    return "NEUTRAL"


@dataclass(frozen=True)
class JointOutcomes:
    """True joint distribution of (baseline correct, treated correct).

    p00 both wrong, p01 rescue, p10 harm, p11 both right.
    """

    p00: float
    p01: float
    p10: float
    p11: float

    def __post_init__(self) -> None:
        values = (self.p00, self.p01, self.p10, self.p11)
        if any(v < -1e-12 for v in values):
            raise ValueError("JointOutcomes probabilities must be non-negative")
        if abs(sum(values) - 1.0) > 1e-9:
            raise ValueError(f"JointOutcomes must sum to 1 (got {sum(values):.6f})")

    @classmethod
    def from_counts(cls, n00: int, n01: int, n10: int, n11: int) -> "JointOutcomes":
        n = n00 + n01 + n10 + n11
        if n <= 0:
            raise ValueError("from_counts requires at least one item")
        return cls(n00 / n, n01 / n, n10 / n, n11 / n)


def observed_event_rates(
    joint: JointOutcomes,
    fpr: float,
    fnr: float,
    *,
    identical_00: float = 0.0,
    identical_11: float = 0.0,
) -> dict[str, float]:
    """Precision/recall of observed RESCUE and HARM labels under grader error.

    Model: the grader errs independently on the two answers of a pair, with
    ``fpr`` = P(judged correct | truly wrong) and ``fnr`` = P(judged wrong | truly
    right). A pair whose two answers are identical is judged identically, so it can
    never produce an observed RESCUE or HARM; ``identical_00`` / ``identical_11``
    are the shares of ALL items that are identical pairs in state 00 / 11 (they must
    not exceed p00 / p11). Rescue and harm pairs always differ by construction.

    Independence across the two judgments of a differing pair is the pessimistic
    case; positively correlated errors lower the spurious-event rate.
    """
    if not (0.0 <= fpr <= 1.0 and 0.0 <= fnr <= 1.0):
        raise ValueError("fpr and fnr must lie in [0, 1]")
    if identical_00 > joint.p00 + 1e-12 or identical_11 > joint.p11 + 1e-12:
        raise ValueError("identical shares cannot exceed the corresponding joint mass")
    a, b = fpr, fnr
    differing = {
        "00": joint.p00 - identical_00,
        "01": joint.p01,
        "10": joint.p10,
        "11": joint.p11 - identical_11,
    }
    # P(observed RESCUE | state) = P(baseline judged wrong) * P(treated judged right)
    obs_rescue = {"00": (1 - a) * a, "01": (1 - a) * (1 - b), "10": b * a, "11": b * (1 - b)}
    # P(observed HARM | state) = P(baseline judged right) * P(treated judged wrong)
    obs_harm = {"00": a * (1 - a), "01": a * b, "10": (1 - b) * (1 - a), "11": (1 - b) * b}
    p_r = sum(differing[s] * obs_rescue[s] for s in differing)
    p_h = sum(differing[s] * obs_harm[s] for s in differing)
    true_r = differing["01"] * obs_rescue["01"]
    true_h = differing["10"] * obs_harm["10"]
    baseline_wrong = joint.p00 + joint.p01
    baseline_right = joint.p10 + joint.p11
    return {
        "observed_rescue_rate": p_r,
        "rescue_precision": true_r / p_r if p_r > 0 else float("nan"),
        "rescue_recall": obs_rescue["01"],
        "spurious_rescue_share": 1 - true_r / p_r if p_r > 0 else float("nan"),
        "observed_harm_rate": p_h,
        "harm_precision": true_h / p_h if p_h > 0 else float("nan"),
        "harm_recall": obs_harm["10"],
        "spurious_harm_share": 1 - true_h / p_h if p_h > 0 else float("nan"),
        "answer_label_error": baseline_wrong * a + baseline_right * b,
    }


def stratified_difference_estimate(
    strata: Mapping[Hashable, tuple[Sequence[float], Sequence[tuple[float, float]]]],
    *,
    finite_population: bool = False,
    z: float = Z95,
) -> dict[str, float]:
    """Audit-corrected population mean (PPI / difference estimator) under stratified sampling.

    ``strata[s] = (auto_all, labeled_pairs)``: ``auto_all`` holds the automatic label
    f(x) for ALL N_s items of stratum s; ``labeled_pairs`` holds (y_gold, f(x)) for the
    n_s items drawn uniformly at random without replacement from stratum s for human
    labeling. Oversampling rare strata (automatic RESCUE/HARM) is allowed because the
    inclusion probability n_s/N_s is known within each stratum.

        theta = sum_s w_s [ mean_{N_s}(f) + mean_{n_s}(y - f) ],   w_s = N_s / N
        Var   = sum_s w_s^2 [ (1 - n_s/N_s) S^2_{y-f} / n_s  (+ S^2_f / N_s for a superpopulation) ]

    ``finite_population=True`` targets the mean of THIS dataset; False (default) targets
    the data-generating distribution.
    """
    total = sum(len(auto) for auto, _ in strata.values())
    if total == 0:
        raise ValueError("stratified_difference_estimate requires at least one item")
    theta = 0.0
    var = 0.0
    labeled_total = 0
    for key, (auto, pairs) in strata.items():
        n_pop = len(auto)
        n_lab = len(pairs)
        if n_pop == 0:
            continue
        if n_lab < 2:
            raise ValueError(f"stratum {key!r} needs at least 2 gold-labeled items (has {n_lab})")
        if n_lab > n_pop:
            raise ValueError(f"stratum {key!r} has more labeled items than population items")
        w = n_pop / total
        mean_f = sum(auto) / n_pop
        resid = [float(y) - float(f) for y, f in pairs]
        mean_r = sum(resid) / n_lab
        s2_r = sum((r - mean_r) ** 2 for r in resid) / (n_lab - 1)
        theta += w * (mean_f + mean_r)
        stratum_var = (1 - n_lab / n_pop) * s2_r / n_lab
        if not finite_population and n_pop > 1:
            s2_f = sum((f - mean_f) ** 2 for f in auto) / (n_pop - 1)
            stratum_var += s2_f / n_pop
        var += w * w * stratum_var
        labeled_total += n_lab
    se = math.sqrt(max(var, 0.0))
    return {"estimate": theta, "se": se, "ci_low": theta - z * se, "ci_high": theta + z * se,
            "n_population": float(total), "n_labeled": float(labeled_total)}


def dawid_skene_binary(
    labels: Mapping[Hashable, Mapping[str, int]],
    *,
    iters: int = 500,
    tol: float = 1e-9,
    smoothing: float = 0.5,
) -> dict[str, object]:
    """EM estimate of grader sensitivity/specificity from binary labels (Dawid & Skene, 1979).

    ``labels[item][grader]`` is 0/1; graders may skip items. With fewer than three
    graders the model is not identified (two graders cannot separate their own error
    from prevalence), so this raises. Graders are assumed conditionally independent
    given the true label; graders that share a failure mode (two LLM judges with the
    same prompt) violate this and make the estimates optimistic.
    """
    graders = sorted({g for votes in labels.values() for g in votes})
    if len(graders) < 3:
        raise ValueError("dawid_skene_binary needs at least 3 graders for identifiability")
    items = list(labels)
    post = {}
    for i in items:
        votes = list(labels[i].values())
        post[i] = sum(votes) / len(votes) if votes else 0.5
    sens = {g: 0.8 for g in graders}
    spec = {g: 0.8 for g in graders}
    prev = 0.5
    last_ll = -math.inf
    for _ in range(iters):
        # M-step (with additive smoothing so no rate hits 0 or 1)
        prev = (sum(post.values()) + smoothing) / (len(items) + 2 * smoothing)
        for g in graders:
            tp = fn = tn = fp = smoothing
            for i in items:
                if g not in labels[i]:
                    continue
                v, q = labels[i][g], post[i]
                if v == 1:
                    tp += q
                    fp += 1 - q
                else:
                    fn += q
                    tn += 1 - q
            sens[g] = tp / (tp + fn)
            spec[g] = tn / (tn + fp)
        # E-step in log space
        ll = 0.0
        for i in items:
            log1 = math.log(prev)
            log0 = math.log(1 - prev)
            for g, v in labels[i].items():
                log1 += math.log(sens[g] if v == 1 else 1 - sens[g])
                log0 += math.log(1 - spec[g] if v == 1 else spec[g])
            m = max(log1, log0)
            norm = m + math.log(math.exp(log1 - m) + math.exp(log0 - m))
            post[i] = math.exp(log1 - norm)
            ll += norm
        if abs(ll - last_ll) < tol:
            break
        last_ll = ll
    return {"prevalence": prev, "sensitivity": sens, "specificity": spec, "posterior": post,
            "log_likelihood": last_ll}


def bootstrap_metric_difference(
    y: Sequence[int],
    score_a: Sequence[float],
    score_b: Sequence[float],
    metric: Callable[[Sequence[int], Sequence[float]], float | None],
    *,
    normalise_by_prevalence: bool = True,
    n_boot: int = 2000,
    seed: int = 13,
) -> dict[str, float]:
    """Paired bootstrap CI for metric(score_a) - metric(score_b) on the same items.

    With ``normalise_by_prevalence`` the difference is in units of lift over the
    resample's prevalence (AP / prevalence), which is how AUPRC lift is reported.
    Resamples with no positive item are skipped and counted.
    """
    n = len(y)
    if not (n == len(score_a) == len(score_b)) or n == 0:
        raise ValueError("bootstrap_metric_difference requires equal-length non-empty inputs")
    rng = random.Random(seed)
    diffs: list[float] = []
    skipped = 0
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        yy = [y[i] for i in idx]
        positives = sum(yy)
        if positives == 0:
            skipped += 1
            continue
        ma = metric(yy, [score_a[i] for i in idx])
        mb = metric(yy, [score_b[i] for i in idx])
        if ma is None or mb is None:
            skipped += 1
            continue
        scale = (positives / n) if normalise_by_prevalence else 1.0
        diffs.append((ma - mb) / scale)
    if not diffs:
        raise ValueError("no valid bootstrap resamples")
    diffs.sort()
    return {
        "mean": sum(diffs) / len(diffs),
        "ci_low": diffs[int(0.025 * (len(diffs) - 1))],
        "ci_high": diffs[int(0.975 * (len(diffs) - 1))],
        "n_valid": float(len(diffs)),
        "n_skipped": float(skipped),
    }


# --------------------------------------------------------------------------
# Additions for Stage 1 (CONFAB_MASTER.md sections 4.6-4.8, section 8 items 6-7)
# --------------------------------------------------------------------------
def auroc(labels: Sequence[int], scores: Sequence[float]) -> float | None:
    """Area under the ROC curve (Mann-Whitney), ties counted one half; None if one class is empty."""
    if len(labels) != len(scores):
        raise ValueError("auroc requires equal-length inputs")
    pos = sum(1 for y in labels if y)
    neg = len(labels) - pos
    if pos == 0 or neg == 0:
        return None
    order = sorted(range(len(scores)), key=lambda i: scores[i])
    rank_sum = 0.0
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and scores[order[j + 1]] == scores[order[i]]:
            j += 1
        mid_rank = (i + j) / 2.0 + 1.0  # average 1-based rank of the tie block
        rank_sum += mid_rank * sum(1 for k in range(i, j + 1) if labels[order[k]])
        i = j + 1
    return (rank_sum - pos * (pos + 1) / 2.0) / (pos * neg)


def lemma1_attenuation(fake_share: float, hidden_share: float) -> float:
    """Lemma 1 factor (1 - a - b): AUROC_obs - 1/2 = factor * (AUROC_true - 1/2)."""
    return 1.0 - fake_share - hidden_share


def rogan_gladen(p_obs: float, fpr: float, fnr: float) -> float:
    """True prevalence from an observed one under known error rates (Rogan & Gladen, 1978)."""
    denom = 1.0 - fpr - fnr
    if denom <= 0:
        raise ValueError("rogan_gladen requires fpr + fnr < 1")
    return (p_obs - fpr) / denom


def matrix_correct_joint(observed: Mapping[str, float], fpr: float, fnr: float) -> dict[str, float]:
    """Invert Q_obs = M Q M^T for the 2x2 joint of (baseline, escalated) correctness.

    ``observed`` maps "00","01","10","11" to observed shares (baseline digit first).
    M[o][t] = P(judged o | truly t): M00 = 1-fpr, M01 = fnr, M10 = fpr, M11 = 1-fnr.
    Independent per-answer errors are assumed (Assumption M1); entries can come out
    negative when the observed table is incompatible with the rates (reported as-is).
    """
    m = [[1 - fpr, fnr], [fpr, 1 - fnr]]
    det = m[0][0] * m[1][1] - m[0][1] * m[1][0]
    if abs(det) < 1e-12:
        raise ValueError("matrix_correct_joint: singular error matrix")
    inv = [[m[1][1] / det, -m[0][1] / det], [-m[1][0] / det, m[0][0] / det]]
    q = [[float(observed.get(f"{i}{j}", 0.0)) for j in (0, 1)] for i in (0, 1)]
    left = [[sum(inv[i][k] * q[k][j] for k in (0, 1)) for j in (0, 1)] for i in (0, 1)]
    true = [[sum(left[i][k] * inv[j][k] for k in (0, 1)) for j in (0, 1)] for i in (0, 1)]
    return {f"{i}{j}": true[i][j] for i in (0, 1) for j in (0, 1)}


def neyman_allocation(weights: Sequence[float], sds: Sequence[float], n_total: int,
                      minimum: int = 2) -> list[int]:
    """Audit sizes n_k proportional to w_k * sigma_k (Neyman, 1934), at least ``minimum`` each.

    Rounding uses largest remainders, so the sizes sum to ``n_total`` exactly.
    """
    if len(weights) != len(sds) or not weights:
        raise ValueError("neyman_allocation requires equal-length non-empty inputs")
    k = len(weights)
    if n_total < minimum * k:
        raise ValueError("n_total too small for the per-stratum minimum")
    raw = [w * s for w, s in zip(weights, sds)]
    total = sum(raw)
    spare = n_total - minimum * k
    shares = [spare * r / total if total > 0 else spare / k for r in raw]
    sizes = [minimum + int(math.floor(s)) for s in shares]
    rest = n_total - sum(sizes)
    for i in sorted(range(k), key=lambda i: shares[i] - math.floor(shares[i]), reverse=True)[:rest]:
        sizes[i] += 1
    return sizes


def neyman_se(weights: Sequence[float], sds: Sequence[float], n_total: int) -> float:
    """Standard error of a stratified mean under Neyman allocation: sum(w_k sigma_k) / sqrt(n)."""
    return sum(w * s for w, s in zip(weights, sds)) / math.sqrt(n_total)


def sign_test_discordant_needed(psi: float, alpha: float = 0.05, power: float = 0.80) -> float:
    """Discordant items a two-sided sign test needs to detect psi = r/(r+h) (normal approximation)."""
    from statistics import NormalDist

    if not 0.0 < psi < 1.0 or psi == 0.5:
        raise ValueError("psi must lie in (0, 1) and differ from 1/2")
    za = NormalDist().inv_cdf(1 - alpha / 2)
    zb = NormalDist().inv_cdf(power)
    return (za * 0.5 + zb * math.sqrt(psi * (1 - psi))) ** 2 / (psi - 0.5) ** 2


def sign_test_min_detectable_psi(n_discordant: int, alpha: float = 0.05, power: float = 0.80) -> float:
    """Smallest psi > 1/2 detectable with ``n_discordant`` items (bisection on the formula above)."""
    if n_discordant <= 0:
        return float("nan")
    lo, hi = 0.5 + 1e-9, 1.0 - 1e-9
    if sign_test_discordant_needed(hi, alpha, power) > n_discordant:
        return float("nan")
    for _ in range(100):
        mid = (lo + hi) / 2
        if sign_test_discordant_needed(mid, alpha, power) > n_discordant:
            lo = mid
        else:
            hi = mid
    return hi


def cluster_bootstrap(
    n_items: int,
    statistic: Callable[[Sequence[int]], float | None],
    *,
    clusters: Sequence[Hashable] | None = None,
    n_boot: int = 2000,
    seed: int = 13,
) -> dict[str, float]:
    """Percentile bootstrap of ``statistic(index_list)``.

    With ``clusters`` (one id per item, e.g. the source filing) whole clusters are
    resampled with replacement and keep all their items (one-stage cluster
    bootstrap; Field & Welsh, 2007). Without, items are resampled. Resamples where
    the statistic is undefined (None) are skipped and counted.
    """
    rng = random.Random(seed)
    if clusters is None:
        groups = [[i] for i in range(n_items)]
    else:
        if len(clusters) != n_items:
            raise ValueError("cluster_bootstrap: one cluster id per item")
        by: dict[Hashable, list[int]] = {}
        for i, c in enumerate(clusters):
            by.setdefault(c, []).append(i)
        groups = [by[c] for c in sorted(by, key=str)]
    values: list[float] = []
    skipped = 0
    g = len(groups)
    for _ in range(n_boot):
        idx: list[int] = []
        for _k in range(g):
            idx.extend(groups[rng.randrange(g)])
        v = statistic(idx)
        if v is None or (isinstance(v, float) and math.isnan(v)):
            skipped += 1
            continue
        values.append(float(v))
    if not values:
        raise ValueError("no valid bootstrap resamples")
    values.sort()
    below = sum(1 for v in values if v <= 0) / len(values)
    above = sum(1 for v in values if v >= 0) / len(values)
    return {"mean": sum(values) / len(values),
            "ci_low": values[int(0.025 * (len(values) - 1))],
            "ci_high": values[int(0.975 * (len(values) - 1))],
            "p_two_sided": min(1.0, 2 * min(below, above)),  # percentile-bootstrap test of 0
            "n_valid": float(len(values)), "n_skipped": float(skipped), "n_clusters": float(g)}
