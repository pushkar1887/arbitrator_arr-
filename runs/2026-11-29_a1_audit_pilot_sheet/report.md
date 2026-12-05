# Paired audit sheet (30 units, 81 cards)

Source: `D:\emnlp_indus\runs\2026-09-06_stage_a_repair`. Allocation: equal. Seed 13. Overlap for annotator 2: 30 units (81 cards). Population: 1800 units.

| Stratum | N_k | n_k | inclusion prob. |
|---|---:|---:|---:|
| harm | 43 | 5 | 0.1163 |
| rescue_evidence | 13 | 5 | 0.3846 |
| rescue | 81 | 4 | 0.0494 |
| grader_sensitive | 16 | 4 | 0.2500 |
| tie_sensitive | 47 | 4 | 0.0851 |
| identical_sanity | 262 | 4 | 0.0153 |
| neutral | 1338 | 4 | 0.0030 |

## Annotator instructions (protocol v1)

1. Open `audit_sheet.csv` (annotator 2: `audit_sheet_annotator2.csv`). Each row is one answer card; cards with the same `audit_id` answer the same question. Do not open `audit_key.csv`.
2. For every card, read the question, the gold answer and the evidence, then fill:
   - `value_correct`: yes / no / unsure. Is the stated value the gold value, allowing rounding to the gold's precision and equivalent units (0.081 = 8.1%)?
   - `unit_period_ok`: yes / no / na. Right unit, scale and fiscal period?
   - `evidence_supports`: yes / no. Do the cited evidence ids and quoted operands actually support the answer (numbers present in the cited chunks, formula consistent with them)?
   - `overall_correct`: yes / no. Would you accept this answer as correct AND supported?
   - `minutes` for the whole unit on its first card; `notes` for anything unclear.
3. Judge each card on its own. Two cards may be identical; label them independently.
4. Save the filled file to `audit/<date>_<batch>/` with your initials in the file name. Never edit this run folder.
