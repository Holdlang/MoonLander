---
id: web-frontend
category: IT-Engineer
name: Web Frontend
description: Build a browser frontend with a chosen framework, styling approach and test depth.
triggers: [frontend, web, ui, react, vue, svelte, css, browser]
requires_research: false
questions:
  - id: framework
    prompt: Which frontend framework?
    type: choice
    choices: [react, vue, svelte, vanilla, other]
    default: react
  - id: styling
    prompt: Styling approach?
    type: choice
    choices: [tailwind, css-modules, plain-css]
    default: tailwind
  - id: tests
    prompt: What testing do you need?
    type: choice
    choices: [none, unit, e2e, both]
    default: unit
  - id: git_target
    prompt: Add to local or remote git repository?
    type: choice
    choices: [local, remote, none]
    default: local
  - id: remote_url
    prompt: Remote git repository URL?
    type: text
    default: ""
    when: "git_target=remote"
---
# Web Frontend — {{project_name}}

## Steps
1. List screens, user flows and data sources for {{project_name}}.
2. Scaffold the `framework` app with the `styling` approach (see Project Answers).
3. Build layout and routing first, then components and state; keep components small.
4. Handle loading, empty and error states explicitly.
5. Add tests per `tests`: unit tests for logic/components; e2e for critical flows; `both` for both.
6. Git: initialize locally or add `remote_url` per `git_target`.
7. Run build and tests after the last edit; verify the UI in a browser when possible.
