---
name: import-job
description: Import a job-type skill or job definition from an external agent project directory into MoonLander templates or into a project's jobs directory.
---

# Import job

1. Inspect what an external agent project directory contains:

```
python scripts/ml_import_job.py import-job --from <external-agent-project-dir> --list
```

   Sources discovered:
   - `<dir>/jobs/<Category>/*.md`
   - `<dir>/skills/*/SKILL.md` whose front-matter marks it as a job (`kind: job`,
     `type: job`, or has `category`).

2. Import one or all:

```
python scripts/ml_import_job.py import-job --from <dir> --name <job-id> \
  [--category <Category>] [--into <project-dir>] [--force]
python scripts/ml_import_job.py import-job --from <dir> --all [--category <Category>]
python scripts/ml_import_job.py import-job --from <dir> --file jobs/Finance/Advisor.md
```

   - Without `--into` → MoonLander `templates/jobs/<Category>/<job-id>.md`.
   - With `--into <project>` → `<project>/jobs/<Category>/<job-id>.md`.
   - Front-matter is normalized (`id`, `category`, `name`, `description`, plus preserved
     `triggers`, `requires_research`, `questions` and unknown fields); the body is
     preserved verbatim. Existing targets are not overwritten unless `--force`.

3. For MoonLander templates, validate with `python scripts/moonlander.py doctor`.
