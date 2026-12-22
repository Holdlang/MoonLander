# Kanban

## Synopsis

Simple to use but modern looking jira like Kanban board to manage the full software life cicle for agents and developers together.

**Job:** Rust Developer (`IT-Engineer` / `Rust-Developer`)
**Agent guide:** `.omp/AGENTS.md`
**Rules:** `.omp/RULES.md`

## Start

Open this directory in your agent and type:

```text
start
```

Or invoke the `start` skill directly:

- OMP: `/skill:start`
- Claude: `/start`
- Hermes: use the installed `start` skill
- OpenCode: use the `start` skill
- Other agents: ask to use the `start` skill

The `start` skill reads `.moonlander.json`, rules, the job file, and `plan.md`
when present, then produces the project deliverable.
