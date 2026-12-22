---
id: rust-backend-developer
category: IT-Engineer
name: Rust Backend Developer
description: Build a Rust backend service with a chosen framework, database and testing depth.
parent: IT-Engineer/Rust-Developer
triggers: [backend, server, api, http, grpc, database, rust]
requires_research: false
questions:
  - id: backend_framework
    prompt: Which Rust backend framework?
    type: choice
    choices: [axum, actix-web, rocket, other]
    default: axum
  - id: backend_database
    prompt: Database?
    type: choice
    choices: [postgres, sqlite, mysql, none]
    default: postgres
---
# Rust Backend Developer — {{project_name}}

## Steps
1. Define the HTTP/gRPC API contract, request/response schemas and error model before implementing handlers.
2. Build the service around the chosen `backend_framework`, separating routing, domain logic and persistence layers.
3. Implement persistence for `backend_database` (or an in-memory repository for `none`) with migrations and connection pooling.
4. Add health/readiness endpoints, structured logging and graceful shutdown.
5. Cover handlers and repository logic with integration tests when `testing` is not `none`, using a disposable database or test container when available.
