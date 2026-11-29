# CONFAB Stage-A Scientific Repair Design

**Status:** Approved in chat on 2026-09-06.

## Objective

Repair CONFAB's zero-API evaluation path so every routing policy is evaluated
on the same exhaustive-arbitration rows, using an observable no-arbitration
counterfactual, an observed arbitration outcome, and explicit rescue, harm, and
neutral labels. Use that repaired substrate to test whether financial
answer-contract and evidence features add held-out value beyond hard rules and
generic uncertainty before any new paid generation run.

## Scientific boundary

The Stage-A result is retrospective diagnostic evidence. Existing final-test
outputs have been inspected repeatedly and cannot confirm a redesigned claim.
Stage A may reject a proposed contribution, but a positive result must later be
replicated once on untouched data.

## Non-goals

- No paid API calls.
- No new dataset adapter.
- No latent `p_g/p_c/p_r` factorization.
- No conformal harm guarantee.
- No learned abstention action.
- No weak-to-strong or multi-round architecture.
- No manuscript claim rewrite.
- No change to existing raw result JSONL files.

## Canonical counterfactual unit

Only rows produced by `full_arbitration` or
`cross_family_full_arbitration` contain an observed arbitrator outcome for
every instance. For each such row, construct:

```text
instance identity
dataset / family / evidence regime
frozen no-arbitration selected source and correctness Y0
observed arbitrator correctness Y1
label: RESCUE if Y0=0,Y1=1; HARM if Y0=1,Y1=0; NEUTRAL otherwise
pre-arbitration answer/conflict features only
observed marginal arbitration token and latency cost
```

The no-arbitration selector must reproduce the frozen order:
non-abstaining, schema-valid, evidence-supported, confidence, answer A. It may
not use the arbitrator output or gold correctness to select A versus B.

## Feature groups

Learned comparisons use primitive features only:

- `confidence`: minimum confidence, confidence gap, abstention disagreement.
- `generic_conflict`: answer dissimilarity, numeric difference, numeric missing.
- `evidence`: inverse evidence-ID overlap, support mismatch, both unsupported.
- `contract`: unit, period, entity, operation, and polarity mismatches.
- `combined`: union of all primitive groups.

`conflict_score` is excluded because it is a hand-weighted composite of
features already present. Hard-rule membership remains a separate policy and
is never silently injected into a learned-only model.

## Observable prediction targets

Fit direct regularized binary models for:

```text
P(RESCUE | pre-arbitration features)
P(HARM | pre-arbitration features)
```

The decision score for sensitivity value `kappa` is:

```text
score_kappa = P(RESCUE) - kappa * P(HARM)
```

`kappa` is a user-specified utility preference and must be swept. It is not a
learned truth or a novelty claim.

## Policy ladder

Evaluate on identical exhaustive rows:

1. never arbitrate;
2. always arbitrate;
3. deterministic random rank, budget matched;
4. historical raw-confidence rule;
5. calibrated confidence-risk rank;
6. hard rules only;
7. learned score only;
8. hard-rule plus learned-score union;
9. generic-conflict model;
10. evidence model;
11. contract model;
12. combined primitive-feature model.

Every rankable policy produces a curve over common escalation counts and
observed marginal arbitration-token budgets. Hard rules are reported as an
explicit operating point. No method is declared superior from native operating
points with unequal budgets.

## Calibration and metrics

The calibrated-confidence baseline maps confidence-derived risk to baseline
error probability using a deterministic isotonic regression fit on development
rows. Direct rescue/harm model scores are reported as model probabilities but
are not called calibrated unless a held-out calibration procedure is supplied.

Required predictor metrics:

- rescue prevalence and AUPRC;
- harm prevalence and AUPRC;
- Brier score;
- reliability-bin rows;
- counts and explicit insufficient-event flags.

Required policy metrics:

- escalation count/rate;
- marginal arbitration tokens;
- supported accuracy under policy;
- rescue and harm counts;
- `rescue - kappa * harm`;
- rescue capture;
- paired bootstrap intervals where defined.

## Evaluator repairs

`evaluate_confab_outputs.py` must:

- include `confidence_only_routing` and `self_consistency_k3` in same-family
  paired comparisons;
- identify the target system in each comparison row;
- compare `cross_family_confab` only against the corresponding
  `cross_family_full_arbitration` group unless another comparator is explicitly
  predeclared;
- stop presenting current mixed-system gate ablation, disagreement-label
  calibration, and proxy oracle capture as counterfactual routing evidence;
- emit canonical exhaustive counterfactual rows and repaired policy artifacts
  when a gate configuration is supplied.

## Paper-number provenance

`make_paper_artifacts.py` emits a deterministic LaTeX macro file derived from
`summary.json`. Macro names encode dataset, system, family, and metric. The
generated file is the only permitted source for manuscript result numbers.
The generator also emits a CSV manifest mapping every macro to its source
group and raw value.

## Manual-audit boundary

Automation may validate queue shape, merge keys, compute agreement, and flag
disagreements. It must not generate human labels. Stage A must report the final
200-row queue as incomplete until labels and double-annotator overlap exist.

## G1 falsification decision

Stage A reports, but does not confirm, whether the combined contract/evidence
policy beats both calibrated confidence and hard rules at matched budget.

- `DIAGNOSTIC_FAIL`: either comparator matches or exceeds the combined policy.
- `DIAGNOSTIC_SIGNAL`: combined policy has positive incremental utility and
  predictor evidence, but confirmation is still required.
- `INSUFFICIENT_EVENTS`: fewer than the declared minimum rescue/harm events
  support the comparison.

No `GO` label is allowed from burned retrospective outputs.

## Verification

- Every new function is test-first.
- Focused unit tests must pass.
- Full `unittest` discovery must pass.
- Edited Python files must compile.
- Existing raw JSONL inputs must retain their pre-run SHA-256 hashes.
- Generated Stage-A artifacts must record input paths, hashes, evaluator
  version, gate hash, and diagnostic-only status.
