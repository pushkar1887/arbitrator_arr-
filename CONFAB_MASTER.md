---
title: CONFAB master document
version: 3.4
updated: 2026-12-05
status: main-track study of escalation-target fragility; Stage 1 done (E1-E7 exploratory); pre-registration frozen at tag prereg-v1 (2026-11-29) and amended at prereg-v1.1 (2026-12-05) because the June models were retired; R1 launched 2026-12-05
target: ARR January 2027 cycle (deadline 2027-01-04), then ACL 2027
next_decision: go / no-go on 2026-12-14 (rule in section 6.3)
tests: 279 passing
api_calls_since_june: 2026-12-05 (free NVIDIA NIM tier): key and catalog probes, a 30-item screen on used items, then R1
repository: github.com/pushkar1887/arbitrator_arr- (public; code on master, workspace on branch workspace)
---

# CONFAB master document

> **The project in three lines.** Routers, cascades and debate systems are trained and judged on per-question labels: RESCUE (escalating fixed a wrong answer) and HARM (escalating broke a right one). We show these labels are not facts about the questions. They move with the grader's definition of "correct", with the baseline's tie-break rule, and with small grader errors. On our own logs, the same model outputs put the FinQA/Llama rescue rate anywhere between 2.6% and 9.2%, and in 3 of 6 arms whether escalation helps at all depends on an arbitrary tie-break.
>
> **Now (2026-12-05):** Stage 1 is done (E1–E7, both R1 inputs, mock runs, `prereg-v1`). The first live probe found that NVIDIA NIM had **retired both June persona models before the freeze** (Qwen3-Next-80B on 2026-07-27, Llama-3.3-70B on 2026-08-26; D21). Section 6 is amended (`prereg-v1.1`): the two family slots move to Nemotron-3.5-Super-120B and MiniMax-M3.1-flash, chosen by a rule written before a 30-item screen on used items; everything else stays frozen. Strong baselines are added as secondary arms: a weak→strong cascade into Nemotron-3-Ultra-550B, the Ultra model alone, self-consistency k = 5, and log-probability cascades. 6 of 24 NVIDIA keys work. R1 runs on the free NIM tier. Code and workspace are public on GitHub. **Next decision:** go / no-go on 2026-12-14. **Deadline:** ARR, 2027-01-04.

This is the only living document of the project. Agents read section 0 before acting. Old documents are kept word for word in `D:\emnlp_indus\archive\CONFAB_SOURCES_VERBATIM.md` (generated, history only); where they disagree with this file, this file wins.

**How this file is ordered.**
- Section 0: rules for agents.
- Sections 1–6: the research (what we do, what the data shows, prior work and its gaps, theory, proposal, hypotheses).
- Sections 7–9: execution (data and runs, system changes, staged experiments with time estimates).
- Sections 10–13: reference (paper, system, references, glossary).
- The Log is last, newest entry first.

## Contents

- [0. For agents: rules, commands, where things live](#0-for-agents-rules-commands-where-things-live)
- [1. What we are doing](#1-what-we-are-doing)
- [2. What our data already shows](#2-what-our-data-already-shows)
- [3. Existing work and the gaps it leaves](#3-existing-work-and-the-gaps-it-leaves)
- [4. Theory: why the targets move and what can still be recovered](#4-theory-why-the-targets-move-and-what-can-still-be-recovered)
- [5. What we propose and how it flows](#5-what-we-propose-and-how-it-flows)
- [6. Hypotheses (pre-registration draft)](#6-hypotheses-pre-registration-draft)
- [7. Datasets, models and runs](#7-datasets-models-and-runs)
- [8. Fixes and new integrations](#8-fixes-and-new-integrations)
- [9. Experiments, in stages](#9-experiments-in-stages)
- [10. The paper](#10-the-paper)
- [11. How CONFAB works](#11-how-confab-works)
- [12. References](#12-references)
- [13. Glossary](#13-glossary)
- [Log](#log)

---

## 0. For agents: rules, commands, where things live

This section applies to every coding agent (Codex, Gemini, Claude or any other) and to every human contributor. It replaces the former `AGENTS.md`, `CLAUDE.md` and `GEMINI.md` files (now in `archive/docs/2026-11-29_agent_files/`). No tool loads this file automatically, so start any agent with: *"Read `D:\emnlp_indus\confab\confab_26\CONFAB_MASTER.md` section 0 before doing anything."*

### 0.1 Read order

1. The box at the top: status, next decision, deadline.
2. This section.
3. Sections 1 and 2: what we do, and what the data shows.
4. The section for your task: section 8 for code, section 9 for an experiment, section 3 for related work.
5. The newest Log entries (top of the Log).

### 0.2 Hard rules

| # | Rule | Why |
|---|---|---|
| 1 | Never edit `configs/gate_v7_frozen.json` or `configs/confab_pilot_config.json`. To change a config, add a new versioned file. | Their SHA-256 hashes are pinned in `runs/2026-09-06_stage_a_repair/INPUT_MANIFEST_BEFORE.csv`; every Stage A number depends on them. |
| 2 | Never open, print, copy or create API-key files, and never commit or push one. Keys come from environment variables (`NVIDIA_API_KEY`, `NVIDIA_API_KEYS`, `NVIDIA_API_KEY_A1..A10`, `NVIDIA_API_KEY_B1..B10`) or from the runner's `--api_key_file C:\Users\PUSHKAR\.secrets\confab\nvidia_keys.txt`, which loads them in-process (approved by Pushkar, 2026-12-05). Scripts report key labels and HTTP status only, never values. | Keys once sat in plain text in the workspace (D15). |
| 3 | NVIDIA NIM free-tier calls are approved for registered runs (Pushkar, 2026-12-05). Any paid service still needs Pushkar's explicit approval in the chat. Never send a confirmation (R1) item to a model outside a registered run; test with `--mock` or on used items. | Budget, and pre-registration. |
| 4 | `runs/` is write-once. Never modify a run folder; write new outputs to a new `runs/YYYY-MM-DD_<what>/`. | Every number must stay reproducible. |
| 5 | `audit/` holds human labels. Never create, infer or edit a label. Code writes blank audit sheets into a run folder; humans save their filled copies to `audit/`. | Human labels are the ground truth the paper corrects against. |
| 6 | Never modify `data/raw/`. In `data/derived/`, add files but never overwrite them. | Provenance. |
| 7 | Never delete files. Move superseded material to `archive/`, which is read-only. | Undo must always be possible. |
| 8 | This file is the only planning document. Do not create planning or notes `.md` files; update this file and add a Log entry (section 0.8). Generated `report.md` files live inside their run folder. | One source of truth. |
| 9 | Never edit `archive/CONFAB_SOURCES_VERBATIM.md`. Rebuild it with `tools/build_master_doc.py`. | It is generated. |
| 10 | Do not change frozen behaviour that existing labels depend on: the S8b selector (`scripts/confab_lib.py::choose_non_arbitrated_answer`) and the any-number fallback at `confab/evaluators.py:165`. Add a new, named variant instead. | Changing them would silently rewrite every past label. |
| 11 | Treat `literature/` and `notebooks/` as read-only; edit `paper/` only when asked. | |
| 12 | Commit and push only when asked. Pushkar approved publishing to github.com/pushkar1887/arbitrator_arr- (2026-12-05): code on `master`, the workspace on branch `workspace` (byte-exact; large files as release assets). Never publish key files, third-party PDFs, or audit unblinding keys (`audit_key.csv`) while an audit is open. | The repository is public. |
| 13 | All 150 FinanceBench items, FinQA test-500 and FinQA dev-200 are exploratory: never use them to confirm a hypothesis. | They were inspected during the redesign. |

### 0.3 Folder structure

```text
D:\emnlp_indus\                      workspace (not a git repository)
├── README.md                        signpost to this file
├── confab\confab_26\                git repository
│   ├── CONFAB_MASTER.md             this file: the only living document
│   ├── README.md                    signpost and test command
│   ├── confab\                      library: grader, gate, statistics, fragility
│   ├── scripts\                     entry points: runs, evaluation, analyses
│   ├── configs\                     frozen, hash-pinned configs (new versions only)
│   ├── tests\                       regression tests (241)
│   ├── tools\                       workspace tools: restructure, archive builder
│   └── data\smoke\                  tiny fixtures for mock runs
├── runs\YYYY-MM-DD_<what>\          experiment outputs, write-once (section 7.3)
├── data\raw\, data\derived\         public datasets (raw is never modified)
├── audit\YYYY-MM-DD_<batch>\        human labels only
├── paper\                           LaTeX drafts, submitted ARR industry text
├── literature\                      PDFs and reading notes (read-only)
├── notebooks\                       Kaggle notebooks (read-only)
└── archive\                         superseded material and undo logs (read-only)
```

**Where new things go.** Keep the number of files small: extend existing files where possible.

| New thing | Goes to |
|---|---|
| Library code | An existing module in `confab/`. Targets, graders, policies, bounds: `confab/targets.py`. Estimators and intervals: `confab/fragility.py`. |
| A new analysis | A new `--analysis` option of `scripts/analyze_target_fragility.py`, not a new script. |
| Outputs of any run | A new `runs/YYYY-MM-DD_<what>/` containing `report.md` and `manifest.json`. |
| Audit sheets | The blank sheet goes in a run folder; filled copies go in `audit/YYYY-MM-DD_<batch>/`. |
| Plans, decisions, results | This file, plus a Log entry. |

Secrets live in `C:\Users\PUSHKAR\.secrets\confab\`, outside the workspace. Never open that folder.

### 0.4 Environment

- Windows 11 and PowerShell. Python 3.10, **standard library only**: there are no third-party imports and no dependency file. Do not add dependencies without asking.
- Run commands from the repository root, `D:\emnlp_indus\confab\confab_26`.
- If printing Unicode fails, set `$env:PYTHONIOENCODING = "utf-8"`.

### 0.5 Commands

| Task | Command |
|---|---|
| Run all tests (264, about 6 s) | `python -m pytest -q` |
| Normalize TAT-QA (refuses to overwrite) and self-check the golds against the frozen grader | `python -I scripts/prepare_public_data.py --dataset tatqa --split dev --input D:\emnlp_indus\data\raw\tatqa\tatqa_dataset_dev.json --out <all.jsonl> --out_in_scope <numeric.jsonl> --self_check_dir D:\emnlp_indus\runs\<YYYY-MM-DD>_<name>` |
| Build the FinQA R1 input (untouched items, gold audit; refuses to overwrite) | `python -I scripts/prepare_public_data.py --dataset finqa_r1 --input D:\emnlp_indus\confab\confab_26\artifacts\pilot_v1\results_zip_eval_run\official_data\finqa_test.json --dev_input D:\emnlp_indus\data\raw\finqa\dataset\dev.json --exclusion_list D:\emnlp_indus\data\derived\used_item_ids.csv --retrieval_inspected D:\emnlp_indus\data\derived\retrieval_inspected_ids.csv --out <untouched.jsonl> --out_in_scope <in_scope.jsonl> --strata_out <strata.csv> --self_check_dir D:\emnlp_indus\runs\<YYYY-MM-DD>_<name>` |
| Mock run (no API calls) | `python scripts/run_confab_experiment.py --config configs/confab_pilot_config.json --input data/smoke/smoke_financebench.jsonl --out outputs/smoke/results.jsonl --systems single_rag,full_arbitration,confab --families qwen --threshold_profile balanced --evidence_regime oracle_gold --protocol_version smoke --mock --limit 3` |
| Evaluate a run | `python scripts/evaluate_confab_outputs.py --input <results.jsonl> --out_dir <dir>` |
| R1, primary and cross-family arms (one dataset; TAT-QA: `--input D:/emnlp_indus/data/derived/tatqa_dev_numeric.jsonl --split dev`) | `python -I scripts/run_confab_experiment.py --config configs/r1_v1_1_config.json --input D:/emnlp_indus/data/derived/finqa_r1_in_scope.jsonl --out D:/emnlp_indus/runs/<date>_r1_finqa_untouched/results_primary.jsonl --systems full_arbitration,single_rag,confidence_only_routing,random_budget_matched,confab,cross_family_full_arbitration,cross_family_confab,self_check,self_consistency_k5 --task_order system_major --families nemotron,minimax --cross_family_pair nemotron,minimax --cross_arbitrator_family nemotron --threshold_profile balanced --evidence_regime retrieved_bm25 --retriever_top_k 8 --protocol_version r1_v1_1 --split test --exclusion_list D:/emnlp_indus/data/derived/used_item_ids.csv --api_key_file C:/Users/PUSHKAR/.secrets/confab/nvidia_keys.txt --key_rpm 40 --key_adaptive --key_cooldown_max_s 60 --workers 48 --resume --retry_failed` |
| R1, secondary arms | as launched on 2026-12-05 (old client): the same without `--task_order` and `--retry_failed`, with `--key_rpm 600`, `--out .../results_w2s.jsonl --systems single_rag,full_arbitration --families w2s --cross_arbitrator_family w2s --workers 16`, and `--out .../results_ultra.jsonl --systems single_rag --families ultra --cross_arbitrator_family ultra --workers 12`. Any rerun or repair pass uses the primary row's key-pool flags |
| C1 chain on R1 (tested end to end on mock rows, L-2026-12-05-07) | (1) `python -I tools/finalize_run.py <each results_*.jsonl>`; (2) `python scripts/evaluate_confab_outputs.py --input <results_primary.final.jsonl> --out_dir D:\emnlp_indus\runs\<date>_c1_confirmatory\eval_<finqa or tatqa>_repaired`; (3) `python scripts/evaluate_counterfactual_policies.py --train D:/emnlp_indus/runs/2026-06-13_v8_dev_gate_fit/fa_finqa.jsonl --train D:/emnlp_indus/runs/2026-06-13_v8_dev_gate_fit/fa_financebench.jsonl --eval <finqa final> --eval <tatqa final> --gate_config configs/gate_v7_frozen.json --experiment_config configs/r1_v1_1_config.json --out_dir D:\emnlp_indus\runs\<date>_c1_confirmatory\counterfactual` (`--train` feeds only the learned predictors, whose outputs no hypothesis test reads; L-2026-12-05-08); (4) `python scripts/analyze_target_fragility.py --stage_a_dir D:\emnlp_indus\runs\<date>_c1_confirmatory --analysis e1` (H1 needs E2, H2 E1, H4 E4b, H6 E5). **Never pass `--fit` to `build_gate_counterfactuals.py`: its default `--gate_out` is the pinned `configs/gate_v7_frozen.json`** |
| E0 fragility analysis | `python -I scripts/analyze_target_fragility.py --stage_a_dir D:\emnlp_indus\runs\2026-09-06_stage_a_repair --out_dir D:\emnlp_indus\runs\<YYYY-MM-DD>_<name>` |
| Stage 1 analyses (E1, E2, E3, E4, E4b, E5, E6, E7) | the same command with `--analysis e1` (… `e7`); options `--n_boot 2000 --n_sim 2000 --seed 13`. E4 and E4b take about 20 minutes, the others under a minute |
| Build a paired audit sheet | `python -I scripts/build_paired_audit.py --source <run folder with eval_*/rescored_results.jsonl> --n 250 --overlap 60 --out_dir D:\emnlp_indus\runs\<YYYY-MM-DD>_<batch>_sheet` |
| Rebuild the exclusion list (refuses to overwrite; write a new dated file) | `python -I tools/build_exclusion_list.py --workspace D:\emnlp_indus --out_used data/derived/used_item_ids_<date>.csv --out_retrieval data/derived/retrieval_inspected_ids_<date>.csv` |
| Collapse a resumed run to one row per run key (latest clean row; writes `<stem>.final.jsonl`, refuses to overwrite) | `python -I tools/finalize_run.py <results.jsonl> ...`, then evaluate the `.final.jsonl` |
| Check the 6 pinned Stage A input hashes | `python -I tools/restructure_workspace.py --verify-only` |
| Rebuild the verbatim archive (after any new `.md` anywhere) | `python -I tools/build_master_doc.py --workspace D:\emnlp_indus` |
| Undo the 2026-11-29 restructure | `python -I tools/restructure_workspace.py --undo D:\emnlp_indus\archive\restructure\restructure_20261129_001128.jsonl` |
| Undo moving the agent files | `python -I tools/restructure_workspace.py --undo D:\emnlp_indus\archive\restructure\restructure_20261129_agent_files.jsonl` |

Live runs, only with approval (rule 3): set the keys as environment variables in the shell, drop `--mock`, add `--exclusion_list D:\emnlp_indus\data\derived\used_item_ids.csv` (the runner refuses a live run without it unless `--allow_used_items` is given), and write to a new dated run folder.

### 0.6 Code conventions

- Every bug fix gets a regression test in `tests/`. Tests are `unittest` classes and run under pytest.
- Results are deterministic: seed 13 is the project default, with no wall-clock or global random state.
- Statistics live in `confab/significance.py` and `confab/fragility.py`. Ranking metrics use `confab.counterfactuals.average_precision`, which groups tied scores.
- Proportions get Wilson intervals; differences get paired bootstrap intervals (resampled by document for FinanceBench, once built); families of tests get Holm correction.
- Once item 9 of section 8 is built, every new run writes a `manifest.json` (model, version and date, decoding, git commit, config hashes).

### 0.7 Code map

| Path | Purpose |
|---|---|
| `confab/gating.py` | 14 conflict features, 8 hard rules, logistic gate |
| `confab/evaluators.py`, `confab/provenance.py`, `confab/finance.py`, `confab/answer_validation.py` | automatic grader: value, unit, period, evidence support, calculation consistency |
| `confab/formula_engine.py` | deterministic recomputation of a formula from its operands |
| `confab/counterfactuals.py` | RESCUE/HARM labels; tie-grouped average precision; gold-free S8b reproduction (`select_baseline_source`) |
| `confab/targets.py` | targets as functions of (grader, policy): grader registry and evaluator variants, policy registry (incl. `calc_first`, oracle), Prop. 2 bounds, Prop. 3 decomposition, headroom, check-flip mechanisms; `gold_audit` (does the frozen grader accept an item's own gold, and the value of its annotated program?) |
| `confab/fragility.py` | label-error model, stratified PPI, Dawid–Skene, Wilson, bootstrap of metric differences, tie-aware AUROC, Rogan–Gladen and matrix correction, Neyman allocation, sign-test power, filing-clustered bootstrap |
| `confab/significance.py` | paired bootstrap, exact McNemar, Holm |
| `confab/calibration.py` | isotonic calibration (pool-adjacent-violators) |
| `confab/retrievers.py`, `confab/evidence.py` | BM25 retrieval and evidence handling |
| `confab/schemas.py` | the JSON answer contract |
| `confab/keypool.py` | API keys from environment variables |
| `scripts/run_confab_experiment.py`, `scripts/confab_lib.py` | runner (exclusion-list guard, run manifest), prompts, S8b selector |
| `scripts/build_paired_audit.py` | blinded, stratified paired audit sheets with inclusion probabilities |
| `scripts/evaluate_confab_outputs.py` | evaluation tables and paired tests |
| `scripts/build_gate_counterfactuals.py`, `scripts/evaluate_counterfactual_policies.py` | Stage A counterfactual tables and policy evaluation |
| `scripts/analyze_target_fragility.py` | E0 and E1–E7 (`--analysis`) |
| `scripts/make_paper_artifacts.py`, `scripts/make_go_no_go_report.py` | paper tables and numbers |
| `scripts/prepare_public_data.py` | dataset normalization (FinQA, FinanceBench, TAT-QA); TAT-QA scope rule and gold self-check; FinQA R1 pool (`--dataset finqa_r1`: untouched items, scope, strata) |
| `tools/restructure_workspace.py`, `tools/build_master_doc.py`, `tools/build_exclusion_list.py` | workspace restructure; verbatim archive; list of items any run has answered (mock records skipped) |

### 0.8 How to record work

Every run, fix, decision, literature finding or document change gets a Log entry at the **top** of the Log, in this form:

```text
### L-YYYY-MM-DD-n · <short title>  [run | fix | decision | literature | doc]
- What: one sentence.
- Where: run folder, files changed.
- How: the exact command, or the procedure.
- Why: the gap, hypothesis or problem it serves (G-, H-, D- or F- ids).
- Result: numbers, with intervals where they exist.
- Meaning for the paper: which claim it supports, weakens or changes.
```

---

## 1. What we are doing

### 1.1 In plain words

CONFAB answers finance questions from documents (FinQA, FinanceBench). Two LLM "personas" answer each question from the same evidence. If they disagree, CONFAB can call an **arbitrator**: one more LLM call that checks both answers against the evidence and writes a final answer. A **gate** decides when that extra call is worth its cost.

Papers on routing, cascades and debate all measure the value of an extra call the same way. For each question, they compare the answer you would give without escalating (the **baseline**) with the escalated answer.

| Baseline answer | Escalated answer | Label | Meaning |
|---|---|---|---|
| wrong | right | **RESCUE** | escalation fixed it |
| right | wrong | **HARM** | escalation broke it |
| same correctness | same correctness | NEUTRAL | no change |

Routers are trained to predict these labels and are evaluated on them.

**Our question.** Are these labels facts about the questions, or by-products of choices the researcher made? On our data they are largely by-products. They move with three things:

1. **The definition of "right".** Is the value enough, or must the cited evidence support it too?
2. **The baseline rule.** Which persona's answer counts as "no escalation" when the selector cannot tell them apart? In our runs this last-resort rule decides 69–86% of same-family questions.
3. **Grader mistakes.** A rescue needs two judgments to come out one exact way, so small grader errors become large label errors, and harms suffer most.

**Why it matters.** If the labels move this much, routers trained on them learn noise, and comparisons between routers can flip without any change in the models. Examples are which signal is best and whether escalation pays. We measure how much the labels move, explain why with short proofs, measure the grader against humans, correct the estimates, and propose targets and a reporting format that do not depend on arbitrary choices.

### 1.2 The system in one picture

```mermaid
flowchart LR
    Q["Question + evidence"] --> A["Persona A answer (forensic)"]
    Q --> B["Persona B answer (portfolio)"]
    A --> F["14 conflict features + 8 hard rules"]
    B --> F
    F --> G{"Escalate? hard rule fires, or gate v7: p_R - 1.5 p_H > 0.0601"}
    G -- no --> S["Selector S8b: non-abstaining, then schema-valid, then evidence-supported, then higher confidence, then answer A"]
    G -- yes --> ARB["Arbitrator: sees both answers in random order, re-checks operands"]
    S --> OUT["Final answer"]
    ARB --> OUT
    OUT --> EV["Grader: value, unit, period, evidence support, calculation consistency"]
```

In the Stage A logs the arbitrator was run on **every** item, whatever the gate said. So for each item we observe both persona answers, the selector's choice and the arbitrated answer. That is why any target under any baseline rule can be computed with no new API calls.

### 1.3 In technical terms

Notation used throughout:

| Symbol | Meaning |
|---|---|
| $i = 1..N$ | items (a question with its evidence) |
| $a_i, b_i$ | candidate answers of persona A and persona B |
| $\pi$ | baseline policy (a selector): picks $s_i^{\pi} \in \{a_i, b_i\}$ without escalation; $\pi_0$ is the frozen S8b selector with final tie-break "answer A" |
| $f_i$ | escalated (arbitrated) answer |
| $g$ | grader; $Y_i(x) = g(i, x) \in \{0,1\}$ says whether answer $x$ is correct |
| $R_i^{g,\pi} = (1-Y_i(s_i^{\pi}))\,Y_i(f_i)$ | RESCUE indicator |
| $H_i^{g,\pi} = Y_i(s_i^{\pi})\,(1-Y_i(f_i))$ | HARM indicator |
| $r$, $h$ | rescue and harm rates (means of $R$ and $H$) |
| $\Delta = r - h$ | net value of always escalating, equal to $\mathrm{acc}(f) - \mathrm{acc}(s^{\pi})$ |
| $p_{uv}$ | joint outcome table, $\Pr[Y(s)=u,\ Y(f)=v]$; so $r = p_{01}$ and $h = p_{10}$ |
| gate v7 | escalate iff $\hat p_R(x) - \lambda\,\hat p_H(x) > \tau$, with $\lambda = 1.5$, $\tau = 0.0601$ |

**The thesis.** The target $(R, H)$ is a function of $(i, \pi, g)$, not of $i$ alone. We quantify how it varies along three axes: definition ($g$), baseline policy ($\pi$), and measurement error ($\hat g \neq g$). We prove what can and cannot be identified from logs, and measure the rest with a paired human audit.

### 1.4 Our claim

Escalation targets are differences of two correctness judgments, taken relative to a baseline policy. On 1,800 exhaustive financial-QA rows:

1. The targets are only **partially identified**. Over admissible baseline policies they lie in sharp intervals, and the sign of escalation's value is not identified in 3 of 6 arms.
2. About **half of all observed rescues are selection errors** of the baseline. A better selector would have fixed them with no escalation.
3. Per-answer grader error is **amplified by the inverse event rate**, more for harms than for rescues.
4. Under class-conditional grader noise, signal rankings by AUROC are preserved, but rankings by average precision are not.

We then measure the error with a paired human audit, correct the rates with stratified prediction-powered inference, and propose policy-invariant targets and a Target Card for reporting.

### 1.5 Why the project pivoted

- **The original contribution failed its own test.** That contribution was the learned gate. The pre-registered Stage A test (2026-09-06) found no arm with 20 rescues and 20 harms (`INSUFFICIENT_EVENTS`). The learned part was not consistently better than hard rules (`NOT_CONSISTENT`): it added +0.6 points over hard rules on FinQA.
- **Concurrent work published the same objective.** Signed Rescue Routing (arXiv 2609.07786, 2026-09-07) published a gate with that objective.
- **The diagnosis became the new paper.** While diagnosing Stage A we found that the labels themselves are unstable (E0, 2026-11-29). The gate stays frozen and becomes the object of study, not the contribution.

---

## 2. What our data already shows

### 2.1 The data behind every number

There are 1,800 exhaustive rows from Stage A, built from the June 2026 final test. They cover 6 arms: FinQA (500 items) and FinanceBench (100 items), each with Llama personas, Qwen personas, and a cross-family pair (Llama + Qwen personas, Llama arbitrator).

These rows were inspected during the redesign, so everything in this section is **exploratory**. It sizes and motivates the confirmatory study; it does not confirm anything.

| Source | What it holds |
|---|---|
| E0 | `runs/2026-11-29_e0_target_fragility/` |
| Stage A | `runs/2026-09-06_stage_a_repair/` |
| E1 policy bounds (reproduces the read-only check exactly) | `runs/2026-11-29_e1_policy_bounds/` (F7–F10) |
| E2 definitions | `runs/2026-11-29_e2_definitions/` (F11, F12) |
| E3 noise-model simulation | `runs/2026-11-29_e3_noise_check/` (F17) |
| E4 signals and routers | `runs/2026-11-29_e4_signals/` (F20) |
| E5 selectors | `runs/2026-11-29_e5_selectors/` (F16) |
| E6 slices | `runs/2026-11-29_e6_slices/` (F18) |
| E7 public gold noise | `runs/2026-11-29_e7_gold_noise/` (F24) |
| TAT-QA adapter: gold self-check, 10-item mock run (no model answers; not exploratory evidence about events) | `runs/2026-11-29_tatqa_adapter_check/`, `runs/2026-11-29_tatqa_mock_10/` (F21, F22) |
| FinQA R1 input: gold audit of the untouched pool, 10-item mock run (no model answers) | `runs/2026-11-29_finqa_r1_input/`, `runs/2026-11-29_finqa_r1_mock_10/` (F23) |

### 2.2 Joint outcomes per arm

Supported grader, frozen tie-break A, counts of items.

| Arm | N | base wrong, esc wrong | RESCUE | HARM | base right, esc right | tie share (selector fell back to A) | net $\Delta$ (points) |
|---|---:|---:|---:|---:|---:|---:|---:|
| FinanceBench / Llama | 100 | 22 | 11 | 2 | 65 | 0.81 | +9.0 |
| FinanceBench / Qwen | 100 | 20 | 6 | 2 | 72 | 0.74 | +4.0 |
| FinanceBench / cross | 100 | 19 | 5 | 4 | 72 | 0.31 | +1.0 |
| FinQA / Llama | 500 | 148 | 29 | 14 | 309 | 0.86 | +3.0 |
| FinQA / Qwen | 500 | 152 | 20 | 3 | 325 | 0.69 | +3.4 |
| FinQA / cross | 500 | 138 | 23 | 18 | 321 | 0.26 | +1.0 |

In total there are 94 rescues (5.2% of rows) and 43 harms (2.4%). The events are rare, which is the root of most of what follows.

### 2.3 Findings

"Overlap" is the Jaccard similarity of two item sets: 1.0 means the same items, 0.0 means none in common.

| # | Finding | Number | Source |
|---|---|---|---|
| F1 | The baseline is decided by the last-resort rule "answer A" on most same-family rows | 69–86% (cross-family 26–31%) | E0 |
| F2 | ...because the two personas report the same verbalized confidence | 71–89% of same-family rows; confidence takes only 6–11 distinct values per arm | Stage A rows |
| F3 | Flip the tie-break from A to B: overlap of the rescue sets | 0.28–0.86 (FinQA/Llama 0.28) | E0 |
| F4 | Switch the grader from "supported" to "value-only": rescue overlap | FinQA 0.77–0.83; FinanceBench 0.36–0.50 | E0 |
| F5 | Both changes together | 0.00–0.59 | E0 |
| F6 | Value of always escalating, $U = R - 1.5H$, across the 4 grader × tie-break choices on the same outputs | FinQA/Llama from +3.5 to +13.5 | E0 |
| F7 | Sharp bounds on the rescue count over all admissible tie-breaks | FinQA/Llama [13, 46] of 500 (2.6–9.2%; frozen rule 29) | E1 |
| F8 | The sign of the net value $\Delta$ is not identified | 3 of 6 arms; FinQA/Llama $N\Delta \in [-5, +39]$ (value grader: 4 of 6) | E1 |
| F9 | Selection events: the other persona already had the right answer (rescue), or the personas split and the baseline had it right (harm) | 48 of 94 rescues; 31 of 43 harms | E1 |
| F10 | Against an oracle selector, arbitration's net value | negative in 3 of 6 arms (FinQA/Llama −1.6 points, FinQA/cross −4.4, FinanceBench/cross −1.0) | E1 |
| F11 | Which check a rescue repaired | FinanceBench: the value in 9 of 22 rescues, only the citation in 11, only the calculation in 2. FinQA: the value in 60 of 72, only the calculation in 8 | E2 (E0's "value unchanged" proxy gave 10 of 22) |
| F12 | Judgments that are correct **only** through the any-number fallback (`evaluators.py:165`) | 2 of 3,753 positive value judgments (0.1%); 0 rescues and 0 harms depend on it. *Corrects the ad-hoc 217 / 8 / 5, which could not be reproduced: the fallback fires on 2,717 positives but is almost always redundant.* The stricter "final reported number only" rule does matter: 89 judgments (2.4%), 4 + 5 rescues and 3 + 4 harms lost + gained | E2 |
| F16 | A gold-free selector captures part of the selection headroom: `calc_first` (prefer the persona whose formula recomputes from its own quoted operands) | FinQA: +0.6 to +1.8 points over the frozen selector, 19 wrong→right and **0** right→wrong across the 3 arms (FinQA/cross Holm p = 0.047). Arbitration's gain over it on FinQA/Llama: +1.6 [−0.4, +3.8], against +3.0 [+0.6, +5.4] over the frozen selector | E5 |
| F17 | Theory checks by simulation | Prop. 1 closed form within 0.007 (rescues) and 0.009 (harms) of Monte Carlo; Cor. 1 in 48 of 48 cells; Lemma 1 exact under class-conditional noise; under judgment noise with protected identical pairs it is **conservative**: on FinQA the AUROC excess shrinks 2–8% less than predicted at ε = 2.5%, 7–32% less at ε = 10% | E3 |
| F18 | Agreement blind spot: both personas give the same wrong value | 31–76% of all both-wrong items; on FinQA a hard rule fires on only 17–37% of them and arbitration repairs 0–5 of 41–120 (value grader) | E6 |
| F20 | Do router comparisons move with the target? | 7 of 36 arm × comparison cells change their Holm conclusion across the 4 definitions, in all 4 same-family arms (e.g. arbitration vs the better persona, FinanceBench/Llama: +4 n.s. under value, +12 under supported). But paired between-target differences exclude 0 in only 12 of 108 contrasts, none on the tie-break axis, and none survive Holm. The tie-break moves *which items* are labelled; at N = 100–500 it does not move these aggregate comparisons | E4, E4b |
| F19 | The June "FinQA test-500" and "dev-200" items all come from the official FinQA **dev** split | untouched: dev 135 of 883, test 1,043 of 1,147 (276 of these seen by a retrieval-only diagnostic); 1,158 of the 1,178 are in scope (F23) | exclusion list, 2026-11-29 |
| F21 | How the frozen grader treats TAT-QA golds (gold rendered as a model answer; value, unit and period checked, no evidence) | Bare-number golds are accepted 1,018 / 1,018. Four conventions surface: (a) a scale word in the gold string ("13182 million") would let **any** number with the same scale word pass on questions the grader classes as comparisons, so the adapter keeps the scale in a separate field; (b) percent golds below 100% accept anything within ±0.5 percentage points (absolute floor 0.005 on the ratio scale), so a value 7% + 1 point off still passes on 14 of 1,018 golds, all small percents; (c) a correct value restated in base units is rejected (531 of 535); (d) for "which year" answers the 1% tolerance accepts the neighbouring year (63 of 63), so year-valued spans are out of scope | TAT-QA adapter check |
| F22 | Retrieval on TAT-QA | With BM25 top-8, every in-scope TAT-QA context is retrieved whole (1–7 chunks of 260 words, median 2). TAT-QA arms have no retrieval misses; FinQA arms do. The two datasets separate reasoning errors from retrieval errors | TAT-QA adapter check |
| F23 | How the frozen grader treats the gold of the 1,178 untouched FinQA items | 20 golds can never be matched by the correct value written normally: 15 are empty strings, and 5 are written with a leading decimal point (".385", ".9%"), which the grader reads as 385 and 9%: it accepts "385" and rejects "0.385". **In scope: 1,158.** In 72 of them (6.2%), the value the item's own annotated program executes to is graded wrong against the gold string: a different value 51, a dropped sign 11, another power of ten 9, a word gold 1. 13 golds carry a currency or share unit and reject a bare number unless the answer's `unit` is filled. All 1,018 in-scope TAT-QA golds pass the same scope rule | FinQA R1 input check |
| F24 | Do Stage A events sit on golds that disagree with their own program (public gold noise)? | 36 of 500 Stage A FinQA items (7.2%) are program-inconsistent, but they carry only 1–3 of 19–29 rescues and 0–1 of 3–18 harms per arm. On them, 18–20 of 72 persona answers per arm are graded wrong while equal to the program's value: about 2% of all persona judgments are candidate false negatives from gold noise alone. 9 of the 500 items (8 empty golds, 1 leading-dot gold) cannot be graded correct when the answer is written normally. **Removing all 44 gold-noise items leaves the fragility intact:** FinQA/Llama tie-break rescue overlap 0.28 → 0.28, rescue bounds [13, 46] → [12, 43], net sign still unidentified in 2 of 3 FinQA arms | E7 |
| F13 | Modelled share of fake events at 2.5% per-answer grader error | rescues 17–38% (3–11% if value-identical pairs share their judgment); harms 37–80% (13–33%) | E0 |
| F14 | Agreement of the automatic grader with human audits | numeric 38/40 = 0.950 [0.835, 0.986]; final verdict 11/15 = 0.733 [0.480, 0.891]; evidence 13/15 = 0.867 [0.621, 0.963] | E0 (Wilson 95%) |
| F15 | The "best" escalation signal changes with the grader | 3 of 6 arms; every bootstrap interval of the lift difference includes 0 | E0 |

### 2.4 What the findings mean

- **The baseline is mostly a coin the designer flipped** (F1, F2). Every target defined relative to it inherits that arbitrariness (F3, F7, F8).
- **About half of escalation's measured value is better selection between answers we already had** (F9, F10). That part could be had without an extra LLM call, and it is exactly the part that moves with the tie-break. A free, gold-free selector already recovers a quarter to a third of it on FinQA without a single wrong switch (F16).
- **The definition matters most where evidence matters** (F4, F11). On FinanceBench, half the rescues are citation repairs, not value repairs. The any-number fallback, which we suspected, turned out not to matter (F12).
- **Grader error hits the paper's claims where they live** (F13, F14): in rare events, and in harms most of all. The closed forms are right (F17), and realistic noise flatters signals slightly more than the uniform-attenuation lemma predicts.
- **Agreement hides the errors routers cannot see** (F18): most both-wrong items are agreed wrong answers, and escalation almost never repairs them.
- **Signal rankings at this sample size are mostly noise** (F15). That is a power problem as much as a grading problem (section 4.8).
- **Per-item targets are fragile on both axes; aggregate comparisons mainly on the definition axis** (F20). Routers *trained* on these labels see different items as positives under each tie-break. Routers *compared* on them change conclusions mostly because estimates sit near significance thresholds. Only the definition moves the estimates themselves, and not beyond multiplicity at this size. The paper must say exactly this, not "conclusions flip".
- **The confirmation pool is smaller than planned** (F19, F21, F23): 1,158 in-scope untouched FinQA items, not 1,330, and 1,018 TAT-QA dev questions, not 1,668. One rule decides scope on both datasets: the frozen grader must accept the item's own gold, written normally.
- **The grader's definition of "correct" has conventions that a second dataset exposes** (F21, F23): a ±0.5-point band on percents, table units required, years ungradeable, leading-dot golds misread. These belong to the definition axis. The paper should state them as part of the grader's definition, and the audit measures what they cost.
- **Public gold noise is real but is not what moves the targets** (F23, F24). About 6–7% of FinQA golds disagree with their own annotated program, yet they carry very few events. This answers the reviewer question "isn't this just FinQA's noisy labels?". They do add a measurable floor of about 2% false-negative judgments, which belongs in the noise model of section 4.5.

### 2.5 What is broken

**Critical** (each one can invalidate a claim):

| ID | Problem | Why it matters | Fix | Status |
|---|---|---|---|---|
| D1 | The baseline falls back to "answer A" on 69–86% of same-family rows | Every rescue and harm label depends on an arbitrary tie-break | Report sharp bounds (Prop. 2) and policy-invariant targets (Prop. 3) | **done** (E1, `confab/targets.py`) |
| D2 | Verbalized confidence has only 6–11 distinct values per arm | Confidence routing cannot rank; reviewers will call it a straw man | Token log-probabilities, or agreement across 5 samples, as an **additional** registered policy; the frozen S8b stays primary (section 6) | **built** (2026-12-05): every R1 call requests log-probabilities; `summarize_logprobs` stores the answer-span and value-span means; `self_consistency_k5` gives sample agreement. Captured in R1 |
| D3 | Half of FinanceBench rescues are citation repairs | Value repair and evidence repair are mixed into one label | Report them as separate targets, by which check flipped | **done** (E2) |
| D4 | Value matching accepts any number in the answer text (`confab/evaluators.py:165`) | Suspected false-positive mode inside the events we study | Strict graders as named variants (`supported_no_fallback`, `supported_strict`) | **done** (E2): the fallback alone decides 2 judgments and no event; the strict final-number rule moves 16 events |
| D5 | The evaluator was certified on only 40 + 15 rows, by one annotator, on final answers only | A grader error of up to 16.5% cannot be ruled out | Paired human audit with a second annotator (A1, A2) | to do |

**Other problems:**

| ID | Problem | Fix | Status |
|---|---|---|---|
| D6 | The gate's harm head was trained on 8 events for 14 features (rule of thumb: at least 10 events per feature), with almost no regularization | Never fit an event model below that; use cross-validated regularization | documented |
| D7 | The gate threshold was chosen on the rows it was trained on, so the June "+12.5 utility" is in-sample | Report out-of-sample numbers only | documented |
| D8 | Stage A ranked "calibrated confidence", which merges ties and hides signal | Rank with raw scores; use calibration only for Brier score and reliability | documented |
| D9 | Signal rankings at N = 100–500 are noise | Power the new study: at least 20 rescues and 20 harms per arm (section 4.8) | measured |
| D10 | Holm correction was not step-down (latent; 0 of 42 published comparisons affected) | Fixed, with a test | **fixed** |
| D11 | Exact McNemar overflowed above about 1,030 discordant pairs | Fixed, with a test | **fixed** |
| D12 | All 150 FinanceBench items and 852 FinQA items (748 dev, 104 test) have been answered by some run | Confirm on the 1,158 in-scope untouched FinQA items and on TAT-QA; the runner refuses listed items (`data/derived/used_item_ids.csv`) | **guard done**; both R1 inputs built (`data/derived/finqa_r1_in_scope.jsonl`, 1,158; `data/derived/tatqa_dev_numeric.jsonl`, 1,018); R1 planned |
| D19 | The frozen grader has a ±0.5-point band on percents, rejects base-unit restatements, and cannot grade year answers (F21) | The same conventions apply on FinQA. Keep them, because the grader is frozen (rule 10). State them in the paper as part of the grader's definition; year spans are out of the TAT-QA scope; the audit (A2) measures the false-accept and false-reject rate. A named scale-aware variant is optional (exploratory) | documented |
| D18 | The June "FinQA test-500" and "dev-200" are both drawn from the official dev split. *Correction (L-2026-11-29-21):* the raw official `test.json` **is** in the workspace, git-tracked at `confab/confab_26/artifacts/pilot_v1/results_zip_eval_run/official_data/finqa_test.json`, byte-identical to the official release; the normalized copy in `runs/2026-06-07_pilot_phase_runs/e2_retrieval_offline_300/` equals its normalization row for row | Call them "FinQA dev-500 / dev-200" in the paper; build the R1 input from the official test and dev files | **done**: `data/derived/finqa_r1_in_scope.jsonl` (1,158); no download needed |
| D20 | The frozen grader reads a gold with a leading decimal point as an integer (".385" as 385, ".9%" as 9%), so it accepts "385" and rejects the correct "0.385" | Frozen (rule 10). Such items are out of scope by the gold self-acceptance rule (5 in the R1 pool, 1 in Stage A). A gold like ".33%" stays in scope, because "0.33%" is still accepted, although "33%" is wrongly accepted too | documented (F23) |
| D13 | Old documents carried stale claims (wrong paths, "0.975 agreement", "gate wins") | This file replaces them | **fixed** |
| D14 | The ARR industry draft reports the wrong FinQA comparison (current numbers: cross-family 70.2 vs persona CONFAB 68.6) | Correct the draft before any use | **not submitted** (Pushkar, 2026-12-05): nothing to withdraw; `paper/submitted_2026_arr_industry/` holds a draft only |
| D15 | 24 plain-text API keys sat in the project root | Moved to `C:\Users\PUSHKAR\.secrets\confab\`; **rotate all keys** | checked 2026-12-05 (L-2026-12-05-02): 6 of 24 keys work, 18 are rejected (HTTP 403); the key pool now disables a rejected key and moves the request on (D22). Never committed: the full-history scan is clean |
| D16 | Single runs at temperature 0; model versions not pinned; some token counts estimated | Run manifest (section 8, item 9); repeat 10% of items | manifest **done** (`<out>.manifest.json`); repeats to do in R1 |
| D17 | Git has only two commits; Stage A code is uncommitted; 109 MB of artifacts are in history | Commit now (section 2.6) | **done**: committed and tagged `prereg-v1` (2026-11-29); pushed to github.com/pushkar1887/arbitrator_arr- on 2026-12-05 (code on branch `master`, workspace on branch `workspace`) |
| D21 | **The pre-registered persona models were retired before the freeze.** NVIDIA NIM ended `qwen/qwen3-next-80b-a3b-instruct` on 2026-07-27 and `meta/llama-3.3-70b-instruct` on 2026-08-26 (HTTP 410 Gone), yet `prereg-v1` (2026-11-29) still named them. Found at the first live probe on 2026-12-05, before any R1 call | R1 cannot run as written. Amendment `prereg-v1.1` (section 6, Amendment 1) remaps the two family slots to served models, chosen by a rule written before a 30-item screen on used items. Everything else stays frozen. Lesson: probe the serving catalog before freezing a protocol that names API models | **amended** (L-2026-12-05-03) |
| D22 | Two runner bugs that would have damaged R1. (i) The key pool gave HTTP 403 no cooldown and the client did not retry it, so with 18 dead keys about 3 in 4 calls would have failed. (ii) The response cache dropped the log-probability summary, so cache hits (persona A reused by single_rag) lost their confidence signal. (iii) Found in the first R1 minutes: under 6 processes NIM returns HTTP 429, and the client spent its 2 retries without waiting, so about 0.2% of calls failed and left a persona answer empty; `--resume` also treated such rows as done. (iv) The fix for (iii) caused a worse failure on the 19:29 relaunch (64 workers, `--key_rpm 600`): every in-flight 429 on a key doubled that key's cooldown, so one congestion event pushed all six keys to the 600 s cap, and `KeyPool.acquire` timed out after 300 s outside the client's `try`. Each primary process lost one full wave: 64 rows, all `TimeoutError('KeyPool: no key available within timeout')`, all `full_arbitration` | (i) A 401/403 disables the key for the run, and the request moves to another key without spending a retry. (ii) The cache keeps `logprobs` when present. (iii) A 429 no longer spends a retry; `KeyPool.acquire` blocks until a key leaves cooldown. `--resume --retry_failed` re-runs every task whose rows all contain a failed call. The running R1 processes keep the old client, so a repair pass follows R1, and the analysis uses the latest clean row per run key. (iv) A 429 or 5xx on a key that is already cooling is counted but does not escalate; `--key_adaptive` runs an AIMD rate per key (halve on 429, add 1/rate per success, ceiling `--key_rpm`), so processes sharing a key converge to a fair share of an unknown limit; `--key_cooldown_max_s`; the client waits up to 3,600 s for a key. June payloads and cache lines are unchanged | **fixed**, with tests (`tests/test_r1_amendment.py`, commit b365c97); R1 repair pass after the run |
| D23 | **`s8b_logprob` never saw a log-probability in the E-analyses.** `confab/targets.py` reads each persona's answer log-probability from the row's calls (`persona_logprobs`), but `analyze_target_fragility.build_items` built each item from the counterfactual CSV row, which has no calls. Every item fell back to the frozen choice, so `s8b_logprob` was silently identical to S8b tie → A on R1 | Amendment 1 registered `s8b_logprob` and its narrowing of the Prop. 2 interval. Left as it was, the report would have said "log-probabilities break no ties" for the wrong reason. No confirmatory result is affected: H1, H2, H4 and H6 never read log-probabilities, and the Prop. 2 bounds cover every tie-break | `build_items` adds `persona_logprobs` of the rescored row to the item features, with a test that the loader and the policy connect (Stage 4b, B1) | **fixed** (commit 3f85d11; E1 on Stage A byte-identical) |

Stale numbers to stop using:
- The June README's "numeric agreement 0.975" is now 38/40 = 0.950.
- "0.867" is the evidence agreement. The final-verdict agreement is 11/15 = 0.733.

### 2.6 Decisions for Pushkar

- [x] **Commit the repository** (done 2026-11-29; 56 changed paths, 820 KB untracked, including `confab/targets.py` and all Stage 1 code; scanned for NVIDIA key patterns, none found). This is needed before pre-registration.

```powershell
git -C D:\emnlp_indus\confab\confab_26 add -A
```

```powershell
git -C D:\emnlp_indus\confab\confab_26 commit -m "Stage A repair, fragility and target modules, E0-E7, TAT-QA and FinQA R1 inputs, audit builder, master v3.3"
```

- [x] **Read section 6 and tag the pre-registration** (done 2026-11-29: annotated tag `prereg-v1`; the tag freezes it):

```powershell
git -C D:\emnlp_indus\confab\confab_26 tag -a prereg-v1 -m "Pre-registration v1: CONFAB_MASTER.md section 6 frozen before R1"
```

- [x] **R1 FinQA pool (F19, F23, L-2026-11-29-22), approved 2026-11-29:** primary = the **1,158 in-scope** untouched items (test 1,025 + dev 133): the 1,178 untouched minus 20 whose gold the frozen grader cannot match when the correct value is written normally (15 empty, 5 leading-dot). Two pre-registered sensitivity splits: without the 275 retrieval-inspected items, and without the 72 program-inconsistent golds. The alternative is all 1,178, which adds 20 items that can carry no event. Recommended: 1,158. Approve before the tag, or say otherwise.
- [ ] **A1 pilot:** both annotators label `runs/2026-11-29_a1_audit_pilot_sheet/audit_sheet.csv` (30 units, 81 cards, about 2 h each).

- [ ] **Rotate all 24 NVIDIA keys** on the NVIDIA portal.
- [ ] **ARR industry paper:** correct or withdraw it (D14).
- [ ] **Second annotator:** who, and by when? Needed for the 30-pair pilot (A1) and the 60-pair overlap (A2).
- [ ] **Approve R1**, the confirmation runs: about 5,500 runs, about 80 model-hours on NIM. Confirm the quota.
- [x] **TAT-QA download** approved and done on 2026-11-29: dev, test and test-gold into `data/raw/tatqa/` (MIT licence; git-blob hashes verified; L-2026-11-29-19).
- [x] **TAT-QA scope (F21, L-2026-11-29-20), approved 2026-11-29:** the confirmatory TAT-QA pool is the **1,018 numeric dev questions** (arithmetic 718, count 32, number-only spans 268), not all 1,668. Text spans, multi-spans and year spans cannot be graded by the frozen grader. Approve before the tag, or say otherwise.
- [ ] **TAT-QA test (1,663 gold answers, now public):** recommended to keep it **sealed** (no normalization, no runs) as a held-out replication set for after the go / no-go or for the camera-ready.
- [ ] **Weak→strong control arm:** choose the pair (a small model answering, a 70B arbitrating) or drop the arm.
- [ ] **R2**, repeated verdicts (about 600 paid calls): optional. Yes or no?
- [ ] **R3**, RouterBench re-grading: in scope for January or not?
- [ ] **Fallback venue** if the go / no-go fails: Findings, or the next ARR cycle.

---

## 3. Existing work and the gaps it leaves

Limitations below are paraphrased from the papers' own text; the full notes are in `literature/limitations_sections_2026-11-28.md`, `literature/top5_gap_fill_2026-11-29.md` and `literature/papers_5-6-7-15_limits_gaps_2026-11-29.md`. Check the paper before quoting it. Numbers in parentheses are arXiv ids.

### 3.1 What exists, area by area

**Routing and cascades.**
- *Which papers.* FrugalGPT (2305.05176), AutoMix (2310.12963), RouteLLM (2406.18665) and RouterBench (2403.12031). From 2026: CRE-Router (2606.27457), Signed Rescue Routing (2609.07786), Compositional Conformal Risk Control (2611.11114), "Predictable performance is suboptimal" (2610.31428), TRIAGE (2611.01174) and RouterWorld (2610.26511); a survey is 2603.04445.
- *What they assume about the target.* All of them learn from, or are evaluated on, per-item labels computed with one grader and one baseline. Examples: "the small model is wrong", "the large model is better (by a judge)", or "gain = rescue − harm".

**Escalation signals.**
- *Evaluating Escalation Signals for LLM Routing* (2610.07354; its "five ways to fool yourself" checklist). It defines three targets (escalation-worthy, rescue, harm) and a calibrated difficulty baseline.
- *Statistical Scouting* (2605.09618). It shows vote entropy finds debate-*safe* items, not debate-*useful* ones.
- *Bayesian Self-Escalation* (2608.24087). It shows that a confidently wrong junior cannot be rescued by any threshold.

**Debate and arbitration.**
- Debate is roughly self-consistency (Smit et al., 2024; 2311.17371), and intrinsic self-correction can hurt (Huang et al., 2024; 2310.01798).
- 2026 work: ARMOR-MAD (2606.13197), Random-NoDup (2609.27150), Mixture of Debaters (2606.29425), Partially Correlated Verifier Cascades (2607.13918).
- These papers report accuracy and tokens, and rarely count correct→wrong flips.

**Labels, judges and estimation with imperfect labels.**
- *Label errors and judges.* Test-set label errors flip model rankings (Northcutt et al., 2021). LLM judges have position and self-preference biases (Zheng et al., 2023). False Floors (2610.01535) shows that which model looks safest depends on the judge. PCCC-RL (2606.05263) shows counterfactual-credit gains vanish under label noise.
- *Estimation.* Prediction-powered inference corrects automatic estimates with a small human sample (Angelopoulos et al., 2023; PPI++ 2311.01453; stratified PPI, Fisch et al., 2024; ARES 2311.09476). Other tools: Dawid–Skene (1979) for grader error rates, difference-score reliability (Lord, 1956; Cronbach & Furby, 1970), misclassification corrections (Rogan & Gladen, 1978; Barron, 1977), and partial identification (Manski, 1990).

**Financial document QA.**
- *Benchmarks.* FinQA (2109.00122), TAT-QA (2105.07624) and FinanceBench (2311.11944).
- *Analyses.* Mathematical reasoning in financial document QA (2402.11194), "Are the financial reasoning from LLMs credible?" (2607.28661) and FinBalance (2606.15949).

### 3.2 The gaps

Each gap lists what is missing, who comes closest (with their own stated limits), why it matters, and how we fill it.

**G1. Escalation targets are treated as fixed ground truth.**
- *Closest work.* Every router learns a target computed once:
  - CRE-Router predicts whether the efficient model is wrong; it says it does not predict whether the strong model can fix it.
  - RouteLLM's GPT-4 judge labels are never human-checked.
  - RouterBench grades MBPP with GPT-4 instead of unit tests.
  - Signed Rescue Routing uses multiple-choice tasks, where correctness is exact, and says free-form answers would need task-specific correctness signals.
  - Evaluating Escalation Signals never varies the grader.
- *Evidence that it matters:*
  - False Floors: the "safest" model depends on the judge.
  - Northcutt et al. (2021): label errors (lower-bound estimate about 3.3%) destabilize benchmark rankings.
  - PCCC-RL (Table 28): the gain over its replay baseline falls from 3.86 to 3.59, 2.85 and 0.12 points as verifier label noise rises to 5%, 10% and 20%.
- *Our evidence.* F3–F8.
- *Fill.* E1–E3, the paired audit (A2), H1–H3.

**G2. Paired labels are differences of two judgments, and nobody models what that does.**
- *Closest work.* Classical measurement theory: difference scores of correlated measurements are unreliable (Lord, 1956; Cronbach & Furby, 1970). Routing papers report rescue and harm counts with no error model for the labels.
- *Why it matters.* Small per-answer error becomes large event error, larger for the rarer event (Prop. 1, Cor. 1).
- *Fill.* Section 4.5; E3; the audit tests the prediction (P1).

**G3. The baseline policy is an unreported free parameter.**
- *Closest work.* None. Cascade and routing papers fix the no-escalation answer (the small model's answer, or a selector's choice) and never report sensitivity to it.
- *Our evidence.* F1–F3 and F7–F10. The tie-break decides 69–86% of same-family rows, and the sign of $\Delta$ is unidentified in 3 of 6 arms.
- *Fill.* Prop. 2 (sharp bounds) and Prop. 3 (policy-invariant core); E1, E5.

**G4. Harm is under-measured.**
- *Closest work:*
  - Random-NoDup reports accuracy and tokens but never counts correct→wrong flips.
  - Mixture of Debaters reports accuracy only.
  - Compositional CRC's guarantee covers accepted errors, not overwrites of correct answers, and excludes fallback answers.
  - Signed Rescue Routing names the harm case, but on multiple-choice tasks.
- *Why it matters.* Harms are rarer than rescues, so their labels are the noisiest (Cor. 1): fake-harm share 37–80% against 17–38% for rescues (F13).
- *Fill.* Split harms into override and selection types (Prop. 3); audited harm precision (H3).

**G5. Evidence-grounded correctness changes the target, and question-only signals cannot see it.**
- *Closest work.* TRIAGE, Proposition 1: when only the evidence changes, any router that reads only the question has AUROC exactly 0.5. Its limits are one corpus, one judge version, and a detection signal repaired after a failed pre-registered prediction.
- *Our evidence.* FinanceBench citation-only rescues are 45% (F11). Benchmark gold answers come from single annotators (FinQA, TAT-QA, FinanceBench).
- *Fill.* Decompose each event by criterion (E2); report value and evidence targets separately.

**G6. Signal comparisons lack uncertainty and confuse ranking with operating point.**
- *Closest work:*
  - Evaluating Escalation Signals has no intervals on its knowledge-base AUROC figures, including the drop from 0.908 to 0.518, because per-item scores were not saved.
  - The routing survey notes that methods rarely share a metric, model pool or cost basis.
  - Statistical Scouting uses N = 300.
  - Compositional CRC uses 300 test items per set, single runs and no tests.
  - Card et al. (2020): many NLP comparisons are underpowered.
- *Fill.* Lemma 1 (AUROC for ranking), AP lift and operating points, paired bootstrap clustered by document, Holm correction, and the power table (section 4.8).

**G7. Agreement signals are blind to "both agree but wrong".**
- *Closest work:*
  - Statistical Scouting: about 66% of the items where debate helps are unanimous and wrong.
  - Bayesian Self-Escalation: confidently wrong juniors defeat any threshold.
  - Partially Correlated Verifier Cascades: a shared blind spot caps what any number of checks can extract. That result is theory only, validated on synthetic data.
- *In our terms.* Repairs on items where both personas agree are invisible to conflict features.
- *Fill.* The both-agree-wrong slice (E6), and a deterministic arithmetic probe (section 8, item 13).

**G8. Same-tier arbitration over structured financial answers is missing.**
- *Closest work:*
  - Signed Rescue Routing, Evaluating Escalation Signals, CRE-Router and TRIAGE escalate weak→strong.
  - ARMOR-MAD and other debate papers use multiple-choice or short answers.
  - TRIAGE warns that a small tier gap hides end-to-end gains. Ours is small too: Llama 0.644 against Qwen 0.636 single-model accuracy on FinQA.
- *Fill.* Our setting (JSON answers with value, unit, period and operand quotes), plus a weak→strong control arm.

### 3.3 What we take, and what we leave

**Take** (each item is used in a named experiment):

| Paper | What we take | Used in |
|---|---|---|
| Signed Rescue Routing (2609.07786) | Signed target (rescue − harm) and its two-head predictor, as a baseline trained on our labels | E4 |
| Evaluating Escalation Signals (2610.07354) | Report three targets side by side; an isotonic-calibrated difficulty baseline; save per-item scores | E4 |
| False Floors (2610.01535) | Vary the judge; the closest precedent, cited prominently | E2, intro |
| PCCC-RL (2606.05263) | Label-noise sweep at 0/5/10/20%; sampling-probability weighting | E3, A2 |
| Statistical Scouting (2605.09618) | Both-agree-wrong slice; format-only control; matched token ceiling | E6, R1 variant |
| TRIAGE (2611.01174) | Evidence-only argument (its Prop. 1); report the tier gap per arm | E2, E4 |
| Partially Correlated Verifier Cascades (2607.13918) | Blind-spot ceiling as theory for the persona plateau; the repeated-verdict protocol | R2 |
| Compositional CRC (2611.11114) | Best single model as a baseline in every table | E4, E5 |
| Random-NoDup (2609.27150) | Token-matched comparisons; its missing harm count is our gap G4 | E4 |
| Routing survey (2603.04445) | Separate discrimination (AUROC) from operating point | E4 |
| Causal methods for LLM evaluation (2605.25998) | Identification statement: our logs observe both outcomes for every item, so no off-policy correction is needed | section 4.1 |
| The Replay Gap (2608.08239) | Why we do not replay: our counterfactuals are exhaustive logs of a stateless call | section 4.1 |
| CRE-Router (2606.27457) | "Predicting error is not predicting fixability", supporting rescue ≠ error | intro |
| Predictable performance is suboptimal (2610.31428) | A bound explaining small same-tier gains | discussion |
| Math reasoning in financial document QA (2402.11194) | Reasoning-type strata (steps, operations) | E6 |
| FinBalance (2606.15949) | Deterministic replay as a probe for agree-but-wrong items | section 8, item 13 |
| Financial reasoning credible? (2607.28661) | Trap items and expert-consensus reporting in the audit protocol | A2 |
| RouterBench (2403.12031) | Public raw responses for re-grading outside finance | R3 |

**Leave** (cite once or not at all):
- Mixture of Debaters (2606.29425): training-based self-debate, with no training-free control. Cite once.
- DR-Sparse (2609.00662): simulator only, and our logs have no time index. Skip.
- TACIT-Switch (2608.27911): one-way handoff in agents. Skip.
- Bayesian Self-Escalation (2608.24087): token-stream architecture. Cite once, for the confident-wrong blind spot.
- ARMOR-MAD (2606.13197): cite as the heterogeneous-debate counterpoint. We do not claim that personas beat cross-family.
- FIND, FinMMR (2508.04625), FinTrust (2510.15232): multimodal or trust benchmarks, out of scope.
- Conformal harm control as a contribution: Compositional CRC's guarantee excludes fallbacks and assumes exchangeability.

### 3.4 Preprints and novelty

Preprints do not threaten the contribution, for two reasons.

**The ARR policy.**
- Papers that appear less than 3 months before the submission deadline are *contemporaneous*. Authors are not obliged to make detailed comparisons that need new experiments, and reviewers are told to disregard contemporaneous papers when judging novelty. They should still be cited and discussed where feasible.
- With the 2027-01-04 deadline, everything first posted after **2026-10-04** is contemporaneous. That covers TRIAGE, Compositional CRC, Evaluating Escalation Signals (posted 2026-10-05), RouterWorld and "Predictable performance". False Floors (2610.01535) is borderline: check its v1 date.
- Sources: the [ARR CFP](https://aclrollingreview.org/cfp), the [ACL submission and citation policy](https://acl-org.github.io/policies/submission) and the [ACL reviewer guidelines](https://acl-org.github.io/policies/reviewers).

**Substance.** None of these papers asks whether the escalation target itself is identified.

What no prior paper does, which is our novelty:
1. Treat the escalation target as an *estimand*, with a definition, a policy and a measurement error, and show that it is only partially identified (sharp bounds; sign unidentified in half the arms).
2. Separate selection value from repair value, which gives targets that do not depend on the baseline policy.
3. Give a closed-form amplification law for paired labels, with the harm asymmetry, and check it against a paired human audit.
4. Correct target rates with stratified PPI using a paired audit, in evidence-grounded financial QA, and release the audit.

**Positioning sentences for the paper:**
- *Signed Rescue Routing.* "SRR optimizes a signed target that we show is often not identified. Their multiple-choice setting makes grading exact, which hides the definition and measurement axes. We add their predictor as a baseline."
- *Evaluating Escalation Signals.* "They compare signals across three targets. We show the targets themselves move, and give the conditions under which rankings survive (Lemma 1)."
- *False Floors.* "They show judge dependence for single-model safety rates. Paired targets are worse: their noise is amplified by $1/r$, and they also depend on the baseline policy."

---

## 4. Theory: why the targets move and what can still be recovered

### 4.1 Setup

We use the notation of section 1.3. Two facts about our logs make the analysis possible:
- **Exhaustive outcomes.** In Stage A the arbitrator ran on every item, so for each item both candidate answers, the selector's choice and the escalated answer are observed. Any baseline policy over $\{a_i, b_i\}$ and any gate can be evaluated offline, with no off-policy correction. In logged routing, by contrast, only the chosen branch is seen (2605.25998); and replaying agent trajectories is unreliable (2608.08239).
- **Deterministic grading.** The automatic grader is a fixed function, so every target can be recomputed under every definition.

### 4.2 The gate is a plug-in Bayes rule

Score each escalation with utility $u = R - \lambda H - c$: a gain of 1 for a rescue, a loss of $\lambda$ for a harm, and a cost $c$ for the call. The policy that maximizes expected utility escalates item $x$ if and only if

$$\Pr[R=1 \mid x] - \lambda\,\Pr[H=1 \mid x] > c.$$

*Proof.* Maximize $\mathbb E[e(x)\,(R - \lambda H - c)]$ separately for each $x$. The same argument gives Chow's reject rule (Chow, 1970). ∎

The frozen gate is this rule with $\lambda = 1.5$, $c = \tau = 0.0601$ and logistic estimates of the two probabilities.

*In plain words:* a gate is only as good as its estimates of "will escalation help" and "will it hurt", and those estimates are fitted to the targets. If the targets move (sections 4.3–4.5), the gate learns a moving object, and so does its evaluation.

### 4.3 Axis A: the definition of correct

Supported correctness is a product of binary checks:

$$Y^{\mathrm{sup}} = Y^{\mathrm{val}}\; Y^{\mathrm{unit}}\; Y^{\mathrm{per}}\; Y^{\mathrm{evid}}\; Y^{\mathrm{calc}}$$

These are value, unit, period, evidence support, and calculation consistency. Two consequences follow.

1. **Targets are not monotone in the grader.** A stricter grader ($g' \le g$ for every answer) can only lower accuracy. But $R = (1 - Y(s))\,Y(f)$ can rise (the baseline now fails) or fall (the escalated answer now fails). So "a stricter grader" has no predictable effect on rescue or harm counts; they must be recomputed. Example: FinanceBench/Llama has 4 rescues under value-only grading and 11 under the stricter supported grading (E0).
2. **Every event has a mechanism.** For each supported rescue, record which checks flipped from failing to passing. A *citation-only* rescue flips only $Y^{\mathrm{evid}}$: the value did not change (F11). Value repair and evidence repair are different targets, to be reported separately (E2).

### 4.4 Axis B: the baseline policy

Let $T$ be the items on which the selector reaches its last rule (tie → answer A). On $T$ the two persona answers are indistinguishable to the selector. Let $\Pi$ be all selectors that agree with the frozen one outside $T$ and pick either answer on each item of $T$. Write $\mathcal R^A$ and $\mathcal R^B$ for the rescue sets under "tie → A" and "tie → B".

**Proposition 2 (sharp bounds).** Over $\pi \in \Pi$, the rescue count takes exactly the integer values in

$$\big[\,\lvert \mathcal R^A \cap \mathcal R^B\rvert,\ \lvert \mathcal R^A \cup \mathcal R^B\rvert\,\big],$$

and likewise for harms. With $v_i = R_i - H_i$, the net value $N\Delta = \sum_i v_i$ ranges over

$$\Big[\sum_{i \notin T} v_i + \sum_{i \in T}\min(v_i^A, v_i^B),\ \ \sum_{i \notin T} v_i + \sum_{i \in T}\max(v_i^A, v_i^B)\Big].$$

*Proof.* Outside $T$ every event is fixed. On $T$ the choice is binary and separate for each item, so each item contributes its own minimum or maximum. Switching items one at a time reaches every value in between. ∎

These are partial-identification bounds in the sense of Manski (1990): the data and the admissible policy class pin the target down only to an interval. They need no assumptions and are computed from logs.

*In plain words:* when the selector cannot choose, the researcher chooses for it, and that choice can move the rescue count anywhere inside this interval.

Supported grader, counts (FinanceBench N = 100, FinQA N = 500). Computed by E1 (`runs/2026-11-29_e1_policy_bounds/`), which reproduces the read-only check of 2026-11-29 exactly and asserts P3 and P4.

| Arm | Rescues: frozen [bounds] | Harms: frozen [bounds] | Net $N\Delta$: frozen [bounds] | Sign of $\Delta$ identified? |
|---|---|---|---|---|
| FinanceBench / Llama | 11 [9, 14] | 2 [2, 2] | +9 [+7, +12] | yes |
| FinanceBench / Qwen | 6 [6, 7] | 2 [1, 2] | +4 [+4, +6] | yes |
| FinanceBench / cross | 5 [3, 7] | 4 [4, 4] | +1 [−1, +3] | **no** |
| FinQA / Llama | 29 [13, 46] | 14 [7, 18] | +15 [−5, +39] | **no** |
| FinQA / Qwen | 20 [12, 27] | 3 [3, 5] | +17 [+7, +24] | yes |
| FinQA / cross | 23 [18, 28] | 18 [16, 24] | +5 [−6, +12] | **no** |

Under value-only grading the sign is unidentified in the same three arms, and the FinanceBench/Llama lower bound touches zero ([0, +5]).

**Proposition 3 (the policy-invariant core).** Classify each item by the persona outcomes $(Y(a), Y(b))$:
- **Both wrong.** For every selector, $R = Y(f)$ and $H = 0$. A rescue here is a **repair**: escalation produced a correct answer that neither persona had.
- **Both right.** For every selector, $R = 0$ and $H = 1 - Y(f)$. A harm here is an **override**: escalation overturned two correct answers.
- **Split** (one right, one wrong). The event depends on the selector. These are **selection** rescues and harms; a better selector could have produced the same outcome with no escalation.

So repair rescues and override harms are the same under every baseline policy, and all policy fragility lives in the split items. ∎

**The headroom identity.** Let $\pi^\star$ be the oracle selector: it picks a correct persona answer whenever one exists. It needs the truth, so it is an upper bound, not a usable policy. Then

$$\underbrace{\mathrm{acc}(f) - \mathrm{acc}(s^{\pi_0})}_{\text{measured gain}} \;=\; \underbrace{\mathrm{acc}(s^{\pi^\star}) - \mathrm{acc}(s^{\pi_0})}_{\text{selection headroom}\ \ge\ 0} \;+\; \underbrace{\mathrm{acc}(f) - \mathrm{acc}(s^{\pi^\star})}_{\text{gain over the best selector}}$$

Supported grader; events are counts, gains are percentage points; E1.

| Arm | Rescues: repair + selection | Harms: override + selection | Measured gain | Selection headroom | Gain over the best selector |
|---|---|---|---:|---:|---:|
| FinanceBench / Llama | 9 + 2 | 1 + 1 | +9.0 | 2.0 | +7.0 |
| FinanceBench / Qwen | 5 + 1 | 1 + 1 | +4.0 | 2.0 | +2.0 |
| FinanceBench / cross | 3 + 2 | 1 + 3 | +1.0 | 2.0 | −1.0 |
| FinQA / Llama | 11 + 18 | 3 + 11 | +3.0 | 4.6 | −1.6 |
| FinQA / Qwen | 12 + 8 | 2 + 1 | +3.4 | 2.2 | +1.2 |
| FinQA / cross | 6 + 17 | 4 + 14 | +1.0 | 5.4 | −4.4 |
| **All arms** | **46 + 48** | **12 + 31** | | | |

*In plain words:*
- Half of all observed rescues (48 of 94), and most harms (31 of 43), are selection events.
- On FinQA, the selection headroom is larger than arbitration's whole measured gain in the Llama and cross-family arms.
- What escalation should be credited with is repair minus override (plus whatever part of the selection term a realistic selector cannot get).

This gives the constructive targets of section 5:
- repair target $R^{\mathrm{rep}} = \mathbb 1[\text{all candidates wrong} \wedge Y(f) = 1]$;
- override target $H^{\mathrm{ovr}} = \mathbb 1[\text{all candidates right} \wedge Y(f) = 0]$;
- a separate selection target, which belongs to the selector.

### 4.5 Axis C: grader error

**Assumption M1.** On items whose two compared answers differ, the grader errs independently on each answer. Its false-positive rate is $\alpha$ (a wrong answer judged right) and its false-negative rate is $\beta$ (a right answer judged wrong). On *value-identical* pairs with the same truth, both answers get the same value judgment, so they cannot produce a fake event.

Let $q_{uv}$ be the mass of items in the differing stratum with $(Y(s), Y(f)) = (u, v)$, so $q_{01} = r$ and $q_{10} = h$.

**Proposition 1 (fake events).** Under M1,

$$\mathbb E[\hat r] = (1-\alpha)(1-\beta)\,r \;+\; \underbrace{\alpha(1-\alpha)\,q_{00} + \beta(1-\beta)\,q_{11}}_{S} \;+\; \alpha\beta\,h,$$

$$\mathbb E[\hat h] = (1-\alpha)(1-\beta)\,h \;+\; S \;+\; \alpha\beta\,r.$$

*Proof.* A rescue is observed when the baseline is judged wrong and the escalated answer is judged right. Sum the probability of that pair of judgments over the four true outcomes; independence makes each term a product. ∎

The fake mass $S$ comes from the large "no change" cells $q_{00}$ and $q_{11}$, and it is **the same for rescues and harms**.

**Corollary 1 (harm labels are noisier whenever harms are rarer).** Define the precision of observed rescues as $\pi_R = (1-\alpha)(1-\beta)\,r / \mathbb E[\hat r]$, and $\pi_H$ likewise. Then

$$\pi_H < \pi_R \iff h < r.$$

*Proof.* Cross-multiplying, $\pi_H < \pi_R$ holds exactly when $(h - r)\,\big(S + \alpha\beta\,(h + r)\big) < 0$. The second factor is positive. ∎

In E0 at $\alpha = \beta = 2.5\%$, fake rescues are 17–38% and fake harms 37–80%. With identical pairs protected they are 3–11% and 13–33%. Harm labels are 1.2–4.9 times more contaminated than rescue labels (F13).

**Corollary 2 (the amplification factor).** Set $\alpha = \beta = \varepsilon$ and drop the $\varepsilon^2$ term. The odds that an observed rescue is fake are

$$\frac{\text{fake}}{\text{real}} \approx \frac{\varepsilon}{1 - \varepsilon}\,\kappa_R, \qquad \kappa_R = \frac{q_{00} + q_{11}}{r}.$$

Here $\kappa$ is the ratio of the "no change" background to the event signal. For FinQA/Llama, $\kappa_R = 0.914 / 0.058 = 15.8$. So a 2.5% per-answer error gives fake:real = 0.41, which is 29% fake rescues. For harms, $\kappa_H = 32.6$ gives 46% fake. E0 computed 0.288 and 0.456 exactly.

**The physics and measurement view.** This is the classic problem of measuring a small difference between two large, noisy readings.
- *Numerical analysis.* The relative condition number of $x - y$ is $(\lvert x\rvert + \lvert y\rvert) / \lvert x - y\rvert$. Here $\kappa$ plays that role, and $\varepsilon\kappa$ is the noise-to-signal ratio.
- *Psychometrics* found the same thing for difference scores (Lord, 1956; Cronbach & Furby, 1970). With equal variances, the reliability of $D = X - Y$ is

$$\rho_D = \frac{\rho_X + \rho_Y - 2\rho_{XY}}{2 - 2\rho_{XY}}.$$

  Baseline and escalated correctness are strongly correlated: on FinQA/Llama, $\phi = 0.81$. With a per-answer reliability of 0.9, $\rho_D = (1.8 - 1.62)/(2 - 1.62) = 0.47$. A good grader still produces poor difference labels.

Two design lessons follow, as in physics:
- *Reduce the background.* Stratify, and protect identical answers.
- *Measure the difference directly.* The audit shows both answers side by side, blinded and in random order. An annotator's errors on the two answers are then positively correlated and cancel in the difference.

**The bracket.** The independent model (all pairs) and the protected model (identical pairs excluded) bracket the truth whenever errors on value-identical pairs are positively correlated. Under supported grading the protected model is optimistic, because evidence judgments can still differ on value-identical pairs. Report both.

### 4.6 What grader error does to signal evaluation

**Lemma 1 (attenuation under class-conditional noise).** Take any escalation signal $s$, the true event $E$ and the observed event $\hat E$. Suppose the noise is class-conditional: given $E$, $\hat E$ does not depend on $s$. Let $a = \Pr[E = 0 \mid \hat E = 1]$ (the fake share among observed events) and $b = \Pr[E = 1 \mid \hat E = 0]$ (the hidden share among observed non-events). Then

$$\mathrm{AUROC}_{\mathrm{obs}}(s) - \tfrac12 = (1 - a - b)\,\big(\mathrm{AUROC}_{\mathrm{true}}(s) - \tfrac12\big).$$

*Proof.*
- The observed positives are the mixture $(1-a)P + aN$ of the true-positive and true-negative score distributions. The observed negatives are $bP + (1-b)N$.
- AUROC is bilinear in the two distributions, with $\mathrm{AUC}(P,N) = A$, $\mathrm{AUC}(N,P) = 1 - A$, and $\mathrm{AUC}(P,P) = \mathrm{AUC}(N,N) = \tfrac12$ (ties count one half).
- Expanding gives $A(1 - a - b) + \tfrac12(a + b)$. ∎

This is the mutual-contamination result (Scott et al., 2013; Menon et al., 2015).

Consequences:
1. **Every signal is pulled toward 0.5 by the same factor.** So under class-conditional noise, the population ranking of signals by AUROC does not change. For FinQA/Llama at 2.5% error the factor is 0.71: a true AUROC of 0.70 is observed as 0.64.
2. **A diagnostic.** If rankings flip between a noisy and a clean target by more than sampling error, then either the noise depends on the signal or the definition itself changed. An example of the first: grader errors that track answer format, which also drives the structural features.
3. **Average precision is not protected.** AP depends on prevalence, which noise inflates, so AP-lift comparisons across graders mix a change of target with noise. Rank signals with AUROC; judge their usefulness with AP lift and operating points; report both.

**When the noise is not class-conditional (E3).** Grader errors act on answers, not on events. If value-identical baseline/final pairs share their judgment (the protected model), they cannot produce a fake event. So fake events come only from items whose answers differ, and those items score high on every routing signal (disagreement, low confidence, hard rules). The fakes then look like true positives, and the observed AUROC excess shrinks *less* than $(1-a-b)$ predicts.
- *Measured* (E3, FinQA arms, Monte Carlo SE about 0.0005): the ratio of observed to predicted excess is 1.02–1.08 at $\varepsilon = 2.5\%$, 1.03–1.16 at 5%, and 1.07–1.32 at 10%. Under class-conditional flips with the same $a$ and $b$, it is 1.00–1.01.
- *Consequences.* (i) Lemma 1 is a conservative correction: $\tfrac12 + (1-a-b)(A_{\mathrm{true}} - \tfrac12)$ is a lower bound on the observed AUROC under protected judgment noise. (ii) The inflation differs by signal (at 10%, FinQA/Llama: 1.07 for the binary hard-rule flag, 1.25 for answer dissimilarity), so close signals can swap order. (iii) Check P2 must allow this direction: the audit is expected to find the automatic AUROC at or slightly above the Lemma 1 prediction.

**A noise floor for agreement on event sets.** Take two graders with the same definition and independent errors, each with event recall $\rho$ and precision $\pi$. Their rescue sets overlap at about

$$J \approx \frac{\rho}{2/\pi - \rho}.$$

*Derivation.* The true set has $t$ items. Each grader keeps a true item with probability $\rho$ and adds $\rho t (1 - \pi)/\pi$ fake items, which almost never coincide. The intersection is about $\rho^2 t$ and the union about $2\rho t / \pi - \rho^2 t$.

For FinQA/Llama at 2.5% error ($\rho = 0.95$), $J \approx 0.51$ under the independent model and $0.78$ under the protected one. So two careful annotators who agree on 97.5% of answers may agree on only about half of the rescues. Agreement on events must be judged against this floor, not against 1. E3 confirms the approximation: across the 6 arms the simulated overlap of two independent graders is within 0.013 of the formula on FinQA and within 0.031 on the smaller FinanceBench arms, where the formula is slightly pessimistic.

### 4.7 Recovering the truth from a small audit

| Estimator | Formula | Assumes | Role |
|---|---|---|---|
| Rogan–Gladen and its matrix form | single rate: $p = (\hat p - \alpha)/(1 - \alpha - \beta)$ (Rogan & Gladen, 1978); paired table: $\hat Q = M Q M^{\top}$, where $M$ maps true to observed labels ($M_{00} = 1-\alpha$, $M_{01} = \beta$, $M_{10} = \alpha$, $M_{11} = 1-\beta$), so $Q = M^{-1}\hat Q M^{-\top}$ (Barron, 1977) | M1 and known $\alpha$, $\beta$ | check; variance grows like $(1-\alpha-\beta)^{-4}$ |
| Stratified PPI | below | random sampling within strata | **primary** |
| Dawid–Skene | EM over several graders' votes estimates each grader's confusion matrix and the latent truth (Dawid & Skene, 1979) | at least 3 graders per item, conditionally independent given the truth | sensitivity analysis (automatic graders share a parser, so independence is doubtful) |

**Stratified prediction-powered inference.** Automatic labels $\hat E_i$ exist on all $N$ items. Human labels $E_j$ come from a random sample within each stratum $k$, with weights $w_k = N_k / N$ and sample sizes $n_k$:

$$\hat\theta = \sum_k w_k\Big[\frac{1}{N_k}\sum_{i \in k}\hat E_i + \frac{1}{n_k}\sum_{j \in \mathcal A_k}\big(E_j - \hat E_j\big)\Big],\qquad \widehat{\mathrm{Var}}(\hat\theta) \approx \sum_k w_k^2\Big[\frac{\hat\sigma^2_{\hat E,k}}{N_k} + \frac{\hat\sigma^2_{E - \hat E,k}}{n_k}\Big].$$

The estimate is unbiased for the human-labelled rate whenever the audit is a random sample within each stratum; no noise model is needed (Angelopoulos et al., 2023; Fisch et al., 2024). It is implemented as `confab.fragility.stratified_difference_estimate`; Dawid–Skene is `confab.fragility.dawid_skene_binary`.

**How many audit pairs (Neyman allocation).** For a fixed total of $n$ pairs, variance is smallest with $n_k \propto w_k \sigma_k$, where $\sigma_k$ is the standard deviation of $E - \hat E$ in stratum $k$ (Neyman, 1934). Then $\mathrm{Var}(\hat\theta) \approx (\sum_k w_k \sigma_k)^2 / n$.

*Worked example.* Observed events are 7% of items with $\sigma \approx 0.46$; non-events are 93% with $\sigma \approx 0.07$. Then $\sum_k w_k\sigma_k \approx 0.097$. A precision of ±1.5 points needs about 160 pairs, and ±1 point about 360. Disagreement concentrates in observed events, but most of the mass is in non-events, so both strata need audit pairs.

**Intervals.**
- Proportions: Wilson (1927).
- Differences: paired bootstrap (Efron, 1979). Resample documents rather than items when items share a filing (Field & Welsh, 2007).
- Paired accuracy: exact McNemar (1947).
- Families of tests: Holm (1979).

### 4.8 Power

A test of escalation against the baseline uses only the discordant items (rescues plus harms). Let $\psi = r / (r + h)$. A two-sided 5% sign test with 80% power needs about

$$n_d \approx \frac{\big(z_{0.975}\cdot\tfrac12 + z_{0.80}\sqrt{\psi(1-\psi)}\big)^2}{(\psi - \tfrac12)^2}$$

discordant items:

| $\psi$ | 0.60 | 0.63 | 0.67 | 0.70 | 0.80 |
|---|---:|---:|---:|---:|---:|
| $n_d$ needed | 194 | 114 | 66 | 47 | 20 |

In E0:
- FinQA/Llama has 43 discordant items at $\psi = 0.67$; it needs 66.
- FinQA/cross has 41 at $\psi = 0.56$; it needs about 525.
- The FinanceBench arms have only 8–13.

This is why most E0 signal comparisons are inconclusive (F15): the problem is power as much as grading (Card et al., 2020).

For the confirmation runs:
- Untouched FinQA has 1,158 in-scope items (F19, F23). At the June Llama discordance rate (8.6%), that gives about 100 discordant items, enough to detect $\psi \ge 0.64$ (0.639; it was 0.638 for 1,178).
- **Harms are the bottleneck.** At Qwen's June harm rate (0.6%) we expect about 7 harms on FinQA and about 6 on the 1,018 in-scope TAT-QA questions, so about 13 pooled. All are below the 20-event minimum (D6, D9). Report Qwen harm results as descriptive, or pool families for harm-side tests.

---

## 5. What we propose and how it flows

### 5.1 The proposal in plain words

1. **Name the target.** Every rescue or harm number states its grader (the definition) and its baseline policy.
2. **Report what the data identify.** Give the sharp interval over admissible tie-breaks next to the frozen number. Split events into repair, selection and override. Credit escalation with repair minus override, and credit the selector with selection.
3. **Measure the grader instead of assuming it.**
   - Use a paired human audit: both answers of an item, blinded and in random order, with two annotators on an overlap.
   - It gives per-answer error rates and the audited precision of events.
4. **Correct, then compare.**
   - Estimate the true rescue and harm rates with stratified PPI.
   - Compare signals by AUROC, which is stable under class-conditional noise, and by operating points.
   - Use paired bootstrap intervals clustered by document, with Holm correction.
5. **Publish a Target Card** (section 5.4) with every routing result, so readers can see how fragile a claim is.

| Step | Simple version | Technical version | Closes |
|---|---|---|---|
| 1 | say which grader and which baseline | targets indexed by $(g, \pi)$ | G1, D1 |
| 2 | give the range, not one number | Prop. 2 bounds; Prop. 3 decomposition | G3, D1 |
| 3 | check the checker | paired audit; per-answer $\alpha, \beta$; event precision | G1, G2, D5 |
| 4 | fix the numbers before comparing | stratified PPI; Lemma 1; clustered bootstrap; Holm | G2, G6 |
| 5 | make it reusable | Target Card | G1–G8 |

### 5.2 Flow chart

```mermaid
flowchart TD
    L["Exhaustive logs: for every item, persona A, persona B, selector choice, arbitrated answer"] --> T["Target builder: grader g x baseline policy pi"]
    T --> AXA["Axis A, definition: value-only, supported, strict; which check flipped"]
    T --> AXB["Axis B, policy: sharp bounds; repair, selection, override"]
    T --> AXC["Axis C, measurement: fake-event bracket from the noise model"]
    AU["Paired human audit: 2 annotators, blinded pairs, stratified sample"] --> EST["Estimators: stratified PPI (primary), matrix correction, Dawid-Skene"]
    AXC --> EST
    AXA --> SIG["Signal and router evaluation: AUROC, AP lift, operating points, clustered bootstrap, Holm"]
    AXB --> SIG
    EST --> SIG
    SIG --> HYP["Hypotheses H1-H5 and model checks P1-P4"]
    HYP --> GO{"Go / no-go, 2026-12-14"}
    GO -- go --> PAPER["Target Cards + paper + release"]
    GO -- no-go --> FALL["Resource + replication paper (Findings or next cycle)"]
```

### 5.3 Components and where they live

| Component | What it computes | Where | Status |
|---|---|---|---|
| Target builder | $R$, $H$ per item for any grader $g$ and policy $\pi$ | `confab/targets.py` | **done** |
| Grader registry | `value`, `answer` (value + unit + period), `supported` (frozen v3.2), `supported_no_fallback`, `supported_strict`, `value_strict`; optional LLM judge (paid) later. Variants re-run v3.2 with one rule switched off (`targets.evaluator_variant`); `evaluators.py` is untouched | `confab/targets.py` | **done** (unit-strict and evidence-only dropped: neither is a correctness definition anyone uses; the per-check mechanism split replaces evidence-only) |
| Policy registry | `s8b_tieA` (frozen), `s8b_tieB`, `s8b_tie_random`, `evidence_first`, `calc_first`, `s8b_logprob` (Amendment 1), `oracle`, `anti_oracle` | `confab/targets.py` | **done** |
| Bounds and decomposition | Prop. 2 and Prop. 3; headroom identity | `confab/targets.py` | **done** |
| Noise model | Prop. 1 bracket | `confab/fragility.py::observed_event_rates` | done; checked by E3 |
| Estimators | stratified PPI, Dawid–Skene, matrix correction, Rogan–Gladen, Neyman allocation, sign-test power | `confab/fragility.py` | **done** |
| Intervals | Wilson, paired bootstrap, filing-clustered bootstrap with a percentile p-value, tie-aware AUROC | `confab/fragility.py` | **done** |
| Paired audit builder | blinded answer cards, seeded order, 7 exclusive strata, inclusion probabilities, overlap sheet, hidden key | `scripts/build_paired_audit.py` | **done** |
| Analyses E1–E7 | everything in Stage 1 | `scripts/analyze_target_fragility.py --analysis e1 ... e7` | **done**; Target Cards come with C1 |

### 5.4 The Target Card

Report this block for every arm and every routing result.

1. **Candidates and escalation.** What answers exist before escalation, and what the escalation does.
2. **Grader.** Its definition, version, and any fallbacks (for example "any number matches").
3. **Baseline policy.** Its tie-break rule and its tie share.
4. **Joint outcome table.** $p_{00}, p_{01}, p_{10}, p_{11}$, and the share of split items.
5. **Events by mechanism.** Repair, selection and override; and by criterion (value, evidence, unit, period, format).
6. **Sharp policy bounds.** For $r$, $h$ and $\Delta$.
7. **Audited per-answer error.** $\alpha$ and $\beta$ with Wilson intervals, and the fake-event bracket.
8. **Corrected rates.** $r$, $h$ and $\Delta$ by stratified PPI, with intervals.
9. **Signal metrics.** AUROC (ranking), AP lift and operating points (usefulness), with paired clustered bootstrap intervals.
10. **Power.** Discordant items, and the smallest detectable $\psi$.

The format follows Model Cards (Mitchell et al., 2019) and Datasheets (Gebru et al., 2021).

---

## 6. Hypotheses (pre-registration draft)

These are fixed before any confirmation data is loaded. **Frozen on 2026-11-29 at the git tag `prereg-v1`** (L-2026-11-29-23); any later change is a logged deviation.

> **Amendment 1 (`prereg-v1.1`, 2026-12-05; D21, L-2026-12-05-03).** Made, committed, tagged and pushed before any R1 item was sent to any model. The frozen text below stands; where it names models, this amendment replaces it.
> - *Why.* NVIDIA NIM retired both persona models of section 7.2 before the freeze: `qwen/qwen3-next-80b-a3b-instruct` on 2026-07-27 and `meta/llama-3.3-70b-instruct` on 2026-08-26 (HTTP 410). No free endpoint serves either. A quantized self-hosted copy (the only option on Kaggle GPUs) would change the policy more than a clean model swap, and would still not be the June system.
> - *Family slots.* "Llama" becomes `nemotron`: `nvidia/nemotron-3.5-super-vl-120b-a12b` (served as `nemotron-3.5-super-120b-a12b`) for both personas and the arbitrator. "Qwen" becomes `minimax`: `minimaxai/minimax-m3.1-flash` for both personas and the arbitrator. The cross-family arm is A = nemotron, B = minimax, arbitrator nemotron. The primary arms are FinQA and TAT-QA × {nemotron, minimax}. Config: `configs/r1_v1_1_config.json`, which inherits the pinned pilot config and replaces only `model_families`.
> - *How they were chosen.* The candidates were the NIM chat models that answered within 60 s and returned token log-probabilities (L-2026-12-05-02). A selection rule was written into `runs/2026-12-05_r1_model_screen/report.md` before a 30-item screen on used FinQA dev items. Accuracy was not a criterion. Both models passed.
> - *Decoding.* Thinking is off for personas and same-tier arbitrators (`chat_template_kwargs.enable_thinking = false`; MiniMax does not think in `json_object` mode), so the frozen temperatures and `max_tokens` stay valid. Both families use the generation ladder `json_object` → `prompt_only` (the June Qwen setting). Every call requests token log-probabilities.
> - *Unchanged.* Data, scope rules and sensitivity splits; hypotheses H1–H6 and their thresholds; the primary policy (frozen S8b with verbalized confidence); the primary grader (v3.2 supported); prompts, answer contract and schema repair; gate v7; retrieval (BM25, top 8); the decision rule and its date.
> - *Added, registered now, outside the decision rule.*
>   - Policy `s8b_logprob` (`confab/targets.py`): S8b with each persona's mean token log-probability over its `answer` string in place of verbalized confidence (higher wins; exact equality falls to answer A; if either log-probability is missing, the frozen choice stands). Reported with how much it narrows the Prop. 2 interval (section 8, item 11).
>   - Secondary arm `w2s` (weak→strong): personas `nvidia/nemotron-3.5-lightning-30b-a3b` with thinking off; arbitrator `nvidia/nemotron-3-ultra-550b-a55b` with thinking on (`max_tokens` 8,192).
>   - Strong baselines, all exploratory: the strongest single model (`ultra`: Nemotron-3-Ultra-550B, thinking on, `max_tokens` 8,192); self-consistency with k = 5 at temperature 0.7 (replaces June's k = 3); and confidence cascades computed offline from the exhaustive logs. A cascade escalates when the persona's log-probability, its verbalized confidence or its 5-sample agreement is below a threshold. The threshold matches the gate's escalation rate in the same arm, so the comparison is budget-matched.
> - *Expected effect, stated before R1.* In the screen the new personas split on 1–3 of 30 items, against about 9% discordance in June. By Prop. 3, tie-break fragility can live only in split items. The primary arms will therefore carry fewer policy-sensitive events than June, and H2 is harder to meet. The power figures of section 4.8 assumed June rates; R1 reports the realized discordant counts and the smallest detectable ψ.
> - *Not allowed.* Choosing weaker models to buy events; changing anything above after R1 rows are read.
- **Confirmation data**, from run R1:
  - **FinQA: the 1,158 in-scope untouched items** (official test 1,025 + official dev 133; F19, F23), `data/derived/finqa_r1_in_scope.jsonl`, SHA-256 `e92a5965…288e`; per-item flags in `data/derived/finqa_r1_strata.csv` (`14fd80a2…b6ab`).
  - **TAT-QA: the 1,018 numeric dev questions** (arithmetic, count, and spans that are only a number), `data/derived/tatqa_dev_numeric.jsonl`, SHA-256 `b0817dec…f836`.
  - *Scope rules,* fixed before any model saw an R1 item. (i) The frozen grader must accept the item's own gold as an answer, both as written and, for a gold that is only a number, in canonical form (`gold_audit` in `confab/targets.py`). This removes 20 FinQA items (15 empty golds, 5 leading-dot golds; D20); all 1,018 TAT-QA golds pass. (ii) TAT-QA text spans, multi-spans and year-valued spans (650 questions) are out of scope, because the frozen grader cannot grade them (F21; `tatqa_scope` in `scripts/prepare_public_data.py`).
  - *Sealed and excluded:* the TAT-QA test split stays sealed. `data/derived/used_item_ids.csv` lists the 1,005 items any earlier run answered; the runner refuses them.
  - *Pre-registered sensitivity splits (FinQA):* without the 275 in-scope test items seen only by the June retrieval diagnostic, and without the 72 items whose gold string disagrees with the value of its own annotated program (F23). Both use the strata file.
- **Primary arms.** FinQA and TAT-QA, each with Llama and with Qwen personas: 4 same-family arms. The cross-family and weak→strong arms are secondary.
- **Primary baseline policy.** The frozen S8b selector exactly as it ran in June: abstention, schema validity, evidence support, *verbalized* confidence, then answer A. It is the system under study, and its ties are a property of that system. A better confidence signal (token log-probabilities or agreement over 5 samples; section 8, item 11) enters only as an **additional** registered policy, reported with how much it narrows the Prop. 2 interval. Replacing the primary signal would remove most ties by construction and turn H2 into a test of a different selector.
- **Primary grader.** Frozen v3.2 supported correctness. The value-only grader is the H1 contrast; the strict variants are exploratory.

### 6.1 Confirmatory hypotheses

| ID | Hypothesis | Test and threshold | Exploratory value (Stage A rows) |
|---|---|---|---|
| H1 | The definition moves the target | Rescue-set overlap, value-only vs supported, below 0.8 in at least 2 of 4 arms | 4 of 4 same-family arms (0.36–0.79; E0, E2) |
| H2 | The baseline policy moves the target | Rescue-set overlap, tie → A vs tie → B, below 0.8 in at least 2 of 4 arms | 3 of 4 (0.28, 0.44, 0.64; FinanceBench/Qwen 0.86; E1) |
| H3 | Grader error is worse for harms | Audited precision of automatic HARM labels is lower than that of RESCUE labels; pooled over arms; one-sided Fisher exact test at 5% | model predicts 1.2–4.9 times more fake harms (E0; closed form confirmed by E3) |
| H4 | The definition moves conclusions | For at least 1 of the 6 comparisons of E4 in at least 1 primary arm, the estimate under value-only grading differs from the estimate under supported grading (tie → A). The test is a paired, filing-clustered bootstrap of the difference (E4b), Holm over the 24 cells (6 comparisons × 4 primary arms). Reported descriptively alongside: how many cells change their Holm conclusion across all 4 definitions, and the tie-break contrast | exploratory: no cell survives Holm over 24 (smallest adjusted p 0.29, FinanceBench/Llama arbitration vs better persona, −8.0 points [−15.7, −2.0]); 7 of 36 cells change conclusion (F20). Plausible on R1, where SEs shrink by about 1.5× on FinQA (1,158 items) and 1.4× on TAT-QA (1,018), relative to the 500-item Stage A arms |
| H5 | Correction matters | In at least 1 arm, the stratified-PPI estimate of the rescue or harm rate differs from the automatic rate by more than the automatic rate's 95% interval half-width | not yet testable |
| H6 | A free selector recovers part of escalation's value | Pooled over the 4 primary arms, `calc_first` (section 8, item 4; specified before E5 was run) is more accurate than the frozen S8b selector under the primary grader: exact McNemar on the items where they differ, two-sided 5% | FinQA: 19 wrong→right, 0 right→wrong over 3 arms (E5) |

### 6.2 Model checks (reported whatever they show)

- **P1 (Prop. 1).** The audited fake-event shares fall inside the predicted bracket, computed from the audited $\alpha$ and $\beta$.
- **P2 (Lemma 1).** For each signal, $\mathrm{AUROC}_{\mathrm{auto}} - \tfrac12$ is close to $(1 - a - b)(\mathrm{AUROC}_{\mathrm{human}} - \tfrac12)$, with $a$ and $b$ taken from the audit. "Close" means the bootstrap interval covers the prediction. An interval *above* the prediction by no more than the E3-simulated inflation at the audited error rate is reported as consistent with protected judgment noise (section 4.6), not as a failure.
- **P3 (Prop. 3).** Repair rescues and override harms are identical under every tie-break. This is a deterministic check and gets a unit test.
- **P4 (Prop. 2).** The reported bounds contain the counts under tie → A, tie → B and seeded random tie-breaks.

### 6.3 Decision rule (go / no-go on 2026-12-14)

- **Go (main track)** if H2 holds on R1 data together with at least one of H1 and H4. These automatic results are available around Dec 11.
- **H3 and H5** are added when the main audit (A2) finishes, around Dec 17, and are reported whatever they show. **H6** is reported with the automatic results; it does not enter the decision.
- **No-go:** write a "resource + replication" paper for Findings or the next ARR cycle.

Null results are reported in every case.

### 6.4 Exploratory analyses (labelled as such in the paper)

- Sign of $\Delta$ unidentified in at least one arm.
- The selection share of rescues, and the selection headroom.
- Signal rankings on the repair-only target.
- The both-agree-wrong slice.
- The format-only control.
- Reasoning-type strata.
- The strict final-number graders, and events by which check flipped.
- `evidence_first` and the oracle selector (H6 tests `calc_first` only).
- Public gold noise (E7 on R1 rows): events and candidate false negatives on program-inconsistent golds.

---

## 7. Datasets, models and runs

### 7.1 Datasets

| Dataset | Size | Used so far | Untouched | Role from now on | Where |
|---|---|---|---|---|---|
| FinQA (Chen et al., 2021) | train 6,251 / dev 883 / test 1,147 | 852 items answered by some run: dev 748 (the June "test-500" and "dev-200" are both official-dev items; D18) and test 104 (June 7–8 pilots) | **1,178**: test 1,043 (276 of them seen by a retrieval-only diagnostic) + dev 135; **1,158 in scope** (F23) | confirmatory, untouched in-scope items only; evidence by BM25 top-8 | official files (byte-identical to github.com/czyssrs/FinQA): dev `data/raw/finqa/dataset/dev.json` (git blob `970f239f`), test `confab/confab_26/artifacts/pilot_v1/results_zip_eval_run/official_data/finqa_test.json` (git blob `59958c7c`; git-tracked); R1 input `data/derived/finqa_r1_in_scope.jsonl` (1,158), with `finqa_r1_untouched.jsonl` (all 1,178) and `finqa_r1_strata.csv`; exclusion list `data/derived/used_item_ids.csv` |
| FinanceBench (Islam et al., 2023) | 150 public items | all 150 (pilot 50, test 100) | none | exploratory only; gold evidence | `data/raw/financebench/`, `data/derived/financebench_sample_150.csv` |
| TAT-QA (Zhu et al., 2021) | train 13,215 / dev 1,668 / test 1,669 (gold public for 1,663) | none (a 10-item mock run only; mock records do not count as used) | dev 1,668, of which **1,018 in scope** (numeric); test sealed | second confirmatory dataset; one table plus paragraphs per context, with scale and derivation labels; whole context retrieved (F22) | `data/raw/tatqa/` (dev, test, test-gold, LICENSE; downloaded 2026-11-29 from github.com/NExTplusplus/TAT-QA, MIT); `data/derived/tatqa_dev_normalized.jsonl` (all 1,668, with scope flags), `data/derived/tatqa_dev_numeric.jsonl` (R1 input) |
| RouterBench (Hu et al., 2024) | responses of 11 models on 8 datasets | none | — | stretch: re-grading outside finance (R3) | not downloaded |

### 7.2 Models

| Role | Model | Access | Decoding | Notes |
|---|---|---|---|---|
| Personas A and B, same-family arms | Llama-3.3-70B-Instruct; Qwen3-Next-80B-A3B | NVIDIA NIM | temperature 0; JSON answer contract | A is "forensic", B is "portfolio" |
| Cross-family arm | A = Llama, B = Qwen; arbitrator = Llama | NIM | temperature 0 | |
| Arbitrator, same-tier | the personas' own model | NIM | temperature 0 | sees both answers in random order |
| Self-consistency baseline | the same model, k = 3 | NIM | temperature 0.7 | |
| Weak→strong control arm | to choose (section 2.6) | NIM | — | small model answers, 70B arbitrates |

**From R1 on (Amendment 1, `prereg-v1.1`).** The June models above were retired by NIM (D21); they describe Stage A only.

| Role | Model | Access | Decoding | Notes |
|---|---|---|---|---|
| Personas and arbitrator, family `nemotron` (primary) | `nvidia/nemotron-3.5-super-vl-120b-a12b` (served as `nemotron-3.5-super-120b-a12b`) | NIM, free tier | temperature 0; thinking off; `json_object`; log-probabilities | replaces Llama-3.3-70B |
| Personas and arbitrator, family `minimax` (primary) | `minimaxai/minimax-m3.1-flash` | NIM | temperature 0; `json_object`; log-probabilities | replaces Qwen3-Next-80B |
| Cross-family arm (secondary) | A = nemotron, B = minimax; arbitrator nemotron | NIM | as above | |
| Weak→strong arm `w2s` (secondary) | personas `nvidia/nemotron-3.5-lightning-30b-a3b` (thinking off); arbitrator `nvidia/nemotron-3-ultra-550b-a55b` (thinking on, `max_tokens` 8,192) | NIM | temperature 0 | 47-point accuracy gap on the screen |
| Strongest single model `ultra` (baseline) | `nvidia/nemotron-3-ultra-550b-a55b`, thinking on | NIM | temperature 0; `max_tokens` 8,192 | |
| Self-consistency baseline | the family's persona model, k = 5 | NIM | temperature 0.7 | replaces k = 3 |

Six of the 24 keys work (D15). With them, 120 burst calls returned 120 HTTP 200s in 1.9 s, so throughput is not the constraint.

The June runs did not pin model versions (D16). Every new run records the model id, the version or date, and the decoding settings in `manifest.json`.

### 7.3 Runs

All runs are under `D:\emnlp_indus\runs\` and are write-once.

| Folder | Date | What | Why | Key outputs | Status |
|---|---|---|---|---|---|
| `2026-06-07_pilot_phase_runs` | Jun 7–11 | Pilot and phase B/C runs: offline retrieval on 300 items, tiny live runs, BM25 table diagnosis, first certification | build and debug the pipeline | one sub-folder per run | development only |
| `2026-06-08_kaggle_pilot` | Jun 8 | Kaggle pilot | early pilot | `results_3.jsonl`, `results_4.jsonl`, `summary.json` | development only |
| `2026-06-11_v7_clean_certification` | Jun 11–16 | Contract v2.2 smoke test, round-3 evaluator certification, E4 dev, pre-pilot failure-risk v3.1 and v3.2, Qwen mode test | certify the evaluator; choose the contract | `e1_round3_certification/` and others | source of the 38/40 certification (F14) |
| `2026-06-13_pilot_clean` | Jun 13 | Clean pilot of all systems on FinQA held-out 100 and FinanceBench 50 | pilot before the final test | `*_pilot_all_systems.jsonl`, `eval_*` | development; consumed 50 FinanceBench items |
| `2026-06-13_v8_dev_gate_fit` | Jun 13 | Full-arbitration (`fa_*`) and cross-family (`xf_*`) development runs; gate fit | train gate v7 (28 rescues, 8 harms) | `fa_*.jsonl`, `xf_*.jsonl`, `gate/` | gate training data (Stage A development split) |
| `2026-06-14_final_test` | Jun 14 | Final test of all systems: FinQA-500 and FinanceBench-100. The last paid calls. | headline numbers for the industry paper | `finqa_test.jsonl`, `financebench_test.jsonl`, `eval_*` | source of all June numbers; exploratory now |
| `2026-09-06_stage_a_repair` | Sep 6 | Re-scoring with the repaired evaluator; counterfactual tables (500 development rows, 1,800 exhaustive evaluation rows); G1 decision; paper tables | pre-registered test of the gate | `counterfactual/`, `eval_*_repaired/`, `paper_*/`, `STAGE_A_FINAL_REPORT.md` | G1 failed; input to E0 and E1 |
| `2026-11-29_e0_target_fragility` | Nov 29 | E0 | measure target fragility on the Stage A rows | `report.md`, five CSV files, `summary.json` | exploratory evidence (section 2) |
| `2026-11-29_e1_policy_bounds` | Nov 29 | E1: Prop. 2 bounds, Prop. 3 split, headroom | G3, H2 | `policy_bounds.csv`, `decomposition.csv` | reproduces the read-only check exactly (F7–F10) |
| `2026-11-29_e2_definitions` | Nov 29 | E2: 6 graders, check-flip mechanisms, fallback list | G1, G5, H1 | `grader_counts.csv`, `rescue_jaccard_matrix.csv`, `fallback_acceptances.csv` (blank `regrade_label` for a human), `event_mechanisms.csv` | F11, F12 (correction) |
| `2026-11-29_e3_noise_check` | Nov 29 | E3: Monte Carlo of Prop. 1, Cor. 1, Lemma 1, noise floor (2,000 draws per setting) | G2, P1, P2 | `prop1_check.csv`, `lemma1_check.csv`, `jaccard_noise_floor.csv` | F17 |
| `2026-11-29_e4_signals` | Nov 29 | E4: 8 rankers, 5 targets, 6 comparisons, filing-clustered bootstrap, Holm | G6, H4 | `ranker_metrics.csv`, `comparisons.csv`, `h4_changes.csv` | F20 |
| `2026-11-29_e4b_target_differences` | Nov 29 | E4b: paired difference of each comparison between targets | H4 robustness | `target_differences.csv` | F20 |
| `2026-11-29_e5_selectors` | Nov 29 | E5: 6 selectors, arbitration's gain over each | F9, F10, H6 | `selector_accuracy.csv`, `selector_tests.csv` | F16 |
| `2026-11-29_e6_slices` | Nov 29 | E6: agree-and-both-wrong slice, FinQA program strata, arithmetic probe | G7 | `agree_both_wrong_slice.csv`, `reasoning_strata.csv` | F18 |
| `2026-11-29_a1_audit_pilot_sheet` | Nov 29 | A1 blank pilot sheet: 30 units, 81 cards, 7 strata, both annotators | A1 | `audit_sheet.csv`, `audit_sheet_annotator2.csv`, `audit_key.csv` (hidden), `sampling_frame.csv` | waiting for annotators |
| `2026-11-29_tatqa_adapter_check` | Nov 29 | TAT-QA normalization and gold self-check: every rendered gold, plus controlled wrong answers, through the frozen grader | section 8 item 10; F21 | `self_check.csv` (5,021 checks), `summary.json`, `report.md`, `manifest.json` | adapter accepted |
| `2026-11-29_tatqa_mock_10` | Nov 29 | `--mock` run on the first 10 in-scope TAT-QA items: 5 systems × 2 families (80 rows), BM25, then `evaluate_confab_outputs.py` | item 10 "done when" | `results.jsonl`, `results.manifest.json`, `eval/` | pipeline passes; no model answers |
| `2026-11-29_finqa_r1_input` | Nov 29 | FinQA R1 pool from the official test and dev files: exclusion, scope rule, strata, gold audit | D18; F23 | `program_inconsistent_golds.csv` (72), `summary.json`, `report.md`, `manifest.json` | R1 input built (third build; the first two are in `archive/superseded/`, L-2026-11-29-21) |
| `2026-11-29_finqa_r1_mock_10` | Nov 29 | `--mock` run on the first 10 in-scope FinQA R1 items: 5 systems × 2 families (80 rows), BM25 top-8, exclusion list, then `evaluate_confab_outputs.py` | check the R1 file end to end | `results.jsonl`, `results.manifest.json`, `eval/` | pipeline passes; no model answers |
| `2026-12-05_r1_model_screen` | Dec 5 | Exploratory screen of the replacement models on 30 used FinQA dev items: primary, cross-family, w2s and ultra families, BM25 top-8; selection rule written before the run | choose the R1 models without touching R1 items (D21) | `report.md`, `screen_*.jsonl`, `eval_*/`, `screen_scores.txt` | both primary models eligible; the new personas split on 1–3 of 30 items |
| `2026-11-29_e7_gold_noise` | Nov 29 | E7: Stage A FinQA events and persona judgments on golds that disagree with their own program; fragility without them | Axis C; reviewer question "is it just label noise?" | `gold_consistency_by_arm.csv`, `inconsistent_items.csv`, `robustness_without_gold_noise.csv`, `report.md` | F24 (second run; the first, without the robustness table, is in `archive/superseded/`) |

**Naming for new runs.** Use `runs/YYYY-MM-DD_<stage>_<what>/`, for example `2026-11-29_e1_policy_bounds`. Each folder holds a `report.md` (what, how, results), a `manifest.json` (command, input and code SHA-256, git commit and dirty flag, seed), and the CSV or JSONL outputs. The analysis script and the audit builder refuse a non-empty output folder. Model runs write `<results stem>.manifest.json` next to their results.

### 7.4 Human audits

All under `audit/`.

| Batch | Rows | Result | 95% interval |
|---|---:|---|---|
| `2026-06-08_diagnostic_40` | 40 | 21 automatic false negatives on evidence | — |
| `2026-06-12_heldout_40_round2` | 40 | 18 formula or operand parsing bugs | — |
| `2026-06-12_preview_reaudit_58` | 58 | 26 parsing bugs, 10 evaluator false negatives | — |
| `2026-06-12_heldout_40_round3_certification` | 40 | numeric agreement 38/40 = 0.950 | 0.835–0.986 |
| `2026-06-13_check_b_15_qualitative` | 15 | final verdict 11/15 = 0.733; evidence 13/15 = 0.867 | 0.480–0.891; 0.621–0.963 |
| Stage A final audit queue (`runs/2026-09-06_stage_a_repair/audit/`) | 200 | 0 labelled | — |
| Second-annotator overlap (same folder) | 60 | 0 labelled | — |

Every audit so far had one annotator and covered final answers only. The paper needs **paired** labels: both answers of each item.

### 7.5 June test results and Stage A

Supported-correct accuracy (%), automatic grader, as re-scored in Stage A (`runs/2026-09-06_stage_a_repair/paper_*/paper_tables.md`):

| System | FinQA Llama | FinQA Qwen | FinanceBench Llama | FinanceBench Qwen |
|---|---:|---:|---:|---:|
| single_rag | 64.4 | 63.6 | 69.0 | 74.0 |
| self_check | 65.4 | 65.2 | 74.0 | 78.0 |
| self_consistency_k3 | 63.0 | 62.8 | 64.0 | 69.0 |
| confidence_only_routing | 64.6 | 66.2 | 67.0 | 75.0 |
| random_budget_matched | 65.6 | 67.2 | 68.0 | 78.0 |
| full_arbitration | 67.6 | 69.0 | 76.0 | 78.0 |
| **confab** | 66.4 | 68.6 | 77.0 | 83.0 |
| cross_family_confab | 70.2 | — | 78.0 | — |
| cross_family_full_arbitration | 68.8 | — | 77.0 | — |

- CONFAB escalation rate on FinQA: 39.4% (Llama) and 26.2% (Qwen). Token savings versus full arbitration: 20.0% and 27.2%.
- On FinanceBench, value-only accuracy is 84.0 for CONFAB/Qwen against 81.0 for single RAG/Qwen. Most of the FinanceBench "gain" is better citations, not better values.

Stage A (2026-09-06):
- *Labels.* Development: 28 rescues, 8 harms, 464 neutral. Evaluation: 94 rescues, 43 harms, 1,663 neutral.
- *G1 gate.* `INSUFFICIENT_EVENTS` (no arm has 20 rescues and 20 harms) and `NOT_CONSISTENT`.
- *Hard rules do almost all the work.* The learned part adds +0.6 points on FinQA, always with more escalation.
- *At equal budget the learned gate is not consistently better.* Against hard rules it loses on FinQA (−2.0 and −4.0 utility) and wins on FinanceBench (+1.5 and +1.0).
- *Significance.* After Holm correction, 1 of 13 comparisons is significant: FinanceBench CONFAB/Llama against confidence-only (Holm p = 0.023).

---

## 8. Fixes and new integrations

These are the changes to CONFAB, in build order. Nothing in the frozen pipeline changes: new behaviour is always a new, named variant (rule 10). Effort is in agent-hours, with Pushkar reviewing.

### 8.1 Changes, in build order

| # | Change | Why (simple) | Technical | Where | Done when | Effort |
|---|---|---|---|---|---|---|
| 1 | Target module: grader and policy registries, bounds, decomposition | targets must be computable under every definition and policy | $(g, \pi) \mapsto (R, H)$ per item; Props 2–3; headroom identity | `confab/targets.py` (new) + tests | E1 reproduces F7–F10 from code; P3 unit test passes | 1 day |
| 2 | Strict grader | the any-number fallback accepts answers by coincidence (F12) | accept only the final reported number (normalized value + unit + scale) | `confab/targets.py`; `evaluators.py` untouched | all 217 fallback acceptances listed and re-graded | 4 h |
| 3 | Paired audit builder | the audit is the paper's ground truth | blinded pairs in random order; strata (observed rescue, observed harm, citation-only, fallback match, tie-sensitive split, random neutral, identical sanity); sampling probabilities; Neyman allocation | `scripts/build_paired_audit.py` (new) | blank sheet and sampling probabilities written; tests pass | 4 h |
| 4 | Better selectors | half the measured value of escalation is selection headroom (F9, F10) | deterministic selectors over $\{a, b\}$: evidence-first (more operands quoted from evidence), calculation-consistency-first | policy registry in `confab/targets.py` | headroom captured is reported (E5) | 4 h |
| 5 | Baselines from 2026 work | reviewers will ask for them, and they are cheap | SRR-style signed two-head predictor (cross-fitted logistic); isotonic-calibrated confidence; random at equal rate; always and never; best single model | `confab/targets.py`, `confab/calibration.py` | present in every E4 table | 6 h |
| 6 | Document-clustered bootstrap | FinanceBench items share filings, so an item bootstrap understates variance | resample documents, then items within them | `confab/fragility.py` | intervals by item and by document side by side | 2 h |
| 7 | Matrix correction, Neyman allocation, power function | the estimators of sections 4.7–4.8 | Rogan–Gladen and Barron inverse; $n_k \propto w_k\sigma_k$; the $n_d$ formula | `confab/fragility.py` | unit tests against hand-computed values | 3 h |
| 8 | Exclusion list | confirmation must use untouched items | ids of every item any run has loaded; the runner refuses them | `data/derived/used_item_ids.csv` + a check in the runner | the runner exits on an excluded id | 2 h |
| 9 | Run manifest | the June runs lack model versions (D16) | model id, version or date, decoding, git commit, config SHA-256, item-list hash | `scripts/run_confab_experiment.py` | `manifest.json` in every new run | 2 h |
| 10 | TAT-QA adapter | second confirmatory dataset | map TAT-QA to the answer contract; mask missing fields (never fill them with 0) | `scripts/prepare_public_data.py` | mock run on 10 TAT-QA items works | 4 h, after download approval |
| 11 | Real confidence (paid runs) | verbalized confidence has 6–11 values (D2) | token log-probabilities if NIM exposes them; otherwise agreement across 5 samples at temperature 0.7 | runner | captured in R1 | 4 h |
| 12 | Format-only control (paid, optional) | arbitration might "rescue" by re-emitting the JSON contract (the format confound found in Statistical Scouting) | the arbitrator re-emits the contract without being asked to decide again; compare flip rates | runner prompt variant | flip rate reported | 2 h + runs |
| 13 | Deterministic arithmetic probe for agree-but-wrong items | agreement signals cannot see them (G7) | recompute the formula from the quoted operands, in the spirit of Program of Thoughts and FinBalance's ledger replay | `confab/formula_engine.py` (exists) | probe flags reported on the slice (E6) | 3 h |
| 15 | R1 amendment support | the June models were retired (D21); dead keys and cache gaps would have damaged R1 (D22) | per-family `request_extra`, `request_extra_by_role` and `decoding_overrides` in the config; `--cross_family_pair`; `self_consistency_k5`; `summarize_logprobs` on every completion; key pool disables 401/403 keys; cache keeps log-probabilities. June payloads, cache keys and run keys are unchanged | `scripts/confab_lib.py`, `scripts/run_confab_experiment.py`, `confab/keypool.py`, `configs/r1_v1_1_config.json` | 19 tests in `tests/test_r1_amendment.py`; the screen runs with 0 failed calls | 3 h |
| 14 | FinQA R1 input and gold audit | confirmation needs the untouched FinQA items in the runner's format, and only items the frozen grader can score (D18) | normalize the official test and dev files; drop excluded ids; scope = gold accepted as written and in canonical form; flag retrieval-inspected and program-inconsistent golds | `scripts/prepare_public_data.py --dataset finqa_r1`; `gold_audit` in `confab/targets.py` | mock run on 10 R1 items works | 3 h |

**Status on 2026-11-29.**
- **Done:** items 1, 2, 3, 4, 6, 7, 8, 9, 10, 13, 14.
  - *Item 2:* there are only 2 fallback-only acceptances, not 217 (F12); both are listed in `runs/2026-11-29_e2_definitions/fallback_acceptances.csv` for a human re-grade.
  - *Item 6:* uses a one-stage cluster bootstrap. Whole filings are resampled and keep all their items. This replaces the planned two-stage design, which adds within-filing resampling variance and double-counts it.
  - *Item 9:* the manifest is `<results stem>.manifest.json`, so several runs can share one folder.
- **Partly done:** item 5. The SRR-style predictor, random at equal rate and the better single persona are in E4. Isotonic calibration is a monotone transform, so it cannot change AUROC or a top-k set; it matters only for Brier score and is left for C1.
- **Done (item 10, 2026-11-29):** `normalize_tatqa` and `tatqa_scope` in `scripts/prepare_public_data.py`.
  - *Gold format:* the gold is a bare number in table units with "%" for percents, the FinQA convention the grader was certified on. The scale, the raw answer, the derivation and the answer type are kept in their own fields; company, year and program are `None`.
  - *Ids:* `instance_id` is `tatqa/<table uid>/<question uid>`, so the analysis cluster rule resamples whole table contexts.
  - *Checks:* the gold self-check accepts all 1,018 in-scope golds. The mock run passes (80 rows, both persona evaluations on every exhaustive row, no gold evidence used), and `confab/targets.py` builds items and events from its rows.
  - *Exclusion builder:* `tools/build_exclusion_list.py` now skips records whose every call is a mock call. On the current workspace this removes only the 3 smoke-fixture ids from a rebuilt list; FinQA and FinanceBench are unchanged.
- **Done (item 14, 2026-11-29):** `build_finqa_r1` in `scripts/prepare_public_data.py`.
  - *Pool:* 1,178 untouched items, 1,158 in scope. Rows are the unmodified output of `normalize_finqa`, the June normalizer: the June test copy equals the normalization of the official test file row for row, and the June dev copy (`runs/2026-06-11_v7_clean_certification/data/finqa_dev_norm.jsonl`) equals that of the dev file.
  - *Checks:* the R1 mock run passes (80 rows, 10 test items, top-k 8 recorded, evidence only from retrieved chunks, both persona evaluations on all 60 exhaustive rows, `confab/targets.py` builds 20 items in 10 filing clusters). The runner's exclusion guard accepts the file.
- **Done (items 11 and 15, 2026-12-05):** log-probabilities on every call and in the cache; sample agreement through `self_consistency_k5`; the amendment runner support (item 15).
- **With R1:** item 12 (optional).

### 8.2 What stays frozen

- Gate v7, the S8b selector, evaluator v3.2 and both pinned configs.
- A noise-aware gate (v9) would be trained on corrected targets with loss correction (Natarajan et al., 2013; Patrini et al., 2017). It is a stretch extension, considered only after the confirmatory analysis, and it is not a claim of this paper.

---

## 9. Experiments, in stages

Each experiment lists what, why, how, where, the expected result, what it means, and the time it takes. "Agent h" is coding time; "human h" is Pushkar's or an annotator's time; "compute" is run time.

### 9.1 Overview

| Stage | Dates | API | Contents | Done |
|---|---|---|---|---|
| 0 | Nov 29 | none | E0 | [x] |
| 1 | Nov 29 – Dec 4 | none | build section 8 items 1–10 and 14; E1–E7 on Stage A rows (exploratory); freeze section 6 | [x] code and E1–E6 (Nov 29); [x] TAT-QA download, adapter and mock run (Nov 29); [x] FinQA R1 input, gold audit, mock run and E7 (Nov 29); [x] scope approval, commit and `prereg-v1` tag (Nov 29) |
| 2 | Dec 1 – Dec 17 | none (human) | A1 pilot audit (30 pairs); A2 main paired audit (about 250 pairs + 60 overlap) | [ ] |
| 3 | Dec 4 – Dec 10 | free NIM tier (approved 2026-12-05) | R1 confirmation runs; R2 repeated verdicts (optional); R3 RouterBench (stretch) | [x] models retired → amendment `prereg-v1.1`, screen (Dec 5); [x] R1 complete (Dec 5–6; `runs/2026-12-05_r1_*`) |
| 4 | Dec 11 – Dec 17 | none | C1 confirmatory analysis; **go / no-go on Dec 14**; H3 and H5 when A2 ends | [x] C1 automatic results (Dec 6, `runs/2026-12-06_c1_confirmatory/`): **NO-GO** (H2 yes, H1 no, H4 no; H6 yes); [ ] H3, H5, P1, P2 after A2 |
| 5 | Dec 14 – Jan 4 | none | writing, figures, release, submission | [ ] |

### 9.2 Stage 0: done

**E0, retrospective target fragility.**
- *What:* labels under 2 graders × 2 tie-breaks; citation-only events; best signal per grader with bootstrap intervals; analytic noise amplification; Wilson intervals for past audits.
- *Where:* `runs/2026-11-29_e0_target_fragility/`.
- *Result:* section 2 (F3–F6, F11, F13–F15).
- *Meaning:* the thesis survives a first test on existing data.

### 9.3 Stage 1: zero-API analyses (exploratory, on Stage A rows)

**E1. Policy bounds and decomposition.**
- *What:* sharp bounds for $r$, $h$ and $\Delta$ (Prop. 2); repair, selection and override split (Prop. 3); oracle-selector headroom. Per arm, per grader.
- *Why:* G3, H2, F7–F10.
- *How:* `python -I scripts/analyze_target_fragility.py --analysis e1 --stage_a_dir D:\emnlp_indus\runs\2026-09-06_stage_a_repair --out_dir D:\emnlp_indus\runs\2026-11-29_e1_policy_bounds`
- *Where:* that run folder.
- *Expected:* reproduces the read-only check exactly (section 4.4 tables).
- **Result (done 2026-11-29):** exact reproduction of every number in section 4.4; frozen labels reproduced 1,800/1,800; P3 holds over all 7 registered policies; P4 asserted. Under the value grader the sign is unidentified in 4 of 6 arms.
- *Meaning:* fixes the paper's headline numbers on exploratory data. If R1 shows the same width, the headline is "escalation targets are only partially identified".
- *Time:* 3 agent h; 3 seconds of compute.

**E2. Definition decomposition and the strict grader.**
- *What:*
  - recompute all targets under `value`, `value_strict`, `answer`, `supported`, `supported_no_fallback` and `supported_strict` (unit-strict and evidence-only were dropped; section 5.3);
  - decompose each supported event by which check flipped;
  - list the fallback-only acceptances for a human re-grade.
- *Why:* G1, G5, H1, F11, F12.
- *How:* `python -I scripts/analyze_target_fragility.py --analysis e2 --stage_a_dir D:\emnlp_indus\runs\2026-09-06_stage_a_repair --out_dir D:\emnlp_indus\runs\2026-11-29_e2_definitions`
- *Where:* `runs/2026-11-29_e2_definitions/`.
- *Expected:* on FinanceBench, evidence-only flips explain about 45% of rescues; the strict grader removes 8 rescues and 5 harms.
- **Result (done 2026-11-29):**
  - The harness re-grades all 5,400 judgments with v3.2 and reproduces them exactly.
  - FinanceBench: 11 of 22 rescues are evidence-only and 2 calculation-only. FinQA: 60 of 72 are value repairs.
  - The fallback alone decides 2 judgments and no event, so the expectation was wrong and F12 is corrected.
  - The strict final-number rule changes 89 judgments; 4 rescues are lost and 5 gained, 3 harms lost and 4 gained.
  - Rescue overlap against supported: 0.83–1.00 for `supported_strict`, against 0.36–0.83 for `value`.
- *Meaning:*
  - Separates "the value got fixed" from "the citation got fixed", which are two different targets.
  - Retires a suspected grader bug (D4).
  - Shows that the definition axis is driven by the evidence requirement, not by number matching.
- *Time:* 6 agent h; 44 seconds.

**E3. Check the noise model by simulation.**
- *What:*
  - Monte Carlo (2,000 draws per setting; enough for an SE of about 0.0005 on AUROC) of per-answer flips on the real joint tables, independent and protected, at ε = 1, 2.5, 5 and 10%; compare with Prop. 1, the bracket and Cor. 1;
  - a class-conditional control matched to the same fake and hidden rates, and the 5/10/20% symmetric label-flip sweep (the PCCC-RL design), on each signal's AUROC and AP;
  - the agreement noise floor for two independent graders.
- *Why:* G2, P1, P2.
- *How:* `python -I scripts/analyze_target_fragility.py --analysis e3 --stage_a_dir D:\emnlp_indus\runs\2026-09-06_stage_a_repair --out_dir D:\emnlp_indus\runs\2026-11-29_e3_noise_check`
- *Where:* `runs/2026-11-29_e3_noise_check/`.
- *Expected:* the closed form agrees within Monte Carlo error; AUROC excess shrinks by the predicted factor $(1 - a - b)$; AP lift falls faster.
- **Result (done 2026-11-29):** Prop. 1 holds (largest deviation 0.007 for rescues, 0.009 for harms). Cor. 1 holds in 48 of 48 cells. Lemma 1 holds exactly under class-conditional noise but is conservative under protected judgment noise (section 4.6). The excess of AP lift over 1 shrinks about 1.2–1.4 times as fast as the AUROC excess (median over FinQA signals, every process). The noise-floor formula is within 0.013 on FinQA.
- *Meaning:* the theory is right where its assumptions hold, and E3 found the one place where they do not: noise is concentrated on items that differ, which are the items routers flag.
- *Time:* 3 agent h; 50 seconds.

**E4. Signals and routers under every target.**
- *What:*
  - Metrics: AUROC, tie-grouped AP lift, and operating points at escalation rates of 10%, 20% and 30%.
  - Rankers: 6 signals and the baselines of section 8 item 5.
  - Targets: 4 definitions (2 graders × 2 tie-breaks) plus the repair-only target.
  - Statistics: paired bootstrap by item and by document; Holm correction.
- *The six pre-specified comparisons:*
  1. hard rules against the learned gate;
  2. conflict score against confidence;
  3. evidence overlap against confidence;
  4. the SRR-style predictor against the CONFAB gate at equal escalation rate;
  5. CONFAB against random at equal rate;
  6. full arbitration against the best single model.
- *Why:* G6, G7, H4.
- *How:* `--analysis e4`, then `--analysis e4b` (the paired between-target differences), into `runs/2026-11-29_e4_signals/` and `runs/2026-11-29_e4b_target_differences/`.
- *Where:* those run folders.
- *Expected:* rankings unstable in AP and more stable in AUROC (Lemma 1); most differences within their intervals (power, section 4.8).
- **Result (done 2026-11-29):**
  - The frozen gate score is the best rescue ranker under every target, averaged over arms (mean AUROC 0.71–0.78; it was fitted on different items, the Stage A development rows).
  - Conflict score beats confidence on FinQA/cross under all 4 targets (+0.24 to +0.28 AUROC, Holm p ≤ 0.006), and on FinQA/Llama under 3 of 4.
  - 7 of 36 cells change their Holm conclusion across definitions. In paired between-target differences, 12 of 108 intervals exclude 0, none on the tie-break axis, and none survive Holm (F20). So H4 was rewritten as the paired-difference test (section 6).
  - The SRR-style signed predictor ranks net value, not rescues. Its rescue AUROC under value targets is below 0.5 (0.41–0.48), probably because its harm head scores the same conflict items high and the signed score pushes them down (not checked). Judge it by the net value at equal rate (comparison 4), where it never differs significantly from the gate.
- *Meaning:* tells us which published-style conclusions survive a change of target: few do so *significantly* at N = 100–500, which is itself the power point of section 4.8. Fixes the analysis code for C1.
- *Time:* 8 agent h; about 20 minutes of compute each for E4 and E4b.

**E5. Selector headroom.**
- *What:* accuracy of each selector (tie → A, tie → B, evidence-first, calculation-consistency-first, oracle), and arbitration's gain over each.
- *Why:* F9, F10; section 8 item 4.
- *How:* `python -I scripts/analyze_target_fragility.py --analysis e5 --stage_a_dir D:\emnlp_indus\runs\2026-09-06_stage_a_repair --out_dir D:\emnlp_indus\runs\2026-11-29_e5_selectors`
- *Where:* `runs/2026-11-29_e5_selectors/`.
- *Expected:* a deterministic selector captures part of the 2.0–5.4-point headroom, so arbitration's gain over the best deterministic selector is smaller than over tie → A.
- **Result (done 2026-11-29):** as expected on FinQA. `calc_first` captures 27–33% of the headroom, with 19 wrong→right switches and 0 right→wrong (F16). `evidence_first` is weaker (+0.0 to +1.0). On FinanceBench neither helps: they change 1–10 decisions per arm for a net −1 to +1 point, against a headroom of 2 points. Over the frozen selector, arbitration's gain is significant on FinanceBench/Llama, FinQA/Llama and FinQA/Qwen. Over the best deterministic selector it stays significant on FinanceBench/Llama (+9.0 [+2.8, +15.5]) and FinQA/Qwen (+2.8 [+1.0, +4.8]), but not on FinQA/Llama (+1.6 [−0.4, +3.8]).
- *Meaning:* a practical message for the paper ("fix the selector before paying for escalation"), the right baseline for R1, and hypothesis H6.
- *Time:* 4 agent h; 11 seconds.

**E6. Slices.**
- *What:*
  - *Both-agree-wrong slice:* identical persona answers, both wrong. How many get a structural or grounding flag, and how many get repaired.
  - *Reasoning-type strata for FinQA:* program length and operation types from the gold program, following 2402.11194.
  - *The arithmetic probe* of section 8 item 13.
- *Why:* G7.
- *How:* `python -I scripts/analyze_target_fragility.py --analysis e6 --stage_a_dir D:\emnlp_indus\runs\2026-09-06_stage_a_repair --out_dir D:\emnlp_indus\runs\2026-11-29_e6_slices`
- *Where:* `runs/2026-11-29_e6_slices/`.
- *Expected:* conflict features rarely fire on both-agree-wrong items; repairs there come from re-checking evidence.
- **Result (done 2026-11-29):**
  - Agreed wrong answers are 31–76% of all both-wrong items. On FinQA a hard rule fires on only 17–37% of them, the arithmetic probe flags 0–6, and arbitration repairs 0–5 (value grader).
  - On FinanceBench the supported grader finds more repairs of agreed answers (2–7 per arm) than the value grader (0–2), which fits citation repairs.
  - Program strata (FinQA, supported grader): 2-step arithmetic gains +3.8 to +4.4 points in every arm; 1-step arithmetic −0.8 to +3.0; 3+-step items (44 per arm) 0, 0 and +4.5.
- *Meaning:* answers the "agreement blind spot" critique with data. It is a limitation that disagreement-based escalation cannot fix.
- *Time:* 3 agent h; 3 seconds.

**E7. Public gold noise.**
- *What:* for every Stage A FinQA item, run `gold_audit`: does the frozen grader accept the gold string, and does it accept the value the item's own annotated program executes to? On the program-inconsistent items, count rescues, harms and both-wrong items per arm and grader, and the persona answers graded wrong that equal the program's value.
- *Why:* Axis C (section 4.5) and the reviewer question "isn't target fragility just FinQA's noisy labels?". Added after the FinQA R1 gold audit (F23) found inconsistent golds in the untouched pool; no expectation was written beforehand.
- *How:* `python -I scripts/analyze_target_fragility.py --analysis e7 --stage_a_dir D:\emnlp_indus\runs\2026-09-06_stage_a_repair --out_dir D:\emnlp_indus\runs\2026-11-29_e7_gold_noise`
- *Where:* `runs/2026-11-29_e7_gold_noise/`.
- **Result (done 2026-11-29):**
  - 36 of the 500 Stage A FinQA items (7.2%) are program-inconsistent: a different value 28, a dropped sign 4, another power of ten 3, same number but rejected 1 (a leading-dot gold). 9 items have golds no normally written answer can match: 8 empty golds and that leading-dot gold.
  - They carry 1–3 of 19–29 rescues and 0–1 of 3–18 harms per arm (both graders); 17–20 of the 36 are both-wrong in each arm.
  - On them, 18–20 of 72 persona answers per arm are graded wrong while equal to the program's value: about 2% of all 1,000 persona judgments per arm.
  - *Robustness:* with all 44 gold-noise items removed (456 items per arm), the headline numbers barely move:

| FinQA arm | Tie A vs B rescue overlap | Supported vs value rescue overlap | Rescue bounds | Net bounds |
|---|---|---|---|---|
| Llama | 0.28 → 0.28 | 0.79 → 0.78 | [13, 46] → [12, 43] | [−5, +39] → [−5, +36] |
| Qwen | 0.44 → 0.42 | 0.77 → 0.74 | [12, 27] → [10, 24] | [+7, +24] → [+5, +21] |
| cross | 0.64 → 0.65 | 0.83 → 0.86 | [18, 28] → [17, 26] | [−6, +12] → [−6, +11] |

- *Meaning:* gold noise does not explain the fragility results: events rarely sit on inconsistent golds, and removing them changes no conclusion. It does put a measured floor under the per-answer grader error of section 4.5 (about 2% false negatives from the public gold alone), which the A2 audit can confirm item by item. On R1, the same split is a pre-registered sensitivity analysis.
- *Time:* 2 agent h; under a minute.

**Pre-registration.**
- *What:* section 6 frozen, committed and tagged before any R1 data is loaded.
- **Status (2026-11-29):** section 6 updated (primary policy, confirmation pools and scope rules, precise H4, new H6, P2 direction), approved by Pushkar, committed and tagged `prereg-v1` (L-2026-11-29-23).
- *Time:* 2 agent h, plus Pushkar's commit.

### 9.4 Stage 2: human audit (no API)

**A1. Pilot audit, 30 pairs (Stage A rows, exploratory).**
- *What:* both annotators label 30 blinded pairs with the protocol. We measure minutes per pair and agreement, then fix the protocol.
- *Why:* to avoid wasting the main audit.
- *How:* `python -I scripts/build_paired_audit.py --source D:\emnlp_indus\runs\2026-09-06_stage_a_repair --n 30 --allocation equal --overlap 30 --out_dir D:\emnlp_indus\runs\2026-11-29_a1_audit_pilot_sheet`. Annotators save their labels to `audit/2026-12-0x_paired_pilot/`.
- **Status (2026-11-29):** sheet built. It has 30 units and 81 answer cards over 7 strata (harm 5, evidence-only rescue 5, other rescue 4, grader-sensitive 4, tie-sensitive 4, identical-sanity 4, neutral 4), and both annotators get all 30. The protocol is in the folder's `report.md`. The sheet carries no system names, automatic labels or arbitration reasons.
- *Expected:* 2–4 minutes per pair; per-answer Cohen's κ of at least 0.7.
- *Meaning:* fixes the protocol and gives the real time per pair.
- *Time:* 2 human h per annotator.

**A2. Main paired audit.**
- *What:*
  - About 250 pairs from the R1 rows, stratified as in section 8 item 3, with Neyman allocation.
  - A 60-pair overlap by the second annotator, with adjudication.
  - The protocol borrows trap items and consensus reporting from 2607.28661.
- *Why:* G1, G2, H3, H5, P1, P2.
- *Where:* sheet in `runs/2026-12-10_a2_audit_sheet/`; labels in `audit/2026-12-1x_paired_main/`.
- *Expected:* per-answer error between 2% and 8%; harm precision below rescue precision.
- *Meaning:* turns the noise model into a measurement, and makes the PPI correction possible.
- *Time:* 12–16 human h for annotator 1, about 4 h for annotator 2, and 2 h of adjudication.

### 9.5 Stage 3: paid runs (each needs Pushkar's approval)

**R1. Confirmation runs.**
- *What:*
  - *Data and arms:* the 1,158 in-scope untouched FinQA items (F19, F23) and the 1,018 in-scope TAT-QA dev questions (F21), with the `nemotron` and `minimax` same-family arms (Amendment 1; they replace Llama and Qwen) and the cross-family arm. Secondary: the `w2s` arm and the `ultra` single model.
  - *Exhaustive:* both personas and the arbitrator on every item, plus the single-model baseline.
  - *Confidence:* real confidence (section 8 item 11): token log-probabilities on every call, and 5-sample agreement from `self_consistency_k5`.
  - *Commands:* section 0.5 ("R1, primary and cross-family arms"; "R1, secondary arms"). Three processes per dataset; `--resume` makes a restart safe; the response cache makes it free.
  - *Size:* about 5,500 runs, about 80 model-hours, about 7 hours wall-clock with 16 workers. This is the earlier 7,600 / 110 estimate scaled by the smaller pool (2,176 of 2,998 items).
  - *Retrieval, as in June:* `--evidence_regime retrieved_bm25 --retriever_top_k 8`. The June rows record `retriever_top_k_requested: 8`; the archived Kaggle runbook's `6` is stale. Always pass `--exclusion_list D:\emnlp_indus\data\derived\used_item_ids.csv`.
  - *Inputs:* TAT-QA `data/derived/tatqa_dev_numeric.jsonl` (`--split dev`); FinQA `data/derived/finqa_r1_in_scope.jsonl` (each row carries its own split, test or dev). Both passed a 10-item mock run.
- *Why:* to confirm H1–H5 on untouched data.
- *Where:* `runs/2026-12-0x_r1_finqa_untouched/` and `runs/2026-12-0x_r1_tatqa_dev/`.
- *Prerequisites:* items 8–11 and 14 of section 8, the `prereg-v1` tag, and the TAT-QA download (done).
- *Expected:* tie shares like June (69–86% same-family). At least 20 rescues and 20 harms in most arms, except the Qwen harms (section 4.8).
- *Meaning:* the confirmatory evidence of the paper.
- *Time:* 1 agent day of setup; about 10 h of compute.

**R2. Repeated verdicts (optional).**
- *What:* re-run the arbitrator 3 times at temperature 0.7 on 200 items (about 600 calls, about 3 model-hours).
- *Why:* estimates how much the personas and the arbitrator share blind spots (the correlation parameter of 2607.13918). E0 cannot do this: it has one arbitration per item per arm, so only first-moment rates are available.
- *Meaning:* supports the "persona plateau" explanation. Not needed for the main claims.

**R3. RouterBench re-grading (stretch).**
- *What:* re-grade the public RouterBench responses with at least 2 graders (for example unit tests for MBPP if available, and exact-match variants elsewhere), then recompute routing targets and bounds.
- *Why:* generality outside finance, which is the best-paper bar.
- *Cost:* no API calls if the tests run locally; the download needs approval.
- *Meaning:* if fragility appears there too, the claim is general.
- *Time:* 1–2 agent days.

### 9.6 Stage 4: confirmatory analysis and go / no-go

**C1.**
- *What:* run the pre-registered analysis on R1 (H1, H2, H4 around Dec 11; H3, H5, P1, P2 when A2 ends around Dec 17), and write a Target Card for every arm.
- *Where:* `runs/2026-12-1x_c1_confirmatory/`.
- *Decision:* section 6.3, on Dec 14, logged.
- *Time:* 1 agent day; the code comes from Stage 1.
- *Done 2026-12-06:* **NO-GO** (H2 yes in 4 of 4 arms; H1 no; H4 no; H6 yes). `runs/2026-12-06_c1_confirmatory/report.md`, Log L-2026-12-06-02.

### 9.6b Stage 4b: strong baselines (exploratory)

**Goal in one line:** is the CONFAB gate worth using, compared with the strongest simple alternatives at the same cost?

> **Answer (Dec 6, all steps done):**
> - Escalation is worth about 2 points of accuracy.
> - The frozen CONFAB gate keeps about half of that, and is no better than a one-line confidence trigger with the same number of arbitrations, which needs fewer calls.
> - A single call to the strongest model (`ultra`) is at least as accurate as every ensemble.
> - Log-probabilities break every confidence tie but do not pick better answers.
> - Details: B2–B5 below; `runs/2026-12-06_strong_baselines/report.md`.
>
> **Paper paragraph (draft).** On R1, always arbitrating improves accuracy over a single persona by 1.5–2.0 points in three of four arms (paired cluster bootstrap, Holm). The frozen gate recovers 39–68% of this gain in those arms while saving 28–35% of tokens. At an identical arbitration budget, a cascade triggered by low verbalized confidence, low answer log-probability or low five-sample agreement matches the gate (differences −0.6 to +0.7 points, none significant) with 1.2–1.5 instead of 2.1–2.3 calls per item. An oracle trigger at the same budget would add 1.1–2.1 points, so the open problem is *which* items to escalate, not *how many*. A single call to Nemotron-3-Ultra-550B is at least as accurate as every ensemble we tested. Replacing verbalized confidence with log-probabilities removes all tie-break ambiguity (the Prop. 2 interval becomes a point) without improving selection.

**Status of this stage:** exploratory. None of it changes the C1 decision. Every number here is labelled "exploratory" in the paper.

**Data:** the finished R1 runs only; no new API calls. FinQA 1,158 items and TAT-QA 1,018 items, every system on the same items (paired).

**Systems compared** (per dataset; each "family" system runs once with Nemotron personas and once with MiniMax personas):

| Group | System | What it does | Cost per item |
|---|---|---|---|
| One model | `single_rag` | one persona answers | 1 call |
| One model | `ultra` | Nemotron-3-Ultra-550B answers alone (thinking on) | 1 large call |
| One model | `w2s` `single_rag` | Lightning-30B answers alone | 1 small call |
| Sampling | `self_consistency_k5` | 5 samples at temperature 0.7, majority vote | 5 calls |
| Sampling | `self_check` | the persona checks its own answer | 2 calls |
| Routing | `confidence_only_routing` | arbitrate if a persona is unsure (on R1 FinQA it fires on only 0.9–3.5% of items) | 2 calls + arbitration when routed |
| Routing | `random_budget_matched` | arbitrate on a random subset. **Not matched on R1:** its rate (31–35% on FinQA) comes from the config, CONFAB's is 22–25%. B4 adds an exact match | 2 calls + arbitration on the subset |
| Routing | **`confab`** | **the frozen gate decides when to arbitrate (system under study)** | 2 calls + arbitration when gated |
| Always arbitrate | `full_arbitration` | two personas, then the arbitrator, always | 3 calls |
| Cross-family | `cross_family_confab`, `cross_family_full_arbitration` | personas from both families, Nemotron arbitrates | as above |
| Weak → strong | `w2s` `full_arbitration` | Lightning personas, Ultra arbitrator | 2 small + 1 large call |
| Offline cascades | logprob, confidence, agreement, random | answer with one persona; arbitrate only when its signal is low; threshold set so the arbitration rate equals CONFAB's in the same arm. Built from the logged rows (`single_rag` = persona A in 2,312 of 2,316 FinQA rows) | 1 call, +2 when arbitrating (+5 for agreement) |
| Selector | `s8b_logprob` | the frozen S8b selector, with log-probability instead of verbalized confidence | no extra call |

**Main measure:** accuracy under the primary grader (v3.2 supported), with 95% cluster-bootstrap intervals (FinQA clusters = filing, TAT-QA clusters = table). Also: the value-only grader, calls, tokens and latency per item.

**Sub-stages** (done one at a time; the Log gets an entry after each):

| Step | What | Why | Output | Time | Done |
|---|---|---|---|---|---|
| B1 | Fix D23; score the `w2s` and `ultra` runs with the same evaluator | every system must be scored the same way, and `s8b_logprob` must see real log-probabilities | `runs/2026-12-06_strong_baselines/eval_*` | 45 min | [x] Dec 6 |
| B2 | One accuracy-and-cost table for every system | the basic picture: who is most accurate, at what cost | `accuracy_cost.csv` | 45 min | [x] Dec 6 |
| B3 | Paired tests against CONFAB and against always-arbitrate | are the gaps real or noise? (McNemar, cluster bootstrap, Holm within each dataset) | `paired_tests.csv` | 30 min | [x] Dec 6 |
| B4 | Offline cascades at CONFAB's budget | a fair test: same number of arbitrations, a simpler trigger | `cascades.csv` | 1 h | [x] Dec 6 |
| B5 | `s8b_logprob` | how many ties log-probability breaks, and whether it helps accuracy (Amendment 1) | `logprob_selector.csv` | 30 min | [x] Dec 6 |
| B6 | Write-up | plain summary here, Log entry, paper paragraph | this section; `runs/2026-12-06_strong_baselines/report.md` | 30 min | [x] Dec 6 |

**Results so far** (all exploratory):

**B2. Accuracy and cost** (`runs/2026-12-06_strong_baselines/b2_accuracy_cost/accuracy_cost.csv`). Accuracy is % correct under the primary grader. Where a system runs with both families, the cell shows MiniMax / Nemotron.

| System | FinQA (1,158) | TAT-QA (1,018) | Calls per item | Tokens per item (FinQA) |
|---|---|---|---|---|
| `single_rag` (one persona) | 75.3 / 73.5 | 88.4 / 85.7 | 1 | 2.8k / 3.1k |
| `self_check` | 75.8 / 73.7 | 89.2 / 87.3 | 2 | 5.4k / 5.9k |
| `self_consistency_k5` | 76.4 / 73.4 | 88.5 / 86.6 | 5 | 14.6k / 16.0k |
| `confidence_only_routing` | 75.1 / 74.3 | 88.0 / 86.2 | 2.0 | 5.7k / 6.4k |
| `random_budget_matched` (not matched; see B1) | 75.9 / 74.1 | 88.7 / 86.9 | 2.3–2.4 | 6.9k / 7.4k |
| **`confab`** (the gate) | **76.1 / 74.4** | **88.3 / 86.9** | 2.1–2.3 | 6.5k / 7.2k |
| `full_arbitration` (always arbitrate) | 77.3 / 75.0 | 89.0 / 87.5 | 3 | 9.2k / 10.0k |
| `ultra` (Ultra-550B alone) | 76.3 | **89.5** | 1 (large) | 4.4k |
| `cross_family_confab` | 76.9 | 87.3 | 2.4–2.5 | 8.1k |
| `cross_family_full_arbitration` | 77.0 | 88.5 | 3 | 9.8k |
| `w2s_single_rag` (Lightning-30B alone) | 33.6 | 57.5 | 1 (small) | 4.3k |
| `w2s_full_arbitration` (Lightning personas, Ultra arbitrator) | 73.8 | 88.0 | 3 | 14.2k |

- A single system's 95% interval is about ±2.8 points on FinQA and ±2.4 on TAT-QA. Most strong systems sit within 2–4 points of each other, so this table alone cannot rank them. B3 does the paired tests.
- Check: every accuracy equals the evaluator's own `summary.csv` (the script stops otherwise). No judgment is missing.
- Latency is **not** used as a cost. In system-major order, `single_rag` reused cached persona calls (it shows 0.2–0.8 s), and the logged times include key-pool waits. Calls and tokens are logical counts and are valid.

**What B2 says, in plain words:**
1. The strongest single model (`ultra`, one call) is as accurate as CONFAB and as always-arbitrate on FinQA, and the most accurate system on TAT-QA.
2. MiniMax personas beat Nemotron personas in every system on both datasets.
3. Arbitration helps most when the personas are weak: Lightning alone scores 34% (FinQA) and 58% (TAT-QA); an Ultra arbitrator over Lightning personas lifts this to 74% and 88%. It still does not beat Ultra alone, at three times the calls.
4. CONFAB sits between one persona and always-arbitrate, as designed. Whether its gain over one persona is real is B3's question.

**B3. Paired tests** (`runs/2026-12-06_strong_baselines/b3_paired_tests/paired_tests.csv`). Each test compares two systems on the same items: difference in accuracy points, 95% cluster-bootstrap interval, Holm within each dataset and reference (22 tests against CONFAB, 10 against always-arbitrate). 64 tests; 11 survive Holm, 4 of which only say that Lightning alone is far worse.

| Question | FinQA MiniMax | FinQA Nemotron | TAT-QA MiniMax | TAT-QA Nemotron | Verdict |
|---|---|---|---|---|---|
| Always-arbitrate minus one persona | **+2.0** [+1.1, +2.9] | **+1.5** [+0.5, +2.5] | +0.6 [−0.6, +1.7] | **+1.9** [+0.9, +2.9] | arbitration helps, in 3 of 4 arms |
| CONFAB minus one persona | +0.8 [+0.1, +1.5] | +0.9 [−0.1, +1.9] | −0.1 [−1.0, +0.8] | +1.3 [+0.5, +2.2] | small gain; none survives Holm |
| Always-arbitrate minus CONFAB | +1.2 [+0.4, +2.0] | +0.6 [−0.2, +1.5] | +0.7 [−0.4, +1.7] | +0.6 [−0.1, +1.4] | CONFAB gives up 0.6–1.2 points for 28–35% fewer tokens; none survives Holm |
| Random routing minus CONFAB (random gets more budget) | −0.2 [−1.0, +0.7] | −0.3 [−1.1, +0.5] | +0.4 [−0.6, +1.4] | 0.0 [−0.7, +0.8] | no difference, even though random arbitrates more often (B4 matches the budget exactly) |
| `ultra` alone minus CONFAB | +0.2 [−2.0, +2.3] | +1.9 [−0.1, +3.9] | +1.2 [−1.0, +3.3] | +2.6 [+0.5, +4.8] | one strong call is at least as good; none survives Holm |
| Self-consistency k = 5 minus CONFAB | +0.4 [−1.2, +1.8] | −1.0 [−2.6, +0.6] | +0.2 [−1.1, +1.5] | −0.3 [−1.8, +1.2] | no gain for 5 calls |
| Cross-family arbitration minus same-family always-arbitrate | −0.3 [−1.6, +1.0] | **+2.1** [+0.7, +3.4] | −0.5 [−1.9, +0.9] | +1.0 [−0.5, +2.4] | mixing families helps the weaker family (Nemotron) on FinQA |
| `w2s` arbitration minus same-family always-arbitrate | **−3.5** [−5.9, −1.1] | −1.2 [−3.4, +1.0] | −1.0 [−3.0, +1.1] | +0.5 [−1.5, +2.5] | weak personas + strong arbitrator do not beat strong personas |

Bold = survives Holm. Intervals are 95% cluster bootstrap.

**What B3 says, in plain words:**
1. Arbitration itself works: always arbitrating beats one persona by 1.5–2.0 points in 3 of 4 arms, and these differences are real (they survive Holm).
2. CONFAB keeps about half of that gain in 3 of 4 arms (39–68%), and none of it on TAT-QA/MiniMax. Its gain over one persona (−0.1 to +1.3) and its loss against always-arbitrate (0.6–1.2) are both too small to be certain after Holm.
3. CONFAB's gate is not better than random routing, even with random given more arbitrations. B4 tests this at exactly the same budget.
4. A single call to the strongest model (`ultra`) is at least as accurate as CONFAB, and never significantly worse than any ensemble.
5. Self-consistency with 5 samples buys nothing here.
6. Mixing model families helps: cross-family arbitration beats Nemotron-only arbitration by 2.1 points on FinQA.

**B4. Cascades at CONFAB's budget** (`runs/2026-12-06_strong_baselines/b4_cascades/cascades.csv`). Each cascade answers with persona A and arbitrates on exactly as many items as CONFAB did in that arm, choosing the items where its signal is lowest. "Random" is the exact expected accuracy of random choice at that budget (no simulation: both outcomes of every item are logged). "Perfect trigger" picks the items where arbitration helps; it is an upper bound, not a method.

| Arm (CONFAB's arbitration rate) | CONFAB | Low confidence | Low log-probability | Low 5-sample agreement | Random | Perfect trigger |
|---|---|---|---|---|---|---|
| FinQA MiniMax (21.7%) | 76.1 | 76.3 | 75.8 | 76.2 | 75.7 | 77.7 |
| FinQA Nemotron (25.1%) | 74.4 | 74.4 | 74.0 | 74.6 | 73.9 | 75.7 |
| TAT-QA MiniMax (10.3%) | 88.3 | 88.7 | 88.4 | 89.1 | 88.5 | 90.4 |
| TAT-QA Nemotron (14.2%) | 86.9 | 86.4 | 86.4 | 86.6 | 85.9 | 88.0 |
| Calls per item | 2.1–2.3 | 1.2–1.5 | 1.2–1.5 | 6.2–6.5 | 1.2–1.5 | 1.2–1.5 |

- Differences from CONFAB: −0.6 to +0.7 points for the three signal cascades, none significant (0 of 16 tests survive Holm). Random is 0.35–1.0 points below CONFAB in 3 of 4 arms (best case TAT-QA Nemotron, p = 0.010, Holm 0.08) and 0.16 above it in the fourth.
- The perfect trigger beats CONFAB by 1.1–2.1 points (intervals exclude 0) and, on both MiniMax arms, beats always-arbitrate too, because it never arbitrates into a harm.

**What B4 says, in plain words:**
1. At the same number of arbitrations, a one-line trigger ("arbitrate when the persona is unsure") is as accurate as the 13-feature frozen gate.
2. The cascades are cheaper: 1.2–1.5 calls per item against CONFAB's 2.1–2.3, because they ask the second persona only when they arbitrate.
3. The gate is slightly better than random choice, but not provably so.
4. There is real headroom: choosing the right items to arbitrate is worth 1–2 points at the same budget, and no signal we have finds them.

**B5. The log-probability selector `s8b_logprob`** (`runs/2026-12-06_strong_baselines/b5_logprob_selector/logprob_selector.csv`). Registered in Amendment 1: the frozen S8b selector with each persona's answer log-probability in place of its verbalized confidence. Supported grader.

| Arm | Tie rows (verbalized confidence) | Ties log-probability breaks | Rescues: any tie-break → log-probability | Net value (rescues − harms): any tie-break → log-probability | Right persona picked: frozen → log-probability |
|---|---|---|---|---|---|
| FinQA MiniMax | 827 of 1,158 | 827 | 18 to 40 → 35 | +7 to +35 → +30 | 75.2% → 74.7% |
| FinQA Nemotron | 926 of 1,158 | 926 | 12 to 32 → 23 | −7 to +21 → +9 | 74.4% → 74.2% |
| TAT-QA MiniMax | 786 of 1,018 | 786 | 13 to 36 → 29 | −2 to +29 → +20 | 88.1% → 87.0% |
| TAT-QA Nemotron | 862 of 1,018 | 862 | 11 to 26 → 18 | −1 to +21 → +11 | 86.3% → 86.4% |

- Checks: the "any tie-break" ranges equal E1's in C1 for all 6 arms (the fixed loader changes nothing else); one log-probability is missing in all of R1.
- Accuracy of the picked persona: −1.1 to +0.3 points against the frozen selector; no difference survives Holm (smallest Holm p 0.25, TAT-QA MiniMax).

**What B5 says, in plain words:**
1. Verbalized confidences tie on 71–85% of rows; log-probabilities break every one of those ties.
2. So the Prop. 2 interval collapses to a single number in every arm (Amendment 1 asked how much it narrows: completely), and the sign of arbitration's net value becomes positive in all 4 arms, where it was undetermined in 3.
3. But the log-probability selector picks the right persona no more often than the frozen one.
4. For the paper: the tie-break fragility (H2) comes from a coarse confidence signal. A finer signal removes the ambiguity, but the escalation target then depends on which selector you chose (FinQA MiniMax: 31 rescues under tie → A, 27 under tie → B, 35 under log-probability). The dependence moves; it does not go away. This answers the reviewer question "why not just use log-probabilities?".

**How to read the results** (decided before computing them):
- "Better" means a paired accuracy difference whose 95% interval excludes 0 and which survives Holm within its dataset.
- Cost is reported next to accuracy, never folded into one score.
- If a simple baseline matches CONFAB at the same budget, the paper says so plainly.

### 9.7 Stage 5: writing and submission

- *Figures:*
  1. bounds per arm, as intervals with the frozen point;
  2. repair, selection and override bars;
  3. the noise bracket against the audited fake share;
  4. AUROC attenuation, predicted against observed;
  5. event-set overlap against the noise floor.
- *Writing and release:* the paper with limitations and ethics; the release of code, Target Cards, audit labels and exhaustive logs; the ARR checklist.
- *Time:* about 3 weeks part-time, Dec 14 – Jan 3.

### 9.8 Calendar

| Dates | Work | Output |
|---|---|---|
| Nov 30 – Dec 1 | commit; rotate keys; exclusion list; finish section 6 | tagged commit `prereg-v1` (**done Nov 29**; key rotation still open) |
| Dec 1 – Dec 4 | section 8 items 1–10 and 14; E1–E7; A1 sheet and pilot labels | run folders, tests (done Nov 29, except the pilot labels) |
| Dec 3 – Dec 4 | TAT-QA download (approval), adapter, mock run; run manifest | **done Nov 29**: mock run passes |
| Dec 3 – Dec 4 | FinQA R1 input (D18), gold audit, mock run; E7 | **done Nov 29**: 1,158 in scope; mock run passes |
| Dec 4 – Dec 10 | R1 (approval) | `runs/2026-12-0x_r1_*` |
| Dec 10 – Dec 17 | A2 main audit | `audit/2026-12-1x_paired_main/` |
| Dec 11 – Dec 13 | C1, automatic part (H1, H2, H4) | run folder |
| **Dec 14** | **go / no-go** | Log entry |
| Dec 14 – Dec 21 | R3, if go and approved; H3, H5, P1, P2 after A2 | run folders |
| Dec 14 – Jan 3 | writing, figures, release | draft |
| Jan 4 | submit to ARR | — |

---

## 10. The paper

### 10.1 Title and claim

**Working title.** *Whose Rescue? Escalation Targets in LLM Routing Are Only Partially Identified.*
- Alternative: *Whose Rescue? Escalation Targets Inherit Grader Error and Baseline Choices.*

**One-sentence claim.** Rescue and harm labels are differences of two correctness judgments relative to a baseline policy. So they move with the grader's definition, the baseline's tie-break and grader error, enough to leave the sign of escalation's value unidentified and to change routing conclusions. We bound them, measure them with a paired human audit, correct them with stratified PPI, and release the data.

### 10.2 Contributions

| ID | Contribution |
|---|---|
| C1 | **Framework and theory.** Targets as estimands with three axes: sharp policy bounds (Prop. 2), the policy-invariant core and headroom identity (Prop. 3), noise amplification with the harm asymmetry (Prop. 1, Cor. 1–2), and AUROC attenuation (Lemma 1). |
| C2 | **Evidence.** All three axes measured on financial document QA: FinQA and TAT-QA untouched, FinanceBench exploratory. The sign of escalation value is unidentified in several arms, and half the rescues are selection. |
| C3 | **Measurement and resource.** A paired two-annotator audit; corrected rates; released exhaustive logs, audit labels, code and Target Cards. |
| C4 | **Replication under corrected targets.** SRR (signed beats error target), Statistical Scouting (learned ≈ threshold), Evaluating Escalation Signals (results flip), plus the selector-headroom message. |
| Stretch | **Generality (R3).** The same fragility on RouterBench, outside finance, with no new generation. |

### 10.3 We do not claim

- a new gate or router;
- rescue/harm heads or the κ asymmetry as a method;
- a "non-monotone learning-to-defer" framework;
- conformal harm control;
- that personas beat cross-family;
- token savings as a contribution;
- that arbitration is useless.

### 10.4 What reviewers will ask, and our answer

| Question | Answer |
|---|---|
| "This is just label noise; it is known." | The policy axis is not noise; it is identification (Prop. 2). Paired targets amplify noise by $\kappa$, with a harm asymmetry no routing paper reports (Cor. 1). We measure it with an audit and correct it (C3). |
| "Just pick a better baseline." | Then most of the measured gain disappears into selection headroom (Prop. 3). Policy-invariant targets are the principled fix, and we report both. |
| "FinQA's gold labels are noisy; that explains it." | We measured it (F23, F24): 6–7% of FinQA golds disagree with their own annotated program, but they carry 1–3 of 19–29 rescues and 0–1 harms per arm. Without them the fragility is unchanged (FinQA/Llama tie-break rescue overlap 0.28 → 0.28; rescue bounds [13, 46] → [12, 43]; E7), and R1 reports the split without them as a pre-registered sensitivity analysis. Gold noise does add about 2% false-negative judgments, which enters the noise model. |
| "Only finance; small N." | We use 2,176 untouched in-scope items with a power analysis (section 4.8), and R3 for generality. The theory is domain-free. |
| "LLM judges would fix grading." | A judge is one more grader. Prop. 1 holds for any grader; an optional LLM-judge grader is part of E2. |
| "Same-tier arbitration is unusual." | The weak→strong control arm is included, and Props 1–3 hold for any escalation with a baseline. |
| "You reuse inspected data." | E0–E7 are labelled exploratory; confirmation is pre-registered on untouched items. |

### 10.5 What a best-paper version needs

1. A general, surprising, simple claim: "escalation value is often not identified", with a one-line proof and numbers.
2. Theory that predicts the audit: P1 and P2 pass.
3. Generality outside finance: R3.
4. A constructive fix that changes a conclusion: corrected or policy-invariant targets reverse at least one published-style comparison.
5. A clean release.

Without item 3 the ceiling is a strong main-track paper.

### 10.6 Skeleton

| Section | Content | Feeds from |
|---|---|---|
| 1 Introduction | the F8 headline; three axes; contributions | section 2 |
| 2 Targets as estimands | setup; the gate as a Bayes rule | sections 4.1–4.2 |
| 3 Theory | Props 1–3, Lemma 1 | sections 4.3–4.6 |
| 4 Data and audit | datasets; exhaustive runs; audit protocol | R1, A2 |
| 5 Results | axis by axis; corrected rates; conclusions that move | E1–E7, C1 |
| 6 Recommendations | Target Card; policy-invariant targets; fix the selector first | sections 5.4, E5 |
| 7 Related work | gaps G1–G8 | section 3 |
| 8 Limitations | exploratory reuse; two model families; harm power; single-annotator gold | section 2.5 |

---

## 11. How CONFAB works

| Part | What it does | Where |
|---|---|---|
| Evidence | BM25 top-8 for FinQA and TAT-QA (on TAT-QA that is the whole context); gold evidence for FinanceBench | `confab/retrievers.py` |
| Answerers | Same model, two personas (A forensic, B portfolio); cross-family arm: A = Llama, B = Qwen; temperature 0 | `scripts/run_confab_experiment.py` |
| Answer format | JSON: value, unit, scale, period, formula, operands with quotes, evidence ids | `confab/schemas.py` |
| Conflict features | 14 features: confidence, similarity, numeric difference, unit, period, entity and operation mismatches, and others | `confab/gating.py` |
| Hard rules | 8 rules; escalate if any one fires | `confab/gating.py` |
| Gate | two logistic models; escalate if `P(rescue) − 1.5 × P(harm) > 0.0601` | `configs/gate_v7_frozen.json` (frozen) |
| Selector (no escalation) | non-abstaining > schema-valid > evidence-supported > higher confidence > **answer A** | `scripts/confab_lib.py::choose_non_arbitrated_answer` |
| Arbitrator | sees both answers in random order; re-checks operands against the evidence | `scripts/run_confab_experiment.py` |
| Grader | "supported correct" = value AND unit AND period AND evidence-supported AND calculation-consistent (evaluator v3.2) | `confab/evaluators.py`, `confab/provenance.py` |
| Statistics | paired bootstrap, exact McNemar, Holm, Wilson, PPI, Dawid–Skene | `confab/significance.py`, `confab/fragility.py` |

Systems compared: `single_rag`, `self_check`, `self_consistency_k3`, `confidence_only_routing`, `random_budget_matched`, `full_arbitration`, `confab`, `cross_family_confab`, `cross_family_full_arbitration`.

---

## 12. References

### 12.1 Recent papers read in full (2026-11-28/29)

The "Contemporaneous" column applies the ARR rule: first posted after 2026-10-04.

| # | Paper | arXiv | Role | Contemporaneous |
|---|---|---|---|---|
| 1 | Signed Rescue Routing | 2609.07786 | closest prior art on signed targets; baseline in E4 | no (2026-09-07) |
| 2 | Statistical Scouting | 2605.09618 | agreement blind spot; format confound; replication | no |
| 3 | Evaluating Escalation Signals for LLM Routing | 2610.07354 | three targets; calibrated baseline; replication | yes (2026-10-05) |
| 4 | ARMOR-MAD | 2606.13197 | heterogeneous-debate counterpoint | no |
| 6 | Distinct-Peer Random Routing (Random-NoDup) | 2609.27150 | no harm accounting; token-matched design | no |
| 7 | Compositional Conformal Risk Control | 2611.11114 | best single model beats the cascade; guarantee excludes fallbacks | yes |
| 8 | Partially Correlated Verifier Cascades | 2607.13918 | blind-spot ceiling; repeated-verdict protocol | no |
| 9 | Cluster, Route, Escalate (CRE-Router) | 2606.27457 | predicts weak-model error, not fixability | no |
| 10 | Predictable performance is suboptimal | 2610.31428 | bound on the routing advantage | yes |
| 11 | Bayesian Self-Escalation | 2608.24087 | confident-wrong blind spot | no |
| 12 | RouterWorld | 2610.26511 | released raw responses | yes |
| 13 | The Replay Gap | 2608.08239 | why we do not replay | no |
| 14 | TRIAGE | 2611.01174 | question-only routers have AUROC 0.5 when only evidence changes | yes |
| 16 | False Floors | 2610.01535 | judge dependence: closest precedent | check the v1 date |
| 18 | Calibrated Counterfactual Replay (PCCC-RL) | 2606.05263 | label-noise sweep (3.86 → 0.12 points) | no (v1 June) |
| 19 | Causal Methods for LLM Development and Evaluation | 2605.25998 | identification framing | no |
| 20 | Dynamic Model Routing and Cascading: A Survey | 2603.04445 | evaluation is not standardized | no |
| 22 | Are the Financial Reasoning from LLMs Credible? | 2607.28661 | traps and expert consensus | no |
| 23 | Evaluating LLMs' Mathematical Reasoning in Financial Document QA | 2402.11194 | reasoning-type strata | no |
| 24 | FinBalance | 2606.15949 | deterministic replay probe | no |

Cited once or not at all: 5 Mixture of Debaters (2606.29425), 15 DR-Sparse (2609.00662), 17 TACIT-Switch (2608.27911), 21 FIND (ACL Findings 2026), 25 FinMMR (2508.04625), 26 FinTrust (2510.15232).

### 12.2 Earlier routing, debate, label and data papers

| Topic | Reference |
|---|---|
| Cascades and routers | FrugalGPT (2305.05176); AutoMix (2310.12963); RouteLLM (2406.18665); RouterBench (2403.12031) |
| Debate and self-correction | Should we be going MAD? (Smit et al., 2024; 2311.17371); LLMs cannot self-correct reasoning yet (Huang et al., 2024; 2310.01798) |
| Label errors | Pervasive label errors in test sets (Northcutt et al., 2021; 2103.14749) |
| LLM judges | Zheng et al. (2023); Wang et al. (2023) |
| Correcting with human labels | PPI (Angelopoulos et al., 2023); PPI++ (2311.01453); stratified PPI (Fisch et al., 2024; 2406.04291); ARES (2311.09476); active inference (Zrnic & Candès, 2024) |
| Datasets | FinQA (Chen et al., 2021; 2109.00122); TAT-QA (Zhu et al., 2021; 2105.07624); FinanceBench (Islam et al., 2023; 2311.11944) |

### 12.3 Methods

All verified against OpenAlex or arXiv on 2026-11-29.

| Use | Reference |
|---|---|
| Difference scores are unreliable | Lord (1956), *Educational and Psychological Measurement* 16(4); Cronbach & Furby (1970), *Psychological Bulletin* 74(1) |
| Attenuation by measurement error | Spearman (1904), *American Journal of Psychology* 15(1) |
| Correcting rates for an imperfect test | Rogan & Gladen (1978), *American Journal of Epidemiology* 107(1); Barron (1977), *Biometrics* 33(2) |
| Partial identification (bounds) | Manski (1990), *American Economic Review* 80(2) |
| Label noise and AUROC | Scott, Blanchard & Handy (2013), COLT; Menon et al. (2015), ICML |
| Learning with noisy labels | Natarajan et al. (2013); Patrini et al. (2017) |
| Reject option and deferral | Chow (1970), *IEEE Trans. Information Theory* 16(1); Mozannar & Sontag (2020); Geifman & El-Yaniv (2017) |
| Grader error without full labels | Dawid & Skene (1979), *JRSS C* 28(1) |
| Stratified sampling | Neyman (1934), *JRSS* 97(4) |
| Intervals and tests | Wilson (1927), *JASA* 22(158); McNemar (1947), *Psychometrika* 12(2); Holm (1979), *Scandinavian Journal of Statistics* 6(2); Efron (1979), *Annals of Statistics* 7(1); Field & Welsh (2007), *JRSS B* 69(3) |
| Significance and power in NLP | Dror et al. (2018), ACL; Card et al. (2020), EMNLP |
| Calibration | Zadrozny & Elkan (2002), KDD (isotonic) |
| Events per variable | Peduzzi et al. (1996); Riley et al. (2020) |
| Off-policy evaluation (not needed with exhaustive logs) | Dudík et al. (2011) |
| Better confidence | Kadavath et al. (2022); Farquhar et al. (2024) |
| Human check of evidence support | Rashkin et al. (2023), AIS; Gao et al. (2023), ALCE |
| Deterministic arithmetic | Program of Thoughts (Chen et al., 2022) |
| Reporting formats | Model Cards (Mitchell et al., 2019); Datasheets (Gebru et al., 2021) |

---

## 13. Glossary

| Term | Meaning |
|---|---|
| Arm | One dataset × model-family combination, e.g. FinQA / Qwen |
| Arbitration, escalation | The extra LLM call that re-checks two answers and writes a final one |
| Baseline answer | The answer the selector picks when we do not escalate |
| Baseline policy, selector | The rule that picks the baseline answer (here S8b, ending in "answer A") |
| Tie, tie share | Items where the selector reaches its last rule; their share of an arm |
| RESCUE, HARM, NEUTRAL | Baseline wrong → escalated right; baseline right → escalated wrong; no change |
| Repair | A rescue where both personas were wrong: only escalation could fix it |
| Selection rescue / harm | An event on a split item (one persona right, one wrong); a selector could have done the same |
| Override | A harm where both personas were right and escalation broke it |
| Oracle selector | Picks a correct persona answer whenever one exists; an upper bound, not a policy |
| Selection headroom | Accuracy of the oracle selector minus accuracy of the actual selector |
| Sharp bounds, partial identification | The exact range a quantity can take over all admissible choices the data cannot rule out |
| Supported correct | Value, unit and period right, evidence supports the answer, and the calculation is consistent |
| Value-only correct | Only the value is checked |
| Citation-only event | An event where the value did not change; only evidence support did |
| Any-number fallback | The grader rule at `evaluators.py:165` that accepts an answer if any number in it matches |
| Fake (spurious) event | An observed event that is not a true event |
| Class-conditional noise | Grader errors that depend only on the true label, not on the signal |
| $\kappa$ (amplification factor) | Background ("no change") mass divided by the event rate; fake:real odds ≈ $\varepsilon\kappa$ |
| Jaccard, overlap | Shared items ÷ items in either set; 1 = identical |
| AUROC | Probability that a random true event scores above a random non-event |
| AP lift | Average precision ÷ base rate; 1 = no better than random |
| PPI | Prediction-powered inference: corrects automatic estimates with a small human-labelled sample |
| Neyman allocation | Audit sample sizes proportional to stratum weight × stratum standard deviation |
| Dawid–Skene | Estimates each grader's error rates from several graders' votes |
| Wilson interval | Confidence interval for a proportion that behaves well at small n |
| Same-tier vs weak→strong | Arbitrator as strong as the answerers, versus escalation to a bigger model |
| Both-agree-wrong (BAW) | Both personas give the same wrong answer |
| Target Card | The reporting block of section 5.4 |
| Exploratory vs confirmatory | Analysis on inspected data (sizes the study) vs pre-registered analysis on untouched data (tests it) |
| G1 (Stage A) | Stage A's pre-registered go / no-go gate (failed); not to be confused with gap G1 |
| F-, D-, G-, H-, P-, E-, A-, R-, C- ids | Findings (section 2), problems (section 2.5), gaps (section 3), hypotheses and checks (section 6), experiments, audits, runs and analyses (section 9) |

---

## Log

Newest first. Dates are local (IST). Entry format: section 0.8.

### L-2026-12-06-08 · Stage 4b, step B6: strong baselines written up  [decision]
- **What:** the Stage 4b answer, a draft paper paragraph, and a run-folder report.
- **Where:** section 9.6b (answer box and paragraph); `runs/2026-12-06_strong_baselines/report.md`.
- **Result:** Stage 4b is complete. Escalation is worth about 2 points. The gate keeps about half and is matched by a one-line trigger at equal budget. `ultra` alone matches the ensembles. Log-probabilities remove ties, not errors.
- **Meaning:** together with C1 this fixes the paper's shape as a replication. The policy fragility (H2) is confirmed. The learned gate is not better than simple triggers, and the open problem is item selection, with 1–2 points of headroom at equal budget.

### L-2026-12-06-07 · Stage 4b, step B5: the log-probability selector  [run]
- **What:** the registered `s8b_logprob` selector (Amendment 1) on R1, now that D23 is fixed: ties broken, accuracy of the picked persona, narrowing of the Prop. 2 bounds.
- **Where:** `runs/2026-12-06_strong_baselines/b5_logprob_selector/`; script commit e6195fa.
- **How:** items rebuilt from the C1 folder with the fixed loader; bounds from `confab.targets.policy_bounds`, once over every tie-break and once with only the ties log-probability cannot break left free; exact McNemar of picked-persona accuracy, Holm over the 4 primary arms.
- **Result:**
  - Log-probability breaks all 3,401 tie rows of the 4 primary arms; the rescue and net-value intervals collapse to points, and the sign of net value is identified (positive) in all 4 arms.
  - Picked-persona accuracy changes by −1.1 to +0.3 points; none significant.
  - The "any tie-break" bounds equal C1's E1 bounds exactly.
- **Meaning:** a finer confidence signal removes the tie-break ambiguity without making selection better. The escalation target still depends on the selector, now through the choice of signal rather than the tie rule.

### L-2026-12-06-06 · Stage 4b, step B4: budget-matched cascades  [run]
- **What:** offline cascades that arbitrate on exactly CONFAB's number of items per arm, triggered by low verbalized confidence, low answer log-probability or low 5-sample agreement; exact random at the same budget; a perfect trigger as the upper bound.
- **Where:** `runs/2026-12-06_strong_baselines/b4_cascades/`; script commit e6195fa.
- **How:** base answer = `single_rag` (persona A); arbitrated answer = the same arm's `full_arbitration`; budget k = CONFAB's escalation count (FinQA 251 and 291; TAT-QA 105 and 145); tie blocks at the cutoff count fractionally; the threshold is fixed on the full sample; cluster bootstrap and Holm per dataset (8 tests each).
- **Result:** signal cascades are within −0.6 to +0.7 points of CONFAB, with 0 of 16 tests surviving Holm, at 1.2–1.5 calls per item instead of 2.1–2.3. Random is 0.35–1.0 points below CONFAB in 3 of 4 arms (not significant after Holm). The perfect trigger is 1.1–2.1 points above CONFAB.
- **Meaning:** the learned gate's features add nothing measurable over a confidence threshold at equal budget. What matters is *which* items get arbitrated, and no available signal finds the right ones. This matches the Stage A result that the learned gate was not consistently better than hard rules (G1 `NOT_CONSISTENT`, section 1), and it is the honest framing for the paper.

### L-2026-12-06-05 · Stage 4b, step B3: paired tests  [run]
- **What:** 64 paired accuracy comparisons: every system against CONFAB (22 per dataset) and against always-arbitrate (10 per dataset).
- **Where:** `runs/2026-12-06_strong_baselines/b3_paired_tests/`; script commit e6195fa.
- **How:** paired cluster bootstrap (2,000, seed 13) for the difference and its p-value; exact McNemar alongside; Holm on the bootstrap p within each dataset × reference.
- **Result:** 11 of 64 survive Holm. The substantive ones:
  - always-arbitrate beats one persona in 3 of 4 arms (+1.5 to +2.0 points);
  - cross-family arbitration beats Nemotron-only arbitration and CONFAB on FinQA (+2.1 to +2.7);
  - w2s arbitration is worse than MiniMax always-arbitrate on FinQA (−3.5).
  No comparison of CONFAB against one persona, always-arbitrate, random routing, `ultra` or self-consistency survives Holm.
- **Meaning:** the value of escalation is real but small (about 2 points). The frozen gate keeps about half of it, and nothing shows it beats random routing. A single strong model matches the ensembles. This supports the replication framing: report CONFAB honestly as one router among simple ones.

### L-2026-12-06-04 · Stage 4b, step B2: accuracy and cost of every system  [run]
- **What:** one table with accuracy (supported and value-only graders, 95% cluster-bootstrap intervals), calls, tokens and arbitration rate for all 19 systems per dataset.
- **Where:** `runs/2026-12-06_strong_baselines/b2_accuracy_cost/` (`accuracy_cost.csv`, `summary.json`, `manifest.json`); script commit e6195fa (cross-check key order fixed before the run was kept).
- **How:** `scripts/analyze_strong_baselines.py --step b2`; C1 grader; clusters = filing (FinQA) and table (TAT-QA); 2,000 resamples, seed 13.
- **Result:** the table in section 9.6b. Most strong systems are within 2–4 points of each other. `ultra` alone matches CONFAB and always-arbitrate on FinQA (76.3 vs 76.1 / 74.4 and 77.3 / 75.0) and leads TAT-QA (89.5). Weak → strong arbitration lifts Lightning from 33.6% to 73.8% (FinQA).
- **Meaning:** the paper's cost-accuracy comparison must include a strong single model. Rankings wait for B3.

### L-2026-12-06-03 · Stage 4b, step B1: inputs ready, `s8b_logprob` bug fixed  [fix, run]
- **What:** two jobs before any strong-baseline number. (1) Fix D23, so `s8b_logprob` sees real log-probabilities. (2) Score the `w2s` and `ultra` runs exactly like the primary runs.
- **Where:** `scripts/analyze_target_fragility.py` (`item_features`), commit 3f85d11; `runs/2026-12-06_strong_baselines/eval_{finqa,tatqa}_{w2s,ultra}/`; analysis script `scripts/analyze_strong_baselines.py` (commit a57d7ed).
- **How:**
  - D23: the item features now include each persona's answer log-probability, read from the rescored row's calls. Checks: 2 new tests that the loader and the policy connect; E1 on Stage A gives byte-identical files (those rows have no log-probabilities).
  - Scoring: `evaluate_confab_outputs.py` with the same flags as C1. Rows: FinQA w2s 2,316, ultra 1,158; TAT-QA w2s 2,036, ultra 1,018.
  - Facts checked on the way: persona A's call comes first in 2,315 of 2,316 FinQA rows; `single_rag` gives persona A's answer in 2,312 of 2,316; 1 log-probability is missing in all of R1.
- **Result:** every system is scored the same way. Two facts change the plan: `random_budget_matched` arbitrates on 31–35% of FinQA items, against CONFAB's 22–25%, so it is not budget-matched on R1 (B4 adds an exact match); `confidence_only_routing` arbitrates on only 0.9–3.5%.
- **Meaning:** B2–B5 can run. No C1 number changes.

### L-2026-12-06-02 · C1 on R1: H2 confirmed in 4 of 4 arms, H1 and H4 not; decision NO-GO  [run, decision]
- **What:** the registered confirmatory analysis of R1 and the section 6.3 decision.
- **Where:** `runs/2026-12-06_c1_confirmatory/` (`report.md`, `decision/decision.json`, one folder per step with manifests); R1 run reports in `runs/2026-12-05_r1_finqa_untouched/report.md` and `runs/2026-12-05_r1_tatqa_dev/report.md`; `tools/c1_decision.py` (commit 616137f).
- **How:** finalize → evaluator → counterfactual (`--train` June dev runs) → E1, E2, E4, E4b, E5 (`--n_boot 2000 --n_sim 2000 --seed 13`) → `tools/c1_decision.py`, run once. The tool was committed before any confirmatory output on R1 existed and reproduces the Stage 1 values of section 6.1 (test `C1DecisionTests`). It applies the registered families where the analysis script's defaults differ: H4 uses Holm over the 24 registered cells (`run_e4b` applies Holm over all 108 rows), and H6 pools the discordant pairs over the 4 primary arms (E5 tests per arm). Integrity check before reporting: E4b's manifest hashes are the C1 inputs, and its top cell is an R1 arm (the smallest Holm-24 p, 0.288, equals the Stage 1 value by coincidence: raw p 0.012 = 24/2,000 in both).
- **Result:**
  - H2 holds in 4 of 4 primary arms: tie-break rescue-set Jaccard 0.36–0.45.
  - H1 holds in 1 of 4: value vs supported Jaccard 0.77–0.90.
  - H4: 0 of 24 cells survive Holm (smallest adjusted p 0.288, TAT-QA/Nemotron arbitration minus better persona, −0.69 points [−1.19, −0.10]); 5 of 36 E4 cells change conclusion across definitions.
  - H6 holds: `calc_first` 34 wrong → right, 3 right → wrong pooled, p = 1.2 × 10⁻⁷.
  - P3 and P4 pass.
  - Splits run at 3.9–5.2% of items (June about 9%); ties at 71–85% of rows; 22–31 policy-sensitive items per arm.
  - Exploratory: the sign of arbitration's net value is unidentified across tie-break policies in 3 of 4 primary arms.
- **Why it is final:** the rule (H2 together with H1 or H4) was frozen at `prereg-v1` and coded before the outputs existed. H1's threshold (0.8 in at least 2 of 4 arms) and H4's family (24 cells) are not revisited.
- **Meaning:** NO-GO for the main-track framing, which needed both the policy and the definition axis. The policy axis replicates strongly on new models and a new dataset; the definition axis does not at the registered threshold. Section 6.3 names the next step: a resource + replication paper (Findings or the next ARR cycle), with H2 and H6 as confirmed pre-registered results and H1 and H4 as registered nulls. H3 and H5 follow A2 (about Dec 17) and are reported whatever they show.

### L-2026-12-06-01 · R1 primaries killed with the Claude session at 23:50; self-consistency resumed detached  [run, incident]
- **What:** both primary processes stopped writing at 23:50:23 and 23:50:26 IST on Dec 5, with no traceback; the launching shell reported exit code 4. They had been started as background jobs of the Claude session, and the session ended then, taking its process tree with it.
- **Where:** `runs/2026-12-05_r1_finqa_untouched/` and `runs/2026-12-05_r1_tatqa_dev/`: `results_primary.resume2.log` (ends mid-run on `wrote` lines), `results_primary.resume3.log` (the resume).
- **How:** counted clean rows per system and family. Every arm except `self_consistency_k5` was complete: FinQA 14 × 1,158 plus 279 of 2,316 self-consistency rows (16,491 run keys); TAT-QA 14 × 1,018 plus 626 of 2,036 (14,878). No unresolved failure (the 64 timeout rows per file from Dec 5 already have clean re-runs). Relaunched at 14:44 IST on Dec 6 with the exact resume2 argv (`--resume --retry_failed`, AIMD key-pool flags; runner, `confab/` and configs unchanged since b365c97) through `Win32_Process.Create`, so the processes no longer belong to the session. Remaining: 2,037 and 1,410 tasks.
- **Why it does not touch the registration:** all confirmatory systems (full arbitration, single RAG, CONFAB, routing baselines, cross-family) finished before the interruption. Self-consistency k = 5 is an exploratory strong baseline (Amendment 1). Run keys, payloads and cache keys are unchanged.
- **Second interruption (15:31 IST, Dec 6):** the WMI-launched processes still had consoles; both logs end with `^C` from the `cmd` wrapper (a console control event), with no Python traceback and no sleep, reboot or crash event in the Windows logs. They had written 610 and 609 self-consistency rows (FinQA 889 of 2,316 done, TAT-QA 1,235 of 2,036; no failed row). Relaunched at 15:34 (`results_primary.resume4.log`) by a launcher that starts the runner with `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW` (no console, so no control event can reach it) and then exits; a supervisor relaunches an arm (next `resumeN` log) on any exit without the runner's closing `key pool:` line. Remaining: 1,427 and 801 tasks.
- **Meaning:** long runs are started detached and consoleless from now on, under a supervisor that resumes on abnormal exit.

### L-2026-12-05-08 · Two C1 questions settled from section 6 and the code; R1 secondaries complete  [decision, run]
- **What:** (1) which rows `--train` may be in C1; (2) whether E6 and E7 must run on R1. Also: the four R1 secondary processes finished.
- **Where:** `scripts/evaluate_counterfactual_policies.py` (lines 295–313 and 540–546), `scripts/analyze_target_fragility.py` (`load`, `build_items`, `SIGNALS`, E4 `COMPARISONS`), section 6.
- **How:** read the code paths; no R1 row was read by any analysis code.
  1. `counterfactual_eval.csv` is written from the `--eval` rows alone (`counterfactual_rows(eval_raw)`). The `--train` rows fit an isotonic map and the per-group predictors, which feed only `predictor_metrics.csv`, `predictor_reliability.csv`, `policy_operating_points.csv`, `policy_curves.csv` and `matched_budget_comparisons.csv`. `analyze_target_fragility.py` reads none of these. Its signals are raw row features (`confidence_min`, `legacy_conflict_score`, `evidence_overlap`, …); the "learned gate" of E4 c1/c5 is the pinned `configs/gate_v7_frozen.json`; the SRR predictor of E4 c4 is cross-fitted inside the evaluated rows by cluster.
  2. E6 (agree-both-wrong slice, reasoning strata) and E7 (public gold noise on R1 rows) are listed in section 6.4, exploratory. The section 6.2 model checks are P1–P2 (need the A2 audit), P3 (unit test) and P4 (E1's bound check).
- **Decision:** C1 keeps the June dev full-arbitration runs as `--train`, as in Stage A. Everything they feed is exploratory and is labelled as cross-family transfer (June personas were Llama and Qwen; R1 personas are Nemotron and MiniMax). E6 and E7 on R1 run after the decision, as exploratory work; the FinQA `test.json` path for E7 is fixed then.
- **Result (secondaries):** `results_w2s.jsonl` holds 2,316 rows on FinQA (1,158 × 2 systems) and 2,036 on TAT-QA (1,018 × 2); `results_ultra.jsonl` holds 1,158 and 1,018. All rows ok, one row per run key, no repair pass needed. At 21:15 IST the primaries had written 1,630 of 18,528 FinQA rows and 1,507 of 16,288 TAT-QA rows (16 system-family arms per item; `full_arbitration` 1,512 of 2,316 and 1,397 of 2,036), with no unresolved failure.
- **Meaning:** no hypothesis test depends on a choice made after R1 began. C1 needs only the R1 primaries.

### L-2026-12-05-07 · C1 chain made to read R1, tested on mock rows only  [fix]
- **What:** three defects that would have broken or silently corrupted C1 on R1 were fixed while R1 runs.
  1. `analyze_target_fragility.py` mapped datasets and families through fixed dictionaries (`KeyError` on `tatqa`, `nemotron`, `minimax`), and its loader required exactly `eval_finqa_repaired` and `eval_financebench_repaired` plus the FinanceBench CSV.
  2. `evaluate_confab_outputs.arbitrator_preference_table` took answer A to be Llama's. On R1 (`nemotron+minimax|arb=nemotron`) it would have inverted P(arbitrator picks its own family) without an error.
  3. E3 divided by the rescue prevalence, so an arm with no rescues crashed it. On R1 that outcome is plausible (Prop. 3).
- **Where:** commits 03c391c and 6f3024a; `tests/test_r1_amendment.py` (273 tests pass). Scratch only: no run folder.
- **How:** the whole chain ran on a `--mock` R1 run over the 30 used screen items (`--protocol_version c1_mock`, 480 rows): evaluator, then `evaluate_counterfactual_policies.py` with the June dev runs as `--train`, then E1–E5. Regression: E1 rerun on the Stage A folder gives byte-identical `policy_bounds.csv`, `decomposition.csv` and `summary.json` (manifest code hashes differ; the report counts 8 registered policies, since `s8b_logprob` joined in Amendment 1).
- **Why mock rows:** running the confirmatory code on partial untouched R1 rows would show H1/H2/H4 numbers before the decision rule is applied. The one evaluator smoke test on a scratch copy of real R1 rows printed record and group counts only.
- **Result:** E1, E2, E4, E4b and E5 run on the R1 layout. E6 and E7 resolve FinQA `dev.json` from the run folder's grandparent, so they work from a real `runs/` folder; whether section 6.2 needs them on R1, whose FinQA items are mostly from `test.json`, is open.
- **Meaning:** C1 can start as soon as R1 is finalized. The C1 command chain is in section 0.5.

### L-2026-12-05-06 · R1 primaries stalled on key cooldowns; adaptive key pool  [fix, run]
- **What:** the two primary processes relaunched at 19:29 stopped writing for minutes at a time, then wrote 64 failed rows each. They were stopped at 19:38 and relaunched at about 19:40 with the fixed key pool. The four secondary processes kept running untouched (0 failed rows).
- **Where:** `confab/keypool.py`, `scripts/confab_lib.py` (`NimClient.acquire_timeout_s`), `scripts/run_confab_experiment.py` (`--key_adaptive`, `--key_cooldown_max_s`, a `pool status` log line every 50 rows), `tests/test_r1_amendment.py` (6 new tests); commit b365c97. Logs: `results_primary.resume2.log` in both R1 run folders.
- **How:** the failed rows were counted by `error`: 64 per primary file, all `TimeoutError('KeyPool: no key available within timeout')`, all `full_arbitration`, which is one row per worker. Mechanism: D22 (iv). Relaunch flags: `--key_rpm 40 --key_adaptive --key_cooldown_max_s 60 --workers 48 --resume --retry_failed`, so the 128 failed tasks re-run first.
- **Why AIMD and not a fixed rate:** six processes share six keys, four of them on the old client, and the NIM limit (per key, or per key and model) is not documented for these models. A fixed per-process rate must be guessed; AIMD halves on each 429 and grows slowly, and independent AIMD senders converge to a fair share (Chiu and Jain, 1989). Latency measured from the stored calls (it includes pool waits): MiniMax answerer median 22.5 s, p90 138 s; Nemotron answerer 6.6 s and 26.3 s; Ultra arbitrator 58.1 s and 124.4 s; Lightning 3.9 s and 8.8 s. The heavy MiniMax tail is why 48 workers per process: idle workers only wait in `acquire` and send nothing.
- **Result:** pending; the throughput sample and ETA go into the R1 report. 270 tests pass.
- **Meaning:** pacing only. Payloads, decoding, run keys and cache keys are unchanged, so the run stays inside Amendment 1. The 128 failed rows are superseded by their re-run rows through `tools/finalize_run.py`.

### L-2026-12-05-05 · R1 launched; primary arms restarted in system-major order  [run, fix]
- **What:** R1 started at 19:24 IST as six processes: FinQA and TAT-QA × {primary + cross-family, `w2s`, `ultra`}.
  - At 19:29 the two primary processes were stopped and resumed with `--task_order system_major`, 64 workers and `--resume --retry_failed`.
  - The secondary processes were left running.
- **Where:** `runs/2026-12-05_r1_finqa_untouched/` and `runs/2026-12-05_r1_tatqa_dev/`: `results_{primary,w2s,ultra}.jsonl`, logs, response caches, one manifest per invocation (the resume manifest is timestamped). Code: `--task_order` in `scripts/run_confab_experiment.py`, `tools/finalize_run.py` (new).
- **How:** the commands are in section 0.5. After the stop, every line of the results and cache files was checked: all parse and end in a newline, so nothing was truncated. The resume skipped the 62 clean FinQA keys and re-queued the one row hit by HTTP 429.
- **Why the restart:**
  - In the June order (instance-major), up to 16 system tasks of one item run at once. They race on the same persona calls before the cache holds them, which duplicates calls about 8 times. Different systems could also receive different persona answers for the same item.
  - In system-major order, `full_arbitration` runs first on every item. Every later system then reuses those exact persona answers from the cache, so system comparisons share one set of persona answers.
  - Run keys are unchanged, so resume works across both orders.
  - The measured rate before the change was about 14 primary tasks per minute, which projects to about 20 h.
- **Result:** pending. The exhaustive rows are written first. 264 tests pass.
- **Meaning:** R1 outputs need `tools/finalize_run.py` before evaluation, because a resumed file can hold several rows per run key.

### L-2026-12-05-04 · Runner fixes before R1: dead keys and lost log-probabilities  [fix]
- **What:** two bugs, found by the probe and the screen, fixed before R1 (D22).
- **Where:** `confab/keypool.py` (`KeyPool.report`, `acquire`, `n_usable`; `ResponseCache.put`), `scripts/confab_lib.py` (`NimClient.chat`), `tests/test_r1_amendment.py`.
- **How:**
  - A 401 or 403 now disables the key for the rest of the run. The client moves the request to another key without spending a retry, up to the pool size. With one key and no pool, the June behaviour is unchanged (one call, then failure).
  - `ResponseCache.put` keeps `logprobs` when present. June cache lines have no such field and are unchanged.
- **Why:** with 18 of 24 keys rejected, about 3 in 4 R1 calls would have failed, because a 403 had no cooldown and no retry. In the screen, all 33 response-cache hits lacked log-probabilities. Persona A is reused by `single_rag` through the cache, so a large share of persona answers would have lost the confidence signal that item 11 registers.
- **Result:** 260 tests pass. In the screen, the 18 dead keys were each hit once, disabled, and their requests rerouted; 0 calls failed.
- **Addendum (R1 launch, 19:24 IST):** 1 of the first ~500 R1 calls failed with HTTP 429, leaving persona A empty on one FinQA item (`AES/2010/page_227.pdf-3`, minimax). Fix (iii) in D22: a 429 no longer spends a retry, and `--resume --retry_failed` re-runs such tasks. The fix is committed before the repair pass. 262 tests pass.

### L-2026-12-05-03 · Amendment `prereg-v1.1`: replacement models, strong baselines, screen  [decision, run]
- **What:** section 6 amended (Amendment 1) because the June persona models are retired (D21). The two family slots move to `nemotron` (Nemotron-3.5-Super-120B) and `minimax` (MiniMax-M3.1-flash). Added, all outside the decision rule: the policy `s8b_logprob`, the `w2s` arm (Lightning-30B → Ultra-550B), the `ultra` single model, self-consistency k = 5, and offline confidence cascades. Committed, tagged `prereg-v1.1` and pushed before any R1 call.
- **Where:** `CONFAB_MASTER.md` sections 6, 7.2, 8.1 (item 15) and 9.5; `configs/r1_v1_1_config.json`; `runs/2026-12-05_r1_model_screen/`.
- **How:**
  - The candidates came from the live NIM catalog (L-2026-12-05-02).
  - A selection rule was written into the screen's `report.md` before the run: schema validity, error rate, latency, log-probabilities; never accuracy.
  - The screen used 30 seeded FinQA official-dev items from the June test-500. They are on the exclusion list and none is in R1. Scoring used the frozen evaluator and `confab/targets.py`.
- **Why these baselines.** The obvious objection to a fragility paper is "your systems are weak". The answer is to add the strongest systems available and test whether fragility survives them:
  - the frontier model alone (the "just call the big model" baseline of RouteLLM, Ong et al., 2024);
  - a weak→strong cascade, the deployment pattern of FrugalGPT (Chen et al., 2023) and AutoMix (Aggarwal et al., 2024);
  - self-consistency at k = 5 (Wang et al., 2023), which Smit et al. (2024) found to match multi-agent debate;
  - log-probability confidence, which removes the ties that drive H2 by construction. Registering it as an extra policy measures how much a real confidence signal narrows the Prop. 2 interval.
- **Result (screen):**
  - Every model ran the frozen pipeline with 0 failed calls and 30/30 schema-valid finals.
  - Supported accuracy on the 30 items: single nemotron 26, minimax 23, ultra 24, lightning 10.
  - The primary personas split on 3 (nemotron) and 1 (minimax) of 30 items; S8b ties are 25 and 20 of 30.
  - The w2s arm rescues 14 of 30.
  - One deviation from the screen rule: the Ultra arbitrator's median latency is 63.2 s against a 60 s limit. It is kept, because the limit was set for throughput and throughput does not bind.
- **Meaning:** the replacement is clean, and every choice was fixed before R1. The big change is scientific: strong 2026 personas disagree far less, so Prop. 3 predicts less policy fragility in the primary arms. H2 may fail on R1 for a reason the theory explains. The `w2s` arm is where a modern cascade's events live. Nothing from n = 30 is a result.

### L-2026-12-05-02 · NVIDIA keys and model catalog probed: 6 of 24 keys work; June models retired  [run]
- **What:** a health check of every key, and the live NIM catalog. Every probe used throwaway arithmetic prompts and no dataset item.
- **Where:** scratch scripts (not kept); results summarized here and in D15, D21.
- **How:**
  - Keys were loaded in-process from the secrets file with `load_api_keys(key_file=...)`; only labels and HTTP status were printed.
  - Each key was probed with a 1-token call to a served model.
  - The catalog came from the public `/v1/models` endpoint (31 models). Each candidate was then called in plain, `json_object` and log-probability modes, and with thinking toggles.
  - A burst test sent 120 calls over the 6 live keys.
- **Result:**
  - **Keys:** 6 of 24 work (labels `keyfile_6–8`, `keyfile_21–23` in local logs only); 18 return 403 "Authorization failed".
  - **Retired models:** `meta/llama-3.3-70b-instruct` (end of life 2026-08-26), `qwen/qwen3-next-80b-a3b-instruct` (2026-07-27) and `meta/llama-3.1-8b-instruct` all return 410 Gone.
  - **Usable:** the Nemotron family (Super-120B, Ultra-550B, Lightning-30B, Nano-Omni-30B, Bolt-e4b) and MiniMax-M3.1-flash. All are fast, and all but Bolt return log-probabilities.
  - **Too slow or unstable:** GLM-5.3-flash (about 150 s per call), Inkling-2 (120–170 s), Mistral-Large-4 (35–63 s, timeouts), Kimi-K3.1 (503 overload, no log-probabilities). Step-5 is a preview, so its end-of-life risk is high.
  - **Thinking:** `chat_template_kwargs.enable_thinking = false` turns reasoning off on every Nemotron model. Without it, the frozen `max_tokens = 1024` is spent on reasoning and the answer comes back empty.
  - **Throughput:** 120/120 HTTP 200 in 1.9 s; no rate limit was visible.
- **Meaning:** R1 as frozen cannot run (D21). The keys are enough. Thinking must be controlled explicitly, or the frozen decoding breaks.

### L-2026-12-05-01 · Code and workspace published on GitHub  [decision]
- **What:** at Pushkar's request ("put all there except the nvidia keys file"), the code repository and the workspace were published to the public repository github.com/pushkar1887/arbitrator_arr-.
- **Where:**
  - branch `master` = `confab/confab_26` (commit `cefc89f`, tag `prereg-v1`);
  - branch `workspace` = a byte-exact snapshot of `D:\emnlp_indus` (1,179 files, 1.02 GB);
  - release `workspace-large-files-v1` = the 9 files over 50 MB, gzip, with `LARGE_FILES.tsv` (path, bytes, SHA-256 of the original, asset name).
- **How:**
  - Before the push, the full git history and the whole workspace were scanned for key patterns (`nvapi-`, `hf_`, `ghp_`, `sk-`, AWS, private keys, Kaggle keys): 0 hits.
  - The workspace branch is built from a separate git directory with `core.autocrlf = false` and `* -text`, so every file keeps its bytes and the pinned SHA-256 values hold on checkout.
  - The workspace commits use the GitHub no-reply e-mail address.
- **Held back, on purpose:**
  - the keys file (outside the workspace; never committed);
  - 35 third-party PDFs in `literature/pdfs/` (copyright; the notes are published);
  - `runs/2026-11-29_a1_audit_pilot_sheet/audit_key.csv` (publishing it would break the blinding of the open A1 audit);
  - the December runs in progress (pushed when finished).
- **Meaning:** `prereg-v1` now has a public timestamp, and `prereg-v1.1` gets one before R1. Note: the three June-to-November commits on `master` carry Pushkar's personal e-mail address in their author field.

### L-2026-11-29-23 · Pre-registration frozen: scopes approved, repository committed, tag `prereg-v1`  [decision]
- **What:** Pushkar approved both scope decisions (L-2026-11-29-20: TAT-QA 1,018 numeric dev questions, test sealed; L-2026-11-29-22: FinQA 1,158 in-scope untouched items). The repository was then committed on `master`, with section 6 as it stands, and given the annotated tag `prereg-v1`. Nothing was pushed.
- **Where:** `confab/confab_26` (commit message in section 2.6; the tag points at that commit); `.gitattributes` (new).
- **How:**
  - Approval was given in chat on 2026-11-29, after the question named both scope rules.
  - Before committing, I scanned the untracked files for NVIDIA key patterns (none found) and checked the 6 pinned hashes (OK).
  - The R1 input files live outside the repository (`data/derived/`). Section 6 pins them by SHA-256, so the tag freezes them too.
- **Why:**
  - Rule: section 6 must be frozen before any R1 data is loaded.
  - *`.gitattributes`:* `core.autocrlf` is `true` here. A later checkout would rewrite `configs/*.json` with CRLF line endings and break their SHA-256 pins, so `configs/*.json -text` turns conversion off. The bytes stay exactly as pinned.
- **Result:** the pre-registration is frozen. Any change to section 6 from here on is a deviation, logged with its reason. The tag is annotated so that it carries its own date and message.
- **Meaning for the paper:** the confirmatory claims rest on a timestamped plan written before R1. The paper cites the tag and the commit hash.

### L-2026-11-29-22 · FinQA confirmatory scope: 1,158 in-scope untouched items; one scope rule for both datasets  [decision]
- **What:** section 6 now names the FinQA confirmation pool as the **1,158** untouched items whose gold the frozen grader accepts, as written and in canonical form, instead of all 1,178. It also pre-registers two FinQA sensitivity splits: without the 275 retrieval-inspected items, and without the 72 program-inconsistent golds.
- **Where:** sections 6, 2.3 (F19, F23), 2.4, 2.5 (D18, D20), 2.6, 4.8, 7.1, 9.5; the rule is `gold_audit` in `confab/targets.py`, applied by `build_finqa_r1` in `scripts/prepare_public_data.py`.
- **How:** decided from the gold audit alone, before any model answered an R1 item. I read the gold strings, executed values and programs of the flagged items (the 20 out of scope and the 72 inconsistent), not model outputs.
- **Why:**
  - The 20 items can carry no event. 15 have an empty gold string. 5 have leading-dot golds that the frozen grader misreads (D20), so the correct value written normally is graded wrong.
  - The same rule passes all 1,018 TAT-QA golds, so one rule now governs both datasets.
  - Program-inconsistent golds stay in scope. The frozen grader defines "correct", the A2 audit measures what that costs, and E7 shows they do not drive the events.
- **Result:** the pool shrinks by 20 items (1.7%). Power is unchanged: about 100 discordant items, $\psi \ge 0.64$. The FinQA Qwen harm expectation stays about 7. R1 is about 5,500 runs and 80 model-hours.
- **Meaning for the paper:** the scope rule is stated once, operationally ("the grader must accept the item's own gold"), and holds for both datasets. Gold noise has its own sensitivity analysis instead of being ignored.
- **Needs:** Pushkar's approval before the `prereg-v1` tag (section 2.6), together with L-2026-11-29-20.

### L-2026-11-29-21 · FinQA R1 input built; D18 corrected; gold audit; mock run; E7  [run, fix]
- **What:**
  - built the FinQA R1 input (section 8 item 14), with a gold audit;
  - corrected D18 (the official test file was in the workspace all along);
  - found a leading-dot gold-parsing defect in the frozen grader (D20);
  - ran a 10-item mock run on the R1 file;
  - added and ran E7 (public gold noise on Stage A rows).
- **Where:**
  - *Code:* `confab/targets.py` (`gold_audit`, `_canonical_number`, `_mismatch_class`); `scripts/prepare_public_data.py` (`build_finqa_r1`, `finqa_gold_kind`, `_write_finqa_r1_check`, `_data_manifest` shared with the TAT-QA self-check; `--dataset finqa_r1`); `scripts/analyze_target_fragility.py` (`--analysis e7`).
  - *Tests:* `tests/test_gold_program_extractor.py` (`GoldAuditTests`, `FinqaR1InputTests`: scope, strata, overlap refusal, write-once CLI). The suite now has 241 tests.
  - *Derived:*
    - `data/derived/finqa_r1_untouched.jsonl` (1,178 rows), SHA-256 `0036641d…bfa1`;
    - `finqa_r1_in_scope.jsonl` (1,158), `e92a5965…288e`;
    - `finqa_r1_strata.csv`, `14fd80a2…b6ab`.
  - *Runs:* `runs/2026-11-29_finqa_r1_input/`, `runs/2026-11-29_finqa_r1_mock_10/`, `runs/2026-11-29_e7_gold_noise/`.
  - *Archive:* `archive/superseded/2026-11-29_finqa_r1_input_v1/`, `_v2/` and `2026-11-29_e7_gold_noise_v1/` (see Result).
- **How:**
  - *Provenance:* the official `test.json` is git-tracked at `confab/confab_26/artifacts/pilot_v1/results_zip_eval_run/official_data/finqa_test.json`. Its git blob (`59958c7c`) and size (14,395,143 B) match `github.com/czyssrs/FinQA/dataset/test.json`, and the local `dev.json` matches too (`970f239f`, 10,954,658 B). Checked through the GitHub contents API, a metadata read, not a download.
  - *Equivalence:* `normalize_finqa` on that file reproduces the June copy `finqa_test_norm.jsonl` exactly (1,147 rows, same order, every field). On `dev.json` it reproduces the June dev copy `runs/2026-06-11_v7_clean_certification/data/finqa_dev_norm.jsonl` (883 rows, every field except split).
  - *Build:* the command in section 0.5.
  - *Mock run:* the TAT-QA mock command with `--input D:/emnlp_indus/data/derived/finqa_r1_in_scope.jsonl --out D:/emnlp_indus/runs/2026-11-29_finqa_r1_mock_10/results.jsonl --retriever_top_k 8 --protocol_version finqa_r1_mock --split test`, then `evaluate_confab_outputs.py` into `eval/`.
  - *E7:* the command in section 9.3.
- **Why:** R1 needs the untouched FinQA items in the runner's format (D18), and a confirmatory test should only contain items the grader can score. E7 answers "is target fragility just FinQA label noise?" before a reviewer asks.
- **Result:**
  - *Pool:* test 1,147 − 104 used = 1,043; dev 883 − 748 used = 135; 1,178 untouched (F19 reproduced). The rows are the unmodified `normalize_finqa` output.
  - *Gold audit (F23):*
    - 20 golds fail self-acceptance: 15 empty, and 5 that the grader rejects in canonical form. The frozen grader reads ".385" as 385: it accepts "385" and rejects "0.385" (D20).
    - 72 of the 1,158 in-scope golds disagree with their own program's value: a different value 51, a dropped sign 11, another power of ten 9, a word gold 1.
    - 13 golds carry a currency or share unit; they reject a bare-number answer unless `unit` is filled.
  - *Mock run:* 80 rows over 10 test items. All 200 calls are mock calls, and every evidence id is a retrieved chunk. Top-k 8 is recorded in the rows' retrieval block. All 60 exhaustive rows carry both persona evaluations; 20 items in 10 filing clusters build in `confab/targets.py`.
  - *E7 (F24):*
    - 36 of 500 Stage A FinQA items are program-inconsistent, and they carry 1–3 rescues and 0–1 harms per arm.
    - On them, 18–20 of 72 persona answers per arm are graded wrong while equal to the program's value.
    - With all 44 gold-noise items removed, the fragility numbers barely move (table in section 9.3).
  - *Builds and reruns:*
    - The first FinQA build used the weaker rule (gold accepted as written), giving 1,163 in scope; the canonical-form check came from inspecting the "same number, rejected" cases.
    - The second build had the right counts but a wrong report sentence (it called all 20 items "empty").
    - Both builds are in `archive/superseded/`, not deleted (rule 7).
    - The first E7 run lacked the robustness table, which I added after checking a claim I had drafted for section 10.4 against the data.
    - The final E7 `report.md` lists mismatch classes in hash order; the code now sorts them. No number changes.
  - *Stray folder:* a mistyped path made an empty folder `confab_26/emnlp_indusruns2026-11-29_e7_gold_noise`. It was empty and is removed.
  - *Checks:* 241 tests pass; the frozen hashes are OK (`--verify-only`).
- **Meaning for the paper:**
  - Both R1 inputs exist and pass the pipeline, so Stage 1's engineering is complete.
  - Public gold noise is measured and shown not to drive the fragility. That removes an obvious reviewer objection.
  - It also gives a measured floor of about 2% false-negative judgments, which the noise model (section 4.5) and the audit should use.

### L-2026-11-29-20 · TAT-QA confirmatory scope: 1,018 numeric dev questions; test sealed  [decision]
- **What:** section 6 now names the TAT-QA confirmation pool as the 1,018 dev questions whose gold is a number (arithmetic 718, count 32, number-only spans 268), not all 1,668. Out of scope: text spans 370, multi-spans 217, year-valued spans 63. The TAT-QA test split (1,663 gold answers public) stays sealed as a later replication set.
- **Where:** sections 6, 2.4, 2.6, 4.8, 7.1, 9.5; the rule is `tatqa_scope` in `scripts/prepare_public_data.py`.
- **How:** decided from the adapter self-check (F21), before any model answered a TAT-QA item. To build the adapter I read dev answer formats and a few dozen dev questions with their golds. On the test-gold file I read only aggregate counts (answer type, scale, source).
- **Why:** H1–H6 are tests about the frozen v3.2 grader. On text and multi-span answers it has no certified matcher. On year answers its 1% tolerance accepts the neighbouring year (63 of 63). Running those items would add grader error by design. A span like "$85.1 million" stays out: moving its scale out of free text would be a second annotation decision.
- **Result:** the pool shrinks by 39%. R1 cost drops to about 80 model-hours. Expected Qwen harms pooled over FinQA and TAT-QA fall from about 18 to about 13. That is still below 20, so the harm side stays descriptive or pooled, as already planned. SEs shrink by 1.4× on TAT-QA (was 1.8×).
- **Meaning for the paper:** the claim is "on numeric financial QA". Text-answer QA is a stated limitation. An official-metric TAT-QA grader (EM/F1 with scale) would be a natural extra definition for H1, and is exploratory if added.
- **Needs:** Pushkar's approval before the `prereg-v1` tag (section 2.6).

### L-2026-11-29-19 · TAT-QA downloaded; adapter, gold self-check, 10-item mock run  [run, fix]
- **What:** downloaded TAT-QA; added the TAT-QA adapter (section 8 item 10) and its gold self-check; ran a 10-item mock run; made the exclusion builder skip mock records.
- **Where:**
  - *Data:* `D:\emnlp_indus\data\raw\tatqa\`, 4 files, 4.95 MB, from `raw.githubusercontent.com/NExTplusplus/TAT-QA/master/` (MIT):
    - `tatqa_dataset_dev.json`, 1,637,431 B, SHA-256 `8da095a8…6af5`;
    - `tatqa_dataset_test.json`, 1,146,306 B, `6efcf044…a96c`;
    - `tatqa_dataset_test_gold.json`, 2,167,546 B, `c4d08418…b597`;
    - `LICENSE`.
    - All three data files match their GitHub git-blob SHA-1. The train split (12.8 MB) was not downloaded; nothing needs it.
  - *Derived:* `data/derived/tatqa_dev_normalized.jsonl` (1,668 rows, SHA-256 `34bbc4b7…c5cc`) and `data/derived/tatqa_dev_numeric.jsonl` (1,018 rows, `b0817dec…f836`).
  - *Runs:* `runs/2026-11-29_tatqa_adapter_check/` and `runs/2026-11-29_tatqa_mock_10/`.
  - *Code:* `scripts/prepare_public_data.py` (`normalize_tatqa`, `tatqa_scope`, `tatqa_number`, `tatqa_gold_self_check`; `--out_in_scope`, `--self_check_dir`; refuses to overwrite); `tools/build_exclusion_list.py` (`is_mock_record`, TAT-QA split lookup).
  - *Tests:* `tests/test_gold_program_extractor.py` (8 TAT-QA tests on a synthetic context); `tests/test_guardrails.py` (2 exclusion-builder tests). The suite now has 237 tests.
- **How:**
  - *Normalize and self-check:* `python -I scripts/prepare_public_data.py --dataset tatqa --split dev --input D:/emnlp_indus/data/raw/tatqa/tatqa_dataset_dev.json --out D:/emnlp_indus/data/derived/tatqa_dev_normalized.jsonl --out_in_scope D:/emnlp_indus/data/derived/tatqa_dev_numeric.jsonl --self_check_dir D:/emnlp_indus/runs/2026-11-29_tatqa_adapter_check`.
  - *Mock run:* `python -I scripts/run_confab_experiment.py --config configs/confab_pilot_config.json --input D:/emnlp_indus/data/derived/tatqa_dev_numeric.jsonl --out D:/emnlp_indus/runs/2026-11-29_tatqa_mock_10/results.jsonl --systems single_rag,full_arbitration,confab,cross_family_confab,cross_family_full_arbitration --families llama,qwen --threshold_profile balanced --evidence_regime retrieved_bm25 --retriever_top_k 6 --protocol_version tatqa_adapter_mock --split dev --mock --limit 10 --exclusion_list D:/emnlp_indus/data/derived/used_item_ids.csv`, then `evaluate_confab_outputs.py` into `eval/`.
  - *Top-k:* `--retriever_top_k 6` was taken from the stale Kaggle runbook. The June rows record 8. It made no difference here, because none of the 10 contexts has more than 4 chunks. R1 uses 8 (section 9.5).
- **Why:** H1–H6 need a second untouched dataset (D12). Section 8 item 10's "done when" is the mock run.
- **Result:**
  - *Gold format.* The first draft put the scale word into the gold ("13182 million"). With a sign-aware wrong-answer control (value × 1.07 ± 1), 22 of 1,079 wrong answers passed: 8 through the grader's categorical matcher, which on "how much more … compared to" questions accepts any number carrying the same scale word, and 14 on small percents. My first control, × 1.07 + 1, was itself flawed: for negative values it lands within 1%, which inflated that count to 52. The fix is bare FinQA-style golds, with the scale in `gold_scale`. Now all 1,018 golds are accepted as text, as structured fields and with a scale word added, and only the 14 small-percent cases still pass a wrong answer (F21 b).
  - *Grader conventions found (F21):* a ±0.5-point band on percents; base-unit answers rejected 531 of 535; neighbouring years accepted 63 of 63; a percent answer without % or unit=percent rejected 277 of 288.
  - *Mock run:* 80 rows (10 items × 5 systems × 2 families, cross-family counted once). All 30 exhaustive rows carry both persona evaluations, no gold evidence was used, and `confab/targets.py` builds items and events from the rows (4 table clusters). BM25 top-8 retrieves every in-scope context whole (F22).
  - *Exclusion builder:* rebuilt into scratch and compared with the current list, it drops only the 3 smoke-fixture ids (94 mock records skipped). FinQA and FinanceBench are unchanged, and the untouched FinQA pool is still 1,178. The current list file was not touched.
  - *Checks:* frozen hashes OK (`--verify-only`).
- **Meaning for the paper:** the TAT-QA arm is ready for R1. It isolates reasoning, extraction and scale errors from retrieval errors (F22), which is a cleaner test of the target claims than FinQA alone. The grader conventions in F21 are part of "the definition of correct" and belong in the paper's grader description.

### L-2026-11-29-18 · Master v3.1: Stage 1 results written in  [doc]
- **What:** updated:
  - front matter and status box;
  - sections 2.1, 2.3 (F7–F12 sources and corrections; new F16–F20), 2.4, 2.5 (D1–D4 closed, D12, D16, new D18) and 2.6 (new decisions);
  - sections 4.4 and 4.6 (the E3 refinement of Lemma 1 and the noise-floor check);
  - sections 5.3, 6, 7.1, 7.3 (8 new run folders) and 8.1 (status);
  - section 9 (results per experiment, A1 status);
  - section 0 (commands, code map, test count).
- **Where:** this file; `tools/build_master_doc.py` (pattern `runs/2026-11-*/report.md`); archive rebuilt.
- **How:** manual edits. Every number was checked against its run CSV before writing. Four statements in section 9.3 were corrected on that check: the AP decay rate, the FinanceBench selector explanation, the E5 significance list and the program-strata wording.
- **Why:** rule 8; Pushkar asked for each run's what/where/how/why/result/meaning.
- **Result:** see L-2026-11-29-08 to -17.
- **Meaning for the paper:** the exploratory evidence base is complete for the go / no-go, apart from human labels and R1.

### L-2026-11-29-17 · Pre-registration changes before the `prereg-v1` tag  [decision]
- **What:** section 6 changed in five places:
  - **Primary baseline policy** = the frozen S8b with verbalized confidence. Better confidence is an additional registered policy, never a replacement.
  - **Confirmation pool** = 1,178 untouched FinQA items + TAT-QA dev.
  - **H4** = a paired between-target difference test on the definition axis, Holm over 24 cells. "Conclusion change" is kept as a descriptive count.
  - **New H6** (`calc_first` beats the frozen selector).
  - **P2** allows the direction E3 predicts.
- **Where:** section 6; section 2.6 (the tag command).
- **How:** decided from E1–E5. No R1 data exists, so nothing confirmatory was seen.
- **Why:**
  - (i) Replacing verbalized confidence would delete most ties by construction and make H2 a test of a different selector (rating flag of 2026-11-29).
  - (ii) F19.
  - (iii) E4b showed that conclusion changes on Stage A rows come from estimates near significance thresholds; a reviewer would dismiss them. The difference test is the defensible statistic, and the go rule (H2 plus H1 or H4) does not depend on it, because H1 is strong.
  - (iv) E5.
  - (v) E3.
- **Result:** section 6 is ready for Pushkar's review, commit and tag.
- **Meaning for the paper:** the pre-registration now matches what the data can support. H4 is harder to pass but cannot be called a threshold artefact.

### L-2026-11-29-16 · E4 and E4b: signals and routers under every target  [run]
- **What:**
  - E4: 8 rankers × 5 targets × 6 arms, with AUROC, AP lift and net value at 10/20/30% escalation; the 6 pre-specified comparisons, with Holm.
  - E4b: the paired difference of each comparison between targets.
- **Where:** `runs/2026-11-29_e4_signals/`, `runs/2026-11-29_e4b_target_differences/`.
- **How:** `--analysis e4`, then `--analysis e4b`; 2,000 filing-clustered bootstrap draws; the SRR-style predictor is cross-fitted over 5 filing-grouped folds and refitted per target; the frozen gate is loaded from `configs/gate_v7_frozen.json` (read only). About 20 minutes each.
- **Why:** G6, H4.
- **Result:**
  - The gate score is the best rescue ranker (mean AUROC 0.71–0.78). Conflict beats confidence on FinQA/cross under all targets.
  - 7 of 36 cells change their Holm conclusion across definitions, in all 4 same-family arms.
  - Paired differences: 12 of 108 intervals exclude 0, 0 of them on the tie-break axis, 0 surviving Holm (24-cell definition family: smallest adjusted p 0.29).
- **Meaning for the paper:**
  - F20. The tie-break changes per-item labels (what a router is *trained* on), not these aggregate comparisons at this size.
  - The definition moves some estimates, but not beyond multiplicity at N = 100–500.
  - Claim "fragile training targets and definition-dependent evaluation", not "conclusions flip". H4 was rewritten (L-2026-11-29-17).

### L-2026-11-29-15 · E6: the agreement blind spot and FinQA program strata  [run]
- **What:** counted items where both personas give the same wrong value, with the flags that could have caught them, and split FinQA by gold-program length and type.
- **Where:** `runs/2026-11-29_e6_slices/` (`agree_both_wrong_slice.csv`, `reasoning_strata.csv`).
- **How:** `python -I scripts/analyze_target_fragility.py --analysis e6 --stage_a_dir D:\emnlp_indus\runs\2026-09-06_stage_a_repair --out_dir D:\emnlp_indus\runs\2026-11-29_e6_slices`. Programs come from `data/raw/finqa/dataset/dev.json`. The arithmetic probe is the formula engine's gold-free `calculation_consistent`.
- **Why:** G7; section 8, item 13.
- **Result:**
  - Agreed wrong answers are 31–76% of all both-wrong items.
  - On FinQA (value grader), hard rules fire on 17–37% of them, the probe flags 0–6, and arbitration repairs 0–5 of 41–120.
  - 2-step programs gain +3.8 to +4.4 points in every FinQA arm.
- **Meaning for the paper:** F18. Agreement-based escalation cannot see most wrong answers. This is a limitation to state, and the case for a deterministic probe (even if this one fires rarely).

### L-2026-11-29-14 · A1 pilot audit sheet built  [run, audit]
- **What:** a blinded, stratified pilot sheet for both annotators. No labels were created.
- **Where:**
  - new `scripts/build_paired_audit.py`, with 3 tests in `tests/test_targets.py`;
  - run folder `runs/2026-11-29_a1_audit_pilot_sheet/`: `audit_sheet.csv`, `audit_sheet_annotator2.csv`, the hidden `audit_key.csv`, `sampling_frame.csv`, and `report.md` with protocol v1.
- **How:** `python -I scripts/build_paired_audit.py --source D:\emnlp_indus\runs\2026-09-06_stage_a_repair --n 30 --allocation equal --overlap 30 --out_dir D:\emnlp_indus\runs\2026-11-29_a1_audit_pilot_sheet`.
  - Strata are mutually exclusive (first match wins), so stratified PPI applies.
  - Each unit shows its distinct answers as cards in seeded random order. Identical-sanity units show the same answer twice, as a consistency trap.
- **Why:** D5; A1 de-risks the main audit, and the second annotator is the biggest schedule risk.
- **Result:**
  - 30 units and 81 cards (21 units with 3 cards, 9 with 2). Strata: harm 5, evidence-only rescue 5, rescue 4, grader-sensitive 4, tie-sensitive 4, identical-sanity 4, neutral 4.
  - Blinding check: no source names, automatic labels or arbitration reasons in the sheet.
  - The recomputed frozen choice matches the Stage A table on 1,800 of 1,800 rows.
- **Meaning for the paper:** the audit protocol now exists as code. A2 on the R1 rows is the same command with `--n 250 --overlap 60`.

### L-2026-11-29-13 · Exclusion list, run manifest, and a FinQA split correction  [fix, decision]
- **What:**
  - Listed every item any earlier run has answered.
  - Made live runs refuse those items, and made every run write a manifest.
  - Found that the June "FinQA test-500" and "dev-200" are both official-dev items.
- **Where:**
  - new `tools/build_exclusion_list.py`;
  - `data/derived/used_item_ids.csv` (1,005 items) and `data/derived/retrieval_inspected_ids.csv` (276);
  - `scripts/run_confab_experiment.py`: `--exclusion_list`, `--allow_used_items`, `check_exclusion_list`, `write_run_manifest`;
  - 3 tests in `tests/test_guardrails.py`.
- **How:** `python -I tools/build_exclusion_list.py --workspace D:\emnlp_indus` scanned 232 JSON/JSONL/notebook files. A line counts as "answered" when it carries an `instance_id` together with a model-answer field. A mock smoke run confirmed `results.manifest.json`.
- **Why:** D12, D16; section 8, items 8–9; rule 13.
- **Result:**
  - FinQA answered: dev 748 of 883, test 104 of 1,147. FinanceBench 150 of 150.
  - Untouched: **1,178** FinQA items (test 1,043, of which 276 were retrieval-inspected only; dev 135), against the 1,330 the plan assumed.
  - The raw FinQA `test.json` is not in the workspace (D18).
- **Meaning for the paper:**
  - Call the June sets "FinQA dev-500 / dev-200".
  - R1 has about 11% fewer FinQA items than planned. At the June discordance rate that is about 101 discordant items, enough to detect ψ ≥ 0.64.
  - Decision for Pushkar in section 2.6.

### L-2026-11-29-12 · E3: Monte Carlo check of the noise model  [run]
- **What:** simulated per-answer grader errors on the real joint tables and compared them with Prop. 1, Cor. 1, Lemma 1 and the noise floor.
- **Where:** `runs/2026-11-29_e3_noise_check/`.
- **How:** `--analysis e3` with 2,000 draws per setting. The processes were judgment noise (independent and protected) at ε = 1, 2.5, 5 and 10%, class-conditional label flips matched to the protected rates, and symmetric flips at 5, 10 and 20%. A rank cache gives exact AUROC and AP in O(positives + tie blocks).
- **Why:** G2, P1, P2: validate the theory before the audit.
- **Result:**
  - Prop. 1: largest deviation 0.007 for rescues and 0.009 for harms. Cor. 1: 48 of 48 cells.
  - Lemma 1 exact under class-conditional noise (ratio 1.00–1.01). Under protected judgment noise the observed AUROC excess is larger than predicted: by 2–8% at ε = 2.5% and 7–32% at 10% on FinQA, with a Monte Carlo SE of about 0.0005.
  - The noise-floor formula is within 0.013 on FinQA.
- **Meaning for the paper:**
  - The theory holds where its assumptions do.
  - Realistic noise is concentrated on items whose answers differ, which are the items routers flag. Lemma 1 is therefore a conservative correction (section 4.6, F17), and P2 now allows that direction.

### L-2026-11-29-11 · E2: the definition axis; F12 corrected  [run, fix]
- **What:** re-graded all judgments under named evaluator variants, decomposed each event by which check flipped, and listed the fallback-only acceptances.
- **Where:** `runs/2026-11-29_e2_definitions/`; `confab/targets.py` (`evaluator_variant`, `regrade`).
- **How:** `--analysis e2`. A variant re-runs evaluator v3.2 on the stored answers with one rule switched off (patched for the duration of the call; `evaluators.py` is unchanged).
- **Why:** G1, G5, H1; D3, D4; F11, F12.
- **Result:**
  - The v3.2 re-grade reproduces all 5,400 stored judgments.
  - Fallback-only acceptances: **2** of 3,753, and 0 events depend on them. The ad-hoc "217 / 8 rescues / 5 harms" cannot be reproduced: the fallback disjunct is true for 2,717 positives but is almost always redundant.
  - The strict final-number rule changes 89 judgments (2.4%) and 16 events.
  - FinanceBench rescues: 9 value, 11 evidence-only, 2 calculation-only. FinQA: 60 of 72 value.
- **Meaning for the paper:**
  - F12 is corrected and D4 closed: number matching is not a hidden error source.
  - The definition axis is the evidence requirement (F4, F11).
  - Strict graders stay exploratory.

### L-2026-11-29-10 · E5: selector headroom  [run]
- **What:** accuracy of 6 selectors and arbitration's gain over each.
- **Where:** `runs/2026-11-29_e5_selectors/`.
- **How:** `--analysis e5`. Intervals come from the filing-clustered bootstrap (2,000 draws); McNemar with Holm over the 12 supported-grader tests.
- **Why:** F9, F10; section 8, item 4.
- **Result:**
  - `calc_first` beats the frozen selector on FinQA by +1.8, +1.4 and +0.6 points, with 19 wrong→right and 0 right→wrong switches (FinQA/cross Holm p = 0.047). It captures 27–33% of the headroom.
  - Arbitration over the best deterministic selector: FinQA/Llama +1.6 [−0.4, +3.8], against +3.0 [+0.6, +5.4] over the frozen one.
  - FinanceBench: no selector helps.
- **Meaning for the paper:** F16, and new hypothesis H6. "Fix the selector before paying for escalation" now has a number behind it. R1 must report gains over `calc_first` as well as over the frozen selector.

### L-2026-11-29-09 · E1: policy bounds and decomposition  [run]
- **What:** Prop. 2 bounds, Prop. 3 split and the headroom identity, per arm and grader.
- **Where:** `runs/2026-11-29_e1_policy_bounds/`.
- **How:** `python -I scripts/analyze_target_fragility.py --analysis e1 --stage_a_dir D:\emnlp_indus\runs\2026-09-06_stage_a_repair --out_dir D:\emnlp_indus\runs\2026-11-29_e1_policy_bounds`.
- **Why:** G3, H2; makes F7–F10 reproducible.
- **Result:**
  - Exact reproduction of the read-only check (L-2026-11-29-06) and of every table in section 4.4. Frozen labels reproduced 1,800 of 1,800.
  - P3 holds over all 7 policies; P4 asserted.
  - Value grader: the sign is unidentified in 4 of 6 arms.
- **Meaning for the paper:** the headline numbers now come from a run folder with a manifest.

### L-2026-11-29-08 · Stage 1 code: target module, estimators, analyses  [fix]
- **What:** built section 8 items 1, 4, 6 and 7, plus the `--analysis` framework.
- **Where:**
  - new `confab/targets.py` (graders, evaluator variants, policies, bounds, decomposition, headroom, mechanisms, `item_from_output`);
  - `confab/fragility.py` (AUROC, Lemma 1 factor, Rogan–Gladen, matrix correction, Neyman allocation and SE, sign-test power and minimum detectable ψ, clustered bootstrap with a percentile p-value);
  - `scripts/analyze_target_fragility.py` (`--analysis e1 … e6`, a write-once guard, `manifest.json`);
  - new `tests/test_targets.py`;
  - `tools/build_master_doc.py` (covers `runs/2026-11-*/report.md`).
- **How:** test-first for the theory checks. P3 invariance, P4 containment, brute-force sharpness of the bounds, gold-free selectors (gold-dependent fields scrambled), exact inversion of the matrix correction, and the section 4.8 power table are each a unit test.
- **Why:** sections 4.4, 4.7 and 4.8 needed code; D1.
- **Result:** tests went from 198 to 227, all passing (about 5 s). E0 output is unchanged (its code path was not modified).
- **Meaning for the paper:** every number in sections 2 and 4 is reproducible from code, with no API calls.

### L-2026-11-29-07 · Master v3: agent rules moved in, theory and staged plan added  [doc]
- **What:** rewrote this file:
  - agent rules first (section 0);
  - gaps with citations (section 3);
  - theory with proofs (section 4);
  - proposal and flow chart (section 5);
  - pre-registration draft (section 6);
  - staged experiments with time estimates (section 9);
  - a structured Log.
  Also moved the six agent-instruction files to the archive and cut both README files to signposts.
- **Where:**
  - this file;
  - `archive/docs/2026-11-29_agent_files/` (workspace and repo `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`);
  - undo log `archive/restructure/restructure_20261129_agent_files.jsonl`;
  - `tools/build_master_doc.py` (new group B10 for the moved files; duplicates are now B11);
  - `README.md` in both folders.
- **How:** manual rewrite; files moved with a write-ahead manifest; archive rebuilt with `python -I tools/build_master_doc.py --workspace D:\emnlp_indus`.
- **Why:** Pushkar asked for a single document with the agent rules at the start, more depth and mathematics, chosen gaps with citations, staged experiments with times, and a log that other agents can use.
- **Result:** archive rebuilt: 70 documents inlined, 9 duplicates listed, 83 Markdown files scanned, 1,147,007 bytes.
- **Meaning for the paper:**
  - no change to any number;
  - new theory sections (Props 1–3, Lemma 1) and the hypothesis set H1–H5 / P1–P4 define the paper;
  - agents no longer auto-load an instruction file, so every agent must be told to read section 0.

### L-2026-11-29-06 · Read-only check: tie-break bounds and the repair/selection split  [run, scratch]
- **What:** recomputed, on the Stage A rows:
  - sharp bounds on rescue, harm and net value over all admissible tie-breaks;
  - the split of events into repair, selection and override;
  - oracle-selector headroom;
  - confidence-tie shares.
- **Where:** nothing written to the workspace (a scratch script outside it). The numbers are in section 2.3 (F2, F7–F10) and section 4.4. E1 will reproduce them as a run folder.
- **How:** a read-only Python script reusing the loaders of `scripts/analyze_target_fragility.py`; 0 API calls.
- **Why:** to make Props 2–3 exact before writing them down (G3, H2).
- **Result:**
  - FinQA/Llama rescues [13, 46] of 500 against 29 under the frozen rule; net $N\Delta \in [-5, +39]$;
  - the sign of $\Delta$ is unidentified in 3 of 6 arms;
  - rescues are 46 repair + 48 selection; harms are 12 override + 31 selection;
  - arbitration's gain over the oracle selector is negative in 3 of 6 arms;
  - same-confidence share is 71–89% (same-family), with 6–11 distinct confidence values per arm;
  - no missing evaluations.
- **Meaning for the paper:** a stronger headline than E0. Escalation value is partially identified, and half of "rescues" are selection.

### L-2026-11-29-05 · Literature: limitations of 26 papers, chosen gaps, and a correction  [literature]
- **What:** the session "LLM routing and financial reasoning research" read 26 papers in full and proposed fills for their gaps. This file adopts a subset: 8 gaps (G1–G8), a take-and-leave list, and a preprint policy.
- **Where:**
  - `literature/limitations_sections_2026-11-28.md`;
  - `literature/top5_gap_fill_2026-11-29.md`;
  - `literature/papers_5-6-7-15_limits_gaps_2026-11-29.md`;
  - adopted in section 3 and section 12.1.
- **How:** reading notes; the ARR contemporaneous-work rule was checked on the ARR CFP and the ACL policy pages.
- **Why:** citations for every gap.
- **Result:**
  - **Correction:** E0 cannot estimate the blind-spot correlation of 2607.13918. That needs repeated verdicts, and E0 has one arbitration per item per arm, so only first-moment rates exist (hence the optional R2).
  - The top-5 note still uses the September gate framing.
  - Papers posted after 2026-10-04 are contemporaneous for the January deadline.
- **Meaning for the paper:**
  - preprints are positioned, not feared (section 3.4);
  - Signed Rescue Routing, Evaluating Escalation Signals and False Floors get positioning sentences;
  - PCCC-RL's noise sweep becomes E3's design.

### L-2026-11-29-04 · Master v2: readability rewrite  [doc]
- **What:** shortened the single 1.18 MB merged document to a readable master, and split the word-for-word copies of old documents into a generated archive. Agent files were added; they were removed again in v3.
- **Where:** this file; `archive/CONFAB_SOURCES_VERBATIM.md`; `tools/build_master_doc.py`.
- **How:** `python -I tools/build_master_doc.py --workspace D:\emnlp_indus` (64 documents inlined at the time).
- **Why:** the merged file could not be read by humans or agents.
- **Result:** six factual corrections:
  - confidence ties are 71–89%;
  - no interval exists for the legacy-vs-learned comparison;
  - removed an unsupported claim about the keys;
  - ARMOR-MAD's τ is fixed, not tuned;
  - Statistical Scouting reports no human validation;
  - CompCRC dates from 2026-11.
- **Meaning for the paper:** none directly; it removed stale claims (D13).

### L-2026-11-29-03 · E0: retrospective target fragility  [run]
- **What:** computed RESCUE and HARM labels under 2 graders (supported, value-only) × 2 tie-breaks (A, B) on the 1,800 exhaustive Stage A rows. Also: citation-only events; the best rescue signal per grader with a paired bootstrap; analytic noise amplification at ε = 1%, 2.5%, 5%, 10% and 16.5%; Wilson intervals for the June audits.
- **Where:** `runs/2026-11-29_e0_target_fragility/` (`report.md`, `label_sensitivity.csv`, `signal_lifts.csv`, `noise_amplification.csv`, `citation_only_events.csv`, `certification_intervals.csv`, `summary.json`). Code: `scripts/analyze_target_fragility.py`, `confab/fragility.py`.
- **How:** `python -I scripts/analyze_target_fragility.py --stage_a_dir D:\emnlp_indus\runs\2026-09-06_stage_a_repair --out_dir D:\emnlp_indus\runs\2026-11-29_e0_target_fragility` (2,000 bootstrap draws, seed 13, 0 API calls).
- **Why:** test the fragility thesis on data we already had before spending on new runs (G1–G3).
- **Result:**
  - rescue overlap 0.28–0.86 under the tie-break flip;
  - 0.77–0.83 (FinQA) and 0.36–0.50 (FinanceBench) under the grader switch;
  - 0.00–0.59 with both changes;
  - FinanceBench citation-only rescues 5/11, 2/5 and 3/6;
  - fake rescues 17–38% and fake harms 37–80% at 2.5% error;
  - best signal changed in 3 of 6 arms, none significantly.
- **Meaning for the paper:** the thesis holds on exploratory data, and these numbers size the confirmatory study. Nothing is confirmed: the rows were inspected earlier.

### L-2026-11-29-02 · Statistics fixes and the fragility module  [fix]
- **What:**
  - Holm correction made step-down (D10);
  - exact McNemar made overflow-safe (D11);
  - new `confab/fragility.py`: Wilson intervals, paired-label error model, stratified PPI, Dawid–Skene, bootstrap of metric differences;
  - 17 new tests.
- **Where:** `confab/significance.py`, `confab/fragility.py`, `tests/test_fragility.py`.
- **How:** `python -m pytest -q` gives 198 passed.
- **Why:** correct statistics, and estimators for the audit.
- **Result:**
  - the Holm bug affected 0 of 42 published comparisons;
  - the round-3 certification rows do not overlap the debugging rounds;
  - the suite is 198/198.
- **Meaning for the paper:** past significance claims stand, and the estimators of section 4.7 exist.

### L-2026-11-29-01 · Workspace restructure; keys moved out  [decision, fix]
- **What:** reorganized the workspace into `confab/`, `runs/`, `data/`, `audit/`, `paper/`, `literature/`, `notebooks/` and `archive/`, and moved the 24 plain-text NVIDIA keys out of the workspace.
- **Where:** `tools/restructure_workspace.py`; undo log `archive/restructure/restructure_20261129_001128.jsonl`; keys now in `C:\Users\PUSHKAR\.secrets\confab\`.
- **How:** a dry run first, then `python -I tools/restructure_workspace.py --apply`, then `--verify-only`.
- **Why:** the old layout ("New folder/", "connfab_down/") hid provenance, and keys sat in the project root (D15).
- **Result:** 78 reversible operations, 0 problems; all 6 pinned Stage A input hashes match.
- **Meaning for the paper:** a reproducible release is now possible. Keys still need rotating.

### L-2026-11-28 · Strategy consultation: the fragility thesis  [decision]
- **What:** chose the new main-track thesis, escalation-target fragility, after Stage A failed. The limitations of 26 cited papers were compiled the same day.
- **Where:** `archive/docs/` (consultation); `literature/limitations_sections_2026-11-28.md`.
- **Why:** the gate was neither a contribution (Stage A) nor novel (Signed Rescue Routing).
- **Meaning for the paper:** defines the current paper.

### L-2026-11 · Compositional Conformal Risk Control appears (2611.11114)  [literature]
- **Meaning:** contemporaneous. A single model beats its cascade, and its guarantee excludes fallbacks. Conformal harm control is dropped as a contribution.

### L-2026-10-12 · NAACL 2027 deadline passed without a submission  [decision]
- **Meaning:** the target moved to ARR January 2027 (deadline 2027-01-04), then ACL 2027.

### L-2026-10-05 · Evaluating Escalation Signals for LLM Routing appears (2610.07354)  [literature]
- **Meaning:** contemporaneous; three-target evaluation. We add the grader and the baseline as axes and replicate its claims (C4).

### L-2026-09-07 · Signed Rescue Routing appears (2609.07786)  [literature]
- **Meaning:** the same objective as our gate. The gate stops being a contribution; SRR becomes a baseline (E4) and a positioning target.

### L-2026-09-06 · Stage A: pre-registered test of the gate  [run]
- **What:**
  - re-scored the June final-test outputs with the repaired evaluator v3.2;
  - built exhaustive counterfactual tables (500 development rows, 1,800 evaluation rows);
  - ran the pre-registered G1 gate test and 13 paired comparisons per dataset;
  - fixed an isotonic-calibration tie-pooling bug.
- **Where:** `runs/2026-09-06_stage_a_repair/` (`STAGE_A_FINAL_REPORT.md`, `VERIFICATION.md`, `counterfactual/`, `eval_*_repaired/`, `paper_*/`, `audit/`); code snapshot in `archive/code_snapshots/2026-09-06_stage_a_snapshot/`.
- **How:** `scripts/build_gate_counterfactuals.py`, `scripts/evaluate_counterfactual_policies.py`, `scripts/evaluate_confab_outputs.py` and `scripts/make_paper_artifacts.py`. Input hashes were checked before and after (0 mismatches). 181 tests passed. 0 paid calls.
- **Why:** decide whether the learned gate could be a main-track contribution.
- **Result:**
  - G1 = `INSUFFICIENT_EVENTS` (development: 28 rescues and 8 harms; no evaluation arm with 20 of each) and `NOT_CONSISTENT`;
  - hard rules do almost all the work (the learned part adds +0.6 points on FinQA);
  - at matched budget the sign flips by dataset (FinQA −2.0 and −4.0; FinanceBench +1.5 and +1.0);
  - 1 of 13 comparisons is Holm-significant.
- **Meaning for the paper:** the gate is not a contribution. The 1,800 exhaustive rows became the E0 and E1 data.

### L-2026-09-02 / 09-03 · Project audit, main-track roadmap, gap analysis  [doc]
- **What:** the September audit, roadmap, gap analysis (GAP-1 to GAP-12) and final design.
- **Where:** `archive/docs/2026-09_main_track/`.
- **Meaning:** superseded by this file. Its gap ids are not used here.

### (date not recorded) · ARR industry submission  [decision]
- **Where:** `paper/submitted_2026_arr_industry/`.
- **Meaning:** it reports a FinQA comparison that is now wrong (D14): correct or withdraw.

### L-2026-06-15 / 06-16 · Paper documents and LaTeX drafts  [doc]
- **Where:** `paper/drafts_2026-06_emnlp_industry/`; `archive/docs/`.
- **Meaning:** superseded; written for the EMNLP Industry framing (the gate as contribution).

### L-2026-06-14 · Final test runs  [run]
- **What:** all systems on FinQA test-500 and FinanceBench-100. These were the last paid API calls.
- **Where:** `runs/2026-06-14_final_test/`.
- **How:** `scripts/run_confab_experiment.py` under the frozen protocol (archive group B2), live NIM, temperature 0.
- **Why:** headline numbers for the industry paper.
- **Result:** section 7.5, as re-scored in Stage A (e.g., CONFAB 66.4 and 68.6 on FinQA; 77.0 and 83.0 on FinanceBench).
- **Meaning for the paper:** every June number is automatic and now exploratory. These outputs are the source of all 1,800 exhaustive rows.

### L-2026-06-13 · Gate v7 trained and frozen; qualitative check; clean pilot  [run]
- **What:**
  - development runs with full arbitration and cross-family arbitration;
  - gate v7 trained on 28 rescues and 8 harms, frozen at θ = 0.0601;
  - a 15-row qualitative check;
  - a clean pilot of all systems.
- **Where:** `runs/2026-06-13_v8_dev_gate_fit/`, `runs/2026-06-13_pilot_clean/`, `configs/gate_v7_frozen.json`, `audit/2026-06-13_check_b_15_qualitative/`.
- **Result:** qualitative final verdict 11/15, evidence 13/15.
- **Meaning for the paper:** the harm head was fit on 8 events for 14 features (D6), and the threshold is in-sample (D7).

### L-2026-06-12 · Audit rounds 2 and preview; round-3 certification  [run, audit]
- **Where:** `audit/2026-06-12_*`.
- **Result:**
  - round 2: 18 formula or operand parsing bugs;
  - preview re-audit: 26 parsing bugs and 10 evaluator false negatives (evaluator patched);
  - round 3 on 40 fresh rows: 38/40 numeric agreement.
- **Meaning for the paper:** the only certification of the grader so far, with one annotator and final answers only (D5).

### L-2026-06-11 · Frozen protocol; git repository; v7 certification runs  [decision, run]
- **Where:** frozen protocol and Kaggle runbook (archive group B2); commits `c2b781f` and `4e3170b`; `runs/2026-06-11_v7_clean_certification/`.

### L-2026-06-10 · Plans v4 to v8; v7 execution plan  [doc]
- **Where:** `archive/docs/2026-06_plans/`.

### L-2026-06-08 · Kaggle pilot; diagnostic audit  [run, audit]
- **Where:** `runs/2026-06-08_kaggle_pilot/`; `audit/2026-06-08_diagnostic_40/`.
- **Result:** 21 of 40 automatic false negatives on evidence.
- **Meaning for the paper:** the first sign that evidence grading drives the labels.

### L-2026-06-07 · Plans v2 and v3; Kaggle notebooks; pilot and phase runs begin  [run, doc]
- **Where:** `runs/2026-06-07_pilot_phase_runs/`; `notebooks/`; `archive/docs/2026-06_plans/`; `literature/notes_2026-06_noteweave/`.

### L-2026-06-06 · First plan (v1)  [doc]
- **Where:** `archive/docs/2026-06_plans/`.
