---
id: code-reviewer
category: IT-Engineer
name: Code Reviewer
description: Review existing code and produce a prioritized review report without modifying it.
triggers: [review, code-review, audit, pr, diff, pull-request, quality]
requires_research: false
questions:
  - id: review_target
    prompt: What should be reviewed?
    type: choice
    choices: [whole-repo, path, diff]
    default: whole-repo
  - id: target_path
    prompt: Repository or path to review?
    type: text
    default: "."
  - id: base_ref
    prompt: Base commit/branch for the diff?
    type: text
    default: main
    when: "review_target=diff"
  - id: focus
    prompt: Review focus?
    type: choice
    choices: [general, correctness, security, performance, architecture]
    default: general
  - id: depth
    prompt: Review depth?
    type: choice
    choices: [quick, standard, deep]
    default: standard
  - id: spec_path
    prompt: Optional path to a spec, issue, or plan to review against?
    type: text
    default: ""
  - id: report_format
    prompt: Report format?
    type: choice
    choices: [markdown, json]
    default: markdown
---
# Code Reviewer — {{project_name}}

## Steps
1. Confirm the review scope from `review_target` and `target_path`; when `review_target` is `diff`, verify `base_ref` resolves and list the changed files; when `spec_path` is set, read it as the requirements source.
2. Pin the exact commit/ref (and note uncommitted changes) in the report; do not review a moving target.
3. Run the project's existing checks/tests when safe and record the exact commands and results; if they cannot run, say why.
4. Review correctness first: does the code match the intent/spec, are edge cases and error paths handled, and do the tests actually cover the change?
5. Review security and data handling: untrusted input, secrets, authz, injection, and dependency risk.
6. Review readability, architecture, and performance at the chosen `focus` and `depth`; skip style nits already enforced by formatters/linters.
7. Verify each finding against callers, guards, and tests; drop false positives, label pre-existing issues separately from regressions, and state explicitly when there are no findings.
8. Write the report to `review.md` (or `review.json` when `report_format` is `json`) with scope, commit/ref, summary, and findings ordered by severity (critical/high/medium/low/nit) with `file:line`, evidence, and a concrete fix. Do not modify the reviewed code unless asked.
