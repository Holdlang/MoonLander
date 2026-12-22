# MoonLander

Template-driven LLM Agent Project Creator. A skill set that generates an agent-specific
project layout (for OMP: `.omp/AGENTS.md`, `.omp/RULES.md`, `.omp/skills/`; for Claude:
`.claude/CLAUDE.md`, `.claude/rules/rules.md`, `.claude/skills/`; for Hermes:
`.hermes.md`, `.hermes/RULES.md`, `.hermes/skills/`; for OpenCode: `AGENTS.md`,
`.opencode/RULES.md`, `.opencode/skills/`; for general: `AGENTS.md`, `rules.md`,
`skills/`), a category-organized job definition for a new project, and a planning
handoff for the worker agent.

> **AI-assisted, human-directed.** MoonLander is built with AI assistance under human
> direction: the design, requirements, review, and final decisions are human-driven,
> while much of the code and documentation was drafted with AI and checked by the
> maintainer.

See `docs/` for user documentation ([docs/README.md](docs/README.md)) and `PLAN.md` for
the design and status.

```
templates/agents/   per-agent md templates (general.md fallback, omp.md, claude.md, hermes.md, opencode.md)
templates/jobs/     <Category>/<JobType>.md job step templates (+ job-specific questions)
templates/extensions/ <Name>.md optional job extensions (flat, not listed as jobs)
templates/rules/    base rules.md seed
skills/             MoonLander skill set (moonlander, catalog, convert-agent, record-example, start, maintenance, import-job)
examples/           recorded Markdown walkthroughs shared in git (optional images/)
scripts/            released Python scripts (stdlib only, Python 3.11+)
projects/           default output directory for created projects (contents ignored)
temp/               local scratch, release checklist, and generated experiments (ignored)
tests/              pytest
```

## Requirements

- Python 3.11+ (stdlib only; no pip install needed)
- Optional: pytest to run MoonLander's own tests (`python -m pytest -q`)

Don't have Python installed? Just ask your agent to install Python for you. For example:

> "Install Python 3.11 or newer for this project and verify it with `python --version`."

## Install

Install the `moonlander` CLI from the GitHub repository:

```bash
# uv
uv tool install git+https://github.com/Holdlang/MoonLander

# pipx
pipx install git+https://github.com/Holdlang/MoonLander
```

Or install from a local checkout:

```bash
uv tool install .
# or
pipx install .
```

Verify the CLI:

```bash
moonlander doctor
```

Then install MoonLander's skills into the agent you use:

```bash
moonlander install --agent omp --scope project
moonlander install --agent claude --scope user
moonlander install --agent hermes --scope user
moonlander install --agent opencode --scope project
```

`--scope project` installs into the current project (or `--project <dir>`); `--scope
user` installs into the agent's user skill directory. Use `--skills-dir <dir>` to
override the target, `--link` to link instead of copy, and `--dry-run` to preview.
Defaults can be saved with `moonlander settings --set default_agent=claude --set
scope=user`.

`install` installs MoonLander's repo-level skills (`moonlander`, `catalog`,
`convert-agent`, `record-example`). It does **not** create a project.

To initialize an empty project directory, run `new` with only the agent template name:

```bash
mkdir kanban && cd kanban
moonlander new --agent omp
```

That creates the agent configuration (for OMP: `.omp/AGENTS.md`, `.omp/RULES.md`,
`.omp/skills/` including the `moonlander` skill), `scripts/`, `logs/`, `README.md`, and
`.moonlander.json` with `status: "initialized"`. Open the directory in your agent and
run the `moonlander` skill; it asks the project/job questions and configures the project
in place with `moonlander configure`.

## Quick start (skills)

MoonLander is driven by its skills — invoke them in your agent (or ask in natural
language); the skills call the Python scripts for you.

- **`moonlander`** — configure an initialized project and produce its plan/rules handoff
  for the worker agent. First run `moonlander new --agent <id>` in an empty directory,
  then open it in your agent and ask *"Use the moonlander skill to create a project"*.
  The skill asks the project/job questions (name, description, job type, research,
  multi-model, quiz, job-specific questions) and runs `moonlander configure` in place.
- **`catalog`** — inspect what is available before creating a project: ask *"Use the
  catalog skill to list jobs / agents / categories / extensions"* or *"list questions for
  IT-Engineer/Software-Developer"*.
- **`convert-agent`** — convert an existing MoonLander project to another agent template
  (e.g. `omp` to `claude`): ask *"Use the convert-agent skill to convert
  `<project-dir>` to claude"*. It applies the target layout, seeds the target rules file
  from the existing rules, copies the agent skills, and updates `.moonlander.json`; old
  layout cleanup is optional and only after confirmation.
- **`record-example`** — record a shareable Markdown walkthrough of using MoonLander
  under `examples/<slug>/README.md` (with optional images): ask *"Use the
  record-example skill to record `<project>`"*. See [examples/README.md](examples/README.md).
- **`start`** — execute an already-planned generated project in any agent template: open
  the project directory and say *"start"* (or use `/skill:start` in OMP, `/start` in
  Claude). It reads `.moonlander.json`, rules, the job file, and `plan.md` if present,
  then produces the project deliverable without redoing planning.
- **`import-job`** — import a job definition from an external agent project directory:
  ask *"Use the import-job skill to import from `<external-dir>`"*.
- **`maintenance`** — mine logs for repeated corrections/errors/fixes and promote them
  into the project rules file or a new skill: ask *"Use the maintenance skill on
  `<project-dir>`"*.

To add another agent's layout to an existing project, use the `convert-agent` skill
(`apply-agent --project <dir> --agent <id>` under the hood).

Created projects go to `projects/<slug>/` by default. Direct CLI flags for every skill
action are documented in [docs/cli-reference.md](docs/cli-reference.md).

## Generated project

The layout below is an example for the **`omp` agent template**
([omp homepage](https://omp.sh)): it uses `.omp/AGENTS.md`, `.omp/RULES.md`, and
`.omp/skills/`. The `claude` template uses Claude Code's `.claude/` directory
(`.claude/CLAUDE.md`, `.claude/rules/rules.md`, `.claude/skills/`), `hermes` uses
`.hermes.md`, `.hermes/RULES.md`, and `.hermes/skills/`, `opencode` uses `AGENTS.md`,
`.opencode/RULES.md`, and `.opencode/skills/`, and `general` uses `AGENTS.md`,
`rules.md`, and `skills/` at the project root.

```
<out>/<slug>/
  README.md                     short synopsis + how to start (type `start`)
  .omp/AGENTS.md | .claude/CLAUDE.md | AGENTS.md   rendered agent template (agent layout)
  .omp/RULES.md | .claude/rules/rules.md | rules.md persistent rules (agent layout)
  .omp/skills/ | .claude/skills/ | skills/         moonlander + catalog + start + maintenance + import-job skills
  jobs/<Category>/<JobType>.md  rendered job steps + `## Project Answers`
  scripts/                      ml_common.py, ml_maintenance.py, ml_import_job.py
  logs/                         maintenance input
  .moonlander.json              manifest (answers, agent, layout, job, multi-model, quiz, ...)
  research.md                   when --research yes
  iterations/<model>.prompt.md  when --multi-model yes (parallel|sequential)
  comparison.md, merge-report.md  when --multi-model yes (single merged plan)
```

An initialized-but-not-yet-configured project (from `moonlander new --agent <id>`) has
the agent layout, `README.md`, `scripts/`, `logs/`, and `.moonlander.json` with
`status: "initialized"` and `job: null`. It has no `jobs/` or `plan.md` until the
`moonlander` skill runs `moonlander configure`.

The selected agent template controls the layout: OMP uses `.omp/AGENTS.md`,
`.omp/RULES.md`, and `.omp/skills/`; Claude uses `.claude/CLAUDE.md`,
`.claude/rules/rules.md`, and `.claude/skills/`; Hermes uses `.hermes.md`,
`.hermes/RULES.md`, and `.hermes/skills/`; OpenCode uses `AGENTS.md`,
`.opencode/RULES.md`, and `.opencode/skills/`; general uses the project root. Use
`apply-agent` to add another agent's layout to an existing project.

Job-specific questions come from the job template's `questions:` front-matter
(`text` / `choice` / `bool` / `int`, optional `default`, `required`, `when: "key=value"`).
Jobs can also declare a `parent:` job and `answers:` presets: selecting a child merges
the parent chain into one job (deduplicated steps, inherited questions) and preset
answers fill inherited questions without asking. Example:
`Software-Developer` → `Rust-Developer` → `Rust-Backend-Developer` presets
`language=rust`.

Pass `--job` more than once (or comma-separated) to combine jobs for one project.
Multiple jobs merge steps/questions in selection order and later presets override
earlier ones.

Jobs can declare optional **extensions** (`extensions: true` plus a separate
`<JobType>-Extensions.md` mapping file); extension templates live under
`templates/extensions/` and are never listed by `list jobs`. When a job has extensions
(including extensions inherited from parent jobs), `new` asks a multi-select
`extensions` question; select with `--answer extensions=lean-testing` or
`--answer extensions=no-testing,lean-testing`, or interactively by numbers/ids. Selected
extension steps, questions and presets are merged into the effective job. Example:

```bash
python scripts/moonlander.py new --name "Rust Lean" --description "..." \
  --job IT-Engineer/Rust-Developer --answer extensions=lean-testing
```

Inspect them with `moonlander list extensions` (or `list extensions --job <ref>`).
Answers are passed with `--answer key=value` (repeatable) or `--answers-json FILE|JSON`,
or prompted interactively.

## Why MoonLander exists

There are many talented people who have created and published their agent workflows,
but in my opinion they are sometimes too specialized.

AI, LLMs, and agents are all changing rapidly. So I wanted to create a simple skill
set that is usable to create, modify, or update projects depending on the user's needs
and the changing ecosystem we work in. Another thing is that most of the released
skill sets are only for IT, and there are many other types of projects where agentic
workflows can be used.

In my opinion, a successful project that is not too token-hungry starts with a proper
plan. This plan needs to be properly written and structured so the agent can follow it.

This is how the idea of a data-driven project generator was born.

I will slowly add new templates to the project as I have a need for them, and the
community can extend it too.

You can download, fork, or change this project freely. I will be happy to hear back
from anyone who was able to use it for something cool or made their work easier.

## Documentation

- [docs/README.md](docs/README.md) — index
- [docs/getting-started.md](docs/getting-started.md) — first project, generated tree, runbook
- [docs/templates.md](docs/templates.md) — agent/job/rules templates, placeholders
- [docs/job-questions.md](docs/job-questions.md) — job-specific questions and conditionals
- [docs/cli-reference.md](docs/cli-reference.md) — commands and flags (`new`, `install`, `settings`, ...)
- [docs/skills.md](docs/skills.md) — moonlander, catalog, convert-agent, maintenance, import-job skills
- [docs/maintenance.md](docs/maintenance.md) — log mining into rules/skills
- [docs/importing-jobs.md](docs/importing-jobs.md) — importing jobs from external projects
- [examples/README.md](examples/README.md) — recorded MoonLander walkthroughs
  (first example: [The Raven](examples/the-raven/README.md))

## Tests

```bash
python -m pytest -q
```

## License

MIT — see [LICENSE](LICENSE).
