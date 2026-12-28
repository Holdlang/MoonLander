# Templates

Templates are Markdown files with a YAML-subset front-matter block between `---`
lines. The parser is minimal (no PyYAML dependency) and supports:

- `key: value` scalars (strings, `true`/`false`, integers)
- inline lists: `key: [a, b, "c, d"]`
- nested maps and lists of maps indented by two spaces
- quoted strings when the value contains special characters

See `templates/` for the shipped set and `scripts/ml_common.py` for the parser.

## Agent templates (`templates/agents/*.md`)

```markdown
---
id: omp
output: .omp/AGENTS.md      # agent guide path, relative to the generated project root
supports_subagents: true    # gates the multi-model questions
detect_env: OMP_AGENT_ID    # env var used for auto-detection (string or list)
defaults:
  rules_file: .omp/RULES.md # persistent rules path
  skills_dir: .omp/skills   # agent skills dir (default: skills)
---
# {{project_name}} — OMP Agent Guide
...
```

Selection order in `new`:

1. `--agent <id>` (must exist)
2. first template whose `detect_env` variable is set in the environment
3. `general.md` fallback

| Template | Agent guide | Rules | Skills dir | Subagents | Detects |
|----------|-------------|-------|------------|-----------|---------|
| `general.md` | `AGENTS.md` | `rules.md` | `skills/` | no | — |
| `omp.md` | `.omp/AGENTS.md` | `.omp/RULES.md` | `.omp/skills/` | yes | `OMP_AGENT_ID` |
| `claude.md` | `.claude/CLAUDE.md` | `.claude/rules/rules.md` | `.claude/skills/` | yes | `CLAUDECODE` |
| `hermes.md` | `.hermes.md` | `.hermes/RULES.md` | `.hermes/skills/` | yes | `HERMES_HOME` |
| `opencode.md` | `AGENTS.md` | `.opencode/RULES.md` | `.opencode/skills/` | yes | — |

Agent templates can also declare `install:` targets used by `moonlander install`:

```yaml
install:
  project_skills_dir: .omp/skills
  user_skills_dir: ~/.omp/agent/skills
```

`--scope project` uses `install.project_skills_dir` (fallback `defaults.skills_dir`);
`--scope user` uses `install.user_skills_dir`. `moonlander install` only installs
skills; `new` renders the agent guide, rules file, job file, and project scripts.

The selected agent template controls the generated project's agent-specific layout:
`output` is the agent guide path, `defaults.rules_file` is the persistent rules path,
and `defaults.skills_dir` is the agent skills directory (default `skills`). Skills are
copied only to that directory. For OMP this produces a proper `.omp/` directory
containing `AGENTS.md`, `RULES.md`, and `skills/` (moonlander + catalog + start + roast + maintenance + import-job); for
Claude it produces Claude Code's `.claude/` layout: `.claude/CLAUDE.md` (project
memory), `.claude/rules/rules.md` (rules loaded at session start from `.claude/rules/`),
and `.claude/skills/<name>/SKILL.md` (skills invoked as `/<name>` or auto-matched).
No layout duplicates a root `skills/` directory. Hermes uses `.hermes.md` as its
project context file plus `.hermes/skills/`; OpenCode uses root `AGENTS.md` plus
`.opencode/skills/`.

If `supports_subagents: false`, `--multi-model yes` is rejected and the multi-model
questions are never asked.

The rendered agent file includes the project description, job info, the
`{{job_answers_block}}` answers, and a reference to `{{rules_ref}}`.

To add an agent layout to an existing project (for example a project created with
`claude` that should also work with OMP), run:

```bash
python scripts/moonlander.py apply-agent --project <project-dir> --agent omp
```

Existing files are preserved unless `--force` is passed; the rules file is created only
when missing (seeded from an existing root `rules.md` when present) and is never
overwritten; `.moonlander.json` is updated.

## Job templates (`templates/jobs/<Category>/<JobType>.md`)

```markdown
---
id: rust-developer
category: IT-Engineer        # must match the parent directory
name: Rust Developer
description: One line for listing/discovery
parent: IT-Engineer/Software-Developer  # optional; Category/JobType or unique bare id
triggers: [rust, cargo, clippy]
requires_research: false
answers:                     # optional preset answers for inherited questions
  language: rust
questions:
  - id: rust_toolchain
    prompt: Rust toolchain?
    type: choice
    choices: [stable, nightly]
    default: stable
---
## Steps
1. ...
2. ...
```

- **Naming convention:** job template files are `Title-Case-Hyphen.md`
  (`Code-Reviewer.md`, `Rust-Backend-Developer.md`, `No-Testing.md`).
  - `id` is the lowercase hyphenated form (`code-reviewer`).
  - `name` is the file stem with hyphens replaced by spaces (`Code Reviewer`).
  - The canonical job reference is `Category/Title-Case-Hyphen` (the file stem);
    lookups are case-insensitive and also accept the `id`.
  - `doctor` enforces the filename, `id`, `name`, and category-directory match.
- **Category** is the parent directory name. `new` creates `jobs/<Category>/` in the
  generated project even when the category is new. `doctor` verifies the directory and
  front-matter `category` agree.
- **id** defaults to the lowercase form of the filename stem.
- **parent** links a job to a parent job (`Category/JobType` or a unique bare id). A
  job can have a chain of parents; `get_job` / `new` resolves root → … → selected and
  merges the chain into one effective job.
  - Steps are merged in root-to-child order and exact repeated steps are dropped.
  - Questions are inherited; a child question with the same `id` overrides the parent
    definition.
  - **answers** (job-level preset answers) are merged root-to-child, so child values
    override parent values. Preset answers fill inherited questions without asking and
    are validated against the merged question definitions. Explicit `--answer` values
    override presets.
  - Missing parents, parent cycles, unknown preset question ids and invalid `when`
    references are rejected by `doctor` and at load time.
- **questions** are optional; see [Job questions](job-questions.md).
- **extensions** — set `extensions: true` on a job that has optional extensions. The
  extension list lives in a separate sibling file `<JobType>-Extensions.md` so large
  extension sets do not bloat the job template:
  ```yaml
  ---
  job: IT-Engineer/Software-Developer
  extensions:
    - No-Testing
    - Lean-Testing
  ---
  ```
  Extension templates live flat under `templates/extensions/<Extension>.md` (no
  category subdirectory) and declare `kind: extension`. They use the same front-matter
  as jobs (steps, questions, `answers:` presets) but are **not** listed by
  `list jobs`/`list categories`; references are bare extension names such as
  `No-Testing` or `Lean-Testing`.
  Extensions are inherited by child jobs; `get_job` exposes the available set and a
  generated `extensions` question (`type: multi`) asks the user to select any at
  project creation. Selected extensions are merged into the job steps/questions/presets
  (`apply_extensions`), and `job.extensions` in `.moonlander.json` records them.
  `moonlander list extensions [--job <ref>]` lists extension templates separately.
- The merged job body is rendered into `jobs/<Category>/<JobType>.md`; parent metadata
  is flattened, and if the user answered questions a `## Project Answers` section is
  appended. `.moonlander.json` records the selected job (`id`, `type`, `ref`, `refs`,
  `parents`, `extensions`).

Shipped jobs:

| Category | Job | Example questions |
|----------|-----|-------------------|
| IT-Engineer | Software-Developer | extensions (multi-select), language, testing, formal verification (Lean), git local/remote |
| IT-Engineer | Rust-Developer | parent Software-Developer; language preset to rust; rust toolchain |
| IT-Engineer | Rust-Backend-Developer | parent Rust-Developer; backend framework, database |
| IT-Engineer | Game-Development | engine, target platform, testing, git |
| IT-Engineer | Web-Frontend | framework, styling, tests, git |
| IT-Engineer | Code-Reviewer | review target (whole-repo/path/diff), target path, base ref, focus, depth, optional spec, report format |
| IT-Engineer | Test-Engineer | scope, language, framework, test depth, coverage target, CI provider |
| IT-Engineer | Security-Auditor | audit target, path/diff ref, threat model, compliance, depth, report format |
| IT-Engineer | DevOps-Engineer | platform, cloud, CI provider, container, IaC tool, environment, observability |
| IT-Engineer | API-Designer | protocol, API style, auth, data store, versioning, spec format, examples |
| IT-Engineer | UI-UX-Designer | product type, platform, style, deliverables, accessibility, output format |
| IT-Engineer | Windows-Binary-Debugger | binary path (required), debugger, goal, git |
| Finance | Finance-Advisor | currency, horizon, risk, constraints |
| Creative-Writing | Short-Novel | genre, length (int), POV, tone |
| Creative-Writing | Character-Biography | genre, role, setting, depth, length, relationships/timeline/secrets |
| Documentation | Technical-Writer | audience, format, include examples (bool) |
| Business | Product-Manager | product stage, audience, deliverable, horizon, metrics, risks, market notes |
| Marketing | Content-Marketer | channel, audience, campaign goal, cadence, count, tone, SEO/CTA |
| Research | Literature-Reviewer | topic (required), scope, source types, citation style, depth, gaps |
| Research | Data-Analyst | data source, input path, analysis goal (required), tools, output format, audience |

Example chain: `IT-Engineer/Software-Developer` → `IT-Engineer/Rust-Developer` →
`IT-Engineer/Rust-Backend-Developer`. Selecting the last job merges all three step
lists (without repeated steps), inherits their questions, and applies the `language:
rust` preset so the language question is not asked.

### Extensions

Extensions are small optional job add-ons attached to a job through its
`<JobType>-Extensions.md` file. Shipped extensions:

| Extension | Attached to | Effect |
|-----------|-------------|--------|
| `Lean-Testing` | Software-Developer (inherited by Rust jobs) | `formal_verification=yes`; Lean 4 toolchain/Lake/proof steps |
| `No-Testing` | Software-Developer (inherited by Rust jobs) | `testing=none` (turn off automated testing) |

When a job has extensions, the job question set starts with a `multi` question
`extensions` whose choices are the available extension ids. Interactive `new` shows a
numbered multi-select; non-interactive use passes
`--answer extensions=lean-testing` (or `extensions=no-testing,lean-testing`, or
`extensions=none`). Selected extensions are merged into the effective job before
scaffolding. Extension presets fill/override inherited question presets unless the user
passes an explicit `--answer` for that question.

### Selecting multiple jobs

`new` accepts `--job` more than once (or a comma-separated list):

```bash
python scripts/moonlander.py new --name "Rust Lean" --description "..." --agent omp \
  --job IT-Engineer/Rust-Developer --answer extensions=lean-testing

python scripts/moonlander.py new --name "Rust Prototype" --description "..." --agent omp \
  --job IT-Engineer/Rust-Developer --answer extensions=no-testing
```

Selected jobs are resolved individually (including their parent chains) and merged into
one effective job:

- steps are merged in selection order; exact repeated steps are dropped
- questions are merged in selection order; a later question with the same `id`
  overrides an earlier definition
- `answers:` presets merge in selection order; later presets override earlier ones
- the generated job file is written under the first selected job's path; `.moonlander.json`
  records `job.refs` (selected jobs) and `job.parents` (unique parent chain refs)
- extensions are selected separately through the `extensions` question (not as extra
  `--job` refs); see [Extensions](#extensions) above

## Rules seed (`templates/rules/base.md`)

Rendered to the project's rules file (`defaults.rules_file` in the agent template;
for OMP this is `.omp/RULES.md`, default `rules.md`). Maintenance appends learned rules
under `## Learned Rules` and uses the manifest's `rules_file` / `skills_dir` paths.

## Placeholders

| Placeholder | Value |
|-------------|-------|
| `{{project_name}}` | Project name as given |
| `{{project_slug}}` | Slugified project name |
| `{{project_description}}` | Description text |
| `{{date}}` | Creation date (ISO) |
| `{{agent_id}}` | Selected agent template id |
| `{{agent_output}}` | Agent guide path (`AGENTS.md`, `CLAUDE.md`, `.omp/AGENTS.md`, ...) |
| `{{skills_dir}}` | Agent skills directory (`skills`, `.omp/skills`, ...) |
| `{{job_id}}`, `{{job_type}}`, `{{job_name}}`, `{{job_category}}` | Selected job (`job_type` is the Title-Case-Hyphen file stem, or `none`) |
| `{{rules_ref}}` | Rules file path (`rules.md`, `.omp/RULES.md`, ...) |
| `{{job_answers_block}}` | Rendered `## Project Answers` block (empty if none) |
| `{{project_state}}` | Empty for configured projects; initialization instructions for empty projects |
| `{{job_steps_line}}` | Job file path line, or a hint to run the `moonlander` skill when no job is set |

Unknown placeholders are a hard error (`TemplateError`) — no silent blanks.
`python scripts/moonlander.py doctor` checks all templates against this set.

## Adding a template

1. Agent: add `templates/agents/<id>.md` with `id`, `output`, `supports_subagents`,
   optional `detect_env`, and optional `defaults.rules_file` / `defaults.skills_dir`.
2. Job: add `templates/jobs/<Category>/<JobName>.md` with front-matter and steps.
3. Extension: add `templates/extensions/<Name>.md` with `kind: extension`,
   then list it in the parent job's `<JobName>-Extensions.md` and set
   `extensions: true` on the job.
4. Run `python scripts/moonlander.py doctor` and `list jobs` / `list extensions` /
   `list questions --job ...`.
