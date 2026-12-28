---
name: convert-agent
description: Convert an existing MoonLander project to another agent template layout (for example omp to claude or general) while preserving its plan, rules, and planning artifacts.
---

# Convert agent

Use when a MoonLander project (a directory containing `.moonlander.json`) should be
converted from one agent template to another.

## 1. Inspect the project

Use the installed `moonlander` CLI (or `python scripts/moonlander.py` from a MoonLander
checkout):

```bash
moonlander list agents
```

Read `<project>/.moonlander.json` and record the current layout before changing it:

- `agent` — current agent template id
- `agent_output` — current agent guide path
- `rules_file` — current persistent rules path
- `skills_dir` — current agent skills directory
- `agent_supports_subagents` and `multi_model.enabled`

If the target agent is not given, ask the user which agent id to convert to. Do not
guess template names; use the ids printed by `list agents`.

## 2. Apply the target layout

For dry-run mode, do not run `apply-agent`; follow section 6 instead.

Run `apply-agent` non-interactively:

```bash
moonlander apply-agent --project <project-dir> --agent <target-agent>
```

This applies the target agent template layout:

- writes the target agent guide at its template `output` (e.g. `.claude/CLAUDE.md`)
- creates the target rules file (`defaults.rules_file`) seeded from the project's
  existing rules file when present; it never overwrites an existing rules file
- copies the `start`, `roast`, `maintenance`, and `import-job` skills into the target `skills_dir`
- copies `scripts/{ml_common,ml_maintenance,ml_import_job}.py` and ensures `logs/`
- updates `.moonlander.json` (`agent`, `agent_output`, `agent_supports_subagents`,
  `rules_file`, `skills_dir`)
- preserves existing project files; old agent files are left in place

Do not pass `--force` unless the user explicitly asks to overwrite existing files.

## 3. Verify the conversion

Check that:

- the target agent guide exists at the path from the updated manifest
- the target rules file exists and contains the previous project rules (for example
  `.omp/RULES.md` → `.claude/rules/rules.md`)
- the target `skills_dir` contains `start/SKILL.md`, `roast/SKILL.md`,
  `maintenance/SKILL.md`, and `import-job/SKILL.md`
- `.moonlander.json` now records the target `agent`, `agent_output`, `rules_file`, and
  `skills_dir`
- planning artifacts are untouched: `plan.md`, `research.md`, `iterations/`,
  `comparison.md`, `merge-report.md`, `questions.md`, `jobs/`, `logs/`, `scripts/`

## 4. Clean up the old layout (only after user confirmation)

Old paths are the values captured from the manifest in step 1. Report them to the user
and ask before deleting anything.

- Preserve custom skills: before removing the old `skills_dir`, copy any subdirectories
  other than `start`, `roast`, `maintenance`, and `import-job` into the new `skills_dir`.
- Preserve agent-specific user configuration (for example `.claude/settings.json`,
  `.claude/agents/`, or other user files in `.omp/`). Do not delete an entire config
  directory if it contains anything beyond the old MoonLander-generated guide, rules
  file, and copied skills.
- Only remove old agent guide/rules files and old MoonLander-copied skill files when the
  user confirms. Never remove planning artifacts (`plan.md`, `research.md`,
  `iterations/`, `comparison.md`, `merge-report.md`, `questions.md`), `jobs/`, `logs/`,
  `scripts/`, or project code.
- If the old rules file was root `rules.md` and the target rules file was seeded from
  it, removing root `rules.md` is optional and only with user confirmation.

## 5. Multi-model check

If the target template has `agent_supports_subagents: false` and the manifest has
`multi_model.enabled: true`, tell the user the new agent template does not support
multi-model subagents. Ask whether to keep the existing plan artifacts and disable
`multi_model.enabled` in `.moonlander.json`, or to choose a subagent-capable agent
template. Do not silently edit `plan.md` or other planning artifacts.

## 6. Dry-run mode

Enable dry-run mode when the user asks to check, preview, or simulate the conversion
without changing files (for example: "dry run", "preview the conversion", or "what
would change?").

Dry-run mode is read-only and always prints a verbose report:

1. Read `.moonlander.json` and record the current layout values.
2. List agent templates with `moonlander list agents` and read the
   target template (`templates/agents/<target>.md`) front-matter to get its `output`,
   `defaults.rules_file`, and `defaults.skills_dir`.
3. Do **not** run `apply-agent`, create directories, copy files, or edit
   `.moonlander.json`.
4. Determine what would change by checking which target paths already exist:
   - target agent guide: would create, or would skip because it already exists
   - target rules file: would create (seeded from the old rules file if present, else
     rendered from `templates/rules/base.md`), or would skip because it exists
   - target skills (`start`, `roast`, `maintenance`, `import-job`): which files would be copied
     or skipped
   - `scripts/{ml_common,ml_maintenance,ml_import_job}.py`: which would be copied or
     skipped
   - `logs/.gitkeep`: whether it would be created
   - `.moonlander.json`: old → new values for `agent`, `agent_output`,
     `agent_supports_subagents`, `rules_file`, and `skills_dir`
   - old layout files that would remain unless separately cleaned up after confirmation
5. Report the same fields as verbose mode (section 7), using "would create",
   "would skip", "would copy", and "would update" wording, and start the report with
   `## Dry run — no changes made`.

If the user asks for a dry run and then confirms, re-run the skill without dry-run mode
to apply the conversion.

## 7. Verbose mode

Enable verbose mode when the user asks for a verbose conversion, a detailed report, or
a summary of every change (for example: "convert with verbose output" or "show me
everything that changed").

In verbose mode, capture the pre-conversion manifest values from step 1 and, after the
conversion and any approved cleanup, print a `## Conversion summary` containing:

- project path, source agent id, and target agent id
- target layout paths written: agent guide, rules file, skills dir, and scripts
- every file created, skipped, or overwritten (paths and outcomes only; do not dump
  file contents or secrets)
- rules migration: old `rules_file` → new `rules_file`, and whether the new rules
  file was seeded from the old rules or rendered from the base template
- `.moonlander.json` changes: old → new values for `agent`, `agent_output`,
  `agent_supports_subagents`, `rules_file`, and `skills_dir`
- old layout cleanup: files deleted, files preserved (and why), and any custom skills
  copied to the new `skills_dir`
- planning artifacts confirmed untouched: `plan.md`, `research.md`, `iterations/`,
  `comparison.md`, `merge-report.md`, `questions.md`, `jobs/`, `logs/`, `scripts/`
- multi-model/subagent warnings and any action taken
- verification results and any skipped steps or errors

In non-verbose mode, report only the conversion result, the target layout, and any
warnings or errors.

## 8. Boundary

Conversion changes only the agent layout, rules, skills, scripts, and manifest. Do not
implement or modify the generated project's application code; MoonLander remains
planning-only.
