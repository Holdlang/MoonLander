---
id: test-engineer
category: IT-Engineer
name: Test Engineer
description: Design a test plan and implement automated tests for a project.
triggers: [test, testing, qa, coverage, pytest, cargo-test, e2e, regression]
requires_research: false
questions:
  - id: test_scope
    prompt: What is the testing scope?
    type: choice
    choices: [existing-code, new-project, specific-feature]
    default: existing-code
  - id: language
    prompt: Primary programming language?
    type: choice
    choices: [python, rust, typescript, go, csharp, cpp, other]
    default: python
  - id: language_other
    prompt: Which language (since you picked other)?
    type: text
    default: ""
    when: "language=other"
  - id: test_framework
    prompt: Test framework (leave blank to detect/choose a standard one)?
    type: text
    default: ""
  - id: test_depth
    prompt: How deep should the test coverage be?
    type: choice
    choices: [smoke, unit, integration, thorough]
    default: unit
  - id: coverage_target
    prompt: Target line coverage percentage (0 for no target)?
    type: int
    default: 70
  - id: ci_provider
    prompt: CI provider for running tests?
    type: choice
    choices: [none, github-actions, gitlab-ci, azure-pipelines, other]
    default: github-actions
---
# Test Engineer — {{project_name}}

## Steps
1. Clarify `test_scope`, the feature or code under test, and the acceptance criteria; inspect the existing test layout and commands.
2. Choose the test framework from `test_framework` (or the project's existing convention) and record how tests are run.
3. Build a risk-based test plan: critical paths, edge cases, error paths, and regressions to prevent; list gaps.
4. Add deterministic, isolated tests at the requested `test_depth`:
   - `smoke`: one runnable check covering the main path.
   - `unit`: focused unit tests for core logic.
   - `integration`: exercise components together with real boundaries where practical.
   - `thorough`: unit + integration + edge/error cases runnable in one command.
5. Use fixtures/mocks only where needed; avoid network, clock, and ordering flakiness. Do not change production behavior unless the task requires it.
6. Run the test suite and coverage command; record exact commands, pass/fail counts, and coverage against `coverage_target`.
7. If `ci_provider` is not `none`, add or update the CI test step and document required commands/environment.
8. Write `test-plan.md` and `test-report.md` with scope, commands, results, coverage, remaining gaps, and recommended next tests.
