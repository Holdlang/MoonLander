---
name: record-example
description: Record a shareable visual, step-by-step Markdown walkthrough of MoonLander in use under examples/<slug>/README.md, using images/SVGs to recreate layouts.
---

# Record example

Use when asked to recreate a project or record how MoonLander's tools look in use as a
repo example.

## 1. Choose the example

- Pick a short slug and target `examples/<slug>/README.md`.
- Create `examples/<slug>/images/` only if screenshots or diagrams are needed.
- Do not commit generated `projects/` contents (they are gitignored). Run scratch
  recreations under `temp/out/<slug>/` or pass `--out temp/out`.

## 2. Recreate with the real tool

- Run the actual commands with the installed `moonlander` CLI (or
  `python scripts/moonlander.py ...` from a MoonLander checkout) and/or the relevant
  skills.
- Capture the exact flags, answers, and command output. Do not invent output.
- **Anonymize subagents:** never write real provider or model names in the recording,
  command examples, diagrams, or prompts. Label them `agent-a`, `agent-b`, `agent-c`,
  and so on. Keep any private mapping outside the recorded files.
- **Planning-only boundary:** MoonLander stops at the scaffold, `plan.md`, rules, and
  quiz artifacts. Do not say MoonLander generated the project's final deliverable.
  If the final artifact (story, app, etc.) is shown, label it as output produced by
  running the generated project separately, and show that step distinctly.
- If agent-driven steps (research, plan, multi-model iterations, merge, quiz) are taken
  from an earlier run rather than executed again, say so explicitly in the recording.

## 3. Write the visual step-by-step recording

Create `examples/<slug>/README.md` as a guided walkthrough, not just a text transcript:

- title and one-line summary
- numbered steps, each led by a visual (SVG or screenshot) and a short caption
- recreate terminal/prompt/quiz layouts visually (e.g. an SVG of the quiz screen,
  selected choices, runbook cards, workflow diagram, result tree)
- inputs and exact recreate command(s) as copyable code blocks beside the visuals;
  wrap the command in a collapsed `<details>` block whose summary starts with
  `Optional:` (for example `Optional: recreate the scaffold command`), and put the
  command inside an HTML `<pre><code>...</code></pre>` block so it renders correctly
  even in Markdown viewers that do not parse fenced code inside `<details>`
- use `agent-a`, `agent-b`, `agent-c` for subagent labels everywhere; no real
  provider/model names
- result: generated tree and key output/excerpt (embed the final artifact when small)
- if showing the generated project's final deliverable, label it as output from running
  the generated project, not from MoonLander
- notes/limitations: layout differences, anonymized agent labels, and what was copied
  vs rerun

## 4. Images

- Save screenshots or diagrams under `examples/<slug>/images/`.
- For terminal/prompt layouts, self-contained SVGs are preferred: they stay crisp,
  diff cleanly in git, and render in Markdown without extra tooling.
- Keep images small and remove secrets, API keys, and personal paths.
- Reference them with relative links such as `![quiz layout](images/05-quiz-layout.svg)`.
- Prefer text/code blocks only for copyable commands or when a visual adds nothing.

## 5. Index and verify

- Add the example to `examples/README.md`.
- Verify relative links exist and that recorded commands match what actually ran.
- Mark unverified claims as inference.
