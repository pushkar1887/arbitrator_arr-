# R1 model screen (2026-12-05)

Exploratory. 30 FinQA official-dev items from the June "test-500" (seed 20261205), all on the exclusion
list, none in the R1 pool. Purpose: check that the replacement models of the prereg-v1.1 amendment run the
frozen pipeline (answer contract, selector, arbitration) before any R1 call.

## Selection rule, written before the run

1. **Eligible persona or arbitrator model:** at least 90% schema-valid final answers; at most 2% error rows;
   median call latency at most 20 s (60 s for thinking-on Ultra calls); token log-probabilities on at least 95%
   of calls.
2. **Primary families** keep the configured models (`nvidia/nemotron-3.5-super-vl-120b-a12b`,
   `minimaxai/minimax-m3.1-flash`) if both are eligible. If the Nemotron model fails, use
   `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` with thinking off. If the MiniMax model fails, use
   `stepfun-ai/step-5-preview` and log its end-of-life risk.
3. **Weak→strong arm:** keep `nvidia/nemotron-3.5-lightning-30b-a3b` as the weak model if it is eligible and its
   supported accuracy is at least 5 points below the Ultra single model's; otherwise use
   `nvidia/nemotron-3.5-bolt-e4b`.
4. Accuracy is **not** used to choose between eligible primary models. Projected R1 event counts are reported
   only.

## Results

Runs: `screen_primary.jsonl` (nemotron and minimax: single_rag, full_arbitration; cross-family full
arbitration, arbitrator nemotron), `screen_w2s.jsonl` (single_rag, full_arbitration), `screen_ultra.jsonl`
(single_rag). BM25 top-8, protocol `r1_v1_1_screen`, config `configs/r1_v1_1_config.json`. Scored with
`evaluate_confab_outputs.py` (`eval_*/`) and `confab/targets.py`; table in `screen_scores.txt`.

| Model (role) | Schema-valid finals | Error rows / failed calls | Median (p90) latency, live calls | Log-probs, live calls |
|---|---|---|---|---|
| Nemotron-3.5-Super-120B (persona; arbitrator) | 30/30 | 0 / 0 | 3.8 s (7.4); 4.2 s (6.3) | 93/93; 60/60 |
| MiniMax-M3.1-flash (persona; arbitrator) | 30/30 | 0 / 0 | 7.0 s (21.4); 12.3 s (27.8) | 109/109; 30/30 |
| Nemotron-3.5-Lightning-30B (weak persona) | 30/30, after schema repair on 37 of 85 calls | 0 / 0 | 5.4 s (9.4) | 85/85 |
| Nemotron-3-Ultra-550B, thinking on (single model) | 30/30 | 0 / 0 | 28.3 s (71.9) | 30/30 |
| Nemotron-3-Ultra-550B, thinking on (w2s arbitrator) | 30/30 | 0 / 0 | **63.2 s** (115.8) | 30/30 |

Log-probabilities were missing on 33 response-cache hits only: the cache dropped the field. Fixed before R1
(`ResponseCache.put` keeps it; test in `tests/test_r1_amendment.py`).

Supported accuracy (frozen v3.2) on the 30 items: single model nemotron 26, minimax 23, ultra 24, lightning 10.
Exhaustive arms (persona A / persona B / arbitrated; split items; S8b ties; rescues and harms under tie → A):

| Arm | A | B | Final | Split | Ties | R / H (tie → A) | R / H (tie → B) |
|---|---:|---:|---:|---:|---:|---|---|
| nemotron | 23 | 24 | 24 | 3 | 25 | 1 / 0 | 0 / 0 |
| minimax | 24 | 23 | 25 | 1 | 20 | 2 / 0 | 2 / 0 |
| cross (nemotron + minimax, arb nemotron) | 25 | 23 | 25 | 4 | 1 | 2 / 0 | 2 / 0 |
| w2s (lightning → ultra) | 10 | 13 | 24 | 3 | 27 | 14 / 0 | 12 / 1 |

## Decision under the rule

- Rule 2: both primary models are eligible; the configured models are kept.
- Rule 3: Lightning is eligible and 47 points below Ultra (10 vs 24 of 30); it is kept as the weak model.
- Rule 1 is **missed by one model**: the Ultra arbitrator's median latency is 63.2 s against a 60 s limit. The
  limit was set for throughput, and throughput does not bind: 120 burst calls over the 6 live keys returned 120
  HTTP 200s in 1.9 s, and 2,176 Ultra arbitrations at this latency take about 2.4 h with 16 workers. Ultra is
  kept as the w2s arbitrator; this is a logged deviation from the screen rule (L-2026-12-05-03). The w2s arm is
  secondary and outside the decision rule.

## What it means

- The pipeline runs end to end on the replacement models with no failed calls and full schema validity.
- **Strong 2026 personas disagree much less than the June models.** Split items are 3 and 1 of 30 in the primary
  arms. By Prop. 3, policy fragility lives only in split items, so the primary arms should carry fewer
  tie-sensitive events than June. This is a prediction of the theory, written down before R1, and a real risk
  for H2. Rule 4 forbids choosing weaker primary models to buy events.
- The w2s arm is event-rich (14 of 30 items rescued). It is where a modern weak→strong cascade lives.
- n = 30: every accuracy above has a standard error of about 7–9 points. Nothing here is a result.
