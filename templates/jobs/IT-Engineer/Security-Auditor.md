---
id: security-auditor
category: IT-Engineer
name: Security Auditor
description: Audit a codebase or change for security risks and produce a prioritized report.
triggers: [security, audit, threat-model, vulnerability, owasp, secrets, auth]
requires_research: false
questions:
  - id: audit_target
    prompt: What should be audited?
    type: choice
    choices: [whole-repo, path, diff]
    default: whole-repo
  - id: target_path
    prompt: Repository or path to audit?
    type: text
    default: "."
  - id: base_ref
    prompt: Base commit/branch for the diff?
    type: text
    default: main
    when: "audit_target=diff"
  - id: threat_model
    prompt: Include a threat model?
    type: bool
    default: yes
  - id: compliance
    prompt: Compliance baseline?
    type: choice
    choices: [none, owasp, soc2, iso27001, pci-dss]
    default: none
  - id: depth
    prompt: Audit depth?
    type: choice
    choices: [quick, standard, deep]
    default: standard
  - id: report_format
    prompt: Report format?
    type: choice
    choices: [markdown, json]
    default: markdown
---
# Security Auditor — {{project_name}}

## Steps
1. Confirm `audit_target`, `target_path`, and `base_ref` when reviewing a diff; read any existing spec or threat model. Pin the reviewed commit/ref and note uncommitted changes.
2. Inventory assets, entry points, trust boundaries, authentication/authorization paths, secrets handling, and external dependencies.
3. When `threat_model` is `yes`, build a lightweight threat model: assets, actors, trust boundaries, threats, and mitigations; use `compliance` as the baseline when set.
4. Review code and configuration for common risks: injection, unsafe deserialization, broken access control, path traversal, SSRF, insecure defaults, secret exposure, dependency/supply-chain risk, and unsafe logging.
5. Inspect dependency manifests and configs for known risky patterns; never print or commit secret values.
6. Verify each finding against callers, guards, tests, and configuration; drop false positives and separate confirmed issues from items needing review. State clearly when no findings are found.
7. Write `security-report.md` (or `security-report.json` when `report_format` is `json`) with scope, threat model, findings ordered by severity, `file:line`, evidence, impact, and concrete remediation. Do not modify the audited code unless asked.
