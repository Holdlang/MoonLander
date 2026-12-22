---
id: devops-engineer
category: IT-Engineer
name: DevOps Engineer
description: Plan and scaffold CI/CD, containers, infrastructure and deployment configuration.
triggers: [devops, ci, cd, pipeline, docker, kubernetes, terraform, deploy, infrastructure]
requires_research: false
questions:
  - id: platform
    prompt: Target platform?
    type: choice
    choices: [linux, windows, kubernetes, serverless, mixed]
    default: linux
  - id: cloud
    prompt: Cloud or hosting target?
    type: choice
    choices: [aws, azure, gcp, on-prem, none]
    default: none
  - id: ci_provider
    prompt: CI provider?
    type: choice
    choices: [github-actions, gitlab-ci, azure-pipelines, jenkins, other, none]
    default: github-actions
  - id: container
    prompt: Containerization?
    type: choice
    choices: [docker, podman, none]
    default: docker
  - id: iac_tool
    prompt: Infrastructure as code tool?
    type: choice
    choices: [terraform, pulumi, ansible, cloudformation, none]
    default: none
  - id: target_environment
    prompt: Primary deployment environment?
    type: choice
    choices: [dev, staging, production]
    default: production
  - id: observability
    prompt: Add health checks, logs, and metrics guidance?
    type: bool
    default: yes
---
# DevOps Engineer — {{project_name}}

## Steps
1. Clarify the application/runtime, `target_environment`, deploy target, constraints, and existing CI/CD, container, and infrastructure files.
2. Design the pipeline stages for `ci_provider`: install, lint, test, build, scan, package, and deploy; define which secrets/variables are required without creating secrets.
3. If `container` is not `none`, add a reproducible container build (multi-stage where useful, non-root user, small runtime image, `.dockerignore`) and document build/run commands.
4. Add CI configuration for the chosen provider: dependency caching, test command, build artifact, and deployment trigger rules.
5. If `iac_tool` is not `none`, add or update infrastructure/deployment files for `cloud` and `platform`; keep environments separate and document state/backend handling.
6. When `observability` is `yes`, add health checks, structured logging, metrics, and rollback/backup notes appropriate to the platform.
7. Run the available local validation/build/lint commands (for example container build or IaC validation) and record exact commands and results; clearly list steps that require credentials or a live environment.
8. Write `devops-plan.md` with architecture, required secrets/variables, deployment flow, rollback procedure, and manual steps. Never commit real credentials.
