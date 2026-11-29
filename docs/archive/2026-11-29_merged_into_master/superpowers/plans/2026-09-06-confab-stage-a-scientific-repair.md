# CONFAB Stage-A Scientific Repair Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a zero-API, same-row counterfactual evaluation path and use it to falsify or retain the proposed contract-signal routing contribution.

**Architecture:** A focused `confab.counterfactuals` module reconstructs observable baseline/arbitration outcomes from exhaustive rows and provides calibration, prediction, and policy-replay primitives. A dedicated script fits on development logs, evaluates burned test logs as retrospective diagnostics, and emits provenance-rich G1 artifacts; the general evaluator and paper artifact generator consume the repaired semantics.

**Tech Stack:** Python 3 standard library, existing CONFAB dataclasses/helpers, `unittest`, JSONL/CSV/Markdown/SVG artifacts.

**Spec:** `docs/superpowers/specs/2026-09-06-confab-stage-a-scientific-repair-design.md`

## Global Constraints

- Make no paid API calls and do not invoke `run_confab_experiment.py` with live models.
- Do not overwrite any raw result JSONL, manual label file, or manuscript.
- Treat current test outputs as retrospective diagnostics, never confirmation.
- Use only pre-arbitration fields as predictor inputs.
- Keep hard rules, learned scores, and their union separately measurable.
- Exclude `conflict_score` from primitive learned feature groups.
- Do not fabricate or infer human audit labels.
- Add no external dependency.
- Work in the approved dirty tree without reverting existing changes; the pre-edit snapshot is `D:\emnlp_indus\.codex_tmp\confab_stage_a_snapshot_20260906`.
- Do not commit automatically on the dirty `master` branch; provide a reviewed diff and verification evidence first.

## Execution Status

- [x] Task 1: canonical exhaustive counterfactual reconstruction.
- [x] Task 2: calibration, rare-event metrics, count- and token-budget policy replay.
- [x] Task 3: feature-group fitting and G1 diagnostic CLI.
- [x] Task 4: paired-comparison repair and exhaustive-scope evaluator artifacts.
- [x] Task 5: deterministic LaTeX number provenance.
- [x] Task 6: Stage-A execution, audit handoff, hash verification, and G1 report.
- [x] Post-execution review: pooled tied isotonic inputs and separated baseline-error calibration from rescue/harm ranking semantics.

---

### Task 1: Canonical exhaustive counterfactual reconstruction

**Files:**
- Create: `confab/counterfactuals.py`
- Create: `tests/test_counterfactual_analysis.py`

**Interfaces:**
- Consumes: raw/rescored result row dictionaries containing A/B/final answers and evaluations.
- Produces: `select_baseline_source(row) -> tuple[str, str]`, `counterfactual_record(row) -> dict | None`, `counterfactual_rows(rows) -> list[dict]`, `primitive_feature_groups(record) -> dict[str, list[float]]`.

- [ ] **Step 1: Write failing selector-parity tests**

```python
def test_select_baseline_source_uses_frozen_rule_order():
    row = exhaustive_row(a_ok=False, b_ok=True)
    row["answer_a"]["schema_valid"] = False
    row["answer_b"]["schema_valid"] = True
    assert select_baseline_source(row) == ("answer_b", "schema_valid")
```

- [ ] **Step 2: Write failing observable-outcome tests**

```python
def test_counterfactual_record_labels_rescue_from_same_row():
    row = exhaustive_row(a_ok=False, b_ok=False, final_ok=True)
    record = counterfactual_record(row)
    assert record["baseline_supported_correct"] is False
    assert record["arbitrated_supported_correct"] is True
    assert record["label"] == "RESCUE"
```

- [ ] **Step 3: Run the focused tests and verify RED**

Run: `python -m unittest tests.test_counterfactual_analysis -v`

Expected: import failure for `confab.counterfactuals`.

- [ ] **Step 4: Implement the minimal reconstruction module**

Implement frozen A/B selection without using final answer or gold correctness; accept only exhaustive arbitration systems; emit primitive conflict values, hard-rule membership, confidence values, outcome label, and marginal arbitrator usage.

- [ ] **Step 5: Verify GREEN and selector parity**

Run: `python -m unittest tests.test_counterfactual_analysis -v`

Expected: all Task-1 tests pass.

---

### Task 2: Calibration, rare-event metrics, and policy replay

**Files:**
- Modify: `confab/counterfactuals.py`
- Modify: `tests/test_counterfactual_analysis.py`

**Interfaces:**
- Consumes: canonical counterfactual records from Task 1.
- Produces: `fit_isotonic(xs, ys) -> list[tuple[float, float]]`, `predict_isotonic(model, x) -> float`, `average_precision(labels, scores) -> float | None`, `predictor_metrics(...) -> dict`, `summarize_policy(records, decisions, kappa) -> dict`, `ranked_policy_curve(...) -> list[dict]`.

- [ ] **Step 1: Write failing isotonic tests**

```python
def test_isotonic_predictions_are_monotone_and_bounded():
    model = fit_isotonic([0.1, 0.2, 0.3, 0.4], [0, 1, 0, 1])
    preds = [predict_isotonic(model, x) for x in [0.1, 0.2, 0.3, 0.4]]
    assert preds == sorted(preds)
    assert all(0.0 <= p <= 1.0 for p in preds)
```

- [ ] **Step 2: Write failing AP and same-budget policy tests**

```python
def test_ranked_curve_uses_observed_same_row_outcomes():
    rows = [counterfactual(label="RESCUE", arb_tokens=10), counterfactual(label="HARM", arb_tokens=10)]
    curve = ranked_policy_curve(rows, [0.9, 0.1], kappa=1.5, budgets=[1])
    assert curve[0]["rescues"] == 1
    assert curve[0]["harms"] == 0
```

- [ ] **Step 3: Verify RED**

Run: `python -m unittest tests.test_counterfactual_analysis -v`

Expected: missing calibration/metric functions.

- [ ] **Step 4: Implement PAV isotonic regression and metrics**

Use deterministic pool-adjacent-violators calibration, prevalence-aware AUPRC, Brier score, reliability bins, explicit positive counts, and `insufficient_events` fields.

- [ ] **Step 5: Implement exact-count and token-budget policy curves**

Use stable instance-ID tie-breaking. Report baseline accuracy, policy accuracy, rescue, harm, utility, capture, escalation rate, and consumed marginal tokens.

- [ ] **Step 6: Verify GREEN**

Run: `python -m unittest tests.test_counterfactual_analysis -v`

Expected: all Task-1/2 tests pass.

---

### Task 3: Feature-group fitting and G1 diagnostic CLI

**Files:**
- Create: `scripts/evaluate_counterfactual_policies.py`
- Create: `tests/test_counterfactual_cli.py`
- Modify: `confab/counterfactuals.py`

**Interfaces:**
- Consumes: `--train` development JSONL path(s), `--eval` retrospective JSONL path(s), `--gate_config`, `--experiment_config`, and `--out_dir`.
- Produces: `counterfactual_train.csv`, `counterfactual_eval.csv`, `predictor_metrics.csv`, `policy_operating_points.csv`, `policy_curves.csv`, `g1_report.json`, and `g1_report.md`.

- [ ] **Step 1: Write a failing tiny-fixture CLI test**

```python
def test_cli_emits_provenance_and_diagnostic_only_g1(tmp_path):
    run_cli(tiny_train_jsonl, tiny_eval_jsonl, tmp_path)
    report = json.loads((tmp_path / "g1_report.json").read_text())
    assert report["confirmation_status"] == "retrospective_diagnostic_only"
    assert report["input_hashes"]
    assert (tmp_path / "policy_curves.csv").exists()
```

- [ ] **Step 2: Verify RED**

Run: `python -m unittest tests.test_counterfactual_cli -v`

Expected: CLI module/file missing.

- [ ] **Step 3: Implement direct rescue/harm feature-group models**

Reuse `fit_l2_logistic` and `_predict_logistic`; fit confidence, generic-conflict, evidence, contract, and combined primitive groups. Fit isotonic confidence-to-baseline-error on development records. Do not label direct model probabilities calibrated.

- [ ] **Step 4: Implement policy ladder and G1 report**

Emit never/always, historical confidence, calibrated-confidence rank, hard-only, learned-only, union, group-specific, and deterministic-random curves. Declare only `DIAGNOSTIC_SIGNAL`, `DIAGNOSTIC_FAIL`, or `INSUFFICIENT_EVENTS`.

- [ ] **Step 5: Record full provenance**

Include SHA-256 for every input/config, evaluator versions, feature names, label counts, command arguments, and a warning that evaluated test logs are burned.

- [ ] **Step 6: Verify GREEN**

Run: `python -m unittest tests.test_counterfactual_cli -v`

Expected: all CLI artifact tests pass.

---

### Task 4: Repair general evaluator comparisons and deprecate invalid semantics

**Files:**
- Modify: `scripts/evaluate_confab_outputs.py`
- Modify: `tests/test_paper_artifact_metrics.py`
- Modify: `tests/test_guardrails.py`

**Interfaces:**
- Consumes: existing evaluator rows.
- Produces: target-identified paired-comparison rows and explicitly legacy/non-counterfactual diagnostics where exhaustive replay is unavailable.

- [ ] **Step 1: Write failing paired-comparison tests**

```python
def test_paired_comparisons_include_confidence_and_self_consistency():
    baselines = {r["baseline"] for r in paired_comparisons(fixture_rows())}
    assert "confidence_only_routing" in baselines
    assert "self_consistency_k3" in baselines
```

- [ ] **Step 2: Write failing cross-family comparison test**

Assert `cross_family_confab` pairs only with the same-family-label `cross_family_full_arbitration` rows and that output includes `target_system`.

- [ ] **Step 3: Write failing invalid-diagnostic guard tests**

Assert non-exhaustive rows cannot be presented as counterfactual gate ablations and calibration output names the actual disagreement/change target when legacy rows are used.

- [ ] **Step 4: Verify RED**

Run: `python -m unittest tests.test_paper_artifact_metrics tests.test_guardrails -v`

- [ ] **Step 5: Implement minimal evaluator repairs**

Extend predeclared comparison mappings, include target system, restrict same-row counterfactual outputs to exhaustive systems, and add explicit `validity_scope`/`target_label` fields.

- [ ] **Step 6: Verify GREEN**

Run: `python -m unittest tests.test_paper_artifact_metrics tests.test_guardrails -v`

---

### Task 5: Deterministic LaTeX number provenance

**Files:**
- Modify: `scripts/make_paper_artifacts.py`
- Create: `tests/test_paper_number_provenance.py`

**Interfaces:**
- Consumes: evaluator `summary.json`.
- Produces: `paper_numbers.tex` and `paper_numbers_manifest.csv`.

- [ ] **Step 1: Write failing macro-generation tests**

```python
def test_macro_manifest_preserves_source_identity_and_value(tmp_path):
    macros, manifest = latex_number_macros(summary_fixture())
    assert "\\newcommand{\\FinqaConfabQwenSupportedAccuracy}{0.686}" in macros
    assert manifest[0]["source_metric"] == "supported_accuracy"
```

- [ ] **Step 2: Verify RED**

Run: `python -m unittest tests.test_paper_number_provenance -v`

- [ ] **Step 3: Implement deterministic sanitized macro names**

Generate macros for supported/numeric accuracy, evidence support, tokens,
latency, p95 latency, escalation, and cost per supported correct. Reject
duplicate macro names and non-finite values.

- [ ] **Step 4: Integrate outputs into `make_paper_artifacts.py`**

Write both files without editing any manuscript.

- [ ] **Step 5: Verify GREEN**

Run: `python -m unittest tests.test_paper_number_provenance -v`

---

### Task 6: Run Stage A on preserved artifacts and issue G1 decision

**Files:**
- Create generated artifacts under: `D:\emnlp_indus\confab_stage_a_20260906\`
- Update: `D:\emnlp_indus\CONFAB_MAIN_TRACK_EVIDENCE_LEDGER.md`

**Interfaces:**
- Consumes: existing v8 development full-arbitration JSONL and final-run JSONL.
- Produces: provenance manifest, retrospective G1 report, repaired evaluator outputs, audit-lineage report, and verification log.

- [ ] **Step 1: Hash raw inputs before execution**

Record SHA-256 for development and final-run JSONL files. Never rewrite them.

- [ ] **Step 2: Run the counterfactual CLI**

```powershell
python scripts\evaluate_counterfactual_policies.py `
  --train "D:\emnlp_indus\New folder\confab_runs_v8_dev\fa_finqa.jsonl" `
  --train "D:\emnlp_indus\New folder\confab_runs_v8_dev\fa_financebench.jsonl" `
  --eval "D:\emnlp_indus\New folder\confab_runs_final\finqa_test.jsonl" `
  --eval "D:\emnlp_indus\New folder\confab_runs_final\financebench_test.jsonl" `
  --gate_config configs\gate_v7_frozen.json `
  --experiment_config configs\confab_pilot_config.json `
  --out_dir "D:\emnlp_indus\confab_stage_a_20260906\counterfactual"
```

- [ ] **Step 3: Re-run evaluator summaries into a new directory**

Do not overwrite canonical final artifacts. Generate repaired comparison artifacts under the Stage-A directory.

- [ ] **Step 4: Generate paper-number artifacts from repaired summaries**

Run `make_paper_artifacts.py` and verify manuscript numbers are not changed automatically.

- [ ] **Step 5: Produce audit-lineage status**

Record numeric current re-score, qualitative final/evidence agreement, disputed rows, and the unlabelled final-200 status. Do not fill labels.

- [ ] **Step 6: Verify raw hashes are unchanged**

Compare pre/post manifests byte-for-byte.

- [ ] **Step 7: Run Python compilation and full tests**

```powershell
python -m py_compile confab\counterfactuals.py scripts\evaluate_counterfactual_policies.py scripts\evaluate_confab_outputs.py scripts\make_paper_artifacts.py
python -m unittest discover -s tests -v
```

- [ ] **Step 8: Update the evidence ledger with measured results**

Report exact paths, counts, metrics, failures, and the diagnostic-only G1 outcome.

---

## Plan Self-Review

- Spec coverage: all Stage-A requirements map to Tasks 1-6.
- Placeholder scan: no deferred implementation placeholder appears in a code step.
- Type consistency: counterfactual records flow from Task 1 through Task 2 into the Task-3 CLI; evaluator and artifact tasks consume the same field names.
- Scope control: paid runs, new datasets, conformal guarantees, latent heads, and manuscript rewriting remain excluded.
- Safety: the dirty live tree is snapshot-backed; raw evidence is read-only; no automatic commits are planned.
