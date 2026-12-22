# Kanban Example — visual walkthrough

A step-by-step visual recording of using MoonLander to prepare **Kanban**, a simple,
modern, Jira-like local Kanban board for the software lifecycle shared by developers and
AI agents. The selected job is `IT-Engineer/Rust-Developer` with OMP, web research, the
`Lean-Testing` extension, and the in-depth quiz. Multi-model is off.

> MoonLander produces the scaffold, rules, `research.md`, `plan.md`, and quiz artifacts;
> it does **not** implement the application. The generated project is run separately by
> the worker agent (via the `start` skill) to build the Tauri/Leptos/Rust app described
> in `plan.md`.

The recorded project directory is [`project/`](project/), next to this README.

## 1. Invoke the skill

![Step 1: ask the moonlander skill to create a Kanban project](images/01-skill-invocation.svg)

The user asks the `moonlander` skill to create a project. The skill loads, lists the
available templates, and moves into a two-round question flow.

## 2. Round 1 — project, job, agent, and multi-model decision

![Step 2: Round 1 answers for Kanban](images/02-round1.svg)

Round 1 collects only the project-level decisions:

- Project name: `Kanban`
- Description: `Simple to use but modern looking jira like Kanban board to manage the full software life cicle for agents and developers together.`
- Job type: `IT-Engineer/Rust-Developer`
- Agent template: `omp`
- Multi-model: `no` (yes/no only; models and mode are not asked yet)

No job-specific questions are shown in Round 1. This prevents questions from unrelated
jobs (for example, Web-Frontend framework/styling) from appearing.

## 3. Round 2 — only the selected job's questions

![Step 3: Round 2 Rust Developer questions and selected answers](images/03-round2.svg)

Before Round 2, the skill resolves the selected job and reads only its questions:

```text
moonlander list questions --job IT-Engineer/Rust-Developer
```

Round 2 answers:

- Research: `yes`
- In-depth quiz: `yes`
- Extensions (multi-select): `lean-testing`
- Testing: `thorough`
- Git target: `local`
- Rust toolchain: `stable`

`language=rust` is preset by `Rust-Developer`, and `formal_verification=yes` is preset
by the selected `Lean-Testing` extension, so those questions are skipped. `testing` is
asked because `No-Testing` was not selected. No Web-Frontend questions are shown.

## 4. Scaffold and read the runbook

![Step 4: scaffold command and printed runbook](images/04-scaffold.svg)

The recorded project is in [`project/`](project/). `new` writes the OMP layout
(`.omp/AGENTS.md`, `.omp/RULES.md`, `.omp/skills/` with `moonlander`, `catalog`, `start`,
`maintenance`, and `import-job`), `README.md`, the merged job definition with Lean steps,
`jobs/IT-Engineer/Rust-Developer.md`, the scripts, and `.moonlander.json`, then prints
the runbook.

<details>
<summary>Optional: recreate the scaffold command</summary>
<pre><code>python scripts/moonlander.py new \
  --name "Kanban" \
  --description "Simple to use but modern looking jira like Kanban board to manage the full software life cicle for agents and developers together." \
  --research yes \
  --job IT-Engineer/Rust-Developer \
  --agent omp \
  --multi-model no \
  --quiz yes \
  --answer extensions=lean-testing \
  --answer testing=thorough \
  --answer git_target=local \
  --answer rust_toolchain=stable \
  --out projects \
  --yes</code></pre>
</details>

## 5. Run the planning workflow

![Step 5: research, draft plan, quiz, fold answers, planning handoff](images/05-workflow.svg)

With multi-model off, the planning workflow is linear:

1. Research Kanban/Jira patterns, agent task boards, and Rust stack options into
   `research.md` with sources and separate assumptions.
2. Write the base `plan.md` following the Rust Developer steps and rules.
3. Write `questions.md` with in-depth questions drawn from `plan.md`.
4. Ask the user and fold the answers into `plan.md`.

Quiz decisions folded into `plan.md`:

- Tauri 2 desktop app with Leptos SSR/WASM + Tailwind UI, Axum + SQLx/SQLite backend
- Local REST API + Rust CLI + MCP server (stdio first)
- Branch/worktree metadata and handoff evidence on cards
- Configurable approval policy (default: approval required for agent-authored tasks)
- Single local user, multiple boards
- Lean 4 formalization of all six invariants in `plan.md` §3

MoonLander stops at the planning handoff. It does not create application code, install
dependencies, run builds/tests, or initialize git.

## 6. MoonLander result

![Step 6: generated Kanban project tree and separate worker-agent step](images/06-result.svg)

The generated project contains the OMP layout, `README.md`, the Rust Developer job file,
`research.md`, `plan.md`, `questions.md`, the scripts, and `.moonlander.json`. The
application itself is produced separately by running the generated project with the
`start` skill; it is not part of MoonLander's output.
