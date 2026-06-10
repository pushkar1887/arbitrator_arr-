from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any


def read_summary(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as f:
        return json.load(f)


def fmt(value: Any, kind: str = "num") -> str:
    if value is None:
        return "n/a"
    if kind == "pct":
        return f"{100 * float(value):.1f}"
    if kind == "int":
        return f"{float(value):.0f}"
    return f"{float(value):.3f}"


def md_cell(value: Any) -> str:
    return str(value if value is not None else "").replace("|", "\\|").replace("\n", "<br>")


def markdown_table(rows: list[dict[str, Any]], columns: list[tuple[str, str, str]]) -> str:
    header = "| " + " | ".join(label for _, label, _ in columns) + " |"
    sep = "| " + " | ".join("---" for _ in columns) + " |"
    body = []
    for row in rows:
        body.append("| " + " | ".join(fmt(row.get(key), kind) if kind else md_cell(row.get(key, "")) for key, _, kind in columns) + " |")
    return "\n".join([header, sep, *body])


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def bar_svg(rows: list[dict[str, Any]], label_key: str, value_key: str, title: str, path: Path) -> None:
    rows = [r for r in rows if r.get(value_key) is not None]
    width = 920
    row_h = 34
    left = 260
    height = max(120, 70 + row_h * len(rows))
    max_v = max([float(r[value_key]) for r in rows] + [1.0])
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="20" y="28" font-family="Arial" font-size="18" font-weight="700">{title}</text>',
    ]
    for i, row in enumerate(rows):
        y = 58 + i * row_h
        label = str(row.get(label_key, ""))[:48]
        val = float(row[value_key])
        bar_w = 1 if max_v <= 0 else int((width - left - 80) * val / max_v)
        parts.append(f'<text x="20" y="{y + 17}" font-family="Arial" font-size="12">{label}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{bar_w}" height="20" fill="#4467c4"/>')
        parts.append(f'<text x="{left + bar_w + 8}" y="{y + 15}" font-family="Arial" font-size="12">{val:.3f}</text>')
    parts.append("</svg>")
    write_text(path, "\n".join(parts))


def make_label(row: dict[str, Any]) -> str:
    threshold = row.get("threshold_profile")
    suffix = "" if threshold in (None, "none", "balanced") else f"/{threshold}"
    return f"{row.get('dataset')} {row.get('system')} {row.get('family')}{suffix}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", required=True)
    parser.add_argument("--out_dir", required=True)
    args = parser.parse_args()

    summary = read_summary(args.summary)
    out_dir = Path(args.out_dir)
    groups = list(summary.get("groups", []))
    for row in groups:
        row["label"] = make_label(row)
    tradeoffs = list(summary.get("tradeoffs", []))
    for row in tradeoffs:
        row["label"] = f"{row.get('dataset')} {row.get('family')} {row.get('threshold_profile')}"

    overview = markdown_table(
        groups,
        [
            ("dataset", "Dataset", ""),
            ("system", "System", ""),
            ("family", "Family", ""),
            ("threshold_profile", "Threshold", ""),
            ("n", "N", "int"),
            ("supported_accuracy", "Automatic Supported-Correct Screen %", "pct"),
            ("numeric_accuracy", "Numeric %", "pct"),
            ("evidence_supported_rate", "Evidence Supported %", "pct"),
            ("avg_total_tokens", "Avg Tokens", "int"),
            ("avg_latency_s", "Avg Latency", "num"),
            ("p95_latency_s", "P95 Latency", "num"),
            ("escalation_rate", "Escalation %", "pct"),
        ],
    )
    tradeoff_table = markdown_table(
        tradeoffs,
        [
            ("dataset", "Dataset", ""),
            ("family", "Family", ""),
            ("threshold_profile", "Threshold", ""),
            ("quality_gap_vs_full_arbitration", "Gap vs Full %", "pct"),
            ("token_savings_vs_full_arbitration", "Token Savings %", "pct"),
            ("accuracy_gain_vs_single_rag", "Gain vs Single %", "pct"),
            ("token_multiplier_vs_single_rag", "Token Mult.", "num"),
        ],
    )
    complementarity_table = markdown_table(
        list(summary.get("complementarity", [])),
        [
            ("dataset", "Dataset", ""),
            ("system", "System", ""),
            ("family", "Family", ""),
            ("threshold_profile", "Threshold", ""),
            ("n", "N", "int"),
            ("complementarity_rate", "A/B Complementarity %", "pct"),
            ("wrong_agreement_rate", "Wrong Agreement %", "pct"),
            ("automatic_net_rescue", "Auto Net Rescue", "int"),
        ],
    )
    calibration_table = markdown_table(
        list(summary.get("stratified_calibration", [])),
        [
            ("dataset", "Dataset", ""),
            ("system", "System", ""),
            ("family", "Family", ""),
            ("evidence_regime", "Evidence", ""),
            ("n", "N", "int"),
            ("ece", "ECE", "num"),
            ("brier_score", "Brier", "num"),
        ],
    )
    report = [
        "# CONFAB Paper Tables",
        "",
        "## Overall Automatic Supported-Correctness Screen / Cost / Latency",
        overview,
        "",
        "## CONFAB Tradeoffs",
        tradeoff_table,
        "",
        "## Complementarity Diagnostics",
        complementarity_table,
        "",
        "## Stratified Calibration",
        calibration_table,
        "",
        "## Arbitration Outcomes",
        "```json",
        json.dumps(summary.get("arbitration", {}), indent=2),
        "```",
        "",
        "## Manual Audit Summary",
        "```json",
        json.dumps(summary.get("manual_audit", {}), indent=2),
        "```",
        "",
    ]
    write_text(out_dir / "paper_tables.md", "\n".join(report))
    bar_svg(groups, "label", "avg_total_tokens", "Average total tokens by system", out_dir / "fig_token_cost.svg")
    bar_svg(groups, "label", "supported_accuracy", "Automatic supported-correctness screen by system", out_dir / "fig_accuracy.svg")
    if tradeoffs:
        bar_svg(tradeoffs, "label", "token_savings_vs_full_arbitration", "CONFAB token savings vs full arbitration", out_dir / "fig_token_savings.svg")
    print(json.dumps({"out_dir": str(out_dir), "tables": "paper_tables.md"}, indent=2))


if __name__ == "__main__":
    main()
