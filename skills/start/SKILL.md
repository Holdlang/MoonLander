---
name: start
description: Execute an already-planned MoonLander-generated project when the user says "start", "run", or "continue". Reads .moonlander.json, rules, the job file, and plan.md if present, then produces the project deliverable.
---

# Start project

Use when the user opens a MoonLander-generated project directory (one containing
`.moonlander.json`) and says "start", "run", "continue", or asks to execute the project.

This skill executes the existing plan/job definition. It does **not** redo the MoonLander
planning process (research, base planning, multi-model iterations, or quiz). This works
with any agent template: read all paths from `.moonlander.json`.

## 1. Read the project state

1. Read `.moonlander.json` and record:
   - `project_name`, `project_description`, `status`
   - `agent`, `agent_output`, `rules_file`, `skills_dir`
   - `job` (`category`, `id`, `type`, `name`, `ref`, `refs`, `parents`, `extensions`)
   - `job_answers` (including `extensions` when selected)
   - If `status` is `initialized` or `job` is null/missing, stop and tell the user to run
     the `moonlander` skill first to configure the project. Do not implement anything.
2. Read the agent guide at `agent_output` (fall back to `AGENTS.md` or `CLAUDE.md`).
3. Read the rules file at `rules_file`.
4. Read the job file at `jobs/<job.category>/<job.type>.md` (or `jobs/<job.category>/<job.id>.md`
   for older projects) — it contains the generated job steps and `## Project Answers`.
   Selected extension steps/questions/presets are already merged into this file; the
   chosen extension refs are also listed in `job.extensions`. If `job.refs` lists
   multiple selected jobs, the generated job file uses the first selected job's path.
5. If `plan.md` exists, read it and treat its decisions as authoritative.
6. Read `research.md`, `questions.md`, `comparison.md`, and `merge-report.md` when they
   exist, for context.

If the job file is missing, stop and report the missing file. If `plan.md` is missing,
continue from the job file and `job_answers`; do not invent a new planning phase unless
the user explicitly asks for one.

## 2. Execute the job

1. Follow the numbered steps in the job file in order.
2. Honor every `job_answers` value, every rule in `rules_file`, and every decision in
   `plan.md` (when present).
3. Produce the project deliverables in the project directory. Examples:
   - writing job: write the finished piece (e.g. `story.md`) with the requested genre,
     length, POV, and tone
   - software job: create the application code, tests, and dependency manifest
4. For software jobs, honor `git_target` (`local` -> `git init` + initial commit;
   `remote` -> add `remote_url` and push; `none` -> skip), the requested `testing`
   depth, and `formal_verification` when set. For other jobs, follow the job-specific
   answers.
5. Do not spawn multi-model subagents or run the in-depth quiz again; those belong to
   the MoonLander planning phase. If `plan.md` or `questions.md` contains unresolved
   questions that block execution, ask the user only those questions and continue.
6. Do not stop at the planning handoff; produce the deliverable the job asks for.

## 3. Verify and report

- Check deliverables against the job steps, `job_answers`, rules, and `plan.md`.
- Run the relevant checks or tests for software jobs and record the exact results.
- Report files created/changed, checks run, and any unresolved gaps.
- Never fabricate results; mark unverified claims as inference.
- Do not rerun `moonlander.py new`, create per-model project directories, or rewrite
  `rules_file` / planning artifacts unless the user asks.
