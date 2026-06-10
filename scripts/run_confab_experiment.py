from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
REPO_ROOT = PACKAGE_ROOT.parent
for import_root in (str(SCRIPT_DIR), str(PACKAGE_ROOT), str(REPO_ROOT)):
    if import_root not in sys.path:
        sys.path.insert(0, import_root)

from confab_lib import (
    NimClient,
    aggregate_usage,
    answerer_prompt,
    append_jsonl,
    arbitrator_prompt,
    automatic_answer_correct,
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


def existing_run_keys(path: Path) -> set[str]:
    keys: set[str] = set()
    if not path.exists():
        return keys
    for row in read_jsonl(path):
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


def get_family_model(config: dict[str, Any], family: str, role: str) -> str:
    return str(config["model_families"][family][f"{role}_model"])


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
                },
                "schema_repair_attempted": False,
            }
        )
        return obj, call, warning
    settings = get_decoding_config(config, role)
    call = client.chat(
        model=model,
        messages=messages,
        temperature=float(settings.get("temperature", 0.0)),
        top_p=float(settings.get("top_p", 1.0)),
        max_tokens=int(settings.get("max_tokens", 1400)),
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
    }
    call["schema_repair_attempted"] = False
    if not obj.get("schema_valid"):
        repair_messages = schema_repair_prompt(messages, obj, list(obj.get("schema_errors") or []))
        repair_call = client.chat(
            model=model,
            messages=repair_messages,
            temperature=0.0,
            top_p=1.0,
            max_tokens=int(settings.get("max_tokens", 1400)),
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
        if repair_obj.get("schema_valid"):
            warning = "schema_repaired"
        else:
            warning = "schema_missing_operands"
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
    conflict = compute_conflict(answer_a, answer_b, thresholds)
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
    else:
        should_arbitrate = system in {"full_arbitration", "cross_family_full_arbitration"} or conflict["decision"] == "major_conflict_arbitrate"
    calls = [call_a, call_b]
    warning = warning_a or warning_b
    if should_arbitrate:
        final, call_arb, warning_arb = call_json(
            client,
            config=config,
            model=model_arb,
            messages=arbitrator_prompt(instance, evidence, answer_a, answer_b, conflict),
            role="arbitrator",
            mock=mock,
            instance=instance,
            family=arb_family,
            system=system,
        )
        calls.append(call_arb)
        warning = warning or warning_arb
    else:
        final = choose_non_arbitrated_answer(answer_a, answer_b)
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
    final_for_eval = dict(final_answer)
    if parse_warning == "json_parse_failed":
        final_for_eval["_parse_error"] = True
    final_eval = to_dict(
        evaluate_financial_answer(
            final_for_eval,
            str(gold),
            str(instance.get("question", "")),
            evidence,
            available_evidence_ids,
        )
    )
    answer_a_eval = (
        to_dict(evaluate_financial_answer(answer_a, str(gold), str(instance.get("question", "")), evidence, available_evidence_ids))
        if answer_a is not None
        else None
    )
    answer_b_eval = (
        to_dict(evaluate_financial_answer(answer_b, str(gold), str(instance.get("question", "")), evidence, available_evidence_ids))
        if answer_b is not None
        else None
    )
    human_review_recommended = bool((conflict or {}).get("human_review_recommended"))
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
        "evidence": evidence,
        "evidence_diagnostics": instance.get("_evidence_diagnostics", {}),
        "retrieval_diagnostics": instance.get("_evidence_diagnostics", {}),
        "conflict": conflict,
        "conflict_features": conflict,
        "escalated": escalated,
        "human_review_recommended": human_review_recommended,
        "decision_source": decision_source,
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--systems", default="single_rag,self_check,full_arbitration,random_budget_matched,confab,cross_family_confab")
    parser.add_argument("--families", default="llama,qwen")
    parser.add_argument("--threshold_profile", default="balanced")
    parser.add_argument("--cross_arbitrator_family", default="llama", choices=["llama", "qwen"])
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--evidence_regime", required=True, choices=["oracle_gold", "preselected_public", "retrieved_bm25", "retrieved_bm25_table", "retrieved_dense", "no_evidence"])
    parser.add_argument("--retriever_top_k", type=int, default=5)
    parser.add_argument("--protocol_version", required=True)
    parser.add_argument("--split", default="pilot")
    parser.add_argument("--random_escalation_rate", type=float, default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config)
    config["evidence_regime"] = args.evidence_regime
    config["retriever_top_k"] = args.retriever_top_k
    systems = [s.strip() for s in args.systems.split(",") if s.strip()]
    families = [f.strip() for f in args.families.split(",") if f.strip()]
    config["runtime"] = {
        "protocol_version": args.protocol_version,
        "split": args.split,
        "evidence_regime": args.evidence_regime,
        "retriever_top_k": args.retriever_top_k,
        "threshold_profile": args.threshold_profile,
        "systems": systems,
        "families": families,
    }
    config_hash = stable_json_hash(config)
    rows = read_jsonl(args.input)
    if args.limit:
        rows = rows[: args.limit]
    out_path = Path(args.out)
    done = existing_run_keys(out_path) if args.resume else set()
    client: NimClient | MockClient
    if args.mock:
        client = MockClient()
    else:
        keys = load_api_keys()
        client = NimClient(base_url=str(config["nvidia_base_url"]), keys=keys)

    for instance in rows:
        instance["protocol_version"] = args.protocol_version
        instance["split"] = instance.get("split") or args.split
        instance["run_id"] = f"{args.protocol_version}:{instance.get('dataset')}:{args.evidence_regime}:{args.threshold_profile}"
        instance["_config_hash"] = config_hash
        instance["evidence_regime"] = args.evidence_regime
        for system in systems:
            target_families = families
            if system == "cross_family_confab":
                target_families = ["llama"]
            for family in target_families:
                family_label = family if system != "cross_family_confab" else f"llama+qwen|arb={args.cross_arbitrator_family}"
                run_key = build_run_key(
                    instance.get("instance_id"),
                    system,
                    family_label,
                    args.threshold_profile,
                    args.protocol_version,
                    args.evidence_regime,
                    str(instance.get("split") or args.split),
                )
                instance["_run_key"] = run_key
                if run_key in done:
                    continue
                try:
                    if system == "single_rag":
                        rec = run_single_rag(client, config, instance, family, args.mock)
                    elif system == "self_check":
                        rec = run_self_check(client, config, instance, family, args.mock)
                    elif system == "full_arbitration":
                        rec = run_arbitrated(client, config, instance, family, system, args.threshold_profile, args.mock)
                    elif system == "random_budget_matched":
                        rec = run_arbitrated(
                            client,
                            config,
                            instance,
                            family,
                            system,
                            args.threshold_profile,
                            args.mock,
                            random_escalation_rate_override=args.random_escalation_rate,
                        )
                    elif system == "confab":
                        rec = run_arbitrated(client, config, instance, family, system, args.threshold_profile, args.mock)
                    elif system == "cross_family_confab":
                        rec = run_arbitrated(
                            client,
                            config,
                            instance,
                            "llama",
                            system,
                            args.threshold_profile,
                            args.mock,
                            answer_family_b="qwen",
                            arbitrator_family=args.cross_arbitrator_family,
                        )
                    else:
                        raise ValueError(f"Unknown system: {system}")
                    rec["run_key"] = run_key
                    rec["threshold_profile"] = args.threshold_profile
                except Exception as exc:
                    rec = {
                        "instance_id": instance.get("instance_id"),
                        "dataset": instance.get("dataset"),
                        "system": system,
                        "family": family_label,
                        "run_key": run_key,
                        "protocol_version": args.protocol_version,
                        "split": instance.get("split") or args.split,
                        "evidence_regime": args.evidence_regime,
                        "threshold_profile": args.threshold_profile,
                        "config_hash": config_hash,
                        "ok": False,
                        "error": repr(exc),
                        "created_unix": time.time(),
                    }
                append_jsonl(out_path, rec)
                print(f"wrote {run_key}")


if __name__ == "__main__":
    main()
