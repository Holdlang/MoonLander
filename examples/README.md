# Examples

Recorded visual, step-by-step walkthroughs of MoonLander in use, shared as Markdown
files with images/SVGs that recreate terminal, prompt, quiz, and result layouts.

## Format

Each example lives in its own directory:

```
examples/
  <slug>/
    README.md      # visual step-by-step recording: inputs, commands, result
    images/        # SVG recreations or screenshots of the layouts
```

Recordings should lead with visuals (SVG recreations or screenshots) and keep exact
commands/results copyable. Anonymize subagents as `agent-a`, `agent-b`, `agent-c` (never
include real provider/model names), wrap optional recreate commands in collapsed
`<details>` blocks labeled `Optional:`, and keep MoonLander's planning-only boundary
clear: final deliverables are produced by running the generated project separately.
Include notes about what was recreated or copied from an earlier run. Generated
projects under `projects/` stay gitignored; scratch recreations go under `temp/out/`.

Use the `record-example` skill to create a new recording.

## Index

- [The Raven Example](the-raven/README.md) — visual walkthrough of creating a 500-word
  Lovecraftian horror short novel with OMP, research, three parallel agent iterations,
  merge, and running the generated project with the `start` skill to produce `story.md`.
- [Kanban Example](kanban/README.md) — visual walkthrough of creating a Rust Developer
  Kanban project with OMP, two-round questions, the `Lean-Testing` extension, research,
  and an in-depth quiz folded into `plan.md`.
