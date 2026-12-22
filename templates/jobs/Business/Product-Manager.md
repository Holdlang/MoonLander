---
id: product-manager
category: Business
name: Product Manager
description: Define a product PRD, user stories, roadmap, metrics and risks.
triggers: [product, prd, roadmap, user-stories, requirements, mvp, prioritization]
requires_research: false
questions:
  - id: product_stage
    prompt: Product stage?
    type: choice
    choices: [idea, discovery, mvp, growth, enterprise]
    default: mvp
  - id: audience
    prompt: Primary audience?
    type: choice
    choices: [consumers, developers, businesses, internal-teams, mixed]
    default: developers
  - id: deliverable
    prompt: Primary deliverable?
    type: choice
    choices: [prd, roadmap, user-stories, all]
    default: prd
  - id: time_horizon
    prompt: Planning horizon?
    type: choice
    choices: [1-month, 3-months, 6-months, 1-year]
    default: 3-months
  - id: include_metrics
    prompt: Define success metrics?
    type: bool
    default: yes
  - id: include_risks
    prompt: Include risks and open questions?
    type: bool
    default: yes
  - id: market_research
    prompt: Include light market/competitor notes?
    type: bool
    default: no
---
# Product Manager — {{project_name}}

## Steps
1. Clarify the problem, target users, business goal, constraints, and what success looks like for the `product_stage`.
2. Define personas, jobs-to-be-done, user problems, non-goals, and assumptions; when `market_research` is `yes`, add concise competitor/market notes with sources.
3. Write the requirements: user stories with acceptance criteria, priority (for example MoSCoW or RICE), and dependencies.
4. Build a roadmap for `time_horizon`: milestones, outcomes, sequencing, and release slices.
5. When `include_metrics` is `yes`, define leading/lagging success metrics, instrumentation needs, and guardrails.
6. When `include_risks` is `yes`, add risks, mitigations, and open questions that need user validation.
7. Write the requested deliverable (`prd.md`, `roadmap.md`, `user-stories.md`, or `product-plan.md` for `all`) with explicit assumptions and next steps.
