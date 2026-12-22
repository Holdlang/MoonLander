---
id: ui-ux-designer
category: IT-Engineer
name: UI UX Designer
description: Design user flows, wireframes, and a design system for a product.
triggers: [ui, ux, design, wireframe, mockup, design-system, accessibility, user-flow]
requires_research: false
questions:
  - id: product_type
    prompt: Product type?
    type: choice
    choices: [web-app, mobile-app, desktop-app, marketing-site, dashboard]
    default: web-app
  - id: platform
    prompt: Primary platform?
    type: choice
    choices: [web, ios, android, desktop, cross-platform]
    default: web
  - id: style
    prompt: Visual style?
    type: choice
    choices: [minimal, modern, playful, enterprise, custom]
    default: minimal
  - id: deliverables
    prompt: Which deliverables are needed?
    type: choice
    choices: [flows, wireframes, design-system, all]
    default: all
  - id: accessibility
    prompt: Accessibility target?
    type: choice
    choices: [basic, wcag-aa, wcag-aaa]
    default: wcag-aa
  - id: output_format
    prompt: Output format?
    type: choice
    choices: [markdown, html-mockup, figma-spec]
    default: markdown
  - id: include_dark_mode
    prompt: Include dark mode guidance?
    type: bool
    default: yes
---
# UI/UX Designer — {{project_name}}

## Steps
1. Clarify users, primary tasks, success metrics, brand/visual constraints, and existing UI or design assets.
2. Map the core user flows and information architecture for `product_type` and `platform`; identify empty, loading, error, and permission states.
3. Produce low-fidelity wireframes for the key screens, including responsive behavior and navigation.
4. Define the design system for `style`: typography, color tokens, spacing, radius, elevation, components, and interaction states.
5. Check the `accessibility` target: contrast, focus order, keyboard use, labels, touch targets, and motion preferences.
6. When `include_dark_mode` is `yes`, define dark-mode tokens and contrast checks.
7. Write `ux-design.md` (or the requested `output_format` artifact) with flows, screen inventory, component notes, accessibility checklist, assumptions, and open questions.
