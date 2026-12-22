---
id: technical-writer
category: Documentation
name: Technical Writer
description: Write or restructure documentation for a chosen audience and format.
triggers: [docs, documentation, readme, guide, tutorial, api-reference, manual]
requires_research: false
questions:
  - id: audience
    prompt: Target audience?
    type: choice
    choices: [developers, end-users, operators, mixed]
    default: developers
  - id: format
    prompt: Documentation format?
    type: choice
    choices: [readme, guide, api-reference, all]
    default: readme
  - id: include_examples
    prompt: Include runnable examples?
    type: bool
    default: yes
---
# Technical Writer — {{project_name}}

## Steps
1. Identify the audience (`audience`) and what they must accomplish after reading {{project_name}}.
2. Inventory existing sources: code, configs, issues, existing docs.
3. Choose the structure for `format` (README quickstart, task guide, or API reference).
4. Write task-oriented sections: goal, prerequisites, steps, expected result, troubleshooting.
5. Add runnable examples when `include_examples` is `yes`; verify every command actually runs.
6. Review for accuracy: every claim traceable to code or tested behavior; cut stale content.
