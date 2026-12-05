from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
REPO_ROOT = PACKAGE_ROOT.parent
for import_root in (str(SCRIPT_DIR), str(PACKAGE_ROOT), str(REPO_ROOT)):
    if import_root not in sys.path:
        sys.path.insert(0, import_root)

from confab_lib import (
    GEN_MODE_LADDER,
    NimClient,
    aggregate_usage,
    answer_confidence,
    answerer_prompt,
    append_jsonl,
    arbitrator_prompt,
    automatic_answer_correct,
    chat_with_gen_modes,
    choose_non_arbitrated_answer,
    compute_conflict,
    json_answer_text,
    load_api_keys,
    load_config,
    parse_json_object,
    read_jsonl,
    repair_answer_schema,
    schema_repair_prompt,
    select_evidence,
    self_check_prompt,
    token_estimate,
)

try:
    from confab.answer_validation import (
        enrich_answer_with_acceptance,
        validate_answer_pair_for_acceptance,
    )
    from confab.finance import scale_multiplier
    from confab.provenance import evidence_support_score
except ImportError:  # pragma: no cover - supports package import from repo parent
    from confab_emnlp2026.confab.answer_validation import (
        enrich_answer_with_acceptance,
        validate_answer_pair_for_acceptance,
    )
    from confab_emnlp2026.confab.finance import scale_multiplier
    from confab_emnlp2026.confab.provenance import evidence_support_score

try:
    from confab.evaluators import evaluate_financial_answer
    from confab.schemas import to_dict
except ImportError:  # pragma: no cover - supports package import from repo parent
    from confab_emnlp2026.confab.evaluators import evaluate_financial_answer
    from confab_emnlp2026.confab.schemas import to_dict


PERSONA_A = "forensic analyst: verify numbers, units, periods, and evidence IDs carefully"
PERSONA_B = "portfolio analyst: answer concisely, but cite the evidence IDs that support the answer"


def stable_score(*parts: str) -> float:
    raw = "::".join(parts).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def stable_json_hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


class MockClient:
    def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float,
        top_p: float,
        max_tokens: int,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prompt_text = "\n\n".join(m.get("content", "") for m in messages)
        time.sleep(0.01)
        return {
            "ok": True,
            "model": model,
            "response_text": "{}",
            "reasoning_content": "",
            "finish_reason": "mock",
            "usage": {
                "prompt_tokens": token_estimate(prompt_text),
                "completion_tokens": 120,
                "total_tokens": token_estimate(prompt_text) + 120,
            },
            "latency_s": 0.01,
            "key_name": "mock",
            "error": None,
            "prompt_text": prompt_text,
        }


def row_has_failure(row: dict[str, Any]) -> bool:
    """A task exception, or any model call that failed (for example HTTP 429)."""
    if row.get("error") or row.get("ok") is False:
        return True
    return any(isinstance(c, dict) and c.get("ok") is False for c in (row.get("calls") or []))


def existing_run_keys(path: Path, retry_failed: bool = False) -> set[str]:
    """Run keys already written. With retry_failed, a key counts as done only if at
    least one of its rows has no failure, so --resume --retry_failed re-runs the rest
    (new rows are appended; the latest clean row per key is the one to analyse)."""
    keys: set[str] = set()
    if not path.exists():
        return keys
    for row in read_jsonl(path):
        if retry_failed and row_has_failure(row):
            continue
        keys.add(str(row.get("run_key")))
    return keys


def build_run_key(
    instance_id: Any,
    system: str,
    family_label: str,
    threshold_profile: str,
    protocol_version: str,
    evidence_regime: str,
    split: str,
) -> str:
    threshold_sensitive = {"confab", "cross_family_confab", "random_budget_matched"}
    suffix = f"::{threshold_profile}" if system in threshold_sensitive else "::none"
    return f"{protocol_version}::{evidence_regime}::{split}::{instance_id}::{system}::{family_label}{suffix}"


def build_run_tasks(
    rows: list[dict[str, Any]],
    *,
    systems: list[str],
    families: list[str],
    threshold_profile: str,
    protocol_version: str,
    evidence_regime: str,
    split: str,
    cross_arbitrator_family: str,
    force_ab_order: str | None,
    config_hash: str,
    done: set[str],
    cross_family_pair: tuple[str, str] = ("llama", "qwen"),
    task_order: str = "instance_major",
) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    if task_order == "system_major":
        # All items of one system before the next: with the response cache, later
        # systems reuse the earlier systems' persona calls instead of racing them.
        pairs = [(raw, system) for system in systems for raw in rows]
    else:
        pairs = [(raw, system) for raw in rows for system in systems]
    for raw_instance, system in pairs:
        instance_split = str(raw_instance.get("split") or split)
        target_families = families
        cross_family_system = system in {"cross_family_confab", "cross_family_full_arbitration"}
        if cross_family_system:
            # Cross-family pairs llama+qwen as the two answerers; one task per
            # instance, not one per family. (full_arbitration variant always
            # arbitrates; confab variant gates.)
            target_families = [cross_family_pair[0]]
        for family in target_families:
            family_label = (
                f"{cross_family_pair[0]}+{cross_family_pair[1]}|arb={cross_arbitrator_family}"
                if cross_family_system
                else family
            )
            run_key = build_run_key(
                raw_instance.get("instance_id"),
                system,
                family_label,
                threshold_profile,
                protocol_version,
                evidence_regime,
                instance_split,
            )
            if force_ab_order:
                run_key += f"::ab_{force_ab_order}"
            if run_key in done:
                continue
            tasks.append(
                {
                    "instance": raw_instance,
                    "system": system,
                    "family": family,
                    "family_label": family_label,
                    "run_key": run_key,
                    "split": instance_split,
                    "config_hash": config_hash,
                }
            )
    return tasks


def get_family_model(config: dict[str, Any], family: str, role: str) -> str:
    return str(config["model_families"][family][f"{role}_model"])


def family_request_extra(config: dict[str, Any], family: str, role: str) -> dict[str, Any] | None:
    """Fixed request fields for one family and role (R1 amendment, prereg-v1.1).

    model_families.<family>.request_extra applies to every role, and
    request_extra_by_role.<role> is merged over it. Absent in the June configs,
    so June payloads and cache keys are unchanged."""
    family_cfg = (config.get("model_families") or {}).get(family) or {}
    merged = dict(family_cfg.get("request_extra") or {})
    merged.update((family_cfg.get("request_extra_by_role") or {}).get(role) or {})
    return merged or None


def decoding(config: dict[str, Any], role: str) -> dict[str, Any]:
    return dict(config.get("decoding", {}).get(role, {}))


def get_decoding_config(config: dict[str, Any], role: str) -> dict[str, Any]:
    decoding_cfg = config.get("decoding", {})
    if role not in decoding_cfg:
        raise ValueError(f"Missing decoding config for role={role}")
    return dict(decoding_cfg[role])


def random_budget_escalation_rate(
    config: dict[str, Any],
    threshold_profile: str,
    override: float | None = None,
) -> float:
    if override is not None:
        return max(0.0, min(1.0, float(override)))
    cfg = config.get("random_budget_matched") or {}
    by_profile = cfg.get("escalation_rate_by_profile") or {}
    rate = by_profile.get(threshold_profile, cfg.get("target_escalation_rate", 0.35))
    return max(0.0, min(1.0, float(rate)))


def mock_answer(instance: dict[str, Any], family: str, role: str, system: str) -> tuple[dict[str, Any], dict[str, Any]]:
    gold = str(instance.get("gold_answer", ""))
    score = stable_score(str(instance.get("instance_id")), family, role, system)
    if role == "arbitrator":
        answer = gold
        confidence = 0.88
    elif score < 0.72:
        answer = gold
        confidence = 0.82
    elif score < 0.86:
        answer = "insufficient evidence"
        confidence = 0.55
    else:
        answer = "not supported by the supplied evidence"
        confidence = 0.48
    active_evidence_ids = [str(eid) for eid in (instance.get("_active_evidence_ids") or []) if str(eid).strip()]
    obj = {
        "answer": answer,
        "confidence": confidence,
        "evidence_ids": active_evidence_ids[:3],
        "numeric_derivation": "mock derivation",
        "abstain": answer.startswith("insufficient"),
    }
    call = {
        "ok": True,
        "model": f"mock/{family}/{role}",
        "response_text": json.dumps(obj),
        "reasoning_content": "",
        "finish_reason": "mock",
        "usage": {"prompt_tokens": 100, "completion_tokens": 60, "total_tokens": 160},
        "latency_s": 0.01,
        "key_name": "mock",
        "error": None,
        "prompt_text": "mock",
    }
    return obj, call


def bind_active_evidence(instance: dict[str, Any], evidence: list[dict[str, Any]]) -> None:
    instance["_active_evidence_ids"] = [
        str(item.get("evidence_id")) for item in evidence if item.get("evidence_id")
    ]


def call_json(
    client: NimClient | MockClient,
    *,
    config: dict[str, Any],
    model: str,
    messages: list[dict[str, str]],
    role: str,
    mock: bool,
    instance: dict[str, Any],
    family: str,
    system: str,
) -> tuple[dict[str, Any], dict[str, Any], str | None]:
    available_evidence_ids = {
        str(eid) for eid in (instance.get("_active_evidence_ids") or []) if str(eid).strip()
    }
    if mock:
        obj, call = mock_answer(instance, family, role, system)
        obj = repair_answer_schema(obj, instance.get("question", ""), available_evidence_ids)
        warning = "schema_missing_operands" if not obj.get("schema_valid") else None
        settings = dict(config.get("decoding", {}).get(role, {}))
        call.update(
            {
                "role": role,
                "family": family,
                "system": system,
                "decoding_profile": settings,
                "temperature": settings.get("temperature"),
                "top_p": settings.get("top_p"),
                "max_tokens": settings.get("max_tokens"),
                "schema_validation": {
                    "schema_valid": obj.get("schema_valid"),
                    "schema_errors": obj.get("schema_errors"),
                    "answer_valid_for_acceptance": obj.get("answer_valid_for_acceptance"),
                    "acceptance_errors": obj.get("acceptance_errors"),
                },
                "schema_repair_attempted": False,
            }
        )
        return obj, call, warning
    settings = get_decoding_config(config, role)
    request_extra = family_request_extra(config, family, role)
    settings.update(((config.get("model_families") or {}).get(family) or {}).get("decoding_overrides", {}).get(role) or {})
    # Ladder resolution: per-family override > run-level config > default.
    # Needed because NIM guided_json latency differs wildly by endpoint
    # (qwen3-next-80b measured ~9-100x slower than llama-3.3-70b under
    # guided_json in the 2026-06-11 live smoke); per-mode schema validity is
    # reported, and the chosen ladder is frozen per family before E4.
    family_cfg = (config.get("model_families") or {}).get(family) or {}
    gen_modes = tuple(
        family_cfg.get("gen_mode_ladder")
        or config.get("gen_mode_ladder")
        or GEN_MODE_LADDER
    )
    call = chat_with_gen_modes(
        client,
        model=model,
        messages=messages,
        temperature=float(settings.get("temperature", 0.0)),
        top_p=float(settings.get("top_p", 1.0)),
        max_tokens=int(settings.get("max_tokens", 1400)),
        gen_modes=gen_modes,
        request_extra=request_extra,
    )
    call.update(
        {
            "role": role,
            "family": family,
            "system": system,
            "decoding_profile": settings,
            "temperature": settings.get("temperature"),
            "top_p": settings.get("top_p"),
            "max_tokens": settings.get("max_tokens"),
        }
    )
    obj, warning = parse_json_object(call.get("response_text", ""))
    obj = repair_answer_schema(obj, instance.get("question", ""), available_evidence_ids)
    call["schema_validation"] = {
        "schema_valid": obj.get("schema_valid"),
        "schema_errors": obj.get("schema_errors"),
        "answer_valid_for_acceptance": obj.get("answer_valid_for_acceptance"),
        "acceptance_errors": obj.get("acceptance_errors"),
    }
    call["schema_repair_attempted"] = False
    validation_errors = list(obj.get("schema_errors") or [])
    validation_errors.extend(str(err) for err in (obj.get("acceptance_errors") or []))
    repairable_errors = {
        "calculation_inconsistent",
        "calculation_unverifiable",
        "formula_operand_unbound",
        "missing_formula_for_computed_answer",
        "missing_operand_evidence_id",
        "missing_operand_value",
        "missing_operands_for_computed_answer",
    }
    needs_repair = (not obj.get("schema_valid")) or bool(repairable_errors & set(validation_errors))
    if needs_repair:
        repair_messages = schema_repair_prompt(messages, obj, sorted(set(validation_errors)))
        repair_call = chat_with_gen_modes(
            client,
            model=model,
            messages=repair_messages,
            temperature=0.0,
            top_p=1.0,
            max_tokens=int(settings.get("max_tokens", 1400)),
            gen_modes=gen_modes,
            request_extra=request_extra,
        )
        repair_call.update(
            {
                "role": role,
                "family": family,
                "system": system,
                "decoding_profile": {**settings, "temperature": 0.0, "top_p": 1.0},
                "temperature": 0.0,
                "top_p": 1.0,
                "max_tokens": settings.get("max_tokens"),
            }
        )
        repair_obj, repair_warning = parse_json_object(repair_call.get("response_text", ""))
        repair_obj = repair_answer_schema(repair_obj, instance.get("question", ""), available_evidence_ids)
        call = merge_repair_call(call, repair_call, repair_obj)
        obj = repair_obj
        if repair_obj.get("answer_valid_for_acceptance", repair_obj.get("schema_valid")):
            warning = "schema_repaired" if not repair_obj.get("schema_errors") else "answer_validation_repaired"
        elif not repair_obj.get("schema_valid"):
            warning = "schema_missing_operands"
        else:
            warning = "answer_validation_failed"
        if repair_warning == "json_parse_failed":
            warning = repair_warning
    return obj, call, warning


def merge_repair_call(initial_call: dict[str, Any], repair_call: dict[str, Any], repair_obj: dict[str, Any]) -> dict[str, Any]:
    merged = dict(repair_call)
    initial_usage = initial_call.get("usage") or {}
    repair_usage = repair_call.get("usage") or {}
    merged["usage"] = {
        "prompt_tokens": int(initial_usage.get("prompt_tokens") or 0) + int(repair_usage.get("prompt_tokens") or 0),
        "completion_tokens": int(initial_usage.get("completion_tokens") or 0) + int(repair_usage.get("completion_tokens") or 0),
        "total_tokens": int(initial_usage.get("total_tokens") or 0) + int(repair_usage.get("total_tokens") or 0),
    }
    merged["latency_s"] = round(float(initial_call.get("latency_s") or 0.0) + float(repair_call.get("latency_s") or 0.0), 3)
    merged["prompt_text"] = f"{initial_call.get('prompt_text', '')}\n\n--- SCHEMA REPAIR ---\n\n{repair_call.get('prompt_text', '')}"
    merged["initial_response_text"] = initial_call.get("response_text", "")
    merged["repair_response_text"] = repair_call.get("response_text", "")
    merged["schema_validation_initial"] = initial_call.get("schema_validation", {})
    merged["schema_validation"] = {
        "schema_valid": repair_obj.get("schema_valid"),
        "schema_errors": repair_obj.get("schema_errors"),
    }
    merged["schema_repair_attempted"] = True
    return merged


def run_single_rag(
    client: NimClient | MockClient,
    config: dict[str, Any],
    instance: dict[str, Any],
    family: str,
    mock: bool,
) -> dict[str, Any]:
    evidence = select_evidence(instance, config)
    bind_active_evidence(instance, evidence)
    model = get_family_model(config, family, "answerer")
    answer, call, warning = call_json(
        client,
        config=config,
        model=model,
        messages=answerer_prompt(instance, evidence, PERSONA_A),
        role="answerer",
        mock=mock,
        instance=instance,
        family=family,
        system="single_rag",
    )
    return finalize_record(instance, "single_rag", family, evidence, [call], answer, False, None, warning, {"answerer": model})


def run_self_check(
    client: NimClient | MockClient,
    config: dict[str, Any],
    instance: dict[str, Any],
    family: str,
    mock: bool,
) -> dict[str, Any]:
    evidence = select_evidence(instance, config)
    bind_active_evidence(instance, evidence)
    model = get_family_model(config, family, "answerer")
    draft, call1, warning1 = call_json(
        client,
        config=config,
        model=model,
        messages=answerer_prompt(instance, evidence, PERSONA_A),
        role="answerer",
        mock=mock,
        instance=instance,
        family=family,
        system="self_check",
    )
    revised, call2, warning2 = call_json(
        client,
        config=config,
        model=model,
        messages=self_check_prompt(instance, evidence, draft),
        role="self_check",
        mock=mock,
        instance=instance,
        family=family,
        system="self_check",
    )
    return finalize_record(
        instance,
        "self_check",
        family,
        evidence,
        [call1, call2],
        revised,
        False,
        None,
        warning1 or warning2,
        {"answerer": model, "self_check": model},
        answer_a=draft,
    )


def _vote_key(answer: dict[str, Any]) -> tuple[str, float | None]:
    """Canonical vote key: value_base for numeric answers, normalized text
    otherwise, 'abstain' for abstentions."""
    if bool(answer.get("abstain")):
        return ("abstain", None)
    value = answer.get("normalized_value")
    try:
        base = float(value) * scale_multiplier(answer.get("scale"))
        return ("numeric", base)
    except (TypeError, ValueError):
        text = str(answer.get("answer") or "").strip().lower()
        return (f"text:{text[:60]}", None)


def majority_vote(samples: list[dict[str, Any]], evidence: list[dict[str, Any]], question: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Majority on canonicalized value_base (1% cluster tolerance); ties broken
    by evidence support then confidence (v6 section 9)."""
    clusters: list[dict[str, Any]] = []
    for sample in samples:
        kind, base = _vote_key(sample)
        placed = False
        for cluster in clusters:
            if cluster["kind"] != kind:
                continue
            if kind == "numeric":
                ref = cluster["base"]
                if abs(base - ref) <= 0.01 * max(abs(ref), 1e-9):
                    cluster["members"].append(sample)
                    placed = True
                    break
            else:
                cluster["members"].append(sample)
                placed = True
                break
        if not placed:
            clusters.append({"kind": kind, "base": base, "members": [sample]})

    def support_of(answer: dict[str, Any]) -> bool:
        try:
            return bool(evidence_support_score(answer, evidence, question)["evidence_supported"])
        except Exception:  # noqa: BLE001
            return False

    best_size = max(len(c["members"]) for c in clusters)
    leaders = [c for c in clusters if len(c["members"]) == best_size]
    if len(leaders) > 1:
        leaders.sort(
            key=lambda c: (
                max(int(support_of(m)) for m in c["members"]),
                max(answer_confidence(m) for m in c["members"]),
            ),
            reverse=True,
        )
    winner = leaders[0]
    representative = max(winner["members"], key=answer_confidence)
    diagnostics = {
        "vote_cluster_sizes": sorted((len(c["members"]) for c in clusters), reverse=True),
        "vote_kind": winner["kind"],
        "vote_unanimous": best_size == len(samples),
    }
    return dict(representative), diagnostics


def run_self_consistency(
    client: NimClient | MockClient,
    config: dict[str, Any],
    instance: dict[str, Any],
    family: str,
    mock: bool,
    k: int | None = None,
    system_name: str = "self_consistency_k3",
) -> dict[str, Any]:
    """self_consistency_k3 (v6 delta 9): k samples at temperature 0.7, majority
    vote on value_base. The MAD-vs-self-consistency baseline (Smit et al. 2024).
    k and system_name default to the June behaviour (k from the config)."""
    evidence = select_evidence(instance, config)
    bind_active_evidence(instance, evidence)
    model = get_family_model(config, family, "answerer")
    if k is None:
        k = int((config.get("self_consistency") or {}).get("k", 3))
    samples: list[dict[str, Any]] = []
    calls: list[dict[str, Any]] = []
    warning = None
    for sample_idx in range(k):
        messages = answerer_prompt(instance, evidence, PERSONA_A)
        if not mock:
            # Distinct stochastic samples; in mock mode call_json is deterministic.
            messages = messages + [
                {"role": "user", "content": f"(sample {sample_idx + 1} of {k}) JSON only:"}
            ]
        answer, call, sample_warning = call_json(
            client,
            config=config,
            model=model,
            messages=messages,
            role="self_consistency",
            mock=mock,
            instance=instance,
            family=family,
            system=system_name,
        )
        samples.append(answer)
        calls.append(call)
        warning = warning or sample_warning
    final, vote_diag = majority_vote(samples, evidence, str(instance.get("question", "")))
    record = finalize_record(
        instance,
        system_name,
        family,
        evidence,
        calls,
        final,
        False,
        None,
        warning,
        {"answerer": model, "k": k},
        answer_a=samples[0],
        answer_b=samples[1] if len(samples) > 1 else None,
    )
    record["self_consistency"] = vote_diag
    return record


def run_arbitrated(
    client: NimClient | MockClient,
    config: dict[str, Any],
    instance: dict[str, Any],
    family: str,
    system: str,
    threshold_profile: str,
    mock: bool,
    answer_family_b: str | None = None,
    arbitrator_family: str | None = None,
    random_escalation_rate_override: float | None = None,
    force_ab_order: str | None = None,
) -> dict[str, Any]:
    evidence = select_evidence(instance, config)
    bind_active_evidence(instance, evidence)
    family_b = answer_family_b or family
    arb_family = arbitrator_family or family
    model_a = get_family_model(config, family, "answerer")
    model_b = get_family_model(config, family_b, "answerer")
    model_arb = get_family_model(config, arb_family, "arbitrator")
    answer_a, call_a, warning_a = call_json(
        client,
        config=config,
        model=model_a,
        messages=answerer_prompt(instance, evidence, PERSONA_A),
        role="answerer",
        mock=mock,
        instance=instance,
        family=family,
        system=system,
    )
    answer_b, call_b, warning_b = call_json(
        client,
        config=config,
        model=model_b,
        messages=answerer_prompt(instance, evidence, PERSONA_B),
        role="answerer",
        mock=mock,
        instance=instance,
        family=family_b,
        system=system,
    )
    thresholds = config["conflict_gate"][threshold_profile]
    conflict = compute_conflict(
        answer_a, answer_b, thresholds, evidence=evidence, question=str(instance.get("question", ""))
    )
    if system == "random_budget_matched":
        target_rate = random_budget_escalation_rate(config, threshold_profile, random_escalation_rate_override)
        should_arbitrate = stable_score(
            str(instance.get("instance_id")),
            family,
            family_b,
            threshold_profile,
            "random_budget_matched",
        ) < target_rate
        conflict["random_budget_target_rate"] = target_rate
        conflict["random_budget_score"] = stable_score(
            str(instance.get("instance_id")),
            family,
            family_b,
            threshold_profile,
            "random_budget_matched",
        )
    elif system == "confidence_only_routing":
        # The FrugalGPT-style cascade baseline (v6 delta 9): escalate iff the
        # weaker answerer is unsure or the two confidences diverge. CONFAB's
        # 13-feature gate must beat this to justify its existence.
        routing_cfg = config.get("confidence_only_routing") or {}
        min_conf = float(routing_cfg.get("min_confidence", 0.6))
        max_gap = float(routing_cfg.get("confidence_gap", 0.25))
        conf_a = answer_confidence(answer_a)
        conf_b = answer_confidence(answer_b)
        should_arbitrate = min(conf_a, conf_b) < min_conf or abs(conf_a - conf_b) > max_gap
        conflict["confidence_routing"] = {
            "min_confidence": min_conf,
            "confidence_gap": max_gap,
            "conf_a": conf_a,
            "conf_b": conf_b,
        }
        conflict["decision"] = "major_conflict_arbitrate" if should_arbitrate else "no_conflict_accept"
    elif system in {"confab", "cross_family_confab"} and config.get("_gate_object") is not None:
        # Frozen counterfactual gate (E4): P(RESCUE) - kappa*P(HARM) > theta,
        # hard rules unioned in. The weighted score stays logged for analysis.
        decision = config["_gate_object"].decide(conflict)
        conflict.update(decision)
        conflict["decision"] = "major_conflict_arbitrate" if decision["escalate"] else "no_conflict_accept"
        should_arbitrate = bool(decision["escalate"])
    else:
        should_arbitrate = system in {"full_arbitration", "cross_family_full_arbitration"} or conflict["decision"] == "major_conflict_arbitrate"
    calls = [call_a, call_b]
    warning = warning_a or warning_b
    ab_order = None
    if should_arbitrate:
        # Position bias control (v6 delta 10): the (A,B) presentation order is
        # randomized per call (deterministically, so reruns reproduce) and logged;
        # selected_source is mapped back to the canonical labels afterwards.
        if force_ab_order in {"ab", "ba"}:
            ab_order = force_ab_order
        else:
            ab_order = "ba" if stable_score(str(instance.get("instance_id")), system, family, "ab_order") >= 0.5 else "ab"
        first, second = (answer_b, answer_a) if ab_order == "ba" else (answer_a, answer_b)
        final, call_arb, warning_arb = call_json(
            client,
            config=config,
            model=model_arb,
            messages=arbitrator_prompt(instance, evidence, first, second, conflict),
            role="arbitrator",
            mock=mock,
            instance=instance,
            family=arb_family,
            system=system,
        )
        if ab_order == "ba":
            swap = {"answer_a": "answer_b", "answer_b": "answer_a"}
            selected = str(final.get("selected_source") or "")
            if selected in swap:
                final["selected_source"] = swap[selected]
            rejected = final.get("rejected_answer_reasons")
            if isinstance(rejected, dict):
                final["rejected_answer_reasons"] = {
                    swap.get(key, key): value for key, value in rejected.items()
                }
        conflict["ab_order"] = ab_order
        calls.append(call_arb)
        warning = warning or warning_arb
    else:
        final = choose_non_arbitrated_answer(
            answer_a, answer_b, evidence=evidence, question=str(instance.get("question", ""))
        )
    model_ids = {
        "answerer_a": model_a,
        "answerer_b": model_b,
        "arbitrator": model_arb if should_arbitrate else None,
    }
    family_label = family if family_b == family else f"{family}+{family_b}|arb={arb_family}"
    return finalize_record(
        instance,
        system,
        family_label,
        evidence,
        calls,
        final,
        should_arbitrate,
        conflict,
        warning,
        model_ids,
        answer_a=answer_a,
        answer_b=answer_b,
    )


def finalize_record(
    instance: dict[str, Any],
    system: str,
    family: str,
    evidence: list[dict[str, Any]],
    calls: list[dict[str, Any]],
    final_answer: dict[str, Any],
    escalated: bool,
    conflict: dict[str, Any] | None,
    parse_warning: str | None,
    model_ids: dict[str, Any],
    *,
    answer_a: dict[str, Any] | None = None,
    answer_b: dict[str, Any] | None = None,
) -> dict[str, Any]:
    usage = aggregate_usage(calls)
    pred = json_answer_text(final_answer)
    gold = instance.get("gold_answer", "")
    evidence_regime = str(evidence[0].get("evidence_regime", "unknown")) if evidence else "no_evidence"
    gold_evidence_used = any(bool(item.get("gold_evidence_used") or item.get("is_gold")) for item in evidence)
    available_evidence_ids = {str(item.get("evidence_id")) for item in evidence if item.get("evidence_id")}
    question = str(instance.get("question", ""))
    final_answer = enrich_answer_with_acceptance(final_answer, evidence, question)
    answer_a = enrich_answer_with_acceptance(answer_a, evidence, question) if answer_a is not None else None
    answer_b = enrich_answer_with_acceptance(answer_b, evidence, question) if answer_b is not None else None
    pair_acceptance = (
        validate_answer_pair_for_acceptance(answer_a, answer_b, evidence, question)
        if answer_a is not None and answer_b is not None
        else None
    )
    final_for_eval = dict(final_answer)
    if parse_warning == "json_parse_failed":
        final_for_eval["_parse_error"] = True
    final_eval = to_dict(
        evaluate_financial_answer(
            final_for_eval,
            str(gold),
            question,
            evidence,
            available_evidence_ids,
        )
    )
    answer_a_eval = (
        to_dict(evaluate_financial_answer(answer_a, str(gold), question, evidence, available_evidence_ids))
        if answer_a is not None
        else None
    )
    answer_b_eval = (
        to_dict(evaluate_financial_answer(answer_b, str(gold), question, evidence, available_evidence_ids))
        if answer_b is not None
        else None
    )
    human_review_recommended = bool(
        (conflict or {}).get("human_review_recommended")
        or not final_answer.get("answer_valid_for_acceptance", True)
        or bool((pair_acceptance or {}).get("manual_required"))
    )
    decision_source = "arbitrator" if escalated else "selector"
    if human_review_recommended:
        decision_source = f"{decision_source}_human_review_recommended"
    automatic_supported_correct = final_eval.get("automatic_supported_correct", final_eval.get("supported_correct"))
    return {
        "run_id": instance.get("run_id"),
        "protocol_version": instance.get("protocol_version", "legacy"),
        "split": instance.get("split", "unknown"),
        "instance_id": instance.get("instance_id"),
        "dataset": instance.get("dataset"),
        "system": system,
        "family": family,
        "evidence_regime": evidence_regime,
        "gold_evidence_used": gold_evidence_used,
        "run_key": instance.get("_run_key") or f"{instance.get('instance_id')}::{system}::{family}",
        "config_hash": instance.get("_config_hash"),
        "prompt_hashes": {
            f"call_{idx}": hashlib.sha256(str(call.get("prompt_text", "")).encode("utf-8")).hexdigest()[:16]
            for idx, call in enumerate(calls)
        },
        "question": instance.get("question"),
        "gold_answer": gold,
        "final_answer": final_answer,
        "final_answer_text": pred,
        "answer_a": answer_a,
        "answer_b": answer_b,
        "automatic_eval": final_eval,
        "final_eval": final_eval,
        "answer_a_eval": answer_a_eval,
        "answer_b_eval": answer_b_eval,
        "automatic_correct": bool(automatic_supported_correct),
        "automatic_supported_correct": automatic_supported_correct,
        "automatic_screen_pass": final_eval.get("automatic_screen_pass", automatic_supported_correct),
        "automatic_screening_only": True,
        "manual_required": True,
        "answer_valid_for_acceptance": final_answer.get("answer_valid_for_acceptance"),
        "acceptance_errors": final_answer.get("acceptance_errors"),
        "acceptance_warnings": final_answer.get("acceptance_warnings"),
        "answer_acceptance": {
            key: final_answer.get(key)
            for key in [
                "answer_valid_for_acceptance",
                "manual_required",
                "acceptance_errors",
                "acceptance_warnings",
                "qualitative_answer",
                "computed_answer",
                "computed_value",
                "calculation_consistent",
                "calculation_engine_tier",
                "operand_role_rate",
                "evidence_supported",
                "evidence_ids_valid",
                "support_tier",
            ]
        },
        "answer_pair_acceptance": pair_acceptance,
        "both_candidates_invalid": bool(
            pair_acceptance and pair_acceptance.get("reason") == "both_candidates_invalid"
        ),
        "evidence": evidence,
        "evidence_diagnostics": instance.get("_evidence_diagnostics", {}),
        "retrieval_diagnostics": instance.get("_evidence_diagnostics", {}),
        "conflict": conflict,
        "conflict_features": conflict,
        "escalated": escalated,
        "human_review_recommended": human_review_recommended,
        "decision_source": decision_source,
        "ab_order": (conflict or {}).get("ab_order"),
        "selection_rule_fired": final_answer.get("_selection_rule_fired"),
        "gen_modes": sorted({str(call.get("gen_mode")) for call in calls if call.get("gen_mode")}),
        "parse_warning": parse_warning,
        "model_ids": model_ids,
        "model_a": model_ids.get("answerer") or model_ids.get("answerer_a"),
        "model_b": model_ids.get("answerer_b"),
        "arbitrator_model": model_ids.get("arbitrator"),
        "usage": usage,
        "latency_ms": {"total": round(float(usage.get("latency_s", 0.0)) * 1000, 3)},
        "calls": calls,
        "created_unix": time.time(),
    }


def run_task(
    task: dict[str, Any],
    *,
    client: NimClient | MockClient,
    config: dict[str, Any],
    threshold_profile: str,
    protocol_version: str,
    evidence_regime: str,
    mock: bool,
    random_escalation_rate: float | None,
    force_ab_order: str | None,
    cross_arbitrator_family: str,
    cross_family_pair: tuple[str, str] = ("llama", "qwen"),
) -> dict[str, Any]:
    instance = copy.deepcopy(task["instance"])
    system = str(task["system"])
    family = str(task["family"])
    family_label = str(task["family_label"])
    run_key = str(task["run_key"])
    instance["protocol_version"] = protocol_version
    instance["split"] = task["split"]
    instance["run_id"] = f"{protocol_version}:{instance.get('dataset')}:{evidence_regime}:{threshold_profile}"
    instance["_config_hash"] = task["config_hash"]
    instance["evidence_regime"] = evidence_regime
    instance["_run_key"] = run_key
    try:
        if system == "single_rag":
            rec = run_single_rag(client, config, instance, family, mock)
        elif system == "self_check":
            rec = run_self_check(client, config, instance, family, mock)
        elif system == "self_consistency_k3":
            rec = run_self_consistency(client, config, instance, family, mock)
        elif system == "self_consistency_k5":
            # R1 amendment (prereg-v1.1): k = 5 samples at the June temperature;
            # also the sample-agreement confidence of section 8 item 11.
            rec = run_self_consistency(client, config, instance, family, mock, k=5, system_name="self_consistency_k5")
        elif system in {"full_arbitration", "confab", "confidence_only_routing"}:
            rec = run_arbitrated(
                client,
                config,
                instance,
                family,
                system,
                threshold_profile,
                mock,
                force_ab_order=force_ab_order,
            )
        elif system == "random_budget_matched":
            rec = run_arbitrated(
                client,
                config,
                instance,
                family,
                system,
                threshold_profile,
                mock,
                random_escalation_rate_override=random_escalation_rate,
                force_ab_order=force_ab_order,
            )
        elif system in {"cross_family_confab", "cross_family_full_arbitration"}:
            # llama answerer + qwen answerer. The full_arbitration variant always
            # arbitrates (should_arbitrate keys on the system name); the confab
            # variant routes through the frozen gate.
            rec = run_arbitrated(
                client,
                config,
                instance,
                cross_family_pair[0],
                system,
                threshold_profile,
                mock,
                answer_family_b=cross_family_pair[1],
                arbitrator_family=cross_arbitrator_family,
                force_ab_order=force_ab_order,
            )
        else:
            raise ValueError(f"Unknown system: {system}")
        rec["run_key"] = run_key
        rec["threshold_profile"] = threshold_profile
        return rec
    except Exception as exc:
        return {
            "instance_id": instance.get("instance_id"),
            "dataset": instance.get("dataset"),
            "system": system,
            "family": family_label,
            "run_key": run_key,
            "protocol_version": protocol_version,
            "split": instance.get("split"),
            "evidence_regime": evidence_regime,
            "threshold_profile": threshold_profile,
            "config_hash": task["config_hash"],
            "ok": False,
            "error": repr(exc),
            "created_unix": time.time(),
        }


def check_exclusion_list(
    rows: list[dict[str, Any]], exclusion_path: str | None, *, live: bool, allow: bool
) -> set[str]:
    """Input ids that appear on the exclusion list (empty set = OK).

    A live run must name an exclusion list unless ``allow`` is set explicitly; mock
    runs never need one.
    """
    if exclusion_path is None:
        if live and not allow:
            raise SystemExit(
                "live runs need --exclusion_list data/derived/used_item_ids.csv "
                "(or --allow_used_items for an exploratory run)"
            )
        return set()
    import csv as _csv

    with open(exclusion_path, encoding="utf-8", newline="") as f:
        excluded = {str(r.get("instance_id") or "").strip() for r in _csv.DictReader(f)}
    excluded.discard("")
    return {str(r.get("instance_id")) for r in rows if str(r.get("instance_id")) in excluded}


def _file_sha256(path: str | Path | None) -> str | None:
    if not path or not Path(path).is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_run_manifest(
    args: argparse.Namespace,
    config: dict[str, Any],
    config_hash: str,
    rows: list[dict[str, Any]],
    out_path: Path,
) -> Path:
    """<out stem>.manifest.json beside the results: what ran, on what, with which code (D16)."""
    import platform
    import subprocess

    repo = Path(__file__).resolve().parents[1]

    def _git(*cmd: str) -> str:
        try:
            return subprocess.run(
                ["git", *cmd], cwd=repo, capture_output=True, text=True, timeout=30
            ).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    ids = sorted(str(r.get("instance_id")) for r in rows)
    gate_file = (config.get("gate") or {}).get("file")
    gate_path = None
    if gate_file:
        gate_path = Path(gate_file)
        if not gate_path.is_absolute():
            gate_path = Path(args.config).resolve().parent / gate_path
    manifest = {
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "command": " ".join(sys.argv),
        "mock": bool(args.mock),
        "models": {
            family: {k: v for k, v in (cfg or {}).items() if k.endswith("_model")}
            for family, cfg in (config.get("model_families") or {}).items()
        },
        "model_version_note": "NIM model ids carry no version; the run date pins the served version",
        "decoding": config.get("decoding"),
        "systems": [s for s in args.systems.split(",") if s.strip()],
        "families": [f for f in args.families.split(",") if f.strip()],
        "evidence_regime": args.evidence_regime,
        "protocol_version": args.protocol_version,
        "split": args.split,
        "config_file": str(args.config),
        "config_sha256": _file_sha256(args.config),
        "config_hash_effective": config_hash,
        "gate_file_sha256": _file_sha256(gate_path),
        "input_file": str(args.input),
        "input_sha256": _file_sha256(args.input),
        "n_items": len(ids),
        "item_list_sha256": hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest(),
        "exclusion_list": args.exclusion_list,
        "exclusion_list_sha256": _file_sha256(args.exclusion_list),
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": bool(_git("status", "--porcelain")),
        "python": platform.python_version(),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = out_path.with_name(out_path.stem + ".manifest.json")
    if manifest_path.exists():  # --resume: keep every invocation's manifest
        stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        manifest_path = out_path.with_name(f"{out_path.stem}.manifest.{stamp}.json")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--systems", default="single_rag,self_check,self_consistency_k3,confidence_only_routing,full_arbitration,random_budget_matched,confab,cross_family_confab")
    parser.add_argument("--families", default="llama,qwen")
    parser.add_argument("--threshold_profile", default="balanced")
    parser.add_argument(
        "--cross_arbitrator_family",
        default="llama",
        help="family whose arbitrator_model arbitrates the cross-family systems (must be in the config)",
    )
    parser.add_argument(
        "--cross_family_pair",
        default="llama,qwen",
        help="answerer families A,B of the cross-family systems (R1 amendment; June default llama,qwen)",
    )
    parser.add_argument(
        "--force_ab_order",
        default=None,
        choices=["ab", "ba"],
        help="force arbitrator presentation order (the 50-row both-order swap-rate check)",
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--evidence_regime", required=True, choices=["oracle_gold", "preselected_public", "retrieved_bm25", "retrieved_bm25_table", "retrieved_dense", "no_evidence"])
    parser.add_argument("--retriever_top_k", type=int, default=5)
    parser.add_argument("--protocol_version", required=True)
    parser.add_argument("--split", default="pilot")
    parser.add_argument("--random_escalation_rate", type=float, default=None)
    parser.add_argument(
        "--api_key_file",
        default=None,
        help="Text file with one NVIDIA API key per line; loaded before environment keys.",
    )
    parser.add_argument(
        "--key_rpm",
        type=float,
        default=2.0,
        help="Per-key request budget for round-robin key rotation (the ceiling with --key_adaptive).",
    )
    parser.add_argument(
        "--key_adaptive",
        action="store_true",
        help="AIMD per-key rate: halve on HTTP 429, grow on success, capped at --key_rpm (D22 iv).",
    )
    parser.add_argument(
        "--key_cooldown_max_s",
        type=float,
        default=600.0,
        help="Cap on a key's 429/5xx cooldown in seconds.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Bounded parallel API workers. Use 1 for sequential execution.",
    )
    parser.add_argument(
        "--cache_file",
        default=None,
        help="Response cache JSONL (default: <out>.cache.jsonl). Reruns and crash "
        "recovery become free; evaluator changes never invalidate this cache.",
    )
    parser.add_argument("--no_cache", action="store_true", help="disable the response cache")
    parser.add_argument(
        "--gen_mode_ladder",
        default=None,
        help="comma list overriding the structured-output ladder for THIS run, "
        "e.g. 'json_object,prompt_only' (per-family overrides live in the config "
        "under model_families.<family>.gen_mode_ladder)",
    )
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--task_order",
        default="instance_major",
        choices=["instance_major", "system_major"],
        help="system_major runs every item of one system before the next, so the response cache "
        "shares persona calls across systems (R1); instance_major is the June order",
    )
    parser.add_argument(
        "--retry_failed",
        action="store_true",
        help="with --resume: also re-run tasks whose rows all contain a failed call or a task error",
    )
    parser.add_argument("--mock", action="store_true")
    parser.add_argument(
        "--exclusion_list",
        default=None,
        help="CSV with an instance_id column (data/derived/used_item_ids.csv): the run exits "
        "if any input item is listed. Required for live runs (master section 8, item 8).",
    )
    parser.add_argument(
        "--allow_used_items",
        action="store_true",
        help="explicitly allow a live run without an exclusion list (exploratory runs only)",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    config["evidence_regime"] = args.evidence_regime
    config["retriever_top_k"] = args.retriever_top_k
    if args.gen_mode_ladder:
        config["gen_mode_ladder"] = [m.strip() for m in args.gen_mode_ladder.split(",") if m.strip()]
        # A run-level CLI override beats per-family config overrides too.
        for family_cfg in (config.get("model_families") or {}).values():
            family_cfg.pop("gen_mode_ladder", None)
    systems = [s.strip() for s in args.systems.split(",") if s.strip()]
    families = [f.strip() for f in args.families.split(",") if f.strip()]
    cross_family_pair = tuple(f.strip() for f in args.cross_family_pair.split(",") if f.strip())
    if len(cross_family_pair) != 2:
        raise SystemExit("--cross_family_pair needs exactly two families, e.g. llama,qwen")
    known_families = set((config.get("model_families") or {}).keys())
    needed = set(families) | {args.cross_arbitrator_family}
    if any(s in {"cross_family_confab", "cross_family_full_arbitration"} for s in systems):
        needed |= set(cross_family_pair)
    unknown = sorted(needed - known_families)
    if unknown:
        raise SystemExit(f"families {unknown} are not in the config's model_families {sorted(known_families)}")
    config["runtime"] = {
        "protocol_version": args.protocol_version,
        "split": args.split,
        "evidence_regime": args.evidence_regime,
        "retriever_top_k": args.retriever_top_k,
        "threshold_profile": args.threshold_profile,
        "systems": systems,
        "families": families,
    }
    if cross_family_pair != ("llama", "qwen"):
        # Only recorded when non-default, so June config hashes are reproducible.
        config["runtime"]["cross_family_pair"] = list(cross_family_pair)
    gate_file = (config.get("gate") or {}).get("file")
    if gate_file:
        from confab.gating import LogisticGate

        gate_path = Path(gate_file)
        if not gate_path.is_absolute():
            gate_path = Path(args.config).resolve().parent / gate_path
        config["gate_version"] = str(gate_path.name)
        config["_gate_object"] = LogisticGate.load(gate_path)
    config_hash = stable_json_hash({k: v for k, v in config.items() if not k.startswith("_")})
    rows = read_jsonl(args.input)
    if args.limit:
        rows = rows[: args.limit]
    overlap = check_exclusion_list(rows, args.exclusion_list, live=not args.mock, allow=args.allow_used_items)
    if overlap:
        raise SystemExit(
            f"{len(overlap)} input items are on the exclusion list {args.exclusion_list} "
            f"(e.g. {sorted(overlap)[:5]}); confirmation runs must use untouched items"
        )
    out_path = Path(args.out)
    write_run_manifest(args, config, config_hash, rows, out_path)
    done = existing_run_keys(out_path, retry_failed=args.retry_failed) if args.resume else set()
    client: NimClient | MockClient
    cache = None
    if args.mock:
        client = MockClient()
    else:
        from confab.keypool import KeyPool, ResponseCache

        keys = load_api_keys(key_file=args.api_key_file)
        pool = None
        if keys and (len(keys) > 1 or args.workers > 1):
            pool = KeyPool(
                keys,
                requests_per_minute=args.key_rpm,
                cooldown_max_s=args.key_cooldown_max_s,
                adaptive=args.key_adaptive,
            )
        if not args.no_cache:
            cache_path = args.cache_file or f"{args.out}.cache.jsonl"
            cache = ResponseCache(cache_path)
        client = NimClient(
            base_url=str(config["nvidia_base_url"]), keys=keys, pool=pool, cache=cache
        )

    tasks = build_run_tasks(
        rows,
        systems=systems,
        families=families,
        threshold_profile=args.threshold_profile,
        protocol_version=args.protocol_version,
        evidence_regime=args.evidence_regime,
        split=args.split,
        cross_arbitrator_family=args.cross_arbitrator_family,
        force_ab_order=args.force_ab_order,
        config_hash=config_hash,
        done=done,
        cross_family_pair=cross_family_pair,
        task_order=args.task_order,
    )
    write_lock = threading.Lock()

    n_written = [0]

    def finish(rec: dict[str, Any]) -> None:
        with write_lock:
            append_jsonl(out_path, rec)
            print(f"wrote {rec.get('run_key')}", flush=True)
            n_written[0] += 1
            pool_ = getattr(client, "pool", None)
            if pool_ is not None and n_written[0] % 50 == 0:
                # Key labels and rates only; never key values (local log, not a paper artifact).
                led = pool_.ledger()
                print(
                    "pool status: "
                    + " ".join(
                        f"{name}:rpm={e['rpm']},429={e['rate_limited']},cool={int(e['cooling_down'])}"
                        for name, e in led.items()
                        if not e["disabled"]
                    ),
                    flush=True,
                )

    common_kwargs = {
        "client": client,
        "config": config,
        "threshold_profile": args.threshold_profile,
        "protocol_version": args.protocol_version,
        "evidence_regime": args.evidence_regime,
        "mock": args.mock,
        "random_escalation_rate": args.random_escalation_rate,
        "force_ab_order": args.force_ab_order,
        "cross_arbitrator_family": args.cross_arbitrator_family,
        "cross_family_pair": cross_family_pair,
    }
    workers = max(1, int(args.workers))
    if workers == 1 or len(tasks) <= 1:
        for task in tasks:
            finish(run_task(task, **common_kwargs))
    else:
        print(f"running {len(tasks)} tasks with {workers} workers", flush=True)
        with ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_task = {
                executor.submit(run_task, task, **common_kwargs): task for task in tasks
            }
            for future in as_completed(future_to_task):
                finish(future.result())

    if cache is not None:
        print(f"cache stats: {json.dumps(cache.stats())}", flush=True)
    if not args.mock and getattr(client, "pool", None) is not None:
        # Local debugging only - key identities never enter paper artifacts.
        ledger = client.pool.ledger()
        cooling = sum(1 for entry in ledger.values() if entry["cooling_down"])
        print(
            f"key pool: {len(ledger)} keys, "
            f"{sum(e['requests'] for e in ledger.values())} requests, "
            f"{sum(e['errors'] for e in ledger.values())} errors, {cooling} cooling down",
            flush=True,
        )


if __name__ == "__main__":
    main()
