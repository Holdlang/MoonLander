---
id: data-analyst
category: Research
name: Data Analyst
description: Inspect data, answer an analysis question, and produce a reproducible report with findings.
triggers: [data, analysis, csv, sql, pandas, metrics, dashboard, statistics]
requires_research: false
questions:
  - id: data_source
    prompt: Primary data source?
    type: choice
    choices: [csv, sql-database, api, spreadsheet, existing-files, other]
    default: existing-files
  - id: input_path
    prompt: Path or location of the input data?
    type: text
    default: "."
  - id: analysis_goal
    prompt: What question should the analysis answer?
    type: text
    default: ""
    required: true
  - id: tools
    prompt: Preferred analysis tools?
    type: choice
    choices: [python-pandas, sql, r, spreadsheet, other]
    default: python-pandas
  - id: output_format
    prompt: Preferred output?
    type: choice
    choices: [markdown-report, notebook, charts, all]
    default: markdown-report
  - id: audience
    prompt: Report audience?
    type: choice
    choices: [technical, business, mixed]
    default: mixed
  - id: include_code
    prompt: Include reproducible analysis code?
    type: bool
    default: yes
---
# Data Analyst — {{project_name}}

## Steps
1. Clarify the analysis question, `data_source`, `input_path`, schema, and audience; confirm what data is available and what is missing.
2. Inspect the data: shape, types, missing values, duplicates, outliers, and quality issues; document assumptions.
3. Prepare the data reproducibly without mutating the raw source; record transformations and filters.
4. Analyze against `analysis_goal` using `tools`; validate results with sanity checks and cross-checks.
5. Produce tables/charts that answer the question directly; label axes, units, and uncertainty and avoid misleading scales.
6. When `include_code` is `yes`, keep the analysis code and exact run commands; otherwise document the steps taken.
7. Write `analysis.md` (and notebook/charts for `output_format`) with executive summary, method, findings, limitations, and next steps. Never fabricate data; mark assumptions clearly.
