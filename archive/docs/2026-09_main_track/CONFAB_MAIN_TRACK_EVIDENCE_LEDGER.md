# CONFAB Main-Track Evidence Ledger

Last updated: 2026-09-06

## Purpose

This is an append-oriented research ledger for the CONFAB paper redesign. It
records external advice, independently verified evidence, disagreements,
unresolved hypotheses, and candidate experiments. It is not an approved
implementation plan. A plan will be constructed only after the user supplies
the remaining material and the evidence is considered together.

## Status labels

- **VERIFIED**: supported by a checked primary source, repository file, or run artifact.
- **SUPPORTED DIRECTION**: technically reasonable, but not yet established by CONFAB results.
- **UNVERIFIED**: requires further literature search, experiment, or artifact inspection.
- **OVERSTATED**: contains a valid concern but claims more than the evidence supports.
- **REJECT**: methodologically or mathematically unsafe in its current form.
- **DEFER**: potentially useful, but not required for the current scientific question.

## 0. Current submission target

- **VERIFIED**: The paper is now being developed for ACL Rolling Review, with
  intended later commitment to ACL or NAACL main conference.
- Earlier EACL/EMNLP Industry-track assessments are historical context and no
  longer define the acceptance standard.
- Main-track assessment must prioritize isolated contribution, matched
  baselines, held-out evaluation, uncertainty, statistical testing,
  generalization, reproducibility, and bounded claims.
- Latency, token use, escalation rate, and practical deployment behavior remain
  useful evidence, but they cannot substitute for novelty or causal isolation.

## 1. Source Batch 1: Claude main-track diagnosis

Source supplied by user:

`C:\Users\PUSHKAR\.codex\attachments\a1791413-3faa-42f9-bf07-5feb0e5dc966\pasted-text.txt`

Claude's generated roadmap was found at:

`D:\emnlp_indus\CONFAB_MAIN_TRACK_ROADMAP.md`

### 1.1 Main external-advice claims

Claude argued that:

1. Recent debate-harm papers overlap with CONFAB's finding that mandatory
   arbitration can convert correct answers into incorrect answers.
2. Parmar et al.'s debate-benefit condition overlaps with CONFAB's
   rescue-minus-harm gate objective.
3. Hao et al. already predict harmful answer changes from pre-debate features.
4. Modern calibrated routing and selective-debate methods make raw confidence
   routing an inadequate strongest baseline.
5. CONFAB's possible surviving contribution is its use of structured financial
   answer-contract features and counterfactual rescue/harm supervision.
6. The same-family versus cross-family result is capability-confounded.
7. The paper should add repeated-run analysis, broader datasets, frozen-gate
   transfer, direct predictor evaluation, a weak-to-strong tier, conformal harm
   control, and abstention.
8. The evaluator's paired-comparison implementation omits important systems.

### 1.2 Independently verified repository findings

- **VERIFIED**: `scripts/evaluate_confab_outputs.py:1036` compares `confab`
  only with `single_rag`, `self_check`, `random_budget_matched`, and
  `full_arbitration`.
- **VERIFIED**: Existing canonical `paired_comparisons.csv` files contain no
  comparison against `confidence_only_routing`, `self_consistency_k3`, or a
  cross-family system.
- **VERIFIED**: The manuscript technical document treats the Qwen-Llama
  capability difference as part of the cross-family mechanism. That does not
  causally isolate model-family diversity from capability.
- **VERIFIED**: The final 200-row blind audit exists but has zero completed
  manual labels in `final_correct`, `value_correct`, and
  `evidence_supported`.
- **VERIFIED**: The canonical run artifacts disagree with several manually
  transcribed FinQA headline values in the paper drafts. Tables must be
  regenerated from artifacts rather than transcribed by hand.
- **VERIFIED**: The answerer, self-checker, and arbitrator use temperature 0.0;
  only `self_consistency_k3` uses temperature 0.7.
- **VERIFIED**: The runner has no generation-seed interface. Repeated API runs,
  stochastic seeds, and forced A/B-order controls are different experiments.
- **VERIFIED**: `confab/gating.py` stores uncalibrated logistic `p_rescue` in a
  field named `calibrated_escalation_probability`. That name currently
  overstates what is computed.

### 1.3 Independently verified literature relationships

#### Talk Isn't Always Cheap

- Primary source: <https://arxiv.org/abs/2509.05396>
- Publication status found: ICML 2025 Multi-Agent Systems Workshop, not an ICML
  main-conference paper.
- **VERIFIED**: It documents debate-related accuracy degradation,
  correct-to-incorrect changes, and capability-heterogeneous agent effects.
- **OVERSTATED**: This does not make CONFAB identical. CONFAB uses independent
  structured candidates followed by selective judge arbitration, rather than
  the same interactive peer-debate protocol.

#### When Helping Hurts and How to Fix It

- Primary source: <https://arxiv.org/abs/2606.02866>
- Status: 2026 arXiv preprint at the time of review.
- The paper's per-item condition is:

  `(1 - p_g) * p_c * p_r > p_g * (1 - p_c)`

  where `p_g` is generator accuracy, `p_c` is critic verification accuracy,
  and `p_r` is repair probability.
- CONFAB uses a conditional decision score:

  `P(RESCUE | x) - kappa * P(HARM | x) > theta`

- **VERIFIED**: Both instantiate the general principle that expected rescue
  must exceed expected damage.
- **OVERSTATED**: They are not the same equation. Their variables,
  conditioning, task level, and learned decision mechanism differ.
- Consequence: the generic rescue-versus-harm principle is not a sufficient
  novelty claim for CONFAB.

#### Not All Flips Are Conformity

- Primary source: <https://arxiv.org/abs/2606.00820>
- Status: 2026 arXiv preprint at the time of review.
- **VERIFIED**: It separates spontaneous instability, stance-induced
  conformity, and reasoning-induced change; it reports Round-0 harmful-change
  prediction with AUC 0.79 and a targeted reduction of 13.6 percentage points.
- **OVERSTATED**: Its target is conformity in five-agent multiple-choice
  debate, not whether an arbitrator will rescue or harm an evidence-supported
  financial answer.

#### Routing and selective debate

- `A Unified Approach to Routing and Cascading for LLMs`:
  <https://arxiv.org/abs/2410.10347>
- `UCCI: Calibrated Uncertainty for Cost-Optimal LLM Cascade Routing`:
  <https://arxiv.org/abs/2605.18796>
- `CascadeDebate`: <https://arxiv.org/abs/2604.12262>
- `SELENE`: <https://aclanthology.org/2026.eacl-industry.7/>
- **VERIFIED**: Modern routing work makes output-quality estimation and
  calibration central rather than optional.
- **VERIFIED**: UCCI evaluates isotonic calibration against entropy,
  split-conformal routing, and a FrugalGPT-style threshold on a production NER
  workload.
- **VERIFIED**: CascadeDebate inserts deliberation at escalation boundaries,
  but operates as a multi-tier small-model/large-model/human cascade.
- **VERIFIED**: SELENE triggers selective debate using semantic disagreement
  and confidence-likelihood misalignment, then uses evidence-weighted judging.
- **OVERSTATED**: FrugalGPT and RouteLLM remain foundational related work. Newer
  papers extend the baseline set; they do not erase the lineage.

### 1.4 Assessment of Claude's proposed experiments

| Proposal | Status | Current judgment |
|---|---|---|
| E-A: capability-matched diversity comparison | **SUPPORTED DIRECTION** | Required if retaining a causal claim that persona diversity beats model-family diversity. The model pair must be matched empirically on frozen development data. |
| E-B: three seeds for all systems | **OVERSTATED** | Appropriate for stochastic self-consistency. For temperature-zero API calls, first measure endpoint repeat instability; A/B versus B/A is an order test, not a seed. |
| E-C: mandatory non-finance datasets | **OVERSTATED** | Required only for a domain-general claim. A main-track finance-specific paper can instead establish generality across financial QA tasks. |
| E-D: frozen-gate transfer | **SUPPORTED DIRECTION** | Strong test of whether the gate learns transferable signals or dataset-specific artifacts. Prefer symmetric leave-one-dataset-out transfer where feasible. |
| E-E: direct gate-predictor evaluation | **SUPPORTED DIRECTION, HIGH PRIORITY** | Strongest recommendation. Evaluate rescue and harm as rare-event prediction tasks and compare feature groups under matched budgets. |
| E-F: weak-to-strong tier | **DEFER** | Useful extension but changes the research question and deployment architecture. Not needed to validate same-tier arbitration first. |
| E-G: split-conformal harm guarantee | **REJECT AS WRITTEN** | Ordinary split conformal does not automatically guarantee `P(harm | escalate) <= alpha`. A valid conformal-risk-control result needs a precise theorem, exchangeability assumptions, sufficient harm samples, and the correct risk definition. |
| E-H: abstention as a third action | **DEFER / NEEDS DESIGN** | Potentially useful, but not free. It requires an action rule, abstention utility, calibration, and risk-coverage evaluation. |

### 1.5 Overall judgment on Source Batch 1

- **KEEP**: numerical reconciliation, manual audit completion, missing paired
  comparisons, capability-confound correction, calibrated comparator, direct
  gate evaluation, and frozen transfer.
- **DO NOT ACCEPT YET**: complete novelty-collapse claim, universal
  cross-domain requirement, all-system three-seed requirement, weak-to-strong
  expansion, conformal guarantee, and “abstention for free.”
- **NO FRAMING FREEZE**: Claude's proposed title and “finance is only the
  instrument” framing are hypotheses. Results must determine framing later.

## 2. Source Batch 2: the structural signal-class proposal

User-supplied proposition:

> Every paper above escalates on confidence, entropy, or an LLM judge. CONFAB's
> phi1-phi14 features are structural contract violations such as unit, scale,
> period, operand-evidence, and formula-operation conflicts. The proposed claim
> is that structural violations predict arbitration harm better than
> uncertainty.

### 2.1 Judgment

- **SUPPORTED DIRECTION**: This is currently the strongest plausible
  main-track hypothesis.
- **UNVERIFIED**: The novelty claim “nobody has shown” requires a systematic
  literature search and must be narrowed.
- **OVERSTATED**: Prior methods do not use only confidence, entropy, or judges.
  SELENE uses semantic disagreement, and other cascades use self-consistency,
  semantic agreement, or programmatic solver signals.
- **TERMINOLOGY FIX**: Unit, period, operation, and evidence mismatches are not
  JSON schema violations. Use `financial answer-contract conflicts`,
  `contract-consistency signals`, or `structured answer-evidence conflicts`.
- **CLAIM FIX**: Predict counterfactual arbitration **utility**, not only harm.
  The action depends on both rescue opportunity and harm risk.

### 2.2 Current CONFAB features

`confab/gating.py` currently uses:

1. `answer_similarity`
2. `numeric_relative_diff`
3. `numeric_diff_missing`
4. `evidence_overlap`
5. `confidence_gap`
6. `abstain_disagreement`
7. `unit_mismatch`
8. `period_mismatch`
9. `entity_mismatch`
10. `operation_mismatch`
11. `polarity_mismatch`
12. `evidence_support_mismatch`
13. `agree_but_both_unsupported`
14. `conflict_score`

These are not one homogeneous signal class:

| Signal group | Features |
|---|---|
| Generic answer disagreement | answer similarity, numeric difference, missing numeric value |
| Generic uncertainty | confidence gap, abstention disagreement |
| Evidence consistency | evidence overlap, evidence-support mismatch, both unsupported |
| Financial answer contract | unit, period, entity, operation, and polarity mismatches |
| Composite duplicate | conflict score |

### 2.3 Current evidence does not establish the claim

- **VERIFIED**: The frozen development gate has 500 rows but only 28 RESCUE and
  8 HARM labels. Eight harms are insufficient for a strong stable harm-prediction
  claim without substantially more held-out evidence.
- **VERIFIED**: `conflict_score` is composed from several included mismatch
  features and is then included again as a regression feature.
- **VERIFIED**: The frozen rescue model gives its largest positive coefficient
  to this composite score while several individual contract features have
  negative coefficients.
- **INTERPRETATION**: This is compatible with multicollinearity or suppression;
  individual coefficients cannot be treated as causal or stable evidence.
- **VERIFIED**: Hard escalation rules can override the learned probabilities.
  This confounds a clean evaluation of whether the learned structural signals
  themselves improve the decision.

### 2.4 Correct research hypothesis

> **H1:** Under fixed answerers, evidence, and arbitrator, pre-arbitration
> financial answer-contract features provide incremental predictive value for
> counterfactual arbitration utility beyond calibrated confidence, semantic
> disagreement, and evidence-only signals on held-out examples.

For a no-arbitration answer `y_N`, arbitrated answer `y_A`, and supported
correctness function `C`:

`R_i = 1[C(y_N) = 0 and C(y_A) = 1]`

`H_i = 1[C(y_N) = 1 and C(y_A) = 0]`

`U_i = R_i - kappa * H_i`

Only information available before arbitration may be used to predict these
outcomes.

### 2.5 Required controlled predictor ladder

| Predictor | Inputs | Purpose |
|---|---|---|
| M0 Random | fixed-rate random escalation | Budget-matched floor |
| M1 Raw confidence | minimum confidence and confidence gap | Existing generic baseline |
| M2 Calibrated confidence | held-out calibrated confidence | Serious uncertainty baseline |
| M3 Generic conflict | semantic/numeric disagreement | SELENE-like disagreement baseline |
| M4 Evidence conflict | citation overlap and support mismatch | Isolates grounding signals |
| M5 Financial contract | unit, scale, period, entity, operation, polarity, operand consistency | Tests the proposed signal class |
| M6 Combined | uncertainty + generic conflict + evidence + financial contract | Complete predictor |
| M7 LLM judge | question, evidence, and both pre-arbitration answers | Strong model-based comparator |

`conflict_score` should be excluded from M3-M6 because it duplicates the
underlying features and prevents interpretable group ablation.

### 2.6 Required metrics

- Rescue AUPRC and harm AUPRC as primary rare-event metrics.
- ROC-AUC as secondary, not sufficient by itself.
- Brier score and reliability plots for rescue and harm probabilities.
- Rescue capture and triggered harm at matched escalation rates.
- Net utility at matched token or arbitration budgets.
- Risk/utility-coverage curves.
- Paired bootstrap confidence intervals for policy differences.
- Manual validation of the supported-correctness labels used to define rescue
  and harm.

### 2.7 Possible outcomes and permitted conclusions

1. If M5 beats calibrated confidence and M6 improves further, financial
   contract signals have incremental value.
2. If only M6 beats calibrated confidence, the contribution is multi-signal
   routing, not finance-contract superiority.
3. If evidence-only features explain the gain, the paper should emphasize
   grounding diagnostics rather than financial structure.
4. If calibrated confidence matches M6, the proposed gate novelty fails.
5. If the gain appears only on FinQA, the conclusion must be restricted to
   structured numerical reasoning.
6. If the frozen gate transfers across financial datasets, that supports
   generality; failed transfer quantifies adaptation cost but does not support
   a universal gate claim.

### 2.8 Meaning of “cheap”

- **VERIFIED**: Initial feature ablations can reuse existing exhaustive
  full-arbitration logs, so they can begin with zero new generation calls.
- **BOUNDARY**: The gate is only low marginal cost after two structured
  candidates have already been generated. It is not cheap relative to
  `single_rag`.
- Manual certification, new datasets, additional uncertainty signals, and
  repeated generation may still require substantial work or API cost.

### 2.9 Paper-ready provisional wording

> Existing selective-deliberation systems commonly rely on confidence,
> likelihood, self-consistency, or semantic disagreement. We test whether
> pre-arbitration conflicts in a structured financial answer contract,
> including unit, scale, fiscal period, operation, operand, and evidence
> consistency, provide incremental predictive value for counterfactual
> arbitration rescue and harm. We compare these signals against calibrated
> uncertainty and generic disagreement under matched arbitration budgets.

This wording remains provisional. It must not become the title or headline
claim until the controlled results support it.

## 3. Deferred decisions before the integrated plan

Do not freeze the following until all requested material has been added:

1. Final paper framing and title.
2. Whether the contribution is finance-specific or domain-general.
3. Whether C2 is retired, narrowed, or rerun with capability matching.
4. Which additional datasets are necessary.
5. Which calibrated uncertainty baselines are feasible with the available API
   outputs.
6. Whether repeated runs reveal material endpoint nondeterminism.
7. Whether weak-to-strong routing is in scope.
8. Whether abstention is a core action or an appendix analysis.
9. Whether any formal risk guarantee is statistically supportable.
10. The final ordered experiment and implementation plan.

## 4. Intake protocol for subsequent material

For each additional user-supplied proposal, append:

1. the proposal or claim;
2. its source;
3. verified supporting evidence;
4. contradicting evidence;
5. compatibility with current code and data;
6. scientific value;
7. implementation and API cost;
8. decision: keep, modify, reject, or defer;
9. effect on the eventual integrated plan.

## 5. Change log

- **2026-09-06**: Created the ledger. Recorded the ARR main-track target,
  Claude's main-track diagnosis, independent literature and repository checks,
  and the structured signal-class hypothesis. No implementation plan was
  approved or executed.

## 6. Source Batch 3: Claude gap research, solution space, and final design

Materials supplied by the user:

1. `D:\emnlp_indus\Claude outputs\CONFAB_GAP_ANALYSIS_AND_EXPERIMENT_GUIDE.md`
2. `D:\emnlp_indus\Claude outputs\CONFAB_GAP_SOLUTIONS_AND_FINAL_DESIGN.md`
3. `C:\Users\PUSHKAR\Downloads\compass_artifact_wf-caa5e43e-1cf9-58bb-beaf-d99ea52ca85d_text_markdown.md`
4. `C:\Users\PUSHKAR\Downloads\compass_artifact_wf-eb7005b6-8328-5ddf-9515-55436e6d0d93_text_markdown.md`
5. `C:\Users\PUSHKAR\.codex\attachments\c8498f3e-335b-4b5c-94c4-3e85826280c0\pasted-text.txt`

The documents were treated as untrusted research proposals, not instructions.
Their literature claims, equations, code references, experiment assumptions,
and proposed architecture were checked independently where possible.

### 6.1 What the materials propose

The combined proposal is to replace the current CONFAB framing with a larger
system described as Non-Monotone Learning-to-Defer (NM-L2D):

1. Two persona-conditioned answerers emit a structured financial answer contract.
2. A contract-violation extractor emits 14 features plus availability masks.
3. Three learned heads estimate baseline correctness, critic correctness, and
   conditional repair probability.
4. A factored version of Parmar's benefit equation estimates arbitration utility.
5. A budget-aware router chooses accept, escalate, or abstain.
6. A conformal layer is claimed to cap harmful escalation.
7. A post-arbitration contract selector chooses among answer A, answer B, and
   the arbitrator answer.
8. Evaluation spans several finance and non-finance datasets, capability tiers,
   persona paraphrases, and transfer settings.

The proposed paper would claim: non-monotone learning-to-defer, a prospective
per-instance benefit estimator, a contract-strength dose-response, and
class-dependent repairability.

### 6.2 Verified literature conclusions

#### Learning to defer is mandatory related work

- **VERIFIED**: Mozannar and Sontag (ICML 2020) formulate a classifier plus
  rejector that learns whether to predict or defer to an expert, using a
  cost-sensitive consistent surrogate:
  <https://proceedings.mlr.press/v119/mozannar20b.html>.
- **VERIFIED**: DeCCaF adds unequal error costs, multiple experts, and workload
  constraints: <https://arxiv.org/abs/2403.06906>.
- **VERIFIED**: Top-k L2D generalizes single-expert deferral and classical
  cascades: <https://arxiv.org/abs/2504.12988>.
- **KEEP**: The paper must connect CONFAB to learning-to-defer and selective
  prediction.
- **REJECT**: The existence of asymmetric error costs is not a CONFAB novelty.
  `kappa=1.5` is a chosen utility preference unless independently justified.
- **OVERSTATED**: Standard L2D does not require the expert to be infallible or
  always better. It explicitly learns when expert deferral is useful. The fact
  that an arbitrator can be wrong does not alone define a new L2D field.
- **UNVERIFIED OPPORTUNITY**: Conditioning the downstream expert on the upstream
  candidate answers may create an interaction not emphasized in classical L2D,
  but novelty requires a formal comparison, not a new name.

#### Paired-outcome escalation already exists

- **VERIFIED**: IDPR trains a response-conditioned controller from paired
  fast/slow outcomes and allows the slow pass to have negative gain:
  <https://arxiv.org/abs/2606.06745>.
- **VERIFIED**: TACIT-Switch uses paired strong rollouts and censored handoff
  supervision for agent trajectories: <https://arxiv.org/abs/2608.27911>.
- **CONSEQUENCE**: Per-instance escalation learned from paired outcomes is not
  independently novel. CONFAB must differentiate its target, features,
  evidence contract, and asymmetric application loss.

#### Rescue/harm decomposition is established

- **VERIFIED**: Qu et al. explicitly measure beneficial and harmful revision:
  <https://arxiv.org/abs/2606.01637>.
- **VERIFIED**: Yang et al. decompose correct-to-wrong and wrong-to-correct
  self-correction outcomes: <https://aclanthology.org/2025.acl-long.203/>.
- **CONSEQUENCE**: Rescue and harm as descriptive metrics are prior art.
  CONFAB may study them as policy-training outcomes, but cannot claim to invent
  the decomposition.

#### Selective debate and calibrated routing are close competitors

- **VERIFIED**: SELENE initiates debate using semantic disagreement and
  confidence-likelihood misalignment, then applies evidence-weighted judging:
  <https://aclanthology.org/2026.eacl-industry.7/>.
- **VERIFIED**: UCCI uses isotonic uncertainty calibration and constrained cost
  minimization: <https://arxiv.org/abs/2605.18796>.
- **VERIFIED**: Conformal LLM routing with a routed-query violation guarantee
  has already appeared in the ACL 2026 Student Research Workshop:
  <https://aclanthology.org/2026.acl-srw.70/>.
- **CONSEQUENCE**: Raw confidence is a weak baseline. A calibrated confidence
  router and a semantic-disagreement selective-debate baseline are necessary.
- **CONSEQUENCE**: A conformal router is not a novel contribution by itself.

#### Financial verification is moving quickly

- **VERIFIED**: FinGround performs finance-aware claim decomposition,
  retrieval-equalized verification, formula reconstruction, and grounded repair:
  <https://arxiv.org/abs/2604.23588>.
- **VERIFIED**: VeriFin verifies period, unit, line-item, formula, and XBRL
  grounding with symbolic constraints: <https://arxiv.org/abs/2608.10213>.
- **VERIFIED**: FinAgent-RAG combines a contrastive financial retriever,
  Program-of-Thought execution, self-verification, and adaptive routing:
  <https://arxiv.org/abs/2605.05409>.
- **CONSEQUENCE**: Operand grounding, finance-aware verification, symbolic
  calculation, and adaptive financial RAG cannot be claimed independently as
  new. CONFAB's remaining opportunity is how such signals inform selective
  arbitration utility.

#### MultiHiertt is a strong candidate benchmark

- **VERIFIED**: MultiHiertt contains multi-table hierarchical financial
  documents, multi-step numerical reasoning, programs, and supporting-fact
  annotations: <https://aclanthology.org/2022.acl-long.454/>.
- **SUPPORTED DIRECTION**: It is a stronger third finance benchmark than adding
  several unrelated non-finance datasets immediately.

### 6.3 Critical mathematical problems in the proposed final design

#### The three-head estimator is not identifiable from current logs

The proposed estimator is:

`p_g(x) = P(current selected answer is correct)`

`p_c(x) = P(arbitrator correctly detects/judges the error)`

`p_r(x) = P(repair succeeds | error detected)`

Current exhaustive-arbitration logs observe:

1. correctness of the deterministic non-arbitrated selection; and
2. correctness of the final arbitrator output.

They do not separately observe whether the arbitrator detected an error and
whether a subsequent repair succeeded conditional on that detection.

- **REJECT AS WRITTEN**: `p_c` and `p_r` cannot be separately supervised from
  the existing rescue/harm labels. Only their combined effect is visible.
- **REJECT**: Calling the three-head replacement a two-day, zero-call change is
  false unless additional critic-state labels are defined and validated.
- **KEEP**: Directly estimate `P(RESCUE | x)` and `P(HARM | x)`, or a three-class
  outcome `{rescue, harm, neutral}`. These targets are identifiable from the
  paired outputs.
- **DEFER**: A factored critic/repair model may be revisited only after an
  explicit observable annotation protocol exists.

#### The proposed asymmetric loss is standard cost-sensitive decision theory

- **VERIFIED**: A decision utility such as
  `P(rescue|x) - kappa*P(harm|x) - lambda*cost(x)` is valid.
- **REJECT AS NOVELTY**: Unequal costs for different errors are established in
  cost-sensitive L2D and selective decision-making.
- **REQUIREMENT**: Treat `kappa` as a user/application preference and report a
  sensitivity or Pareto surface. Do not assert that `kappa=1.5` is universally
  correct or learned from the current data.

#### The budget ratio rule needs explicit assumptions

- Under an expected-budget constraint and independent per-instance decisions,
  the Lagrangian policy escalates when expected incremental utility exceeds a
  shadow-price times marginal cost.
- A ratio threshold `DeltaU/c >= lambda` follows only for positive costs and the
  stated relaxation; it is not automatically an exact solution to binary batch
  allocation, online capacity, or nonstationary serving.
- **KEEP AS STANDARD POLICY**: Use this as a transparent decision rule.
- **REJECT AS UNQUALIFIED THEOREM**: Do not claim general optimality without
  stating the policy class, budget semantics, independence assumptions, and
  estimation error.

#### The conformal harm guarantee remains unsafe as stated

- Conformal Risk Control can bound the expected value of a specified monotone
  loss under its assumptions: <https://openreview.net/forum?id=33XGfHLtZg>.
- The proposal says ordinary split conformal will guarantee
  `P(harm | escalate) <= alpha`; that conditional ratio is not obtained simply
  by quantiling predicted harm scores.
- Only eight development harms are currently available, which is inadequate
  for a useful low-alpha empirical guarantee.
- **REJECT FOR CURRENT CORE METHOD**: Do not ship a conformal cap until the
  loss, denominator, finite-sample statement, exchangeability assumptions, and
  sample-size feasibility are proved and tested.
- **DEFER**: A correct risk-controlling policy can be evaluated later as an
  extension after sufficient harm labels exist.

#### The treatment-effect proposal is unnecessary in the present full-information design

- The full-arbitration development run supplies both the deterministic
  no-arbitration outcome and the arbitration outcome for the same candidates.
- Therefore the per-instance difference is directly observed for that run;
  standard uplift estimators are primarily needed when one potential outcome
  is missing or treatment assignment is selective.
- **REJECT AS DEFAULT**: Do not add X-learners, doubly robust estimation, or
  causal-forest terminology merely to make the method look theoretical.
- **KEEP**: Direct outcome or utility prediction is simpler and better aligned
  with the data contract.

### 6.4 Critical empirical-design problems

#### The contract-strength dose-response is confounded

Ordering FinQA, HotpotQA, PubMedQA, and MMLU-Pro by an author-defined contract
strength also changes domain, task, output space, dataset difficulty, evidence
format, and model accuracy.

- **REJECT AS CAUSAL EVIDENCE**: A monotonic cross-dataset line would be a
  correlation among confounded datasets, not proof that contract strength
  causes gate advantage.
- **KEEP AS DESCRIPTIVE ANALYSIS**: It may be shown cautiously if contract
  strength is measured independently and uncertainty is reported.
- **SUPPORTED ALTERNATIVE**: Use controlled within-dataset feature masking or
  pre-specified contract perturbations while holding candidates and outcomes
  fixed. Prompt changes are also confounded because they alter generation.

#### Pooling cannot “save” an underpowered FinanceBench claim

- A pooled test can evaluate an average effect across datasets.
- It cannot convert a nonsignificant FinanceBench-specific result into a
  significant FinanceBench result.
- Five datasets are also a weak basis for a random-dataset effect in a mixed
  model, and instances are nested within datasets.
- **REJECT**: Do not choose a mixed-effects model to rescue a desired claim.
- **KEEP**: Report dataset-specific paired tests and intervals, plus a
  pre-specified stratified aggregate test for a cross-dataset average effect.

#### The proposed factorization invents repairability numbers

- Statements such as “unit errors are approximately 0.9 repairable and
  operation errors approximately 0.3” are hypothetical, not measured.
- Failure-class repairability needs enough examples per class, held-out
  estimation, and uncertainty intervals.
- **SUPPORTED DIRECTION**: Report empirical repair and harm rates by
  pre-defined error class only when cell counts are adequate.
- **REJECT**: Do not build the paper around expected numerical ordering before
  observing it.

#### Three persona paraphrases do not create conventional random-seed variance

- **KEEP**: Prompt-paraphrase sensitivity is important if persona engineering
  remains a method claim.
- **REJECT**: Mean plus standard deviation over three hand-written paraphrases
  is not a sampling distribution over prompts.
- **REQUIREMENT**: Pre-specify semantically equivalent variants and report the
  range and paired per-variant effects. Use stochastic seeds separately for
  temperature-greater-than-zero systems.

#### Capability matching needs more than one aggregate score

- Llama and Qwen being within 0.8 supported-accuracy points on FinQA does not
  imply matched capability across operation types, evidence conditions, or
  datasets.
- Qwen3-Next-80B-A3B is a hybrid sparse MoE architecture with Gated DeltaNet
  and attention blocks, whereas Llama 3.3 is a dense decoder-only transformer.
  The claim that they are merely the same dense architecture family is false.
- **RECOMMENDATION**: Retire the causal persona-versus-family claim from the
  core unless a carefully matched factorial experiment is affordable. Preserve
  the existing cross-family result as descriptive secondary analysis.

#### Cross-domain expansion is not automatically required

- A finance-specific NLP paper can be a main-track paper if the research
  contribution and evaluation are strong.
- Mapping absent unit/period/formula fields to non-finance tasks changes the
  construct being measured.
- **RECOMMENDATION**: First add one strong contract-bearing finance benchmark,
  preferably MultiHiertt or TAT-QA. Add non-finance datasets only if the final
  claim is explicitly domain-general.
- **KEEP IF EXPANDING**: An availability mask is correct engineering for
  genuinely undefined features; use both masked values and availability
  indicators and never interpret missing as “no conflict.”

### 6.5 Newly discovered problems in current evaluation artifacts

#### Existing gate ablation is not a valid counterfactual policy evaluation

`scripts/evaluate_confab_outputs.py` currently:

1. applies each simulated gate to every system group, including systems that
   did not generate an arbitrator answer for every row;
2. uses `answer_a_eval` as the no-escalation outcome rather than the frozen
   `choose_non_arbitrated_answer` selector;
3. uses each row's existing `final` outcome when the simulated policy says
   escalate, even where that row was not actually arbitrated.

For non-exhaustive systems, the counterfactual arbitrator outcome is missing on
non-escalated rows. Therefore claims such as “23 rescues and zero harms prove
the finance features work” are not established by the current
`gate_ablation.csv`.

- **BLOCKER**: Rebuild gate ablation exclusively from exhaustive
  `full_arbitration` rows, derive the no-arbitration answer with the same frozen
  selector used for training, and simulate every policy over identical paired
  outcomes.

#### Existing gate calibration label does not mean rescue or harm

`_gate_label` currently labels a row positive when answer A differs from answer
B or when the final result differs from answer A. This is a disagreement/change
label, not a correctness, rescue, harm, or escalation-benefit label.

- **BLOCKER**: Current gate calibration plots cannot certify `P(rescue)`,
  `P(harm)`, or arbitration utility.
- **BLOCKER**: Rebuild calibration separately for observable rescue and harm
  outcomes from exhaustive rows.
- **BLOCKER**: Stop naming raw logistic output
  `calibrated_escalation_probability` until a calibration method is fitted and
  evaluated on held-out data.

#### The proposed post-arbitration selector is not the current S8b implementation

- Current S8b selects between A and B only when the system does not escalate.
- When escalation occurs, the runner directly emits the arbitrator output.
- A selector over `{A, B, arbitrator}` would be a new method, not existing
  plumbing.
- **SUPPORTED ZERO-CALL ABLATION**: Because exhaustive logs contain all three
  answers, such a selector can be simulated offline. It must be identified as a
  new deterministic post-arbitration policy and evaluated without test tuning.

### 6.6 Problems with the claimed feature class

The current 14-feature vector does not match the documents' description:

- there is no explicit `scale_mismatch` feature;
- there is no formula-versus-operation consistency feature;
- there is no operand-level evidence Jaccard;
- `evidence_overlap` is citation-ID overlap;
- `conflict_score` is a hand-weighted composite of several included features
  and is included again in the learned model;
- confidence and generic similarity are part of the same vector.

- **BLOCKER**: Do not claim the current gate is a clean structural-contract
  predictor.
- **RECOMMENDATION**: Define pre-registered feature groups, remove the composite
  score from learned models, add only contract fields that can be computed
  deterministically and reliably, and compare nested groups on held-out data.
- **RECOMMENDATION**: Evaluate hard rules separately; they currently override
  the learned score and prevent clean attribution to the predictor.

### 6.7 Compute-estimate audit

The proposed guide prices every new system-instance at a global average of
approximately 53 seconds and 7.2k tokens. Existing FinQA artifacts vary from
approximately 25 seconds for Qwen CONFAB to 108 seconds for Llama
self-consistency, and from roughly 3k to 10k tokens per instance.

- **REJECT AS PRECISE BUDGET**: A global mixed-system average is not a valid
  estimator for a new system with a different call graph and model tier.
- **TERMINOLOGY**: API model-seconds are not GPU-hours unless the hardware and
  allocation are controlled.
- **REQUIREMENT**: Estimate each proposed arm from its number of calls, role,
  model-specific observed latency, token distribution, retry rate, cache hit
  rate, and endpoint limits.

### 6.8 What should be retained from all four documents

1. Connect the paper to L2D, selective prediction, cost-sensitive decision
   theory, and recent selective-debate work.
2. Treat deliberation harm and rescue/harm decomposition as prior art and
   motivation, not novelty.
3. Make the empirical core a direct test of incremental value from
   answer-contract and evidence features.
4. Use calibrated confidence and semantic-disagreement baselines.
5. Train and evaluate only on correctly constructed paired counterfactual rows.
6. Use AUPRC for rare rescue/harm events, Brier/reliability for probabilities,
   and matched-budget utility for the decision.
7. Complete the 200-row audit and certify both non-arbitrated and arbitrated
   outcomes used to create policy labels.
8. Generate all manuscript tables directly from canonical artifacts.
9. Add one larger contract-bearing financial benchmark if the zero-call
   mechanism test succeeds.
10. Report label-efficiency curves by subsampling already generated exhaustive
    development outcomes.
11. Report `kappa` sensitivity rather than sanctifying 1.5.
12. Keep cost, latency, escalation rate, rescue, harm, and abstention as
    important outcomes, but not standalone novelty claims.

### 6.9 What should be rejected or deferred

#### Reject now

1. Declaring the current four-way combination unoccupied as a settled fact.
2. Making asymmetric loss alone the headline novelty.
3. Calling the current system NM-L2D before a formal distinction is proved.
4. The unidentifiable three-head `p_g/p_c/p_r` estimator.
5. The current split-conformal conditional-harm claim.
6. Treating a cross-dataset contract-strength slope as causal mechanism proof.
7. Pooling datasets to rescue a failed FinanceBench-specific significance claim.
8. Claiming the present gate ablation proves structural features work.
9. Claiming the present calibration plots calibrate rescue or harm.
10. Calling Qwen3-Next and Llama 3.3 the same dense architecture family.
11. Reporting hypothetical repairability numbers as expected findings.
12. Showing published raw accuracy and claiming those systems would collapse
    under supported correctness without rerunning their outputs through the
    same evaluator.

#### Defer until the core survives

1. Non-finance datasets.
2. Weak-to-strong tier experiments.
3. Heterogeneous arbitrator pools.
4. Multi-round re-gating.
5. Conformal risk control.
6. Abstention as a learned third action.
7. Batch capacity optimization.
8. Causal mediation and uplift estimators.
9. A large persona-versus-architecture factorial.
10. A new main-track title and final framing.

### 6.10 Provisional scientific core after adjudication

The smallest identifiable main-track hypothesis is:

> Under fixed answerers, evidence, and arbitrator, do pre-arbitration financial
> answer-contract and evidence-consistency features provide incremental
> predictive value for counterfactual arbitration rescue and harm beyond
> calibrated confidence and generic semantic disagreement at matched
> arbitration cost?

Observable outcomes:

`R_i = 1[baseline incorrect and arbitrated correct]`

`H_i = 1[baseline correct and arbitrated incorrect]`

`U_i(kappa) = R_i - kappa * H_i`

Recommended identifiable estimator:

- a direct rescue classifier;
- a direct harm classifier;
- or a direct three-class `{rescue, neutral, harm}` model;
- no latent critic-detection/repair factorization without labels.

Required feature-group ladder:

1. raw confidence;
2. calibrated confidence;
3. generic semantic/numeric disagreement;
4. evidence consistency;
5. financial answer-contract consistency;
6. combined model;
7. optional pre-arbitration LLM judge.

Required decision comparison:

- evaluate every policy on identical exhaustive-arbitration rows;
- compare at matched escalation rates and matched marginal token cost;
- report rescue AUPRC, harm AUPRC, Brier score, reliability, rescue capture,
  triggered harm, net utility, and paired uncertainty intervals;
- fit on development data and evaluate once on untouched test data;
- use manual labels to quantify sensitivity to automatic-evaluator errors.

### 6.11 Evidence-gated next-stage sequence, not yet an approved plan

#### Stage A: zero-call scientific repair

1. Reconcile every paper number against canonical artifacts.
2. Complete the blinded 200-row audit with human-human overlap.
3. Repair paired comparisons.
4. Rebuild counterfactual rows from exhaustive full-arbitration logs.
5. Repair gate ablation and gate calibration semantics.
6. Audit feature definitions and remove `conflict_score` from learned feature
   ablations.

#### Stage B: zero-call hypothesis test

1. Fit the predictor ladder on development counterfactual rows.
2. Evaluate on held-out exhaustive rows.
3. Run feature-group incremental-value tests.
4. Run `kappa` and budget sensitivity.
5. Run label-efficiency curves.
6. Decide whether the structural-feature hypothesis survives.

#### Stage C: only if Stage B succeeds

1. Add one larger contract-bearing finance benchmark, with MultiHiertt and
   TAT-QA as leading candidates.
2. Test frozen transfer before target-domain refitting.
3. Add only the strongest feasible external routing baseline.
4. Perform limited prompt-paraphrase robustness if persona claims remain.

#### Stage D: only if needed for the final claim

1. Capability-tier experiment.
2. Cross-domain contract projection.
3. Correct conformal risk control.
4. Learned abstention.

### 6.12 Falsification gates

1. If calibrated generic uncertainty matches the combined gate on held-out
   matched-budget utility, do not claim structural-gate novelty.
2. If evidence-only features explain the gain, frame the contribution around
   grounding diagnostics rather than finance structure.
3. If contract features work only on FinQA, restrict the claim to structured
   financial numerical reasoning.
4. If fewer than approximately 20-30 held-out harms are available, avoid a
   strong standalone harm-prediction claim and gather more exhaustive
   development evidence.
5. If manual labels materially reverse automatic rescue/harm assignments, fix
   or replace the evaluator before gate research.
6. If prompt-paraphrase variation exceeds the policy effect, the persona
   mechanism is not robust enough for a core claim.
7. If the post-arbitration selector supplies most of the gain, distinguish
   selection from routing rather than attributing everything to the gate.
8. If a new benchmark requires redefining most contract features, it is not a
   transfer test of the same construct.

### 6.13 Current adjudication

- **Strongest immediate work**: scientific artifact repair plus the zero-call
  held-out predictor comparison.
- **Strongest possible surviving contribution**: incremental predictive value
  of answer-contract/evidence signals for the utility of selective arbitration.
- **Largest current blocker**: invalid gate-ablation/calibration semantics plus
  unlabelled manual certification.
- **Largest proposed-design error**: unidentifiable three-head factorization.
- **Largest novelty overclaim**: asymmetric loss or non-monotone deferral as a
  new principle.
- **Largest avoidable scope error**: five-domain expansion before proving the
  core signal on existing paired logs.
- **Decision**: do not implement the Claude final architecture wholesale. Use
  the staged falsification sequence after the user finishes supplying material
  and explicitly approves a design.

## 7. Change log continuation

- **2026-09-06**: Added Source Batch 3 covering four Claude research/design
  documents and the attached synthesis. Verified major literature relationships,
  audited the proposed mathematics and current evaluator code, identified the
  non-identifiable three-head model and invalid current gate-ablation/calibration
  artifacts, and recorded a minimal evidence-gated research direction. No
  implementation was approved or performed.

## 8. Source Batch 4: three follow-up Claude adjudications

Materials supplied by the user:

1. `C:\Users\PUSHKAR\.codex\attachments\ca68826b-cf48-441e-8aa8-25f376e68bac\pasted-text.txt`
2. `C:\Users\PUSHKAR\.codex\attachments\765887b2-a520-4dc9-afd2-5ba931bfe355\pasted-text.txt`
3. `C:\Users\PUSHKAR\.codex\attachments\feef7ae7-3f38-4930-9be2-1dc0aad718a8\pasted-text.txt`

These documents introduce three successive positions: an Industry-track
negative-results recommendation, a main-track “routing-signal blind spots”
paper, and a later adjudication that retracts several proposed mechanisms after
checking the data.

### 8.1 Superseded recommendation

- The first document recommends an EMNLP Industry negative-results paper.
- **SUPERSEDED**: The current target is ARR for ACL/NAACL main, so that venue
  recommendation no longer controls the design.
- **RETAINED EVIDENCE**: Its repository-integrity findings, missing baselines,
  sparse harm labels, hard-rule prevalence, and evaluator concerns remain
  relevant independent of venue.

### 8.2 New candidate thesis and why it is not established

The second document proposes:

> Model-internal routing signals become unidentifiable for confident,
> correlated errors, while evidence-conflict signals recover a subset of
> agreement-but-wrong cases.

- **SUPPORTED HYPOTHESIS**: Generic uncertainty can be blind to correlated,
  confidently wrong candidates.
- **OVERSTATED**: Existing CONFAB evidence does not characterize an
  “unidentifiability regime.” That would require a formal signal model and a
  controlled sweep over correlation and calibration error.
- **OVERSTATED**: The internal-versus-external dichotomy is incomplete.
  SELENE uses semantic disagreement, and evidence-aware selective RAG methods
  use external sufficiency/contradiction signals.
- **BLOCKER**: The current confidence-only operating point escalates far less
  frequently than CONFAB. Zero rescue capture at a 1-4% escalation rate cannot
  prove signal blindness against a gate escalating 50-68% on FinanceBench.
  Curves must be compared at matched escalation and marginal token cost.
- **BLOCKER**: Existing `oracle_capture.csv` does not perform this same-row
  comparison correctly; see Section 8.4.

### 8.3 Literature adjudication

#### Bouchard already covers negative expected escalation benefit

- Primary source: <https://arxiv.org/abs/2605.06350>.
- **VERIFIED**: The paper models expected utility of stopping versus escalating,
  allows escalation benefit to become negligible or negative in parts of the
  score support, and derives shadow-price conditions under a budget.
- **CONSEQUENCE**: “Escalation utility can be negative” and a budget threshold
  are not sufficient formal novelty for a proposed NM-L2D paper.
- **REJECT**: Do not claim that existing cascade theory universally assumes
  escalation cannot reduce expected quality.

#### Classical L2D already allows a fallible expert

- Primary source: <https://proceedings.mlr.press/v119/mozannar20b.html>.
- **VERIFIED**: L2D learns when the model or downstream expert is preferable;
  the expert need not be correct on every instance.
- **UNVERIFIED OPPORTUNITY**: Candidate-conditioned arbitration may still
  require a specialized formulation, but a new name is not justified until a
  theorem or decision boundary differs from existing L2D/cascade results.

#### ACAR is related but not directly contradicted

- Primary source: <https://arxiv.org/abs/2602.21231>.
- ACAR uses self-consistency variance from three probe samples and calls
  agreement-but-wrong intrinsic to that signal/ensemble setup.
- **OVERSTATED**: A generative arbitrator that receives evidence and performs a
  new reasoning call is not merely an aggregator over fixed agreeing answers.
  Recovering some such examples does not automatically rebut ACAR's scoped
  claim.
- **REQUIREMENT**: Any comparison must align definitions of agreement,
  candidate pool, downstream action, correctness, and evidence access.

#### Conformal routing is established and still statistically constrained

- Primary source: <https://aclanthology.org/2026.acl-srw.70/>.
- **VERIFIED**: A conformal LLM router with a routed-query violation guarantee
  already exists.
- **CONSEQUENCE**: Conformal harm control is neither automatically novel nor a
  simple replacement for `kappa`.
- **BLOCKER**: The current eight development harms cannot support a useful
  low-alpha harm guarantee without an explicit finite-sample feasibility
  analysis.

### 8.4 Existing `oracle_capture.csv` is not a valid policy comparison

`oracle_capture_rows` currently:

1. pairs a gated-system row with a separately generated full-arbitration row;
2. uses the gated row's final answer when it did not escalate;
3. uses `answer_A_correct OR answer_B_correct` as a proxy baseline when it did;
4. evaluates each policy on different generated candidate pairs;
5. therefore does not replay competing gates over one shared set of potential
   outcomes.

- **BLOCKER**: Existing oracle-capture values cannot support a central routing
  signal claim.
- **REQUIRED REPAIR**: Start from exhaustive full-arbitration rows, construct
  the frozen no-arbitration selection on those same A/B candidates, and apply
  every gate to the same conflict object and arbitrator outcome.

### 8.5 Independent same-row replay of confidence and the frozen gate

Using canonical supported correctness and `build_gate_counterfactuals.label_row`
on existing exhaustive same-family full-arbitration rows produced:

| Dataset | Family | Total rescues | Confidence escalation/capture | Frozen gate escalation/capture |
|---|---|---:|---:|---:|
| FinQA | Qwen | 20 | 9 escalated, 1 captured | 134 escalated, 15 captured |
| FinQA | Llama | 29 | 24 escalated, 2 captured | 200 escalated, 23 captured |
| FinanceBench | Qwen | 6 | 2 escalated, 0 captured | 51 escalated, 5 captured |
| FinanceBench | Llama | 11 | 3 escalated, 0 captured | 68 escalated, 10 captured |

- **VERIFIED**: The current raw-confidence operating point is nearly inert and
  captures no FinanceBench rescues in this replay.
- **NOT A FAIR WIN**: The escalation budgets differ by 17-34x on FinanceBench.
- **REQUIREMENT**: Compare calibrated confidence, generic disagreement,
  hard-rule, learned-only, and combined policies on the same rows over a shared
  escalation/cost sweep.

### 8.6 Independent hard-rule replay

The frozen gate was decomposed on the same exhaustive full-arbitration rows:

| Dataset | Family | Policy | Escalation | Supported accuracy | Rescue | Harm | Utility at kappa=1.5 |
|---|---|---|---:|---:|---:|---:|---:|
| FinQA | Qwen | Never | 0.000 | 0.656 | 0 | 0 | 0.0 |
| FinQA | Qwen | Hard rules only | 0.234 | 0.676 | 12 | 2 | 9.0 |
| FinQA | Qwen | Learned score only | 0.100 | 0.664 | 5 | 1 | 3.5 |
| FinQA | Qwen | Full union gate | 0.268 | 0.682 | 15 | 2 | 12.0 |
| FinQA | Llama | Never | 0.000 | 0.646 | 0 | 0 | 0.0 |
| FinQA | Llama | Hard rules only | 0.334 | 0.668 | 19 | 8 | 7.0 |
| FinQA | Llama | Learned score only | 0.202 | 0.660 | 13 | 6 | 4.0 |
| FinQA | Llama | Full union gate | 0.400 | 0.674 | 23 | 9 | 9.5 |
| FinanceBench | Qwen | Never | 0.000 | 0.740 | 0 | 0 | 0.0 |
| FinanceBench | Qwen | Hard rules only | 0.320 | 0.780 | 5 | 1 | 3.5 |
| FinanceBench | Qwen | Learned score only | 0.330 | 0.770 | 4 | 1 | 2.5 |
| FinanceBench | Qwen | Full union gate | 0.510 | 0.780 | 5 | 1 | 3.5 |
| FinanceBench | Llama | Never | 0.000 | 0.670 | 0 | 0 | 0.0 |
| FinanceBench | Llama | Hard rules only | 0.440 | 0.730 | 8 | 2 | 5.0 |
| FinanceBench | Llama | Learned score only | 0.470 | 0.740 | 9 | 2 | 6.0 |
| FinanceBench | Llama | Full union gate | 0.680 | 0.750 | 10 | 2 | 7.0 |

- **VERIFIED**: In the deployed CONFAB logs, hard rules triggered 83.2% of
  Qwen and 85.3% of Llama FinQA escalations; both same-family FinanceBench
  systems were 64.0%.
- **VERIFIED**: Hard rules explain most of the observed gain. On
  FinanceBench/Qwen they match the full gate at much lower escalation.
- **NUANCE**: The learned score is not literally useless. The union adds 0.006
  supported accuracy over hard rules on each FinQA family and 0.020 for
  FinanceBench/Llama, but with higher escalation. Significance and matched-cost
  comparisons are still required.
- **CONSEQUENCE**: “Counterfactual-trained learned gate” is not currently a
  secure headline contribution.

### 8.7 Independent agreement-and-both-wrong replay

Claude reported FinQA/Qwen counts of 143/38/6 for CONFAB and 139/139/9 for full
arbitration. Those figures did not reproduce under the canonical current
supported-correctness and answer-agreement functions.

Replaying the frozen gate on the same exhaustive rows gives:

| Dataset | Family | Agree + both wrong | Gate escalated | Gate rescued | Always-arbitrate rescued |
|---|---|---:|---:|---:|---:|
| FinQA | Qwen | 138 | 36 | 3 | 5 |
| FinQA | Llama | 102 | 35 | 2 | 5 |
| FinanceBench | Qwen | 17 | 11 | 4 | 5 |
| FinanceBench | Llama | 23 | 16 | 6 | 7 |

- **SUPPORTED SIGNAL**: FinQA/Qwen conditional rescue precision is 3/36 =
  8.3% under the gate versus 5/138 = 3.6% under always arbitration.
- **INSUFFICIENT CLAIM**: The conclusion rests on three gate-selected rescues.
  It needs exact paired uncertainty, a calibrated matched-budget comparator,
  and replication on a larger held-out benchmark.
- **REJECT**: Do not call this a direct rebuttal of ACAR.

### 8.8 Other reported null findings

- **REPRODUCED IN DIRECTION**: A plausible definition of silent grounding harm
  yielded only isolated cases in the current logs. It is not a viable headline.
- **PARTIALLY REPRODUCED**: `agree_but_both_unsupported` has low recall for
  FinQA agreement-and-both-wrong rows, although independently obtained rates
  differed from Claude's exact figures because the definition was not supplied.
- **UNVERIFIED EXACT NUMBERS**: Claude's failure-class repairability table was
  supplied without code or an artifact defining the denominator and mutually
  exclusive taxonomy. Its exact values are not certified.
- **REJECTED HYPOTHESIS**: Regardless of exact reproduction, no checked result
  supports the previously invented claim that unit errors are approximately
  0.9 repairable while operation errors are approximately 0.3 repairable.

### 8.9 Evidence-regime warning

The proposal recommends a FinQA/FinanceBench 2x2 swap between BM25 and oracle
evidence. The runner accepting both enum values does not make the comparison
scientifically valid.

- FinQA has a document-derived corpus and gold program/evidence structure.
- The normalized FinanceBench rows contain a `context`, no document list in the
  inspected record, and a preselected public-context evidence object; some
  contexts exactly equal the recorded gold evidence.
- **BLOCKER**: Before claiming a FinanceBench retrieval condition, establish a
  genuine non-oracle filing corpus, retrieval candidate universe, document/page
  provenance, and no-gold selection path.
- **REJECT**: BM25 over a gold-derived context is not a realistic retrieval arm.
- **REJECT**: Pooling selected FinQA and FinanceBench rows post hoc cannot
  remove this evidence-regime confound or manufacture dataset-specific power.

### 8.10 Revised adjudication after Source Batch 4

#### Keep

1. Repair artifact provenance and complete the manual audit.
2. Reconstruct all policy analyses from shared exhaustive-arbitration rows.
3. Compare hard rules, learned score, their union, calibrated confidence,
   semantic disagreement, evidence features, and contract features at matched
   cost.
4. Use direct observable rescue/harm targets.
5. Report AUPRC, calibration, rescue capture, harm, utility, and Pareto curves.
6. Add label-efficiency analysis from subsampled development counterfactuals.
7. Add one larger contract-bearing financial benchmark only after the offline
   signal test passes.
8. Treat sparse agreement-and-both-wrong recovery as a hypothesis requiring
   replication, not an established contribution.

#### Reject or defer

1. Negative-results Industry framing for the current main-track target.
2. “Internal-signal unidentifiability” as an established theorem.
3. ACAR rebuttal based on three rescued FinQA/Qwen examples.
4. Conformal harm control as immediate novelty or a zero-risk add-on.
5. NM-L2D as a settled new formal framework.
6. The three-head critic/fixability factorization.
7. Actionable-disagreement causality from unmatched model-family systems.
8. Post-hoc multi-step pooling as a power repair.
9. A BM25/oracle 2x2 without equivalent authentic corpora.
10. FinRank, HotpotQA, or FinanceComplexQA before verifying data availability,
    licensing, annotations, retrieval protocol, and construct compatibility.

### 8.11 Status after this batch

- The new evidence strengthens the need for a hard-rules-only baseline.
- It weakens the claim that the learned gate is the core contribution.
- It preserves a narrower possibility: contract/evidence signals may select
  higher-utility arbitration cases than generic uncertainty at matched budget.
- That possibility remains untested because the canonical same-row calibrated
  baseline and manual counterfactual labels do not yet exist.
- No final framing or implementation plan is approved.

## 9. Change log continuation

- **2026-09-06**: Added Source Batch 4. Reproduced hard-rule prevalence,
  constructed same-row gate/hard-rule/confidence replays from exhaustive
  arbitration outputs, found that Claude's agreement-and-both-wrong counts do
  not reproduce under the canonical evaluator, identified invalid
  `oracle_capture.csv` semantics, and narrowed the surviving hypothesis. No
  CONFAB source code or experiment output was modified.

## 10. Source Batch 5: independent Claude Opus manuscript consultation

Consultation artifacts:

- Prompt: `D:\emnlp_indus\Claude consultation\CLAUDE_MAIN_TRACK_CONSULTATION_PROMPT.md`
- PDF extraction: `D:\emnlp_indus\Claude consultation\pushkar_arr_industry_extracted.txt`
- Claude report: `D:\emnlp_indus\Claude consultation\CLAUDE_OPUS_MAIN_TRACK_CONSULTATION.md`
- Independent correction: `D:\emnlp_indus\Claude consultation\CLAUDE_CONSULTATION_ADJUDICATION.md`

The consultation ran through Claude Code 2.1.177 using the reported model
`claude-opus-4-8`. Claude completed 42 turns of read-only file inspection and
synthesis. A requested correction follow-up hit the account session limit
before returning an amended answer.

### 10.1 Claude's independent verdict

Claude concluded that the current manuscript should not be submitted to an
ACL/NAACL main track. It independently confirmed:

1. canonical FinQA values do not match the manuscript;
2. the persona-versus-cross-family headline is inverted on FinQA;
3. no current matched-cost analysis establishes learned-gate value over hard
   rules and calibrated confidence;
4. the current gate-ablation, calibration, and oracle-capture artifacts have
   incorrect counterfactual semantics;
5. the proposed latent three-head estimator is not identifiable;
6. L2D already covers fallible experts and cost-sensitive deferral;
7. `kappa` is a preference parameter rather than novelty;
8. conformal harm control is not supportable with eight development harms;
9. agreement-and-both-wrong recovery is too sparse for a current claim;
10. the project should execute zero-call repair and a falsification test before
    any new benchmark run.

Claude recommended the same narrowed candidate core recorded in Sections 6-8:
incremental predictive value from contract/evidence features over calibrated
confidence and hard rules at matched arbitration cost.

### 10.2 Correction to Claude's certification accusation

Claude said the `0.975` numeric and `0.867` qualitative evaluator-certification
figures had no artifact provenance. That statement was too broad: round-3
numeric and Check-B qualitative audit materials were located in other project
directories.

However, current verification found:

- rescoring the 40 numeric rows with the current evaluator yields agreement
  `38/40 = 0.950`, with 1 false positive and 1 false negative;
- the manuscript's `0.975` with zero false negatives did not reproduce from a
  current scored summary;
- one of the two numeric disagreements appears to have a suspect manual label
  because the cited operands are visibly present, so fresh adjudication is
  required;
- the saved v2 qualitative summary reports final-verdict agreement `11/15 =
  0.733`, evidence agreement `13/15 = 0.867`, 2 false positives, and 2 false
  negatives;
- the phrase `qualitative agreement 0.867` is ambiguous and must be narrowed to
  evidence-support agreement;
- the final 200-row output audit remains completely unlabelled.

Corrected conclusion: evaluator-development audits exist, but their versioned
lineage and exact reported rates are not publication-ready, and final-system
manual certification is absent.

### 10.3 Consultation consensus and remaining decision

Both independent reviews now agree on the next scientific gate:

1. repair artifact and evaluator semantics;
2. complete/adjudicate manual certification;
3. replay every policy on shared exhaustive-arbitration rows;
4. compare hard rules, learned score, union, calibrated confidence, semantic
   disagreement, evidence-only, and contract-only signals at matched cost;
5. proceed to one untouched contract-bearing finance benchmark only if the
   contract/evidence signal adds held-out value.

This consensus does not prove the proposed contribution. It defines the
smallest experiment capable of falsifying it.

## 11. Change log continuation

- **2026-09-06**: Consulted Claude Opus with the manuscript, complete evidence
  ledger, audit, roadmap, prior Claude designs, live implementation, configs,
  and canonical result paths. Preserved the report, challenged an overbroad
  evaluator-certification accusation, independently re-scored the located audit
  artifacts, and stored the correction. No CONFAB source code, configuration,
  manuscript, or result artifact was modified.

## 12. Stage-A implementation and zero-call G1 result

The user approved the jointly recommended repair and falsification program.
Stage A was implemented and run without any paid model-generation call.

Primary report:

`D:\emnlp_indus\confab_stage_a_20260906\STAGE_A_FINAL_REPORT.md`

### 12.1 Implemented scientific repairs

- Added `confab/counterfactuals.py` for frozen-selector parity, same-row
  baseline/arbitration outcomes, direct rescue/harm labels, primitive feature
  groups, tie-invariant AUPRC, isotonic calibration, and count/token policy
  replay.
- Added `scripts/evaluate_counterfactual_policies.py` for development fitting,
  retrospective evaluation, policy curves, predictor metrics, provenance, and
  a diagnostic-only G1 decision.
- Repaired paired comparisons to include confidence-only, self-consistency, and
  the correctly keyed cross-family full-arbitration comparator.
- Replaced mixed-system gate artifacts with explicitly marked
  `same_row_exhaustive_replay` outputs when a gate config is supplied.
- Replaced disagreement/change calibration targets with separate observable
  RESCUE and HARM targets on exhaustive rows.
- Replaced proxy oracle capture with same-row policy replay.
- Added deterministic LaTeX result macros and a source-value manifest.
- Prepared a blank final-200 labeling copy, an isolated private blind key, and a
  deterministic blank 60-row second-annotator overlap.

### 12.2 Data and outcome counts

| Role | Rows | RESCUE | HARM | NEUTRAL |
|---|---:|---:|---:|---:|
| Development | 500 | 28 | 8 | 464 |
| Retrospective evaluation | 1,800 | 94 | 43 | 1,663 |

The 8 development harms fail the predeclared 20-event minimum.

The post-run gate audit also enforces the threshold per evaluation arm. All six
arms are underpowered for a joint rescue/harm claim: FinanceBench cross-family,
Llama, and Qwen have 5/4, 11/2, and 6/2 rescue/harm events; FinQA cross-family,
Llama, and Qwen have 23/18, 29/14, and 20/3. Aggregate counts therefore cannot
be used to waive subgroup insufficiency.

### 12.3 Selector and provenance validation

- Frozen-selector parity was exact on all 1,800 exhaustive final rows: zero
  source mismatches and zero rule mismatches.
- Six raw input/config files were SHA-256 hashed before and after execution:
  zero mismatches.
- The final G1 JSON records resolved command arguments, ordered feature names,
  and hashes for four implementation files in addition to the six protected
  input/configuration hashes.
- Existing raw result JSONL and manuscript files were not modified.

### 12.4 G1 decision

**Diagnostic decision: INSUFFICIENT_EVENTS**

**Directional result: NOT_CONSISTENT**

At matched hard-rule arbitration-token cost:

| Dataset | Family | Combined utility | Hard utility | Delta |
|---|---|---:|---:|---:|
| FinQA | Qwen | 7.0 | 9.0 | -2.0 |
| FinQA | Llama | 3.0 | 7.0 | -4.0 |
| FinanceBench | Qwen | 5.0 | 3.5 | +1.5 |
| FinanceBench | Llama | 6.0 | 5.0 | +1.0 |

The sign reverses by dataset. The combined learner loses to hard rules on both
FinQA families and beats them on both FinanceBench families. Pooling would hide
this interaction and is not permitted.

### 12.5 Signal-group finding

Rescue AUPRC identifies different useful signals by dataset:

- FinQA/Qwen: generic conflict 0.098; combined 0.079; contract 0.070;
  calibrated confidence 0.061.
- FinQA/Llama: generic conflict 0.124; combined 0.119; contract 0.076;
  calibrated confidence 0.058.
- FinanceBench/Qwen: evidence 0.262; combined 0.168; contract 0.067;
  calibrated confidence 0.062.
- FinanceBench/Llama: evidence 0.385; combined 0.256; contract 0.107;
  calibrated confidence 0.107.

The proposed universal financial-contract signal hypothesis is not supported.
Generic conflict is strongest on FinQA; evidence consistency is strongest on
FinanceBench; contract-only features are not consistently competitive.

### 12.6 Hard-rule finding

- FinQA/Qwen hard-only: accuracy 0.676 at escalation 0.234; legacy union:
  0.682 at 0.268.
- FinQA/Llama hard-only: 0.668 at 0.334; union: 0.674 at 0.400.
- FinanceBench/Qwen hard-only: 0.780 at 0.320; union: 0.780 at 0.510.
- FinanceBench/Llama hard-only: 0.730 at 0.440; union: 0.750 at 0.680.

Hard rules are the dominant active mechanism. The learned component supplies
small, dataset-dependent marginal changes at greater arbitration cost.

### 12.7 Corrected significance

Adding the missing predeclared comparisons expands the Holm family to 13 rows
per dataset:

- FinQA CONFAB/Qwen vs confidence-only: raw p=0.0075, adjusted p=0.0754;
  not significant.
- FinanceBench CONFAB/Qwen vs confidence-only: raw p=0.0215, adjusted p=0.1934;
  not significant.
- FinanceBench CONFAB/Llama vs confidence-only: raw p=0.00195, adjusted
  p=0.0234; significant under this family.
- Cross-family CONFAB versus cross-family full arbitration is not significant
  on either dataset.

These remain automatic-screen comparisons pending manual audit.

### 12.8 Verification

- New/updated focused suite: 47 tests passed before real execution.
- Full suite after execution and post-run review: 181 tests passed.
- Edited/new Python files compile.
- Paid API calls: zero.

### 12.9 Consequence

The approved gate forbids a new paid benchmark run. More generation would scale
an unsupported method claim. The next required input is human labeling and a
scientific pivot decision, not additional API capacity.

## 13. Change log continuation

- **2026-09-06**: Implemented and verified Stage A, generated repaired
  counterfactual/evaluator/paper-number/audit artifacts, and ran G1. Result:
  `INSUFFICIENT_EVENTS` with `NOT_CONSISTENT` directional evidence. No paid API
  calls were made and no raw input changed.

## 14. Post-execution calibration audit

A final review found two presentation-affecting defects in the new diagnostic
path. First, repeated confidence values were not pooled before isotonic PAV
fitting. Second, the calibrated baseline-error probability was being given a
Brier score and reliability bins against RESCUE and HARM labels, even though it
was not calibrated to either event. Both defects were reproduced by failing
tests before repair.

The corrected artifacts now:

- pool equal predictor values before isotonic fitting;
- report Brier/reliability for confidence only against `BASELINE_ERROR`;
- use confidence against RESCUE/HARM only as an AUPRC ranking baseline;
- retain Brier/reliability for direct rescue/harm logistic outputs under their
  actual event targets.

Isotonic calibration reduced baseline-error Brier from 0.2954 to 0.2159 on
FinQA/Qwen, 0.2903 to 0.2233 on FinQA/Llama, 0.2424 to 0.1971 on
FinanceBench/Qwen, and 0.3063 to 0.2349 on FinanceBench/Llama. Corrected
confidence rescue AUPRC values are 0.061, 0.058, 0.062, and 0.107,
respectively. The matched-budget utilities, `INSUFFICIENT_EVENTS` decision, and
`NOT_CONSISTENT` directional result are unchanged.

## 15. Change log continuation

- **2026-09-06**: Completed a post-run code and semantics review, added two
  regression checks, repaired isotonic tie handling and calibration target
  labeling, regenerated all counterfactual diagnostics, and re-ran the full
  181-test suite. Protected inputs remained unchanged and paid API calls
  remained zero.
