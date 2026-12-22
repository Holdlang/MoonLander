# Research — Kanban

## Scope

Local, Jira-like Kanban board for a software lifecycle shared by human developers and AI agents: boards, columns/statuses, backlog, tasks, WIP limits, swimlanes, comments/activity, approvals, and a local API/CLI so agents can claim and update work.

## Facts (sourced)

### Kanban / Jira patterns

- Jira Kanban boards typically ship with `Backlog`, `Selected for Development`, `In Progress`, and `Done` columns and allow workflow configuration. ([Atlassian Kanban tutorial](https://www.atlassian.com/agile/tutorials/how-to-do-kanban-with-jira))
- WIP limits cap how many work items may be in a column and are used to expose bottlenecks. ([Atlassian Kanban boards](https://www.atlassian.com/software/jira/features/kanban-boards), [WIP limits](https://www.atlassian.com/agile/kanban/wip-limits))
- Swimlanes are horizontal groupings of work items, commonly by assignee or epic. ([Configure swimlanes](https://support.atlassian.com/jira-software-cloud/docs/configure-swimlanes))
- Backlog is a separate planning surface in Jira Kanban, and board view settings (sidebar, card fields, swimlanes) are configurable. ([Use your kanban backlog](https://support.atlassian.com/jira-software-cloud/docs/use-your-kanban-backlog), [Customize board/backlog](https://support.atlassian.com/jira-software-cloud/docs/customize-your-view-of-the-board-and-backlog))

### Agent-oriented Kanban / task boards

- Existing local-first agent Kanban tools commonly use SQLite + a local HTTP API and integrate agents through MCP or OpenAPI/JSON; they run on localhost without cloud auth. ([agent-kanban](https://github.com/nerkoman/agent-kanban))
- Some agent task boards use a status flow such as Backlog / To Do / In Progress / Review / Done, and treat moves as workflow decisions with required conditions (e.g., approval before Done). ([AgentWorks board](https://agent-works.ai/docs/board/overview), [PortBay task board](https://docs.portbay.app/guides/task-board), [Rowset task board](https://rowset.app/blog/ai-agent-task-management))
- Human approval is commonly required for commitments such as priority changes, assignment changes, or accepting agent-completed work. ([Remnus](https://www.remnus.com/docs/ai-agent-manage-kanban-board), [Society AI tasks](https://docs.societyai.com/docs/work/tasks))

### Rust stack

- Axum is a widely used Tokio-based Rust web framework; SQLite with SQLx is a common lightweight local persistence choice. ([Axum + SQLite single-file API](https://hamy.xyz/blog/2026-03_rust-webapi-db))
- Leptos is a Rust full-stack framework with fine-grained reactivity, SSR, and WASM hydration; `cargo-leptos` is its build tool. ([Leptos GitHub](https://github.com/leptos-rs/leptos), [Rust web frameworks overview](https://blog.logrocket.com/top-rust-web-frameworks))
- A full-stack Rust Kanban reference uses Leptos SSR/WASM + Axum + SQLx/SQLite (WAL, single writer + read pool). ([lanes](https://github.com/litvancom/lanes))
- Tauri can package a Rust web UI/backend as a desktop app, but it is optional for a localhost web app. ([Tauri + Leptos starter](https://github.com/codeitlikemiley/tauri-leptos-ssr))

## Assumptions (not externally verified)

- `[INFERENCE]` The target is a single-user local application bound to `127.0.0.1`, with no cloud auth in the first iteration.
- `[INFERENCE]` A localhost web app (Axum + Leptos SSR/WASM + SQLite) is preferred over desktop packaging for the first iteration; Tauri can be added later.
- `[INFERENCE]` Agents integrate through a local REST JSON API and a small Rust CLI; an MCP adapter can be added later without changing the domain model.
- `[INFERENCE]` “Modern looking” means a clean responsive board with drag/drop, dark/light theme, keyboard shortcuts, and a task detail drawer; no external design system is mandated.
- `[INFERENCE]` A board is single-user/shared by humans and agents; multi-tenant auth and remote collaboration are out of scope for the first iteration.

## Open questions for the user

- Should the board launch/run agents itself (spawning CLI sessions/worktrees), or only track tasks and expose an API/CLI that agents claim from?
- Is a localhost web app acceptable, or is a packaged desktop app required?
- Which agent integration is most important first: CLI, REST API, MCP, or all?
- Are multiple users/boards needed in the first iteration, or is one local user + multiple boards enough?
- Should worktree/branch isolation be modeled on cards?
