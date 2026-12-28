# Skills

MoonLander ships eight skills in `skills/`, each a `SKILL.md` an agent can read and
follow:

| Skill | Purpose | Copied into generated projects |
|-------|---------|--------------------------------|
| `moonlander` | Configure an initialized project and produce its plan/rules handoff | yes |
| `catalog` | List agent templates, job categories, jobs, extensions and questions | yes |
| `convert-agent` | Convert an existing MoonLander project to another agent template | no |
| `record-example` | Record a shareable Markdown walkthrough under `examples/` | no |
| `start` | Execute an already-planned generated project; produce the job deliverable | yes |
| `roast` | Technically roast the project plan, propose fixes, and record user decisions/overrides | yes |
| `maintenance` | Learn from logs; promote patterns to rules/skills | yes |
| `import-job` | Import job definitions from external agent projects | yes |

Skills are plain Markdown with `name` and `description` front-matter. The scripts stay
in `scripts/`; skill docs use the installed `moonlander` CLI (or
`python scripts/moonlander.py` from a checkout).

## Installing MoonLander skills

Install the CLI with `uv` or `pipx`, then install the skills into the agent you use:

```bash
uv tool install git+https://github.com/Holdlang/MoonLander
# or: pipx install git+https://github.com/Holdlang/MoonLander

moonlander install --agent omp --scope project
moonlander install --agent claude --scope user
moonlander install --agent hermes --scope user
moonlander install --agent opencode --scope project
```

Targets come from each agent template's `install:` metadata. Use `--skills-dir <dir>`
to override, `--link` to link instead of copy, and `--dry-run` to preview. Defaults
(`default_agent`, `scope`, `link`) are stored by `moonlander settings`.

Default `install` copies the repo-level skills (`moonlander`, `catalog`,
`convert-agent`, `record-example`). Generated projects copy `moonlander`, `catalog`,
and the project-scoped skills (`start`, `roast`, `maintenance`, `import-job`) into the
agent `skills_dir`; select project-only skills explicitly with `--skill` only when needed.
`install` does not create `.omp/AGENTS.md`, `.omp/RULES.md`, job files, or project
scripts — use `new` for an initialized project or `apply-agent` for an existing one.

## `skills/moonlander/SKILL.md`

The orchestrator an agent follows when asked to configure an initialized project:

0. **Check project state** — read `.moonlander.json`. If missing, initialize an empty
   directory with `moonlander new --agent <id>` (only the agent template name is
   needed). If `status` is `initialized` / `job` is null, configure it in place. If
   already configured, tell the user to use the `start` skill.
1. **Collect answers (two rounds)** — round 1: project name, description (text or
   file), job type(s), agent template, and the multi-model yes/no decision (only if the
   agent supports subagents; do not ask models/mode yet). Round 2: resolve the selected
   job(s) with `moonlander list questions --job ...` and ask only research, models/mode
   (only if round 1 chose multi-model), quiz, roast (yes/no), and those job-specific questions
   (including the `extensions` multi-select when available). Questions from unselected
   jobs are never shown.
2. **Configure in place** — run `moonlander configure --project . ...` with flags (not
   the interactive prompt) and `--answer key=value` for job answers. The selected agent
   template controls the agent layout (`output`, `defaults.rules_file`,
   `defaults.skills_dir`); OMP writes `.omp/AGENTS.md`, `.omp/RULES.md`, `.omp/skills/`.
   `configure` renders the job file, updates README/guide/manifest, preserves rules and
   scripts, and creates planning stubs. `apply-agent --project <dir> --agent <id>`
   applies an agent layout to an existing project.
3. **Execute the runbook** from `.moonlander.json`:
   - `research: true` -> web search / read, write `research.md` with sources
   - `multi_model.enabled` -> write the base `plan.md` first; spawn subagents per
     `iterations/<model>.prompt.md` (parallel = all at once, each reviewing the base
     independently; sequential = one after another, each reading the base and earlier
     `iterations/*.md`); models write only `iterations/<model>.md` (no new project
     dirs); merge into the single `plan.md` and fill `comparison.md` + `merge-report.md`
   - otherwise write `plan.md` following the job steps
   - `quiz: true` -> after the merge (or draft), write `questions.md` drawing question
     ideas from `comparison.md` and `iterations/*.md`, ask the user, fold answers into `plan.md`
   - `roast: true` -> after the plan (and quiz) is complete, run the `roast` skill on
     `plan.md` and write `roast.md`; do not edit `plan.md` unless the user accepts a
     finding and asks for the fix
   - record job answers (`git_target`, `testing`, `formal_verification`, `language`)
     in `plan.md`/`rules.md` for the worker agent; do not implement the project here
     (no app scaffold, dependency installs, builds/tests, or `git init`/commit)

## `skills/catalog/SKILL.md`

Lists what is available before creating a project:

```bash
moonlander list agents
moonlander list categories
moonlander list jobs
moonlander list extensions [--job Category/JobType]
moonlander list questions --job Category/JobType
```

Use the results for `new --agent <id>`, `new --job Category/JobType`,
`--answer extensions=...`, and `--answer key=value`. Extensions are not listed with
jobs; `list extensions` shows them separately. The skill tells the agent to run the
list commands instead of guessing template names.

## `skills/convert-agent/SKILL.md`

Converts an existing MoonLander project (one with `.moonlander.json`) to another agent
template layout, for example `omp` to `claude`:

1. Inspect the project manifest and list agent templates with
   `moonlander list agents`.
2. Run `moonlander apply-agent --project <dir> --agent <target>`.
   This writes the target agent guide, seeds the target rules file from the existing
   rules file, copies the project skills (`moonlander`, `catalog`, `start`, `roast`,
   `maintenance`, `import-job`) into the target `skills_dir`, copies scripts, and
   updates `.moonlander.json`.
3. Verify the new layout and that planning artifacts are untouched.
4. Offer optional cleanup of the old agent layout; delete old files only after user
   confirmation, preserving custom skills and agent-specific user configuration.
5. Warn if the target template has `supports_subagents: false` while the manifest has
   `multi_model.enabled: true`.
6. **Dry-run mode** (when requested): read the manifest and target template without
   running `apply-agent`, then report what would be created, skipped, copied, or
   updated (including old → new manifest values) under `## Dry run — no changes made`.
7. **Verbose mode** (when requested): print a `## Conversion summary` with the source
   and target agents, every file created/skipped/overwritten, rules migration, old →
   new `.moonlander.json` values, old-layout cleanup actions, planning artifacts
   confirmed untouched, warnings, and verification results.

Installed globally with `moonlander install`; it invokes the `moonlander` CLI (or
`python scripts/moonlander.py` from a checkout).

## `skills/record-example/SKILL.md`

Creates a shareable Markdown recording under `examples/<slug>/README.md` (with an
optional `images/` directory):

1. Recreate the project with the real MoonLander commands in a scratch directory under
   `temp/out/` (generated `projects/` stay gitignored).
2. Capture the exact flags, answers, command output, runbook steps, generated tree,
   and result excerpt/artifact.
3. Mark anything copied from an earlier run rather than rerun.
4. Add the example to `examples/README.md` and verify relative links.

The skill is repo-only because it documents the MoonLander repo itself. See
[examples/README.md](../examples/README.md) and
[The Raven](../examples/the-raven/README.md).

## `skills/start/SKILL.md`

Copied into every generated project and works with all agent templates. When the user
opens a generated project directory and says "start" (or invokes `/skill:start` in OMP,
`/start` in Claude), the skill:

1. Reads `.moonlander.json`, the agent guide, rules, job file, `plan.md` when present,
   and existing supporting artifacts.
2. Executes the job steps in `jobs/<Category>/<JobType>.md`, honoring job answers, rules,
   and `plan.md` decisions, then verifies and reports results.
3. Does not redo MoonLander planning (research, multi-model iterations, quiz); if
   `plan.md` is absent it uses the generated job file and project answers directly.

 ## `skills/roast/SKILL.md`

Copied into every generated project. It technically reviews the project plan and
records the outcome in `roast.md`:

1. Reads `.moonlander.json`, `plan.md` (authoritative), rules, the job file, research,
   and relevant repository files; if `plan.md` is missing it stops and asks for a plan.
2. Steel-mans the plan first, then audits requirements, architecture, data/state, API
   contracts, security, reliability, performance, testing, delivery, maintainability,
   and agent-executability. Findings are severity-tagged with location, impact,
   evidence, and a concrete fix (or a test/spike that settles the uncertainty).
3. Gives a verdict (`Sound`, `Sound with revisions`, `Rethink`, or `Not viable`).
4. Evaluates user decisions on technical merit: valid user reasoning or a valid
   alternative withdraws a finding; insufficient reasoning keeps it open. A user can
   still overrule, recorded as `Overruled by user — skill disagrees` with the user's
   reason and remaining risk.
5. Writes `roast.md` with findings, decision log, accepted plan changes, and open
   questions; appends a dated review round when the file already exists.

## `skills/maintenance/SKILL.md`

Copied into every generated project along with `scripts/ml_maintenance.py` and
`ml_common.py`. Workflow: put logs in `logs/`, run `learn`, review candidates with the
user, `--apply` the chosen ones. See [Maintenance](maintenance.md).

## `skills/import-job/SKILL.md`

Copied into every generated project along with `scripts/ml_import_job.py` and
`ml_common.py`. Workflow: `import-job --from <dir> --list`, then import with
`--name`/`--file`/`--all`, optionally `--into <project>` or `--category <Cat>`. See
[Importing jobs](importing-jobs.md).

## Installing skills locally in OMP

For this repo, project-local OMP skills live in `.omp/skills/` as junctions (or
symlinks) to the single source in `skills/`:

```
.omp/skills/moonlander     -> ../../skills/moonlander
.omp/skills/catalog        -> ../../skills/catalog
.omp/skills/convert-agent  -> ../../skills/convert-agent
.omp/skills/record-example -> ../../skills/record-example
.omp/skills/start          -> ../../skills/start
.omp/skills/roast          -> ../../skills/roast
.omp/skills/maintenance    -> ../../skills/maintenance
.omp/skills/import-job     -> ../../skills/import-job
```

`.omp/` is gitignored (local per-folder config), matching the machine convention.
Create the links on Windows without admin rights:

```python
import _winapi, os
for name in ("moonlander", "catalog", "convert-agent", "record-example", "start", "roast", "maintenance", "import-job"):
    _winapi.CreateJunction(
        os.path.abspath(os.path.join("skills", name)),
        os.path.abspath(os.path.join(".omp", "skills", name)),
    )
```

To make a skill available in every OMP session, use `moonlander install --agent omp
--scope user` (targets `~/.omp/agent/skills`), or link into `~/.agents/skills/<name>`.

## Generated project layout for skills

```
<project>/
  skills/
    start/SKILL.md
    roast/SKILL.md
    maintenance/SKILL.md
    import-job/SKILL.md
  scripts/
    ml_common.py
    ml_maintenance.py
    ml_import_job.py
  logs/
```

The copied scripts are self-contained: `python scripts/ml_maintenance.py learn --project .`
works in the generated project without MoonLander present.

OMP, Claude, Hermes, and OpenCode generated projects place these skills under their
agent-specific `skills_dir` (`.omp/skills`, `.claude/skills`, `.hermes/skills`,
`.opencode/skills`) instead of a root `skills/` directory.
