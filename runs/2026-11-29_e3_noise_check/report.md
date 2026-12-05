# E3: Monte Carlo check of the noise model (zero API calls)

Truth = the frozen target (supported grader, tie -> A) on the 1800 Stage A rows (100 or 500 per arm); 2000 draws per setting. Processes:
- `judgment_independent`: every judgment flips with probability eps (Assumption M1, no protection).
- `judgment_protected`: as above, but value-identical baseline/final pairs with equal truth share one flip.
- `label_matched`: class-conditional flips of the event label itself, with the hidden and fake rates matched to `judgment_protected` at the same eps (the setting where Lemma 1 holds by construction).
- `label_symmetric`: symmetric event-label flips at rate rho (the PCCC-RL sweep).

## Proposition 1 and Corollary 1

- Largest |closed form - Monte Carlo| fake-rescue share over all arms and settings: 0.0072; fake-harm share: 0.0087.
- Corollary 1 (harm labels noisier iff harms are rarer) agrees with simulation in 48/48 arm x setting cells.

| Arm | Process | eps | Fake rescue share: closed / MC | Fake harm share: closed / MC |
|---|---:|---:|---:|---:|
| financebench/cross | judgment_independent | 0.025 | 0.318 / 0.322 | 0.369 / 0.376 |
| financebench/cross | judgment_protected | 0.025 | 0.106 / 0.103 | 0.129 / 0.129 |
| financebench/llama | judgment_independent | 0.025 | 0.169 / 0.165 | 0.528 / 0.521 |
| financebench/llama | judgment_protected | 0.025 | 0.032 / 0.031 | 0.155 / 0.149 |
| financebench/qwen | judgment_independent | 0.025 | 0.282 / 0.284 | 0.542 / 0.541 |
| financebench/qwen | judgment_protected | 0.025 | 0.072 / 0.071 | 0.189 / 0.195 |
| finqa/cross | judgment_independent | 0.025 | 0.339 / 0.341 | 0.396 / 0.395 |
| finqa/cross | judgment_protected | 0.025 | 0.111 / 0.113 | 0.138 / 0.136 |
| finqa/llama | judgment_independent | 0.025 | 0.288 / 0.288 | 0.456 / 0.454 |
| finqa/llama | judgment_protected | 0.025 | 0.078 / 0.078 | 0.149 / 0.147 |
| finqa/qwen | judgment_independent | 0.025 | 0.380 / 0.383 | 0.803 / 0.805 |
| finqa/qwen | judgment_protected | 0.025 | 0.068 / 0.070 | 0.330 / 0.325 |

## Lemma 1: is grader noise class-conditional?

Ratio of the simulated AUROC excess (AUROC - 1/2) to the excess Lemma 1 predicts from the simulated fake and hidden shares, averaged over arms (signals with |AUROC_true - 1/2| >= 0.05). 1.00 = Lemma 1 holds; above 1 = the signal looks better on noisy labels than uniform attenuation predicts.

| Signal | judgment_independent @ 0.025 | judgment_protected @ 0.025 | label_matched @ 0.025 | judgment_protected @ 0.05 | label_matched @ 0.05 |
|---|---:|---:|---:|---:|---:|
| low_confidence_min | 1.02 | 1.01 | 1.01 | 1.03 | 1.02 |
| hard_rule_fired | 1.01 | 1.04 | 1.01 | 1.07 | 1.02 |
| legacy_conflict_score | 1.02 | 1.01 | 1.01 | 1.01 | 1.01 |
| answer_dissimilarity | 1.01 | 1.02 | 1.01 | 1.04 | 1.01 |
| numeric_relative_diff | 1.03 | 1.01 | 1.01 | 1.02 | 1.01 |
| low_evidence_overlap | - | - | - | - | - |

## Agreement noise floor for two independent graders (eps = 0.025)

| Arm | Process | J formula | J Monte Carlo |
|---|---:|---:|---:|
| financebench/cross | judgment_independent | 0.479 | 0.507 |
| financebench/cross | judgment_protected | 0.739 | 0.77 |
| financebench/llama | judgment_independent | 0.653 | 0.671 |
| financebench/llama | judgment_protected | 0.853 | 0.86 |
| financebench/qwen | judgment_independent | 0.518 | 0.545 |
| financebench/qwen | judgment_protected | 0.79 | 0.802 |
| finqa/cross | judgment_independent | 0.458 | 0.469 |
| finqa/cross | judgment_protected | 0.731 | 0.738 |
| finqa/llama | judgment_independent | 0.512 | 0.522 |
| finqa/llama | judgment_protected | 0.78 | 0.785 |
| finqa/qwen | judgment_independent | 0.418 | 0.431 |
| finqa/qwen | judgment_protected | 0.795 | 0.798 |

Per-signal detail (AUROC and AP lift, true and simulated) is in `lemma1_check.csv`.
