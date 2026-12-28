# CLI reference

Entry point: `moonlander` (installed CLI via `uv`/`pipx`) or
`python scripts/moonlander.py` (Python 3.11+, stdlib only).

```
moonlander [--root <moonlander-dir>] <command> [options]
python scripts/moonlander.py [--root <moonlander-dir>] <command> [options]
```

`--root` overrides the MoonLander directory that templates/skills/scripts are read
from (default: the repo or installed package data).

Exit codes: `0` success, `2` error (invalid template/answer, existing target without
`--force`, missing required flag, ...); `doctor` exits `1` when validation fails.
Errors are printed to stderr.

## `new` — initialize an empty project or create a full project

Initialize an empty project for an agent template (the only parameter needed is the
agent template name):

```bash
moonlander new --agent omp
# or positional:
moonlander new omp
```

Run this inside an empty project directory (or pass `--out <dir>` as the target
directory). It creates the agent layout, rules, skills, scripts, logs, README, and
`.moonlander.json` with `status: "initialized"` and `job: null`. Then open the directory
in your agent and run the `moonlander` skill, which asks the questions and runs
`moonlander configure` in place.

Full project creation is still available when `--name` is provided:

```
python scripts/moonlander.py new
  --name <name>
  --description <text|file> | --description-file <file>
  [--research yes|no]
  [--multi-model yes|no] [--models a,b] [--mode parallel|sequential]
  [--quiz yes|no]
  [--roast yes|no]
  [--job Category/JobType ...]   # repeatable or comma-separated; or none
  [--agent <id>]
  [--answer KEY=VALUE ...] [--answers-json FILE|JSON]
  [--out <dir>]        # default: <MoonLander>/projects
  [--force]            # overwrite existing non-empty target directory
  [--yes]              # accept defaults for unanswered optional questions
```

| Flag | Question answered | Notes |
|------|-------------------|-------|
| `--name` | Project name | Required for full project creation; omit for empty init with `--agent` |
| `--description` | Description | Text, or a path to an existing file (read as description) |
| `--description-file` | Description | Always read from file |
| `--job` | Job type(s) | Repeatable or comma-separated `Category/JobType` / unique bare id; `none` disables. Multiple jobs merge into one effective job (later presets override earlier ones) |
| `--agent` | Agent template | Default: env detection, else `general` |
| `--research` | Research on the internet? | `yes`/`no`; writes `research.md` stub |
| `--multi-model` | Use other models too? | Only valid if agent template has `supports_subagents: true`; models add to the same project (`iterations/<model>.md`), merged into one `plan.md` + `comparison.md` + `merge-report.md` |
| `--models` | Which models? | Comma-separated; required with `--multi-model yes` |
| `--mode` | Parallel or sequential? | Default `parallel` |
| `--quiz` | In-depth quiz after iteration 1? | `yes`/`no`; runs AFTER the multi-model merge, using model iterations/comparison for question ideas |
| `--roast` | Run the roast skill after the plan is created? | `yes`/`no`; adds a runbook step to review `plan.md` and write `roast.md` after the plan/quiz |
| `--answer` | Job-specific questions | Repeatable `key=value`; see [Job questions](job-questions.md) |
| `--answers-json` | Job-specific questions | JSON file path or inline JSON object; flags override |
| `--out` | — | Full creation: parent directory for `<slug>/` (default: `<MoonLander>/projects`). Empty init (`new --agent <id>`): target project directory (default: current directory) |
| `--force` | — | Overwrite existing project dir |
| `--yes` | — | Non-interactive, use defaults |

Order of questions when prompting: name -> description -> job -> multi-model
(yes/no, only if the agent supports subagents) -> research -> models -> mode (only if
multi-model yes) -> quiz -> roast -> job-specific questions (the `extensions` multi-select comes
first when the selected job has extensions). This is two rounds: round 1 resolves
project/job/agent and the multi-model yes/no decision; round 2 asks only the remaining
questions for the selected job(s).

Output: the scaffolded tree (including `README.md` with the synopsis and start
instructions), `.moonlander.json`, and the runbook (next steps).
Agent-specific paths come from the selected template (`output`, `defaults.rules_file`,
`defaults.skills_dir`); OMP writes `.omp/AGENTS.md`, `.omp/RULES.md`, `.omp/skills/`,
Claude writes `.claude/CLAUDE.md`, `.claude/rules/rules.md`, `.claude/skills/`,
Hermes writes `.hermes.md`, `.hermes/RULES.md`, `.hermes/skills/`, OpenCode writes
`AGENTS.md`, `.opencode/RULES.md`, `.opencode/skills/`, and general writes
`AGENTS.md`, `rules.md`, `skills/`.

## `configure` — configure an initialized project in place

```
moonlander configure [--project <dir>]
  [--name <name>]
  [--description <text|file> | --description-file <file>]
  [--research yes|no]
  [--multi-model yes|no] [--models a,b] [--mode parallel|sequential]
  [--quiz yes|no]
  [--roast yes|no]
  [--job Category/JobType ...]
  [--agent <id>]
  [--answer KEY=VALUE ...] [--answers-json FILE|JSON]
  [--force] [--yes]
```

Configures a project created by `moonlander new --agent <id>`. It runs the same
questions as full `new` (job, multi-model, research, quiz, roast, job-specific answers) and
updates the existing directory: renders the job file, updates `README.md`, the agent
guide, and `.moonlander.json` (`status: "configured"`), adds `research.md` and
multi-model stubs when requested, and preserves the existing rules file and scripts.
The `moonlander` skill runs this command after collecting answers.

## `install` — install MoonLander skills into an agent

```
moonlander install
  [--agent <id>] [--scope project|user]
  [--project <dir>] [--skills-dir <dir>]
  [--skill NAME ...] [--link|--no-link] [--force] [--dry-run]
```

- `--agent` — agent template id (default: `settings.default_agent`, else env detection,
  else `general`)
- `--scope project` — install into the project directory (`--project`, default cwd)
  using `install.project_skills_dir` (or `defaults.skills_dir`)
- `--scope user` — install into the agent's `install.user_skills_dir` (for example
  `~/.claude/skills`, `~/.hermes/skills`, `~/.config/opencode/skills`,
  `~/.omp/agent/skills`)
- `--skills-dir` — explicit destination override
- `--skill` — install only the named skill (repeatable); default: repo-level skills
  (`moonlander`, `catalog`, `convert-agent`, `record-example`). Project-scoped skills
  (`start`, `roast`, `maintenance`, `import-job`) are copied by `new` and can be selected
  explicitly with `--skill`.
- `--link` — link skill directories instead of copying
- `--force` — replace existing skill directories
- `--dry-run` — print what would change without writing

`install` only installs skills; it does not render agent guides/rules, job files, or
project scripts. Use `new` to create a project or `apply-agent` to add an agent layout
to an existing project.

## `settings` — user install defaults

```
moonlander settings [--json]
moonlander settings --set KEY=VALUE [--set KEY=VALUE ...]
moonlander settings --reset
```

Settings are stored in `~/.moonlander/settings.json` (override with
`MOONLANDER_SETTINGS`). Keys: `default_agent`, `scope` (`project`/`user`), `link`
(`true`/`false`). `install` uses these defaults when flags are omitted.

## `apply-agent` — add/update an agent layout on an existing project

```
python scripts/moonlander.py apply-agent --project <project-dir> --agent <id> [--force]
```

- Applies the agent template layout to an existing MoonLander project (for example
  `--agent omp` adds `.omp/AGENTS.md`, `.omp/RULES.md`, `.omp/skills/` to a project
  created with another agent).
- Existing files are preserved unless `--force` is passed; the rules file is only
  created when missing (seeded from an existing root `rules.md` when present) and is
  never overwritten.
- Ensures `README.md`, the agent skills dir (`skills_dir`) with `start`, `roast`,
  `maintenance`, and `import-job` skills, `scripts/`, and `logs/` exist and updates `.moonlander.json`
  (`agent`, `agent_output`, `agent_supports_subagents`, `rules_file`, `skills_dir`).
- Other agent files (e.g. `CLAUDE.md`) are left untouched.

## `list` — inspect templates

```
python scripts/moonlander.py list agents
python scripts/moonlander.py list jobs
python scripts/moonlander.py list extensions [--job Category/JobType]
python scripts/moonlander.py list categories
python scripts/moonlander.py list questions --job Category/JobType
```

- `agents` — id, output file, `subagents`/`no-subagents`, detected env vars
- `jobs` — `Category/JobType`, name, description, optional `parent=<ref>` (extension
  templates are not listed here)
- `extensions` — extension templates (`Category/Name`, id, name, description); with
  `--job` shows only extensions available to that job (including inherited ones)
- `categories` — distinct job category directories
- `questions` — `--job` may be repeated/comma-separated; shows merged parent/multi-job
  questions (preset-answered questions omitted), including the `extensions` multi-select
  when available; question id, prompt, type, choices, default, `when`, `required`

## `import-job` — import from an external agent project

```
python scripts/moonlander.py import-job --from <dir>
  [--list] [--all] [--file <md>] [--name <id>] [--category <Cat>]
  [--into <project-dir>] [--force]
```

- `--list` — show discovered sources without importing
- `--name` — select a source by id (or override target id)
- `--file` — import one specific Markdown file
- `--all` — import every discovered source
- `--category` — override the target category directory
- `--into` — target project dir (writes `<into>/jobs/<Category>/<JobType>.md`);
  without it writes MoonLander `templates/jobs/<Category>/<JobType>.md`
- `--force` — overwrite existing target

See [Importing jobs](importing-jobs.md).

## `learn` — mine logs into rules/skills

```
python scripts/moonlander.py learn --project <project-dir>
  [--logs <dir>] [--min-count 2] [--json] [--apply ID|INDEX|all] [--dry-run] [--force]
```

- `--project` — project root (default `.`); logs default to `<project>/logs`
- `--min-count` — minimum occurrences to propose a candidate (default 2)
- `--json` — print candidates as JSON
- `--apply` — comma-separated candidate ids or 1-based indices, or `all`
- `--dry-run` — print proposals without modifying files
- `--force` — overwrite an existing learned skill file
- Interactive terminals without `--apply` prompt for a selection (EOF-safe)

See [Maintenance](maintenance.md).

## `doctor` — validate the installation

```
python scripts/moonlander.py doctor
```

Checks: agent templates parse and use only known placeholders; `general` exists; job
and extension categories/names match directories; job questions are valid; extension
mappings (`<Job>-Extensions.md`) resolve and match `extensions: true`; skills and
scripts exist; `templates/rules/base.md` exists. Prints `OK: ...` or `FAIL: ...` lines;
exit 1 on problems.

## Standalone scripts

The maintenance and import scripts can also be run directly (and are copied into
generated projects as `<project>/scripts/ml_maintenance.py` and `ml_import_job.py`):

```bash
python scripts/ml_maintenance.py learn --project . --apply 1
python scripts/ml_import_job.py import-job --from <dir> --list
```
