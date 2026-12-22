# The Raven Example — visual walkthrough

A step-by-step visual recording of using MoonLander to prepare **The Raven Example**, a
500-word Lovecraftian horror short novel, with OMP, web research, three parallel agents
(`provider/agent-a`, `provider/agent-b`, `provider/agent-c`), a merge, and the `start`
skill that runs the generated project to produce `story.md`.

> MoonLander produces the scaffold, rules, and `plan.md`; it does **not** generate the
> final story. The story is produced separately by running the generated project (the
> worker agent executing the plan via the `start` skill). The visual panels recreate
> the terminal/prompt layouts from the run.

## 1. Invoke the skill

![Step 1: ask the moonlander skill to create The Raven Example](images/01-skill-invocation.svg)

The user asks the `moonlander` skill to create the project. The skill loads, lists the
available templates, and moves into a two-round question flow.

## 2. Round 1 — project, job, agent, and multi-model decision

![Step 2: Round 1 answers for The Raven Example](images/02-round1.svg)

Round 1 collects only the project-level decisions:

- Project name: `The Raven Example`
- Description: `A 500-word horror novel about a raven in the style of H. P. Lovecraft.`
- Job type: `Creative-Writing/Short-Novel`
- Agent template: `omp`
- Multi-model: `yes` (yes/no only; models and mode are asked in Round 2)

No job-specific questions are shown in Round 1. This keeps unrelated job questions out
of the initial prompt.

## 3. Round 2 — research, quiz, multi-model details, and job questions

![Step 3: Round 2 questions and selected answers for The Raven Example](images/03-round2.svg)

Before Round 2, the skill resolves the selected job and reads only its questions:

```text
moonlander list questions --job Creative-Writing/Short-Novel
```

Round 2 answers:

- Research: `yes`
- In-depth quiz: `yes`
- Models: `provider/agent-a`, `provider/agent-b`, `provider/agent-c`
- Mode: `parallel`
- `genre=horror`
- `length_words=500`
- `pov=third-omniscient`
- `tone=Lovecraftian gothic horror`

Models and mode are asked here only because Round 1 selected multi-model `yes`. Only
questions from the selected `Creative-Writing/Short-Novel` job are shown.

## 4. Scaffold and read the runbook

![Step 4: scaffold command and the printed runbook](images/04-scaffold.svg)

The recorded scaffold is in [`project/`](project/), next to this README. `new` writes
the OMP layout (`.omp/AGENTS.md`, `.omp/RULES.md`, `.omp/skills/` with `moonlander`,
`catalog`, `start`, `maintenance`, and `import-job`), `README.md` with the synopsis and
start instructions, the job definition, the scripts, and `.moonlander.json`, then prints
the runbook steps shown above.

<details>
<summary>Optional: recreate the scaffold command</summary>
<pre><code>python scripts/moonlander.py new \
  --name "The Raven Example" \
  --description "A 500-word horror novel about a raven in the style of H. P. Lovecraft." \
  --job Creative-Writing/Short-Novel \
  --agent omp \
  --research yes \
  --multi-model yes \
  --models "provider/agent-a,provider/agent-b,provider/agent-c" \
  --mode parallel \
  --quiz yes \
  --answer genre=horror \
  --answer length_words=500 \
  --answer pov=third-omniscient \
  --answer "tone=Lovecraftian gothic horror" \
  --out temp/out \
  --yes</code></pre>
</details>

## 5. Run the planning workflow

![Step 5: research, base plan, parallel agents, merge, quiz, plan handoff](images/05-workflow.svg)

Research feeds the base `plan.md`. Three subagents (`provider/agent-a`,
`provider/agent-b`, `provider/agent-c`) contribute to the same project; the primary
agent merges the best contributions into the single `plan.md`, fills `comparison.md`,
and writes `merge-report.md`. In this example `plan.md` is authoritative:
`comparison.md` and `merge-report.md` match the Silas Vane / Hollowmere plan, and no
post-quiz adjustments are applied. MoonLander stops at the planning handoff; it does
not generate the story.

## 6. Start the generated project

![Step 6: the start skill reads the plan and writes story.md](images/06-start-layout.svg)

Open the recorded project in [`project/`](project/) and type `start` (or use
`/skill:start` in OMP, `/start` in Claude). The `start` skill reads `.moonlander.json`,
`.omp/RULES.md`, `jobs/Creative-Writing/Short-Novel.md`, and `plan.md`, then produces `story.md`.
It does not redo research, planning, multi-model iterations, or the quiz.

## 7. MoonLander result

![Step 7: generated project tree and the separate project run producing the story](images/07-result.svg)

The generated tree contains the OMP layout, `README.md`, the merged plan, the agent
prompts, `comparison.md`, and `merge-report.md`. The final story is not part of the
MoonLander output; it is produced by running the generated project with the `start`
skill.
