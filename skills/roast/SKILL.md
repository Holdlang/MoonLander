---
name: roast
description: Technically roast a MoonLander project plan, challenge assumptions, identify technical problems, and propose concrete fixes. Records user decisions and marks overrides where the skill still disagrees.
---

# Roast project plan

Use when the user asks to "roast" a plan, "technically review the plan", "challenge
the plan", "poke holes in it", or invokes `/roast` (OMP: `/skill:roast`) in a
MoonLander project.

The `moonlander` creation flow can schedule this review with `--roast yes` (manifest
`roast: true`). When that option is set, run it after the plan (and quiz, when
enabled) is complete.

This is a read-only technical critique by default. It focuses on whether the plan is
technically sound and executable; it does not judge subjective creative, business, or
aesthetic preferences unless they create a technical risk.

## 1. Load the target and context

1. Read `.moonlander.json` when present. If missing, use the plan file the user names,
   or ask for the target plan.
2. Read `plan.md` as the authoritative plan. If `plan.md` does not exist, stop and say
   so; offer to roast `README.md`/the project description instead, or ask for the plan.
3. Read the surrounding project context when present:
   - `research.md`, `questions.md`, `comparison.md`, `merge-report.md`
   - the agent guide (`agent_output`) and rules file (`rules_file`)
   - the job file at `jobs/<category>/<type>.md` and `job_answers`
   - relevant repository files or existing code when the plan references them
4. State the target, scope, and technical context in 1–2 lines. If the plan is small
   or trivial, scale the review depth accordingly.

Do not modify code or the plan during this review pass unless the user later accepts a
finding and explicitly asks for the fix to be applied.

## 2. Steel-man the plan first

Before raising any objection, restate the plan as its strongest version:

- intended user workflow and deliverable
- non-goals and constraints
- chosen stack and architecture
- genuine strengths and why the plan is reasonable

If you cannot explain why the plan is reasonable, read more context before critiquing.

## 3. Audit the technical plan

Cover only the lenses that are relevant; do not pad the review to fill a template.

- **Requirements fit**: missing requirements, contradictions, scope creep, unclear
  acceptance criteria, or requirements the proposed stack cannot satisfy.
- **Architecture and boundaries**: coupling, hidden dependencies, overengineering,
  unnecessary services/layers, and simpler alternatives.
- **Data and state**: schema, ownership, invariants, migrations, backups, recovery,
  concurrency, races, idempotency, and partial-failure behavior.
- **API and integration contracts**: request/response shapes, versioning, error
  handling, authentication/authorization, timeouts, and external service limits.
- **Security and privacy**: secrets, input validation, least privilege, dependency and
  supply-chain risk, unsafe defaults, and data exposure.
- **Reliability and observability**: failure modes, retries, degradation, logging,
  metrics, alerts, and what happens when dependencies fail.
- **Performance and scale**: workload assumptions, bottlenecks, caching, limits, and
  whether the chosen design meets the stated constraints.
- **Testing and verification**: test strategy, acceptance checks, CI, formal
  verification when required, and whether the plan can be verified objectively.
- **Delivery and operations**: environment setup, configuration, deployment order,
  rollback, monitoring, release strategy, and operational cost.
- **Maintainability**: dependency weight, toolchain fit, documentation, complexity, and
  whether a worker agent can follow the plan without guessing.
- **Plan quality for agent execution**: conflicting answers, missing job answers,
  unresolved assumptions, unclear milestones, and instructions that cannot be executed
  or verified.
- **Assumptions**: list material assumptions and what evidence or experiment would
  falsify each one.

## 4. Produce findings

Every finding must contain:

- **ID**: `R1`, `R2`, ...
- **Severity**: `Critical` (blocks a safe/valid build), `Major` (should be fixed before
  implementation), or `Minor` (optional improvement).
- **Where**: the exact plan section, quote, line, or referenced file.
- **Problem**: what is wrong, stated concretely.
- **Why it matters**: the failure scenario or consequence.
- **Evidence / assumption**: what in the plan or repository supports it; mark inference.
- **Proposed solution**: a concrete fix, or a specific test/spike that would settle the
  uncertainty.
- **Fix cost**: small / medium / large.
- **Status**: initially `Open`.

Rules:

- No bare objections. Every finding needs a concrete fix or a clear way to settle it.
- Drop findings that are already handled by the plan, rules, or existing controls.
- Separate blocking findings from optional improvements.
- Do not manufacture dissent. If the plan is sound at its stakes level, say so and keep
  the findings list short or empty.

## 5. Give a verdict

Use exactly one verdict:

- **Sound** — proceed as written.
- **Sound with revisions** — viable after the listed blocking fixes.
- **Rethink** — structural problems require re-planning.
- **Not viable** — the plan cannot meet its requirements safely or feasibly.

Include a one-paragraph rationale and name the blocking findings.

## 6. Handle user judgement

After presenting the findings, ask the user to decide on each finding: **accept**,
**reject with a reason**, or **overrule**.

Evaluate the user's reasoning against the plan, repository evidence, and technical
constraints:

- If the user provides a valid technical reason or evidence that the finding is wrong or
  already mitigated, **accept the judgement** and mark the finding
  `Withdrawn — user rationale accepted`.
- If the user chooses a different solution that still satisfies the requirements, accept
  it as a valid alternative and mark the finding `Withdrawn — alternative accepted`,
  noting the tradeoff.
- If the user rejects a finding without a technically valid reason, do not silently
  agree. Explain the disagreement, keep the finding `Open — skill disagrees`, and ask
  for evidence or whether they want to overrule it.
- If the user insists on their decision, record it as
  `Overruled by user — skill disagrees`, including the user's reason, the remaining
  risk, and what evidence would change the skill's assessment. Never relabel an
  overruled finding as accepted.
- A user may overrule any finding. The override must remain visible in the report.
- If the user accepts a finding, mark it `Accepted — fix required` or
  `Accepted — fix applied`. Apply plan edits only when the user asks for the fix to be
  applied; do not rewrite unrelated sections.

## 7. Write the roast report

Write `roast.md` in the project root (or `<target>.roast.md` when there is no project
manifest). Include:

1. **Metadata**: date, target plan, project, verdict, scope.
2. **Steel-man**: strongest version of the plan and its genuine strengths.
3. **Findings**: all findings with severity, location, problem, impact, proposed fix,
   and final status.
4. **Decision log**: finding ID, user decision, user rationale, skill position
   (agrees / disagrees / withdrawn), and action taken.
5. **Accepted plan changes**: list any edits applied to `plan.md`; otherwise state that
   the plan was not changed.
6. **Open questions**: unresolved items that still need a decision or evidence.

If `roast.md` already exists, append a dated review round rather than silently
overwriting earlier decisions. Report the path to the user and summarize the verdict,
blocking findings, accepted fixes, and any overridden disagreements.
