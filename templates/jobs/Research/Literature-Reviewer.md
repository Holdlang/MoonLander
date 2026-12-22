---
id: literature-reviewer
category: Research
name: Literature Reviewer
description: Research a topic and write a sourced literature review with synthesis and gaps.
triggers: [literature, review, research, sources, citations, synthesis, survey]
requires_research: true
questions:
  - id: topic
    prompt: Research topic or question?
    type: text
    default: ""
    required: true
  - id: scope
    prompt: Review scope?
    type: choice
    choices: [broad, focused, systematic]
    default: focused
  - id: sources
    prompt: Preferred source types?
    type: choice
    choices: [web, papers, books, mixed]
    default: mixed
  - id: citation_style
    prompt: Citation style?
    type: choice
    choices: [apa, mla, chicago, ieee, bibtex]
    default: apa
  - id: depth
    prompt: Review depth?
    type: choice
    choices: [brief, standard, deep]
    default: standard
  - id: include_gaps
    prompt: Identify gaps and open questions?
    type: bool
    default: yes
---
# Literature Reviewer — {{project_name}}

## Steps
1. Define the research question, inclusion/exclusion criteria, date range, and `scope` for `topic`.
2. Search the selected `sources`; record queries, search dates, and selection decisions.
3. Extract key findings, methods, limitations, and points of disagreement; separate facts from assumptions.
4. Synthesize by theme rather than source-by-source; identify consensus, conflicts, and evidence quality.
5. When `include_gaps` is `yes`, call out gaps, contradictions, and open questions for further research.
6. Cite every claim in `citation_style` with source URL/DOI and access date where applicable.
7. Write `literature-review.md` with executive summary, scope/method, synthesis, evidence table, gaps, and references.
