# Getting started

## Requirements

- Python 3.11+ (stdlib only; no pip install needed)
- Optional: pytest to run MoonLander's own tests (`python -m pytest -q`)

Install the CLI with `uv` or `pipx`:

```bash
uv tool install git+https://github.com/Holdlang/MoonLander
# or
pipx install git+https://github.com/Holdlang/MoonLander
moonlander doctor
```

Or run scripts from the MoonLander repository root:

```bash
python scripts/moonlander.py doctor
```

`doctor` validates templates, placeholders, skills and scripts. Expected output:

```
OK: 5 agents, 20 jobs, 2 extensions, skills and scripts present
```

## Simple workflow (agent-driven)

Initialize an empty project directory with only the agent template name:

```bash
mkdir my-project && cd my-project
moonlander new --agent omp
```

This creates the agent configuration (`.omp/AGENTS.md`, `.omp/RULES.md`, `.omp/skills/`
including the `moonlander` skill), `scripts/`, `logs/`, `README.md`, and
`.moonlander.json` with `status: "initialized"` and `job: null`.

Open the directory in your agent and run the `moonlander` skill (OMP:
`/skill:moonlander`). The skill asks the project/job questions and runs
`moonlander configure --project .` to render the job file, update the rules/guide, and
create the planning stubs. Then use the `start` skill to execute the project.

The full `moonlander new --name ... --job ...` form below is still available for
non-interactive project creation.

## Interactive flow

In a terminal, `new` asks for anything not passed as a flag. It is split into two
rounds so questions are only asked when relevant:

**Round 1 — project, job, agent, and multi-model decision**

1. Project name
2. Simple description (text, or a path to a file to read from)
3. Job type(s) (`Category/JobType`, comma-separated, or `none`)
4. Agent template id (`--agent`, or detected from environment; default `general`)
5. Use other models too and compare them? (only if the selected agent template has
   `supports_subagents: true`, e.g. OMP; yes/no only — do not ask models/mode yet)

**Round 2 — only what remains**

6. Research the topic on the internet before creating the project? (yes/no)
7. **Only if round 1 chose multi-model:** which models? parallel or sequential?
   If multi-model is off, models/mode are not asked.
8. After the first iteration, quiz the user in-depth? (yes/no)
9. After the plan is created, run the roast skill to technically review it? (yes/no)
10. Job-specific questions **only from the selected job template(s)** (see
   [Job questions](job-questions.md)); parent jobs and multiple selected jobs are merged
   and preset answers are skipped. If the job has extensions, the first question is a
   numbered multi-select (`extensions`) listing the available extensions; enter
   numbers/ids, or blank for none. Questions from unselected jobs are never shown.

Agent template selection is not prompted: pass `--agent <id>`, or MoonLander detects it
from environment variables (`detect_env` in the template), else falls back to `general`.

If stdin hits EOF (for example a PTY inside an agent with no one answering), prompts
degrade to defaults instead of crashing. `--yes` disables prompts entirely.

## Non-interactive flow

Pass flags for everything you already know; remaining optional questions use defaults:

```bash
python scripts/moonlander.py new \
  --name "Demo App" --description "A demo application" \
  --job IT-Engineer/Software-Developer --agent omp \
  --research yes \
  --multi-model yes --models "model-a,model-b" --mode parallel \
  --quiz yes \
  --roast yes \
  --answer language=rust --answer testing=thorough \
  --answer formal_verification=no --answer git_target=local

# combine multiple job templates (repeat --job or use comma-separated refs)
python scripts/moonlander.py new \
  --name "Rust API" --description "A Rust API with review" \
  --agent omp \
  --job IT-Engineer/Rust-Developer --job IT-Engineer/Code-Reviewer

# select extensions for a job (Lean 4 verification, or turn testing off)
python scripts/moonlander.py new \
  --name "Rust Lean Service" --description "A Rust backend with Lean verification" \
  --agent omp \
  --job IT-Engineer/Rust-Developer --answer extensions=lean-testing

python scripts/moonlander.py new \
  --name "Rust Prototype" --description "A Rust prototype without automated tests" \
  --agent omp \
  --job IT-Engineer/Rust-Developer --answer extensions=no-testing
```

Without `--out`, projects are created in `projects/<slug>/` inside the MoonLander
directory (override with `--out <dir>`).

Description can be a file path (`--description ./brief.md` or
`--description-file ./brief.md`); `description_source` in the manifest records `file`.

## What gets generated

```
<out>/<slug>/
  README.md                     short synopsis + how to start (type `start`)
  .omp/AGENTS.md                rendered OMP agent template (agent-specific layout)
  .omp/RULES.md                 persistent rules for OMP (maintenance appends learned rules here)
  .omp/skills/moonlander/SKILL.md    OMP skill dir (configure an initialized project)
  .omp/skills/catalog/SKILL.md       OMP skill dir (list templates/jobs/extensions/questions)
  .omp/skills/start/SKILL.md         OMP skill dir (execute the existing plan/job)
  .omp/skills/roast/SKILL.md         OMP skill dir (technically review the plan -> roast.md)
  .omp/skills/maintenance/SKILL.md   OMP skill dir (log mining -> rules/skills)
  .omp/skills/import-job/SKILL.md    OMP skill dir (import jobs from external projects)
  .claude/CLAUDE.md             rendered Claude agent template (Claude Code memory file)
  .claude/rules/rules.md        persistent rules for Claude (loaded from `.claude/rules/`)
  .claude/skills/moonlander/SKILL.md    Claude skill dir (invoked as `/moonlander`; configures the project)
  .claude/skills/start/SKILL.md         Claude skill dir (invoked as `/start`; executes the plan/job)
  .claude/skills/roast/SKILL.md         Claude skill dir (invoked as `/roast`; technically reviews the plan)
  .claude/skills/maintenance/SKILL.md   Claude skill dir (invoked as `/maintenance`)
  .claude/skills/import-job/SKILL.md    Claude skill dir (invoked as `/import-job`)
  .hermes.md                    rendered Hermes context file
  .hermes/RULES.md              persistent rules for Hermes
  .hermes/skills/               Hermes skill dir (moonlander, catalog, start, roast, maintenance, import-job)
  AGENTS.md                     rendered OpenCode/general agent template
  .opencode/RULES.md            persistent rules for OpenCode
  .opencode/skills/             OpenCode skill dir (moonlander, catalog, start, roast, maintenance, import-job)
  rules.md                      persistent rules (general layout)
  jobs/<Category>/<JobType>.md  rendered job steps + `## Project Answers`
  skills/moonlander/SKILL.md    general skill dir (configure an initialized project)
  skills/catalog/SKILL.md       general skill dir (list templates/jobs/extensions/questions)
  skills/start/SKILL.md         general skill dir (execute the existing plan/job)
  skills/roast/SKILL.md         general skill dir (technically review the plan -> roast.md)
  skills/maintenance/SKILL.md   general skill dir (log mining -> rules/skills)
  skills/import-job/SKILL.md    general skill dir (import jobs from external agent projects)
  scripts/                      ml_common.py, ml_maintenance.py, ml_import_job.py
  logs/                         maintenance input
  .moonlander.json              manifest (answers, agent, job, layout, multi-model, quiz, roast, ...)
  research.md                   when --research yes
  iterations/<model>.prompt.md  when --multi-model yes
  comparison.md                 when --multi-model yes (criteria matrix: base vs models)
  merge-report.md               when --multi-model yes (what each model added to the base)
```

`<slug>` is the project name slugified (`Demo App` -> `demo-app`). The job's category
directory is created even for a new category. An existing non-empty target directory
requires `--force`.

The selected agent template drives the agent-specific layout: OMP writes `.omp/AGENTS.md`,
`.omp/RULES.md`, and `.omp/skills/`; Claude writes `.claude/CLAUDE.md`,
`.claude/rules/rules.md`, and `.claude/skills/`; Hermes writes `.hermes.md`,
`.hermes/RULES.md`, and `.hermes/skills/`; OpenCode writes `AGENTS.md`,
`.opencode/RULES.md`, and `.opencode/skills/`; general keeps `AGENTS.md`, `rules.md`,
and `skills/` at the project root. To add an agent layout to an existing project (for
example add `.omp/` to a project created with another agent), run:

```bash
python scripts/moonlander.py apply-agent --project <project-dir> --agent omp
```

Existing files are preserved unless `--force` is passed, and a missing rules file is
seeded from an existing root `rules.md` when present.

## After scaffolding: the runbook

`.moonlander.json` records every answer. The CLI prints the next steps; the
`skills/moonlander/SKILL.md` workflow tells the agent to execute them:

- **research=yes** — use web search / read, write findings + sources to `research.md`
- **multi_model.enabled** — one project directory only; models contribute to the same
  project, never scaffold their own:
  1. Base draft first: write the base plan to `plan.md`.
  2. Spawn one subagent per model using `iterations/<model>.prompt.md`:
     - `parallel`: all at once; each reviews the base `plan.md` independently and
       writes only `iterations/<model>.md`
     - `sequential`: one at a time; each later model reads the base and earlier
       `iterations/*.md` and critiques/extends them
  3. Merge the best contributions into the single `plan.md`; fill `comparison.md`
     (criteria matrix) and `merge-report.md` (what each model added to the base,
     adopted/rejected + reason, what you changed)
- **no multi-model** — write `plan.md` following the job steps
- **quiz=yes** — after the merge (or the draft when no multi-model) write `questions.md`,
  drawing question ideas from `comparison.md` and `iterations/*.md` (open questions,
  risks, disagreements), ask the user, fold answers into `plan.md`
- **roast=yes** — after the plan is complete (and after the quiz when enabled), run the
  `roast` skill on `plan.md`; write findings and user decisions to `roast.md` without
  changing `plan.md` unless the user accepts a finding and asks for the fix
- **job answers** — record them in `plan.md` and the project rules file (`rules.md` or
  `.omp/RULES.md` per agent layout) as worker-agent instructions:
  `git_target=local` -> `git init` + initial commit; `remote` -> add `remote_url`;
  `testing` -> test scaffolding to that depth; `formal_verification=yes` -> Lean project
  with stated invariants. Selected extensions are already merged into the generated job
  file and recorded in `job.extensions`. MoonLander stops at the plan/rules handoff; the
  worker agent executes these, not MoonLander.
- **extensions** — extension templates are optional add-ons attached through
  `<JobType>-Extensions.md`; they are not listed by `list jobs`. Use
  `moonlander list extensions [--job <ref>]` to inspect them.

## Using the skills

Point your agent at the skill docs:

- `skills/moonlander/SKILL.md` — create a project
- `skills/start/SKILL.md` — execute an already-planned generated project in any agent template
- `skills/roast/SKILL.md` — technically review the plan and record decisions in `roast.md`
- `skills/maintenance/SKILL.md` — learn rules/skills from logs
- `skills/import-job/SKILL.md` — import jobs from external agent projects

Generated projects already contain `start/`, `roast/`, `maintenance/`, and `import-job/` skills
plus the scripts they need in `<project>/scripts/`, so they run standalone.

## Running MoonLander's tests

```bash
python -m pytest -q
```
