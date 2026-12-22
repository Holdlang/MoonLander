# Maintenance — learn from logs

The `maintenance` skill scans logs for repeated patterns and offers to promote them
into the project's rules file or a new skill. Paths come from `.moonlander.json` when
present (`rules_file`, e.g. `.omp/RULES.md`; `skills_dir`, e.g. `.omp/skills`), falling
back to `rules.md` and `skills/`. It is copied into every generated project together
with `scripts/ml_maintenance.py` and `scripts/ml_common.py`.

## Log input

Default directory: `<project>/logs` (override with `--logs <dir>`). Files scanned:
`.log`, `.txt`, `.md`, `.jsonl`, `.json` (files over 20 MB are skipped).

Recognized patterns:

- **User messages**
  - text logs: lines starting with `User:` or `Human:`
  - `.jsonl` / `.json`: records with `role: user`/`human`, including nested
    `message.content` blocks (e.g. `{"type":"user","message":{"role":"user","content":[...]}}`)
- **Errors** — lines containing `error`, `exception`, `failed`, `failure`, `denied`,
  `timeout`, `panic`, `traceback`
- **Fixes** — a line within 3 lines after an error starting with `Fix:`, `Fixed:`,
  `Resolved:`, `Solution:`, `Run:`, `Cmd:`, `Command:`, or `$`

## Candidate detection

Text is normalized (lowercase, timestamps stripped, whitespace collapsed, edge
punctuation trimmed). Lines shorter than 8 characters are ignored. Candidates with
count >= `--min-count` (default 2):

| Kind | Source | Suggested text |
|------|--------|----------------|
| `repeated-user-message` | same normalized user message repeated | the message text |
| `repeated-fix` | same error -> fix pair repeated | `When you see "<error>", apply: <fix>` |
| `repeated-error` | same error line repeated (not already in a fix pair) | `Avoid repeated failure: "<error>"` |

Target suggestion: `skill` when the text is longer than 160 characters, contains
` then `, or has multiple lines; otherwise `rule`. Evidence is up to 5 `file:line`
references. Candidates are sorted by count (descending), then kind, then text.

## Usage

From a generated project:

```bash
# list candidates
python scripts/ml_maintenance.py learn --project .

# JSON output (for agents)
python scripts/ml_maintenance.py learn --project . --json

# preview without modifying files
python scripts/ml_maintenance.py learn --project . --dry-run

# promote chosen candidates (1-based indices, ids, comma list, or "all")
python scripts/ml_maintenance.py learn --project . --apply 1,3
python scripts/ml_maintenance.py learn --project . --apply all

# interactive selection
python scripts/ml_maintenance.py learn --project .
```

Or via the main CLI: `python scripts/moonlander.py learn --project <dir> ...` (same
flags).

## What `--apply` changes

- **rule** — appends `- <text> (seen Nx)` to the rules file (`rules_file`, default
  `rules.md`). Creates `## Learned Rules` if missing. If the text already exists, nothing
  is written.
- **skill** — writes `<skills_dir>/learned-<slug>/SKILL.md` (`skills_dir`, default
  `skills`) with front-matter (`name`, `description`), `## When this applies`,
  `## Steps`, and `## Evidence`. Existing files are not overwritten unless `--force`.

## Example

`logs/session.log`:

```
User: Always run the tests before claiming done
Error: ENOENT missing config.json
Fix: create config.json from config.example.json
User: Always run the tests before claiming done
Error: ENOENT missing config.json
Fix: create config.json from config.example.json
```

Candidates: the fix pair (`repeated-fix` x2) and the user message
(`repeated-user-message` x2). Applying the first appends:

```
- When you see "error: enoent missing config.json", apply: create config.json from config.example.json (seen 2x)
```

## Notes

- Review candidates with the user before applying; mining is heuristic.
- The skill instructions in `skills/maintenance/SKILL.md` (copied to `.omp/skills/` for
  OMP projects) tell the agent to propose candidates and let the user choose.
- Interactive prompting is EOF-safe (falls back to skipping when stdin closes).
