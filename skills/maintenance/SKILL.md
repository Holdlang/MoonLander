---
name: maintenance
description: Learn from logs — find repeated corrections, errors and fixes, then offer to promote them into rules.md or a new skill. Use when a mistake repeats or when asked to improve rules/skills.
---

# Maintenance — learn from logs

1. Put agent logs/transcripts in `logs/` (or pass `--logs <dir>`). Supported: `.log`, `.txt`,
   `.md` (lines starting with `User:` / `Human:`), `.jsonl` / `.json` transcript records
   with `role: user`.
2. Scan for candidates:
   - `python scripts/ml_maintenance.py learn --project . --json`
   - or `--dry-run` to preview proposals.
3. Review the numbered candidates with the user (count, evidence, target: rule or skill).
4. Promote the chosen ones:
   - `python scripts/ml_maintenance.py learn --project . --apply 1,3`
   - `--apply all` or `--apply <candidate-id>`
   - Interactive terminals can just run `python scripts/ml_maintenance.py learn --project .`.
5. Where things go (paths come from `.moonlander.json` when present):
   - `rule` → appended under `## Learned Rules` in the project's rules file
     (`rules_file`, e.g. `.omp/RULES.md` for OMP; default `rules.md`).
   - `skill` → `<skills_dir>/<slug>/SKILL.md` with the pattern, steps and evidence
     (`skills_dir`, e.g. `.omp/skills` for OMP; default `skills`; `--force` to overwrite).
6. Only patterns seen at least twice are proposed (`--min-count` adjusts this).
