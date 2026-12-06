# Stage 4b: strong baselines on R1 (exploratory)

**Answer in one line:** escalation is worth about 2 points of accuracy. The frozen CONFAB gate keeps about half of that, and does no better than a one-line confidence trigger with the same number of arbitrations. A single call to the strongest model is at least as accurate as any of the ensembles.

- Status: exploratory. Nothing here changes the C1 decision (`runs/2026-12-06_c1_confirmatory/`, NO-GO).
- No API calls. Inputs: the R1 finals and their C1 scoring, plus the `w2s` and `ultra` runs scored here the same way.
- Script: `scripts/analyze_strong_baselines.py` (commits a57d7ed, e6195fa). Every step folder has a `manifest.json` with input and code SHA-256 hashes.

## Steps

| Step | Folder | What it answers | Main result |
|---|---|---|---|
| B1 | `eval_{finqa,tatqa}_{w2s,ultra}/` | score the secondary runs like the primaries; fix D23 | done; `s8b_logprob` now sees log-probabilities |
| B2 | `b2_accuracy_cost/` | accuracy and cost of 19 systems per dataset | strong systems within 2–4 points; `ultra` alone ≈ CONFAB ≈ always-arbitrate on FinQA, best on TAT-QA |
| B3 | `b3_paired_tests/` | which gaps are real (64 paired tests, Holm) | always-arbitrate beats one persona in 3 of 4 arms (+1.5 to +2.0); nothing about CONFAB survives Holm |
| B4 | `b4_cascades/` | one-line triggers at CONFAB's exact budget | equal accuracy (−0.6 to +0.7), fewer calls (1.2–1.5 vs 2.1–2.3); a perfect trigger would add 1.1–2.1 points |
| B5 | `b5_logprob_selector/` | the registered log-probability selector | breaks every tie, so the Prop. 2 interval collapses to a point; no gain in accuracy |

## Conventions (fixed before computing)

- **Grading:** C1's grader (v3.2 supported, primary; value-only too). A missing judgment counts as wrong; none were missing.
- **Statistics:**
  - Clusters are the filing (FinQA) and the table (TAT-QA), with 2,000 bootstrap resamples, seed 13.
  - Holm is applied within each dataset and reference.
- **Cascades:**
  - Persona A answers; the k lowest-signal items get the same arm's arbitrated answer, with k = CONFAB's escalation count.
  - A tie block at the cutoff counts fractionally.
  - The threshold is fixed on the full sample.
- **Cost:** calls and tokens are logical counts. Latency is not used: cached calls and key-pool waits distort it.

## Caveats

- `random_budget_matched` is not budget-matched on R1: it arbitrates on 31–35% of FinQA items, against CONFAB's 22–25%, because its rate comes from the config. B4's exact random baseline replaces it.
- The cascades replay logged responses. Persona A's answer is the `single_rag` call, and an arbitration is the same item's `full_arbitration` calls, with identical prompts. A live cascade would send the same prompts; its outputs could differ only through server-side nondeterminism at temperature 0.
- R1 is one run per system. Decoding is greedy, except self-consistency at temperature 0.7.
