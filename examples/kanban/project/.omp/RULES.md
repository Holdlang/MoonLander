# Rules — Kanban

These rules are persistent. Learned rules are appended here by `skills/maintenance`.

## Core
- Keep changes scoped to the task; do not rewrite unrelated code.
- Verify before claiming done: run the checks that cover the change.
- Never fabricate output; mark unverified claims as inference.
- Record recurring corrections here so they are not repeated.

## Project constraints (from MoonLander answers)

- Language: Rust (`rust_toolchain=stable`); commit `Cargo.lock`.
- Testing: `thorough` — unit tests for core logic plus integration/edge-case tests,
  runnable in one command.
- Formal verification: Lean 4 (`formal_verification=yes`); formalize the invariants in
  `plan.md` §3 and run `lake build`.
- Git: `git_target=local` — initialize a repository and make an initial commit after
  checks pass.
- Extension: `Lean-Testing` selected; its Lean 4 steps are merged into the job file.
