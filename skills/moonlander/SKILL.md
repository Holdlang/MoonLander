---
name: moonlander
description: Create a new LLM agent project (agent rules md, rules.md, skills, and a category-organized job definition) from templates. Use when asked to create or scaffold a new project or job workspace.
---

# MoonLander — project creator

Configures a MoonLander project from `templates/agents/`, `templates/jobs/` and
`templates/rules/base.md`.

Run commands with the installed `moonlander` CLI. If it is not installed, use
`python scripts/moonlander.py` from a MoonLander checkout instead.

## 0. Check the project state

Read `.moonlander.json` in the current project directory.

- **No `.moonlander.json`:** this directory is not initialized yet. Ask the user to
  initialize it from an empty directory with the agent template, for example:
  `moonlander new --agent omp`. The only required parameter is the agent template
  name. Then continue in this skill.
- **`status: "initialized"` or `job: null`:** this is an empty initialized project.
  Continue with sections 1–3 to ask the questions and configure it in place.
- **`status: "configured"` or a job is present:** the project is already planned.
  Do not redo the planning process; tell the user to use the `start` skill to execute
  it. Only reconfigure if the user explicitly asks.

## 1. Collect answers — two rounds

Ask only what is needed. **Never show questions from jobs the user did not select.**
Do not ask everything in one form; collect in two rounds so round 2 can be filtered by
the job, agent, and multi-model answers from round 1.

### Round 1 — project, job, agent, and multi-model decision

Ask for anything the user has not already stated:

1. Project name (if `.moonlander.json` already has a real name, confirm or reuse it).
2. Simple description of the project (text, or a path to a file to read from). Ask this
   when `project_description` is empty or the user wants to change it.
3. Job type(s) `Category/JobType` (repeatable/comma-separated, or `none`). List with
   `moonlander list jobs` first. Multiple jobs merge into one effective job; parent
   jobs are merged automatically. Extensions are not jobs; list them with
   `moonlander list extensions [--job <ref>]` if the job has any.
4. Agent template id if not explicitly chosen or detectable (`moonlander list agents`;
   default: detected from env, else `general`).
5. Use other models to create the project too and compare them? **Only ask if the
   selected agent template has `supports_subagents: true`** (e.g. OMP). This is a
   yes/no decision only; do **not** ask which models or the mode yet.

### Round 2 — only what remains for the selected job(s)

Before asking round 2, resolve the selected job(s) and query only their questions:

```bash
moonlander list questions --job Category/JobType [--job ...]
moonlander list extensions --job Category/JobType
```

Then ask:

6. Use the internet / research the topic before creating the project? (yes/no)
7. **Only if round 1 chose multi-model:** which models? Run them in parallel or one
   after the other (sequential)? If multi-model is off (or the agent template does not
   support subagents), do not ask these.
8. After the first iteration, quiz the user about the project more in-depth? (yes/no)
9. After the plan is created, run the `roast` skill to technically review `plan.md`?
   (yes/no). This is a selectable planning option; record it with `--roast yes|no`.
10. Job-specific questions **only from the `list questions` output for the selected
   job(s)**. Do not invent questions or copy questions from unselected jobs (for
   example, a Rust Developer must never be asked Web Frontend's framework/styling
   questions). Jobs may inherit from parent jobs; `list questions` returns the merged
   question set and omits questions already answered by job presets (e.g.
   `Rust-Backend-Developer` presets `language=rust`).
   - If a `multi` question `extensions` is present, ask it first. Its choices are the
     extension ids available to the job (inherited by child jobs). Ask the user to
     select any (or none), then pass `--answer extensions=id1,id2` (or
     `extensions=none`). Skip any later question whose answer is preset by a selected
     extension (e.g. `No-Testing` presets `testing`, `Lean-Testing` presets
     `formal_verification`), unless the user explicitly overrides it.
   - Pass all answers as `--answer key=value` (or `--answers-json`).
   - If the job is `none`, skip job-specific questions entirely.

## 2. Configure the initialized project

Run non-interactively with flags, from inside the initialized project:

```
moonlander configure --project . \
  --name "<project name>" --description "<text or file path>" \
  --research yes|no \
  --job Category/JobType [--job Category/JobType ...] \
  --multi-model yes --models "model-a,model-b" --mode parallel|sequential \
  --quiz yes|no \
  --roast yes|no \
  --answer extensions=lean-testing \
  --answer language=rust --answer testing=thorough --answer formal_verification=no --answer git_target=local
```

Omit `--multi-model` / `--models` / `--mode` when multi-model is off; they are rejected
for agent templates with `supports_subagents: false`. If the user answers round 1 with
multi-model off, do not ask which models or the mode.

`configure` updates the existing project in place: it renders the selected job under
`jobs/<Category>/<JobType>.md` (with a `## Project Answers` section; selected extension
steps/questions/presets are already merged), updates `README.md`, the agent guide, and
`.moonlander.json`, and adds `research.md` / `iterations/<model>.prompt.md` stubs when
requested. It preserves the existing rules file and project scripts.

To convert an existing MoonLander project to another agent template later, use the
`convert-agent` skill.

## 3. Execute the runbook (from `.moonlander.json`)

**Planning-only handoff.** MoonLander's job is to produce the plan and rules for the
worker agent. Never implement the target project here: no app source/config/package
files, no dependency installs, no build/test runs, no `git init`/commit/push inside the
generated project. Stop once the planning artifacts below exist.

- `research: true` → use web search / read on the topic; write `research.md` with sources.
  Separate facts from assumptions.
- Base draft first: write the base plan to `plan.md`. There is ONE project directory;
  never create per-model project dirs or re-run `new`/`configure` for models.
- `multi_model.enabled` → spawn subagents from `iterations/<model>.prompt.md`:
  - `parallel`: spawn all models at once; each reviews the base `plan.md` independently
    and writes ONLY `iterations/<model>.md` (no new project dirs, no edits to `plan.md`).
  - `sequential`: one at a time; each later model reads the base and earlier
    `iterations/*.md` and critiques/extends them.
  - Merge the best contributions into the single `plan.md`; fill `comparison.md`
    (criteria matrix: base vs each model) and `merge-report.md` (what each model added
    to the base, adopted/rejected + reason, what the primary agent changed).
- No multi-model → write `plan.md` following the job steps in `jobs/<Category>/<JobType>.md`.
- `quiz: true` → **only after the merge** (or the draft when no multi-model): write
  `questions.md` with in-depth questions about assumptions and ambiguities, drawing
  question ideas from `comparison.md` and each `iterations/<model>.md` (`## Open
  questions for the user`, `## Risks`, disagreements with the base). Ask the user,
  then fold the answers into `plan.md`.
- `roast: true` → after the plan is complete (and after the quiz when `quiz: true`),
  run the `roast` skill on `plan.md` and write `roast.md` with findings and user
  decisions. Do not modify `plan.md` unless the user accepts a finding and asks for
  the fix.
- Record job answers (`git_target`, `remote_url`, `testing`, `formal_verification`,
  `language`, `language_other`, ...) in `plan.md` and `rules.md` as instructions for the
  worker agent. Do NOT execute them in MoonLander: the worker agent does `git init` +
  commit/push, test scaffolding, Lean project setup and toolchain selection.
 - Never fabricate results; mark unverified claims as inference.
- After the planning handoff, the user can run the `roast` skill to technically review
  `plan.md`; roast records findings and user decisions in `roast.md`.
