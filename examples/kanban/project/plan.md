# Plan — Kanban

> MoonLander planning handoff for the worker agent. This plan is authoritative for the
> generated project; the worker agent implements it. MoonLander does not create app
> code or run builds/tests.

## 1. Goal and scope

Build a simple, modern, Jira-like **local Kanban board** that manages the full software
lifecycle for human developers and AI agents together.

### In scope (first iteration)

- Multiple boards; each board has ordered columns/statuses, a backlog, and configurable
  WIP limits.
- Task cards with title, description, priority, labels, estimate, assignee (human or
  agent), parent/epic, due date, position, comments, and activity history.
- Branch/worktree metadata on cards (`branch`, `worktree_path`, `base_commit`,
  `head_commit`) and handoff evidence for agent work.
- Board view with drag/drop between columns, WIP-limit enforcement, swimlanes by
  assignee or epic, filters/search, quick-add, and a task detail drawer.
- Lifecycle workflow: `Backlog -> Ready -> In Progress -> Review -> Done`, plus
  `Blocked`; explicit transition rules and human approval for accepting agent work.
- Agent integration: local REST JSON API + Rust CLI + MCP server for listing, claiming,
  updating, commenting, moving, and heartbeating tasks; agents identify as agent
  actors.
- Desktop delivery via Tauri 2 wrapping the Leptos UI and local Rust backend; no cloud
  dependency; backend binds to `127.0.0.1` internally.
- Dark/light theme and keyboard-friendly board interactions.

### Out of scope (first iteration)

- Cloud hosting, multi-tenant auth, SSO, real-time multi-user collaboration.
- Launching/spawning agent processes or creating git worktrees automatically (the
  board tracks branch/worktree metadata and handoff evidence; agents work in their own
  environment).
- Mobile apps.

### Acceptance criteria

1. A user can create a board, configure columns/WIP limits, add tasks, drag tasks
   between columns, and see changes persisted after restart.
2. Moving a task to a column at its WIP limit is rejected with a clear error.
3. An agent can authenticate as a local agent actor (token/header), claim a ready task,
   update status, add comments, and release/heartbeat it through the REST API, CLI, and
   MCP server.
4. The workflow enforces allowed transitions and board approval policy (default:
   human approval required for agent-authored tasks before `Done`).
5. The board UI is responsive and usable at desktop and tablet widths, with a task
   detail drawer, branch/worktree metadata, handoff evidence, and dark/light themes.
6. The app runs as a packaged Tauri desktop application with the local backend and UI.
7. `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings`,
   `cargo test --workspace`, the UI build, the Tauri build, and `lake build` (formal
   module) are runnable and reported by the worker agent.
8. Lean 4 formalization states and proves the six core invariants (or lists explicit
   remaining `sorry` obligations).

## 2. Stack and toolchain

- **Language:** Rust stable (`rust_toolchain=stable`), committed `Cargo.lock`.
- **Workspace:** Cargo workspace with:
  - `crates/kanban-core` — pure domain types, workflow transitions, validation, WIP,
    ordering, approval, and lease rules; no async or database dependencies.
  - `crates/kanban-server` — Axum 0.8 + Tokio HTTP server, SQLx 0.8 + SQLite
    persistence, REST API, SSE/live updates if needed, serves the UI assets.
  - `crates/kanban-ui` — Leptos 0.8 SSR + WASM UI built with `cargo-leptos`; Tailwind
    CSS for the modern board layout.
  - `crates/kanban-cli` — `kanban` CLI for agents/developers talking to the local API.
  - `crates/kanban-mcp` — MCP server adapter exposing board/task/agent tools over the
    local API (stdio transport first).
  - `src-tauri/` — Tauri 2 desktop shell that starts the local backend and renders the
    Leptos UI; ships the packaged app.
  - `migrations/` — SQLx SQLite migrations.
  - `formal/` — Lean 4 Lake project for invariants.
- **Persistence:** SQLite via SQLx, WAL mode, foreign keys enabled, busy timeout,
  migrations on startup. Use runtime-checked queries (`sqlx::query` / `query_as`) or
  committed offline query metadata so builds do not require a live database.
- **HTTP:** bind `127.0.0.1:7878` by default (configurable via env/flag); no cloud
  auth. Browser UI uses same-origin session/local token; non-browser agents (CLI/MCP)
  use an `Authorization: Bearer <token>` header from local config. In the Tauri shell,
  the backend runs as a managed local service and the webview loads the local UI.
- **Testing:** `cargo test --workspace` (unit + integration/edge cases), plus UI build
  and a browser smoke check. `testing=thorough` requires unit tests for core logic,
  API integration tests against a temporary SQLite file, and edge-case tests for WIP
  limits, transitions, ordering, approvals, and agent claims.
- **Formal verification:** `formal/` Lake project using Lean 4; `lake build` in the
  check loop. List any remaining `sorry`/unproven obligations in the final report.

## 3. Domain model and invariants

### Entities

- **Board:** `id`, `name`, `description`, `created_at`, `updated_at`, `archived`.
- **Column:** `id`, `board_id`, `name`, `position`, `wip_limit` (nullable), `is_done`.
- **Task:** `id`, `board_id`, `column_id`, `title`, `description`, `priority`
  (`low|medium|high|urgent`), `status` (derived from column), `position`,
  `assignee_kind` (`human|agent|none`), `assignee_id`, `epic_id` (nullable),
  `labels`, `estimate`, `due_date`, `branch`, `worktree_path`, `base_commit`,
  `head_commit`, `created_at`, `updated_at`, `version`.
- **Handoff evidence:** structured handoff records attached to a task (summary,
  changed files/commits, test results, links/paths) stored as JSON/comment metadata and
  shown in the task drawer.
- **Board approval policy:** `approval_policy` (`agent-authored|always|configurable`),
  default `agent-authored`; `configurable` allows per-board override.
- **Comment:** `id`, `task_id`, `author_kind`, `author_id`, `body`, `created_at`.
- **Activity:** `id`, `task_id`, `actor_kind`, `actor_id`, `action`, `detail_json`,
  `created_at`.
- **Agent session/lease:** `id`, `task_id`, `agent_id`, `token_hash` (or actor id),
  `claimed_at`, `last_heartbeat_at`, `released_at`.
- **Approval:** `id`, `task_id`, `requested_by`, `approved_by`, `state`
  (`pending|approved|rejected`), `reason`, timestamps.

### Workflow

- Default columns: `Backlog`, `Ready`, `In Progress`, `Review`, `Done`; optional
  `Blocked` column or status flag.
- Allowed transitions:
  - `Backlog <-> Ready`
  - `Ready <-> In Progress`
  - `In Progress <-> Review`
  - `Review <-> In Progress` (changes requested)
  - `Review -> Done` only after approval according to the board's `approval_policy`
    (default `agent-authored`: agent-authored tasks require human approval; `always`
    requires approval for all tasks; `configurable` allows per-board override)
  - any active column <-> `Blocked`
- Moving to a column with `wip_limit` is rejected when the target column already has
  `wip_limit` tasks.
- Task ordering within a column is a strict total order via `position`; moves update
  positions transactionally.

### Core invariants (Lean targets)

1. **Membership:** every task belongs to exactly one board and one column, and that
   column belongs to the same board.
2. **WIP limit:** for every column with a `wip_limit`, the number of tasks in that
   column never exceeds the limit after a valid move.
3. **Transition legality:** only transitions in the allowed workflow graph can occur;
   `Done` is reachable from `Review` only with an approval record when the board's
   approval policy requires it (default: agent-authored tasks).
4. **Position order:** tasks within a column have a total order (no duplicate
   positions after normalization/reorder).
5. **Assignment:** an agent claim references a task that is in `Ready` or `In Progress`
   and not already claimed by another active agent lease.
6. **Approval:** an agent-authored task cannot be `Done` without an approved approval
   record.

## 4. API and CLI contract

### REST API (JSON, `/api`)

- `GET /api/health` — liveness/version.
- `GET /api/boards`, `POST /api/boards`, `GET/PATCH /api/boards/:id`.
- `GET /api/boards/:id/board` — board with columns, tasks, WIP counts, approval policy.
- `POST /api/boards/:id/columns`, `PATCH/DELETE /api/columns/:id`, reorder columns.
- `POST /api/boards/:id/tasks`, `GET/PATCH/DELETE /api/tasks/:id`.
- `POST /api/tasks/:id/move` — `{column_id, position}`; enforces workflow and WIP.
- `POST /api/tasks/:id/comments`, `GET /api/tasks/:id/activity`.
- `POST /api/tasks/:id/claim` / `POST /api/tasks/:id/release` /
  `POST /api/tasks/:id/heartbeat` — agent lease endpoints.
- `POST /api/tasks/:id/approvals` and `POST /api/approvals/:id/decision`.
- `GET /api/agents` — local agent actors/status.
- `POST /api/tasks/:id/handoff` — attach handoff evidence (summary, commits/files,
  test results) and branch/worktree metadata.
- Errors use a consistent JSON shape `{ "error": { "code", "message", "details" } }`
  with 4xx/5xx statuses; no panics on invalid input.

### CLI (`kanban`)

- `kanban server` — start local server (or `kanban serve`).
- `kanban boards list|create`, `kanban tasks list|create|show`.
- `kanban tasks claim <id> --agent <id>`, `kanban tasks move <id> --column <name>`,
  `kanban tasks comment <id> "..."`, `kanban tasks release <id>`.
- `kanban tasks heartbeat <id>`.
- `kanban tasks handoff <id> --summary ... --commit ... --test ...`.
- Config via env (`KANBAN_URL`, `KANBAN_TOKEN`) or flags; output human-readable table
  or `--json`.

### MCP server

- `crates/kanban-mcp` exposes the same local API as MCP tools: `list_boards`,
  `list_tasks`, `get_task`, `create_task`, `move_task`, `claim_task`, `release_task`,
  `heartbeat_task`, `comment_task`, `add_handoff`, `list_agents`.
- Start with stdio transport; optional SSE/HTTP later. The MCP server uses the same
  `KANBAN_URL`/`KANBAN_TOKEN` configuration and never bypasses domain validation.

## 5. UI plan

- **Board view:** horizontal columns with cards; drag/drop; WIP indicator
  (`count/limit`) and disabled/error state at limit; quick-add card per column.
- **Card:** title, priority badge, labels, assignee avatar/agent badge, epic tag,
  estimate, due date, activity count.
- **Task detail drawer:** edit fields, description, comments, activity timeline,
  workflow actions, approval state, agent claim/lease info, branch/worktree metadata,
  and handoff evidence.
- **Backlog view:** ordered list for grooming; move to `Ready`.
- **Filters:** search, assignee (human/agent), priority, label, epic; saved view state
  in URL/local storage.
- **Swimlanes:** group by assignee or epic (toggle).
- **Theme:** dark/light with system preference; accessible contrast; keyboard shortcuts
  (`n` new task, `/` search, `Esc` close drawer).
- **Empty/error/loading states** and optimistic UI with server reconciliation.

## 6. Implementation milestones

1. **Workspace + skeleton:** Cargo workspace, `rust-toolchain.toml` (stable), shared
   lint config, `migrations/0001_init.sql`, `kanban-core` domain types and transition
   validator with unit tests.
2. **Persistence + API:** SQLx SQLite repository, migrations, Axum router, board/task/
   column/comment/handoff endpoints, WIP/transition/order transactions, approval
   policy, integration tests with temporary SQLite.
3. **Agent lifecycle + integrations:** agent actors, claim/release/heartbeat, approval
   records, REST endpoints, `kanban` CLI, and `kanban-mcp` stdio server; tests for
   lease conflicts, stale heartbeat, approval gate, MCP tool calls.
4. **UI:** Leptos SSR/WASM shell, board view, drag/drop, task drawer (including
   branch/worktree + handoff evidence), backlog, filters, swimlanes, theme; build with
   `cargo-leptos`.
5. **Desktop shell:** Tauri 2 app in `src-tauri/` starting the local backend and
   hosting the UI; verify packaged build.
6. **Formalization:** `formal/` Lean 4 Lake project with core invariant definitions and
   theorems; `lake build`; document any remaining `sorry`.
7. **Hardening:** input validation, error shapes, logging, config, README run
   instructions, local git initialization and initial commit.

## 7. Testing plan (`testing=thorough`)

- **Unit (`kanban-core`):** transition graph, WIP checks, ordering, assignment/claim
  rules, approval rules, validation.
- **Integration (`kanban-server`):** Axum router with temporary SQLite; create/move/
  reorder tasks, WIP rejection, workflow rejection, comments/activity, agent
  claim/release/heartbeat conflicts, approval gate, malformed requests.
- **CLI tests:** argument parsing and JSON/human output against a test server or
  in-process router.
- **MCP tests:** in-process stdio JSON-RPC tests for tool discovery and core tool calls
  (list/create/move/claim/comment/handoff).
- **UI:** `cargo leptos build`; component/unit tests where practical; browser smoke
  check for create board, add task, drag/move, WIP error, task drawer (including
  branch/worktree/handoff), theme toggle.
- **Desktop:** `cargo tauri build` (or `cargo tauri dev` smoke) and verify the app
  launches the local backend and UI.
- **Commands to run after the last edit:**
  - `cargo fmt --check`
  - `cargo clippy --workspace --all-targets -- -D warnings`
  - `cargo test --workspace`
  - `cargo leptos build` (from `crates/kanban-ui` or workspace root as configured)
  - `cargo tauri build` (from `src-tauri/`)
  - `lake build` (in `formal/`)
  Report exact commands and results; list any skipped check with reason.

## 8. Formal verification plan (`formal_verification=yes`)

- Create `formal/` Lake project with `lean-toolchain` and `lakefile.toml`.
- Modules:
  - `Kanban/Model.lean` — board/column/task/status/approval/lease types.
  - `Kanban/Invariants.lean` — membership, WIP, transition, ordering, assignment,
    approval invariants.
  - `Kanban/Transitions.lean` — executable transition validator and proofs that valid
    transitions preserve invariants.
- State theorems for the core invariants listed in §3; prove them where feasible and
  explicitly list remaining `sorry` or unproven obligations in the final report.
- Keep proofs in a dedicated module and include `lake build` in the check loop.

## 9. Git and delivery

- `git_target=local`: worker agent initializes a git repository and makes an initial
  commit after the implementation and checks pass.
- Do not commit generated build artifacts, SQLite data files, or local tokens; include
  `.gitignore`.
- Deliverables: Cargo workspace, migrations, UI, CLI, tests, `formal/`, README with run
  and agent-integration instructions, and a final verification report.

## 10. Risks and mitigations

- **Scope creep (Jira parity):** keep first iteration focused on boards, tasks, WIP,
  workflow, approvals, agent API/CLI/MCP; defer sprints, custom fields, and MCP
  transports beyond stdio.
- **Leptos/cargo-leptos/Tauri toolchain friction:** pin versions in `Cargo.lock`; keep
  UI build isolated; verify Tauri packaging early; provide a fallback static/SSR path if
  WASM build fails.
- **MCP scope:** keep MCP as a thin adapter over the same local API; do not duplicate
  domain validation.
- **SQLite concurrency:** WAL + busy timeout + short transactions; serialize position
  reorders; integration-test concurrent moves.
- **Agent lease races:** transactional claim with unique active lease constraint;
  heartbeat timeout; tests for double-claim and stale lease.
- **Approval bypass:** enforce in domain transition function, not only UI; formalize
  and test.
- **Lean proof time:** formalize the six core invariants; document remaining
  obligations rather than blocking delivery.
