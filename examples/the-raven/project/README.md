# The Raven Example

## Synopsis

A 500-word horror novel about a raven in the style of H. P. Lovecraft.

**Job:** Short Novel (`Creative-Writing` / `Short-Novel`)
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
- Other agents: ask to use the `start` skill

The `start` skill reads `.moonlander.json`, rules, the job file, and `plan.md`
when present, then produces the project deliverable.
