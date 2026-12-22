---
id: rust-developer
category: IT-Engineer
name: Rust Developer
description: Build Rust software with Cargo, ownership-aware design and Rust tooling.
parent: IT-Engineer/Software-Developer
triggers: [rust, cargo, crate, borrow, ownership, clippy]
requires_research: false
answers:
  language: rust
questions:
  - id: rust_toolchain
    prompt: Rust toolchain?
    type: choice
    choices: [stable, nightly]
    default: stable
---
# Rust Developer — {{project_name}}

## Steps
1. Configure the `Cargo.toml`/workspace layout and pin the `rust_toolchain` (stable or nightly) with a committed `Cargo.lock`.
2. Design ownership and borrowing boundaries first; prefer borrowed data, explicit lifetimes only where needed, and typed errors (`Result`).
3. Keep the code `rustfmt`-clean and `clippy`-clean; run `cargo clippy -- -D warnings` in the check loop.
4. Add module-level unit tests and doc tests for public APIs when `testing` is not `none`.
