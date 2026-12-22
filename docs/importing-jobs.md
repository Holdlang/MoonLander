# Importing jobs

The `import-job` skill brings a job-type definition from an external agent project
directory into MoonLander's templates or into a project's `jobs/` directory. It is
copied into every generated project together with `scripts/ml_import_job.py` and
`scripts/ml_common.py`.

## What gets discovered

Given `--from <dir>`, the importer looks for:

1. `<dir>/jobs/<Category>/*.md` — category is the parent directory name.
2. `<dir>/skills/*/SKILL.md` whose front-matter marks it as a job: `kind: job`,
   `type: job`, or a `category` field.

Non-job skills (e.g. `skills/maintenance/SKILL.md`) are ignored. Use `--file` to import
any specific Markdown file explicitly.

## List sources

```bash
python scripts/ml_import_job.py import-job --from <dir> --list
```

Output lists `Category/id  <- path` for each discovered source.

## Import

```bash
# one source by id
python scripts/ml_import_job.py import-job --from <dir> --name novel-writer

# override category / target id
python scripts/ml_import_job.py import-job --from <dir> --name budget-review --category Finance

# import every discovered source
python scripts/ml_import_job.py import-job --from <dir> --all

# import one specific file (path relative to --from or absolute)
python scripts/ml_import_job.py import-job --from <dir> --file jobs/Finance/Budget-Review.md

# into a project instead of MoonLander templates
python scripts/ml_import_job.py import-job --from <dir> --name novel-writer --into <project-dir>

# overwrite an existing target
python scripts/ml_import_job.py import-job --from <dir> --name novel-writer --into <project-dir> --force
```

Same command via the main CLI: `python scripts/moonlander.py import-job ...`.

## Target location

| Target | Where |
|--------|-------|
| Default (no `--into`) | MoonLander `templates/jobs/<Category>/<JobType>.md` |
| `--into <project>` | `<project>/jobs/<Category>/<JobType>.md` |

Category resolution order: `--category` -> source front-matter `category` -> source
directory (`jobs/<Category>/`, or the skill directory for `skills/*/SKILL.md`) ->
`Imported`. The category must be a plain name (no `/` or `\`).

## Normalization

The imported front-matter is normalized, with `id`, `category`, `name`, and
`description` written first:

- `id` — `--name`, or source `id`/`name`, or file/dir name, slugified
- `category` — as resolved above
- `name` — source `name`, or a humanized id
- `description` — source `description`, or derived from the first meaningful body line
- `triggers`, `requires_research`, `questions` — preserved when present; defaults
  `[]` and `false` are added if absent
- any other front-matter fields are preserved as-is

The body is preserved verbatim (leading blank lines stripped, trailing newline
ensured).

## Safety

- Existing targets are not overwritten without `--force` (exit code 2).
- With multiple discovered sources and no `--name`/`--file`/`--all`, the command lists
  the sources and exits 2.
- After importing into MoonLander templates, run
  `python scripts/moonlander.py doctor` to validate the new template, and
  `list questions --job <Category>/<id>` to inspect imported questions.

## Example: importing from a generated MoonLander project

A generated project has `jobs/<Category>/<JobType>.md` files. To reuse one elsewhere:

```bash
python scripts/moonlander.py import-job --from ./projects/demo-app --list
python scripts/moonlander.py import-job --from ./projects/demo-app \
  --name software-developer --category IT-Engineer
```
