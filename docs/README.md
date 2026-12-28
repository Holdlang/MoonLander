# MoonLander documentation

MoonLander is a template-driven LLM agent project creator. It is a skill set plus a
small Python CLI that scaffolds a new agent project: agent rules file, `rules.md`,
skills, a category-organized job definition, and an execution runbook.

## Requirements

- Python 3.11+ (stdlib only; no pip install needed to run the scripts)
- Optional: `uv` or `pipx` to install the `moonlander` CLI
  (`uv tool install git+https://github.com/Holdlang/MoonLander` or
  `pipx install git+https://github.com/Holdlang/MoonLander`)
- Optional: pytest to run MoonLander's own tests (`python -m pytest -q`)

## Guides

| Doc | What it covers |
|-----|----------------|
| [Getting started](getting-started.md) | Install (uv/pipx or scripts), first project, generated tree, next steps |
| [Templates](templates.md) | Agent templates, job templates, rules seed, placeholders |
| [Job questions](job-questions.md) | Asking job-specific questions (language, testing, Lean, git, ...) |
| [CLI reference](cli-reference.md) | Every command and flag |
| [Skills](skills.md) | The `moonlander`, `catalog`, `convert-agent`, `record-example`, `start`, `roast`, `maintenance`, and `import-job` skills |
| [Examples](../examples/README.md) | Recorded walkthroughs of MoonLander in use (e.g. The Raven) |
| [Maintenance](maintenance.md) | Mining logs and promoting patterns to rules/skills |
| [Importing jobs](importing-jobs.md) | Importing job definitions from external agent projects |

## Repository layout

```
templates/agents/   per-agent md templates (general.md fallback, omp.md, claude.md, hermes.md, opencode.md)
templates/jobs/     <Category>/<JobType>.md job step templates (+ job-specific questions)
templates/extensions/ <Name>.md optional job extensions (flat, not listed as jobs)
templates/rules/    base rules.md seed
skills/             MoonLander skill set (moonlander, catalog, convert-agent, record-example, start, roast, maintenance, import-job)
examples/           recorded Markdown walkthroughs shared in git (optional images/)
scripts/            released Python scripts (stdlib only, Python 3.11+); `pyproject.toml` installs `moonlander`
temp/               local scratch, release checklist, and generated experiments (ignored)
tests/              pytest suite
```

## Quick example

```bash
python scripts/moonlander.py new \
  --name "Demo App" --description "A demo application" \
  --job IT-Engineer/Software-Developer --agent omp \
  --answer extensions=lean-testing \
  --answer language=rust --answer testing=thorough --answer git_target=local
```

Projects are created in `projects/<slug>/` by default (override with `--out <dir>`).
Then follow the runbook printed by the command (research, draft, multi-model compare,
quiz, honor job answers).
