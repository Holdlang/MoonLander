# MoonLander — Plan

Template-driven LLM Agent Project Creator. A skill set that generates, for a target
project: an agent rules file (`AGENTS.md` / `CLAUDE.md` / …), a `rules.md`, a skill set
(maintenance + import-job), and one or more category-organized job definitions.

Python 3.11+, stdlib only for the generator core (PyYAML-free frontmatter parser; tests use pytest).

## 1. Repository layout

```
MoonLander/
  templates/
    agents/                 # one md per agent; general.md is the fallback
      general.md            # default: AGENTS.md + rules.md + skills/, no subagents
      omp.md                # .omp/AGENTS.md + .omp/RULES.md + .omp/skills/, subagents allowed
      claude.md             # .claude/CLAUDE.md + .claude/rules/rules.md + .claude/skills/, subagents allowed
    jobs/
      <Category>/           # category dir IS the category: Finance/, IT-Engineer/, Documentation/, ...
        <JobType>.md        # front-matter + numbered steps
    rules/
      base.md               # seed rules.md for generated projects
  skills/                   # MoonLander's own skill set (SKILL.md per skill)
    moonlander/SKILL.md     # orchestrator: question flow -> scaffold -> research -> draft -> compare -> quiz
    catalog/SKILL.md        # list agents, job categories, jobs and their questions
    convert-agent/SKILL.md  # convert a project to another agent template
    start/SKILL.md          # copied into every generated project (start/resume project)
    roast/SKILL.md          # copied into every generated project (technical plan review)
    maintenance/SKILL.md    # copied into every generated project
    import-job/SKILL.md     # copied into every generated project (also usable by MoonLander itself)
  scripts/                  # RELEASED scripts: shipped with the skill, copied where needed
    moonlander.py           # CLI entry: new | apply-agent | import-job | learn | list | doctor
    ml_common.py            # frontmatter parse, slugify, path helpers, placeholder render
    ml_templates.py         # template discovery, agent detection/selection, job lookup
    ml_questions.py         # interactive prompt flow + non-interactive flag mapping
    ml_scaffold.py          # writes generated project tree
    ml_maintenance.py       # log mining -> rule/skill candidates -> promote
    ml_import_job.py        # import job-type skill from an external agent project dir
  projects/                 # default output for created projects (contents ignored, .gitkeep tracked)
  temp/
    scripts/                # tracked: dev-time/bootstrap scripts used to build MoonLander itself
    out/                    # ignored: scratch generated projects, experiments
  tests/                    # pytest
  PLAN.md
```

- `scripts/` = released, stable, tested. `temp/` = local scratch, never shipped.
- `projects/` = default `--out` for `new`; generated projects are ignored by git
  (except `.gitkeep`).
- `.gitignore`: `temp/`, `projects/*` except `projects/.gitkeep`,
  `__pycache__/`, `.pytest_cache/`.

## 2. Template format

Every md template starts with YAML-ish front-matter between `---` lines (parsed by
`ml_common.parse_frontmatter`, simple `key: value` + inline lists + indented lists).

### Agent template (`templates/agents/*.md`)
```
---
id: omp
output: .omp/AGENTS.md      # agent guide path, relative to the generated project root
supports_subagents: true    # gates the multi-model questions
detect_env: OMP_AGENT_ID    # env var set by this agent, used for auto-detection
defaults:
  rules_file: .omp/RULES.md # persistent rules path
  skills_dir: .omp/skills   # agent skills dir (default: skills)
---
# Agent: OMP
...quirks, tool conventions, subagent syntax, do/don't...
{{project_name}} / {{project_description}} / {{job_name}} / {{job_category}} / {{rules_ref}} / {{agent_output}} / {{skills_dir}}
```
Agent template paths drive the generated layout. `apply-agent --project <dir> --agent <id>`
applies an agent layout (e.g. `.omp/` for OMP) to an existing project.
Selection order: `--agent <id>` → `templates/agents/<id>.md`; else first template whose
`detect_env` is set; else `general.md`.

### Job template (`templates/jobs/<Category>/<JobType>.md`)
```
---
id: software-developer
category: IT-Engineer        # must match the parent directory
name: Software Developer
description: One line for listing/discovery
triggers: [develop, implement, code]
requires_research: false     # hint only; user answer wins
questions:
  - id: language
    prompt: Primary programming language?
    type: choice              # text | choice | bool | int
    choices: [python, rust, typescript, other]
    default: python
  - id: language_other
    prompt: Which language (since you picked other)?
    type: text
    default: ""
    when: "language=other"    # asked only when the condition holds
  - id: formal_verification
    prompt: Want formal verification (Lean)?
    type: bool
    default: no
  - id: git_target
    prompt: Add to local or remote git repository?
    type: choice
    choices: [local, remote, none]
    default: local
  - id: remote_url
    prompt: Remote git repository URL?
    type: text
    default: ""
    required: false
    when: "git_target=remote"
---
## Steps
1. ...
2. ...
```
Category is the directory name; `new` creates `jobs/<Category>/` in the target project
even when the category is new. `ml_templates.list_jobs()` returns `(category, id, path)`.

### Job-specific questions
- Declared in the job template's `questions:` list; asked during `new` after the project
  questions (interactive), or supplied with repeatable `--answer key=value` /
  `--answers-json FILE|JSON`. Defaults apply when non-interactive (`--yes`, no TTY, EOF).
- `type`: `text` | `choice` | `bool` (stored as `yes`/`no`) | `int`. `choice` answers are
  validated case-insensitively and canonicalized; `int` validated.
- `when: "key=value"` / `"key!=value"` skips a question unless the referenced answer
  matches. Skipped questions and their provided answers are omitted.
- `required: true` with no default → error naming the missing `--answer` when
  non-interactive.
- Answers land in `.moonlander.json` (`job_answers`), are rendered into the generated
  job md under `## Project Answers`, and fill `{{job_answers_block}}` in agent templates.
- The runbook and `skills/moonlander/SKILL.md` record them in the plan/rules as
  instructions for the worker agent (`git_target=local` → `git init`; `remote` → add
  `remote_url`; testing depth; Lean). MoonLander never implements the generated project.
- `python scripts/moonlander.py list questions --job Category/JobType` prints them.

### Placeholders
`{{project_name}}`, `{{project_slug}}`, `{{project_description}}`, `{{date}}`,
`{{agent_id}}`, `{{job_name}}`, `{{job_category}}`, `{{job_id}}`,
`{{rules_ref}}`, `{{job_answers_block}}`. Unknown placeholder → hard error (no silent blanks).

## 3. Question flow (`new`)

Order, each skipped if given via flag:

| # | Question | Flag |
|---|----------|------|
| 1 | Project name | `--name` |
| 2 | Description (text, or path to existing file → read contents) | `--description` / `--description-file` |
| 3 | Research the topic on the internet first? | `--research yes\|no` |
| 4 | Use other models too and compare? — asked ONLY if the selected agent template has `supports_subagents: true` | `--multi-model yes\|no` |
| 5 | Which models? (comma list) — only if #4 yes | `--models a,b` |
| 6 | Parallel or sequential? — only if #4 yes (sequential passes each model the previous outputs) | `--mode parallel\|sequential` |
| 7 | After the first iteration, quiz you more in-depth? | `--quiz yes\|no` |
| 8 | After the plan is created, run the roast skill? | `--roast yes\|no` |
| 9 | Job type (category/job id, or `none` for now) | `--job Category/JobType` |
| 10 | Agent template id | `--agent` |
| 11 | Job-specific questions from the job template (see §2) | `--answer key=value`, `--answers-json` |

Non-interactive when all needed answers are flagged; `--yes` accepts defaults for the
rest. If stdin is a TTY with no input (EOF, e.g. inside an agent), prompts fall back to
defaults instead of crashing. Manifest `.moonlander.json` records all answers.

## 4. Generated project tree

`<out>` defaults to `<MoonLander>/projects` (override with `--out <dir>`).

```
<out>/<slug>/
  .omp/AGENTS.md              # OMP agent layout: rendered agent template
  .omp/RULES.md               # OMP rules file; maintenance appends here (or to .omp/skills)
  .omp/skills/
    start/SKILL.md            # OMP skill dir (skills_dir)
    roast/SKILL.md
    maintenance/SKILL.md
    import-job/SKILL.md
  .claude/CLAUDE.md           # Claude layout: project memory file
  .claude/rules/rules.md      # Claude rules (loaded from .claude/rules/)
  .claude/skills/
    start/SKILL.md            # Claude skill dir (skills_dir)
    roast/SKILL.md
    maintenance/SKILL.md
    import-job/SKILL.md
  AGENTS.md                   # general layout: rendered agent template
  rules.md                    # general rules file
  jobs/<Category>/<JobType>.md# rendered job steps (category dir created)
  skills/
    start/SKILL.md            # general skill dir (skills_dir)
    roast/SKILL.md
    maintenance/SKILL.md
    import-job/SKILL.md
  scripts/                    # copied ml_common.py, ml_maintenance.py, ml_import_job.py
  .moonlander.json            # includes agent_output, rules_file, skills_dir
  research.md                 # created when research=yes (agent fills via web_search)
  plan.md                     # base draft, then the single merged plan (agent-authored)
  iterations/<model>.md       # per-model contributions when multi-model=yes (no project dirs)
  comparison.md               # criteria matrix: base vs each model
  merge-report.md             # what each model added to the base; adopted/rejected; what changed
  questions.md                # quiz after the merge (when quiz=yes), ideas from iterations/comparison; answers folded into plan.md
  roast.md                    # technical plan review after plan/quiz (when roast=yes)
  logs/                       # maintenance mining input (agent transcripts / notes)
```

## 5. What scripts do vs. what the agent does

Scripts are deterministic only (no API keys, no network):
- `ml_scaffold` renders templates, creates dirs, writes manifest, prints the next-step
  runbook (`research` / `draft` / `spawn subagents` / `quiz` / `roast` prompts) to stdout.
- LLM work (research, drafting, multi-model spawn, comparison, quiz) is driven by
  `skills/moonlander/SKILL.md`, which reads the manifest/runbook and uses the host
  agent's own tools. Multi-model spawning uses the agent's subagent mechanism; the
  primary agent writes the base `plan.md` first, each model writes only
  `iterations/<model>.md` (never a project dir), and the primary agent merges the best
  contributions into the single `plan.md`, `comparison.md`, and `merge-report.md`.
- If `supports_subagents: false`, questions 4–6 are never asked and `--multi-model yes`
  is rejected with an error.

## 6. Maintenance skills (copied into every generated project)

`skills/maintenance/SKILL.md` + `scripts/ml_maintenance.py`:
- `learn --project <dir> [--logs <dir>]` scans logs/transcripts for repeated patterns:
  - same user correction ≥2× (normalized text similarity),
  - repeated failure → fix command pairs,
  - repeated tool-error strings.
- Outputs candidates: `{pattern, count, evidence[], suggested_target: rule|skill, suggested_text}`.
- `--apply <id>` appends a rule to the manifest's `rules_file` or creates
  `<skills_dir>/<slug>/SKILL.md` (defaults `rules.md` / `skills`); `--dry-run` prints
  proposals. Interactive: numbered list, user selects.

`skills/import-job/SKILL.md` + `scripts/ml_import_job.py`:
- `import-job --from <external-agent-project-dir> [--category <Cat>] [--name <id>]`
- Detects job definitions in the source: `jobs/<Category>/*.md`, `skills/*/SKILL.md`
  with job front-matter, or explicit `--file`.
- Normalizes to MoonLander front-matter (fills category/name/description from source or
  flags), copies to `templates/jobs/<Category>/<id>.md` (for MoonLander itself) or into
  `<project>/jobs/<Category>/<id>.md` with `--into <project>`. Refuses overwrite unless
  `--force`. Preserves the original body verbatim.

## 7. Implementation status (complete)

1. Repo bootstrap: git init, skeleton, `.gitignore`, this plan. ✓
2. `ml_common.py`, `ml_templates.py`, `ml_questions.py`, `ml_scaffold.py`, `moonlander.py new`. ✓
3. Seed templates: `agents/{general,omp,claude}.md`, `rules/base.md`, jobs in
   `IT-Engineer/` (Software-Developer, Game-Development, Web-Frontend, Windows-Binary-Debugger),
   `Finance/Finance-Advisor`, `Writing/Short-Novel`, `Documentation/Technical-Writer`. ✓
4. `skills/{moonlander,maintenance,import-job}/SKILL.md`. ✓
5. `ml_maintenance.py`, `ml_import_job.py`, `moonlander.py learn|import-job|list|doctor`. ✓
6. `tests/` (pytest, 70 tests): front-matter roundtrip, render errors, agent detection/fallback,
   subagent gating, job-specific questions (choice/bool/int/conditional/required/interactive/EOF),
   category dir creation, description-from-file, import-job normalization/overwrite guard,
   maintenance candidate detection + apply, CLI subprocess + standalone copied script. ✓
7. Release pass: README + plan updated; no `temp/scripts` items needed. ✓

## 8. Non-goals / decisions
- No network calls in scripts; research is agent-executed.
- No model SDKs; multi-model is host-agent subagents.
- YAML front-matter parser is intentionally minimal (no dependency on PyYAML).
- `temp/` is local scratch and is ignored entirely.
- Generated projects receive copies of `skills/{start,roast,maintenance,import-job}/SKILL.md`
  and the scripts they need in `<project>/scripts/` (`ml_common.py`, `ml_maintenance.py`,
  `ml_import_job.py`), so start/maintenance/import run standalone.
- `general.md` has `supports_subagents: false`; `omp.md`/`claude.md` have `true`.
