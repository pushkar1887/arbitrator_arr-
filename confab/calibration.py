from __future__ import annotations

from typing import Any


def _confidence(row: dict[str, Any]) -> float | None:
    final = row.get("final_answer")
    if not isinstance(final, dict):
        return None
    try:
        return max(0.0, min(1.0, float(final.get("confidence"))))
    except Exception:
        return None


def calibration_table(rows: list[dict[str, Any]], bins: int = 10) -> dict[str, Any]:
    buckets: list[dict[str, Any]] = [
        {"bin": idx, "n": 0, "confidence_sum": 0.0, "correct_sum": 0.0}
        for idx in range(bins)
    ]
    total = 0
    brier_terms: list[float] = []
    for row in rows:
        conf = _confidence(row)
        eval_obj = row.get("final_eval") or row.get("automatic_eval") or {}
        correct = eval_obj.get("automatic_supported_correct", eval_obj.get("supported_correct", eval_obj.get("final_correct"))) if isinstance(eval_obj, dict) else None
        if conf is None or correct is None:
            continue
        idx = min(bins - 1, int(conf * bins))
        buckets[idx]["n"] += 1
        buckets[idx]["confidence_sum"] += conf
        buckets[idx]["correct_sum"] += 1.0 if correct else 0.0
        brier_terms.append((conf - (1.0 if correct else 0.0)) ** 2)
        total += 1
    ece = 0.0
    out = []
    for bucket in buckets:
        n = bucket["n"]
        avg_conf = bucket["confidence_sum"] / n if n else None
        acc = bucket["correct_sum"] / n if n else None
        if n and avg_conf is not None and acc is not None:
            ece += (n / max(total, 1)) * abs(avg_conf - acc)
        out.append({"bin": bucket["bin"], "n": n, "avg_confidence": avg_conf, "accuracy": acc})
    return {"n": total, "ece": ece if total else None, "brier_score": sum(brier_terms) / len(brier_terms) if brier_terms else None, "bins": out}


def stratified_calibration(rows: list[dict[str, Any]], strata: list[str] | None = None, bins: int = 10) -> list[dict[str, Any]]:
    strata = strata or ["dataset", "system", "family", "evidence_regime"]
    grouped: dict[tuple[str, ...], list[dict[str, Any]]] = {}
    for row in rows:
        key = tuple(str(row.get(field) or "unknown") for field in strata)
        grouped.setdefault(key, []).append(row)
    out: list[dict[str, Any]] = []
    for key, group in sorted(grouped.items()):
        cal = calibration_table(group, bins=bins)
        rec = {field: value for field, value in zip(strata, key)}
        rec.update({"n": cal["n"], "ece": cal["ece"], "brier_score": cal["brier_score"]})
        out.append(rec)
    return out
