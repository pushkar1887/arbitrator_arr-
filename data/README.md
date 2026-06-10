# CONFAB Data Layout

Raw public datasets should be stored under `raw_data/`, which is intentionally
ignored by git.

Recommended raw sources:

- FinanceBench: https://arxiv.org/abs/2311.11944
- FinQA: https://aclanthology.org/2021.emnlp-main.300/
- ConvFinQA: https://aclanthology.org/2022.emnlp-main.421/

Normalize each dataset into JSONL with:

```powershell
python confab_emnlp2026/scripts/prepare_public_data.py `
  --dataset financebench `
  --input confab_emnlp2026/raw_data/financebench.csv `
  --out confab_emnlp2026/data/normalized/financebench.jsonl
```

The normalized schema is:

```json
{
  "instance_id": "financebench_000001",
  "dataset": "financebench",
  "question": "...",
  "gold_answer": "...",
  "context": "...",
  "evidence": [{"evidence_id": "gold_1", "text": "..."}],
  "metadata": {}
}
```

