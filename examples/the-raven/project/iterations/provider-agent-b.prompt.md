# Contribution brief — The Raven Example (model: provider/agent-b)

You are contributing to ONE existing project. Do NOT create a new project directory,
do NOT run `moonlander.py new`, and do NOT edit any file except your own output:
`iterations/provider-agent-b.md`.

Read these files first:
- `plan.md` — the base draft written by the primary agent (the merge target)
- `.omp/RULES.md`
- `.moonlander.json` (`agent_output` names the agent rules file)
- `jobs/Creative-Writing/Short-Novel.md` (job steps + project answers)
- `research.md` (filled by the research step)

## Project
Name: The Raven Example
Description: A 500-word horror novel about a raven in the style of H. P. Lovecraft.

## Job
Creative-Writing/Short-Novel — Short Novel

## Job answers
- genre: horror
- length_words: 500
- pov: third-omniscient
- tone: Lovecraftian gothic horror

## Your output
Write `iterations/provider-agent-b.md` with exactly these sections:

1. `## Critique of base` — errors, gaps and weak choices in `plan.md` (cite sections)
2. `## Proposed additions` — concrete improvements the base lacks
3. `## Concrete changes` — file-level edits you recommend for the merged project
4. `## Risks` — what could go wrong with your suggestions
5. `## Open questions for the user` — questions worth asking the user after the merge

Be additive and specific. The primary agent merges the best of all iterations into the
single `plan.md`, records your contribution in `merge-report.md`, and only then runs the
in-depth quiz (drawing question ideas from `iterations/*.md` and `comparison.md`).

## Parallel mode
Review the base `plan.md` independently; do not read other `iterations/*.md` files.
