---
id: software-developer
category: IT-Engineer
name: Software Developer
description: Build and maintain software in a chosen language with a chosen testing depth.
triggers: [develop, implement, code, refactor, library, cli, backend, app]
requires_research: false
extensions: true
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
# Software Developer — {{project_name}}

## Steps
1. Clarify the scope and list acceptance criteria for {{project_name}}.
2. Set up the project skeleton in the chosen `language` (see Project Answers below) with the standard toolchain and dependency manifest.
3. Design the module layout; keep interfaces small and explicit.
4. Implement incrementally, committing at coherent checkpoints.
5. Match the requested `testing` level:
   - `none`: rely on manual smoke runs only.
   - `smoke`: one runnable smoke script/test covering the main path.
   - `unit`: unit tests for core logic, deterministic and isolated.
   - `thorough`: unit + integration/edge-case tests, runnable in one command.
6. If `formal_verification` is `yes`: create a Lean 4 project, state the critical invariants as theorems, and prove them (or document what remains unproven).
7. Git: if `git_target` is `local`, initialize a repository and make an initial commit; if `remote`, add `remote_url` as origin and push; if `none`, skip.
8. Run the project's checks/tests after the last edit and report exact results.
