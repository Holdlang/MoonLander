---
name: catalog
description: List MoonLander's agent templates, job categories, job templates and their questions. Use when asked what agents, categories or jobs are available, or before creating a project.
---

# Catalog — list agents, categories and jobs

Use the installed `moonlander` CLI (or `python scripts/moonlander.py` from a MoonLander
checkout):

```bash
# agent templates (id, output file, subagent support, detected env vars)
moonlander list agents

# job category directories (Finance, IT-Engineer, Documentation, Creative-Writing, ...)
moonlander list categories

# all jobs: Category/JobType, name, description, optional parent
moonlander list jobs

# extension templates (not listed with jobs); optional --job to show a job's inherited set
moonlander list extensions [--job Category/JobType]

# questions asked by one job (merged parent chain; preset questions omitted)
moonlander list questions --job Category/JobType
```

## Using the results

- Pass an agent id from `list agents` to `new --agent <id>` to initialize an empty
  project (`general` is the fallback; `omp`/`claude`/`hermes`/`opencode` support
  multi-model subagents). For a full CLI project, also pass `--name`.
- Pass `Category/JobType` from `list jobs` to `configure --job <ref>` (or full
  `new --job <ref>`), repeatable or comma-separated to combine jobs, or `--job none`.
  Extensions are not jobs and are never listed by `list jobs`; inspect them with
  `list extensions [--job <ref>]`.
- Answer the job's questions from `list questions --job <ref>` (repeatable/comma-separated
  for combined jobs) with `--answer key=value` (repeatable) or `--answers-json FILE|JSON`.
  Child jobs inherit parent steps/questions and may preset answers (e.g.
  `Rust-Backend-Developer` presets `language=rust`, so that question is not asked).
- If a job has extensions, `list questions` includes a `multi` question `extensions`
  whose choices are the available extension ids (inherited by child jobs). Select them
  with `--answer extensions=lean-testing` / `extensions=no-testing,lean-testing` or
  interactively by numbers/ids. Selected extensions merge steps/questions/presets
  (`No-Testing` sets `testing=none`; `Lean-Testing` sets `formal_verification=yes`).
- Validate the installation with `moonlander doctor`.

Do not guess template names: run the list command first and report the real output.
