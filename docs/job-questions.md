# Job questions

Job templates can ask project-specific questions during `new`. Example: the Software
Developer job asks for the language, how much testing is needed, whether formal
verification (Lean) is wanted, and whether to add a local or remote git repository.

## Declaring questions

Add a `questions:` list to a job template's front-matter:

```yaml
---
id: software-developer
category: IT-Engineer
name: Software Developer
description: Build and maintain software in a chosen language with a chosen testing depth.
questions:
  - id: language
    prompt: Primary programming language?
    type: choice
    choices: [python, rust, typescript, go, csharp, cpp, other]
    default: python
  - id: language_other
    prompt: Which language (since you picked other)?
    type: text
    default: ""
    when: "language=other"
  - id: testing
    prompt: How much testing do you need?
    type: choice
    choices: [none, smoke, unit, thorough]
    default: unit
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
    when: "git_target=remote"
---
```

### Question fields

| Field | Meaning |
|-------|---------|
| `id` | Unique key used in answers (required) |
| `prompt` | Text shown to the user (defaults to `id`) |
| `type` | `text`, `choice`, `multi` (alias `multiselect`), `bool`, or `int` (default `text`) |
| `choices` | Required for `choice`/`multi`; inline list of allowed values |
| `default` | Used when the user presses Enter, passes `--yes`, or is non-interactive |
| `required` | If true and no default/answer, non-interactive use errors naming `--answer <id>=...` |
| `when` | Ask only if `key=value` (or `key!=value`) matches an earlier answer |

Validation (`doctor` and load time): unique ids, known types, `choice` needs non-empty
`choices`, `when` must reference an existing question id.

## Answering

### Interactive

`new` asks the questions in order after the project questions. Enter accepts the
default. Invalid answers (bad choice, non-integer, non-boolean) are re-prompted.

### Flags

```bash
--answer language=rust \
--answer testing=thorough \
--answer formal_verification=yes \
--answer git_target=remote \
--answer remote_url=git@example.com:demo.git
```

`--answer key=value` is repeatable. `--answers-json` accepts a file path or an inline
JSON object; flags override JSON values:

```bash
--answers-json answers.json
--answers-json '{"language": "go", "formal_verification": true}'
```

List the questions for a job:

```bash
python scripts/moonlander.py list questions --job IT-Engineer/Software-Developer
```

## Normalization rules

- `choice` — matched case-insensitively, stored as the canonical choice value.
- `multi` — comma- or semicolon-separated choices; matched case-insensitively, deduplicated,
  and stored in declaration order (or `""`/`none` for none). Interactive prompts show
  numbered options and accept numbers or ids.
- `bool` — accepts `yes/y/true/1/on` -> `yes`, `no/n/false/0/off` -> `no`.
- `int` — must parse as an integer; stored without surrounding whitespace.
- `text` — trimmed string.

## Conditionals (`when`)

- Conditions are evaluated in declaration order against answers resolved so far (and
  values supplied via flags/JSON).
- When the condition is false, the question is skipped and any provided answer for it
  is dropped from the manifest.
- Syntax: `key=value` or `key!=value` (compared case-insensitively).

Example: with `git_target=local`, `remote_url` is not asked and not stored; with
`git_target=remote` it is asked (or must be passed via `--answer`).

## Parent jobs and preset answers

Jobs can inherit from a parent job with `parent:` in front-matter:

```yaml
---
id: rust-developer
category: IT-Engineer
name: Rust Developer
parent: IT-Engineer/Software-Developer
answers:
  language: rust
questions:
  - id: rust_toolchain
    prompt: Rust toolchain?
    type: choice
    choices: [stable, nightly]
    default: stable
---
```

- The parent chain is resolved root → … → selected. Parent steps and questions are
  merged into one effective job; repeated steps are removed.
- Child questions are appended; a child question with the same `id` overrides the
  parent definition.
- `answers:` defines job-level preset answers. They are inherited by children and fill
  matching questions automatically, so those questions are not asked. For example,
  `Rust Developer` presets `language: rust`, so `language` is not asked for
  `Rust Developer` or `Rust Backend Developer` (and `language_other` is skipped because
  its `language=other` condition is false).
- Explicit `--answer` / `--answers-json` values override preset answers.
- Preset answers participate in `when` conditions.
- `list questions --job <ref>` shows the merged questions excluding preset-answered
  questions and conditions made false by presets.
- `.moonlander.json` stores the resolved answers, including preset answers, in
  `job_answers`.

## Extensions

Jobs with `extensions: true` get an extra `multi` question named `extensions` at the
start of their question list. Its `choices` are the extension ids available to the job
(including extensions inherited from parent jobs). Answer it like any other question:

```bash
--answer extensions=lean-testing
--answer extensions=no-testing,lean-testing
--answer extensions=none
```

Interactive `new` shows a numbered multi-select (for example `1. no-testing` / `2.
lean-testing`; enter `1,2`, ids, or blank for none). The selected extension templates
are then merged into the effective job: their steps are appended (deduplicated), their
questions are appended, and their `answers:` presets are applied. Extension presets can
override inherited presets (e.g. `No-Testing` sets `testing=none`, `Lean-Testing` sets
`formal_verification=yes`), but explicit `--answer`/`--answers-json` values still win.
Extension selection is recorded in `job_answers["extensions"]` (ids, comma-separated)
and `job.extensions` (canonical refs) in `.moonlander.json`.

`list questions --job <ref>` includes the `extensions` question; `list extensions`
lists extension templates separately (they are never listed by `list jobs`).

## Multiple jobs

Pass `--job` more than once (or comma-separated) to combine job templates for one
project:

```bash
--job IT-Engineer/Rust-Developer --job IT-Engineer/Code-Reviewer
```

The selected jobs are merged into one effective job:

- each selected job resolves its parent chain first
- steps are merged in selection order with repeated steps removed
- questions are merged in selection order; a later question with the same `id` overrides
  the earlier definition
- preset `answers:` merge in selection order; later presets override earlier ones
- preset answers fill matching questions so they are not asked; extensions are selected
  through the `extensions` question (see [Extensions](#extensions))
- `.moonlander.json` records `job.refs` (the selected job refs), `job.parents`
  (unique parent refs), and `job.extensions` (selected extension refs)
- the generated job file uses the first selected job's path
  (`jobs/<Category>/<JobType>.md`) and contains the combined steps and questions

`list questions --job <ref> --job <ref>` shows the merged, non-preset questions.

## Where answers go

1. `.moonlander.json` -> `job_answers` (dict of id -> canonical string).
2. The generated `jobs/<Category>/<JobType>.md` gets a `## Project Answers` section
   listing every answer with its prompt.
3. Agent templates can embed `{{job_answers_block}}`.
4. The runbook and `skills/moonlander/SKILL.md` record them in `plan.md` / `rules.md` as
   instructions for the worker agent (MoonLander itself does not implement the project):
   - `git_target=local` -> initialize a git repository and make an initial commit
   - `git_target=remote` -> add `remote_url` as origin and push
   - `testing` -> scaffold tests to that depth (`smoke` / `unit` / `thorough`)
   - `formal_verification=yes` -> Lean 4 project with stated invariants
   - `language` / `language_other` -> toolchain and project skeleton
   - `extensions` -> selected extension refs/steps are already merged into the job file
