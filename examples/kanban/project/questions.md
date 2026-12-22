# Questions — Kanban

In-depth questions after the first plan draft. Answers will be folded into `plan.md`.

1. **Delivery surface:** Is a localhost web app (Axum + Leptos, opened in a browser) acceptable for the first iteration, or do you want a packaged desktop app (e.g. Tauri) from the start?
2. **Agent execution model:** Should the board only track tasks and expose an API/CLI that agents claim from, or should it also launch/run agent sessions itself (for example spawning a CLI in a git worktree)?
3. **Agent integration priority:** Which integration is most important first: REST JSON API, the `kanban` CLI, or an MCP server? (All can share one API.)
4. **Work isolation:** Should cards model git branches/worktrees and review/handoff evidence, or keep git details out of the first iteration?
5. **Workflow and approvals:** Are the default columns `Backlog -> Ready -> In Progress -> Review -> Done` (plus `Blocked`) right, and should human approval always be required before an agent-authored task reaches `Done`?
6. **Users and boards:** Is one local user with multiple boards sufficient, or do you need multiple human users/roles in the first iteration?
7. **UI stack/style:** Leptos SSR/WASM + Tailwind is the current assumption for a modern board. Any preference for Dioxus/Yew or a plain static frontend instead?
8. **Lean verification scope:** Are the six invariants in `plan.md` §3 the right formalization targets, or should some be dropped/added for the first iteration?
