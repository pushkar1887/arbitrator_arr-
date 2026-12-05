# AGENTS.md — CONFAB research workspace

This folder is the workspace (not a git repository). The code and the detailed agent instructions are in `confab/confab_26/AGENTS.md`. The project status, results and plan are in `confab/confab_26/CONFAB_MASTER.md` (read sections 1–7 first).

## What lives where

| Folder | Contents | Rule |
|---|---|---|
| `confab/confab_26/` | git repository: code, configs, tests, master document | follow its `AGENTS.md` |
| `runs/` | experiment outputs, one folder per run, `YYYY-MM-DD_<what>` | never modify; write new runs to a new folder |
| `data/raw/` | public datasets | never modify |
| `data/derived/` | normalized inputs | add new files, do not overwrite |
| `audit/` | human labels | never create, infer or edit labels |
| `paper/` | LaTeX drafts, submitted ARR industry text | edit only when asked |
| `literature/` | related-work PDFs and notes | read-only |
| `notebooks/` | Kaggle notebooks | read-only |
| `archive/` | superseded documents, duplicates, undo logs | read-only; `CONFAB_SOURCES_VERBATIM.md` is generated |

## Hard rules

1. Never read, print, copy or create API key files; keys are in environment variables only.
2. Never make paid API calls without the user's explicit approval.
3. Never delete files; move superseded material to `archive/`.
4. Do not create new planning `.md` files; update `confab/confab_26/CONFAB_MASTER.md` and add a Log row.
5. Do not commit or push unless the user asks.
