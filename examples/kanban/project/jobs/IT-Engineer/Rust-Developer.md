---
id: rust-developer
category: IT-Engineer
name: Rust Developer
description: "Build Rust software with Cargo, ownership-aware design and Rust tooling."
triggers: [rust, cargo, crate, borrow, ownership, clippy]
requires_research: false
questions:
  - id: extensions
    prompt: "Select extensions to apply (comma-separated ids, or 'none')?"
    type: multi
    choices: [no-testing, lean-testing]
  - id: language
    prompt: Primary programming language?
    type: choice
    choices: [python, rust, typescript, go, csharp, cpp, other]
    default: python
  - id: language_other
    prompt: Which language (since you picked other)?
    type: text
    when: language=other
  - id: testing
    prompt: How much testing do you need?
    type: choice
    choices: [none, smoke, unit, thorough]
    default: unit
  - id: formal_verification
    prompt: Want formal verification (Lean)?
    type: bool
    default: "no"
  - id: git_target
    prompt: Add to local or remote git repository?
    type: choice
    choices: [local, remote, none]
    default: local
  - id: remote_url
    prompt: Remote git repository URL?
    type: text
    when: git_target=remote
  - id: rust_toolchain
    prompt: Rust toolchain?
    type: choice
    choices: [stable, nightly]
    default: stable
---
# Rust Developer — Kanban

## Steps
1. Clarify the scope and list acceptance criteria for Kanban.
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
9. Configure the `Cargo.toml`/workspace layout and pin the `rust_toolchain` (stable or nightly) with a committed `Cargo.lock`.
10. Design ownership and borrowing boundaries first; prefer borrowed data, explicit lifetimes only where needed, and typed errors (`Result`).
11. Keep the code `rustfmt`-clean and `clippy`-clean; run `cargo clippy -- -D warnings` in the check loop.
12. Add module-level unit tests and doc tests for public APIs when `testing` is not `none`.
13. Pin the Lean 4 toolchain and create a Lake project layout for the verification module.
14. Keep proofs in a dedicated module and run `lake build` as part of the check loop.
15. List any remaining `sorry` or unproven obligations explicitly in the final report.

## Project Answers

- **language** — Primary programming language?: `rust`
- **testing** — How much testing do you need?: `thorough`
- **formal_verification** — Want formal verification (Lean)?: `yes`
- **git_target** — Add to local or remote git repository?: `local`
- **rust_toolchain** — Rust toolchain?: `stable`
- **extensions** — Select extensions to apply (comma-separated ids, or 'none')?: `lean-testing`
