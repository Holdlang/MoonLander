---
id: api-designer
category: IT-Engineer
name: API Designer
description: Design an API contract, schemas, authentication, versioning and examples.
triggers: [api, rest, graphql, grpc, openapi, endpoint, contract, schema]
requires_research: false
questions:
  - id: protocol
    prompt: API protocol?
    type: choice
    choices: [rest, graphql, grpc, mixed]
    default: rest
  - id: api_style
    prompt: API style?
    type: choice
    choices: [resource-oriented, rpc, event-driven]
    default: resource-oriented
  - id: auth
    prompt: Authentication method?
    type: choice
    choices: [none, api-key, oauth2, jwt, session]
    default: jwt
  - id: data_store
    prompt: Primary data store?
    type: choice
    choices: [none, postgres, mysql, sqlite, mongodb, other]
    default: postgres
  - id: versioning
    prompt: Versioning strategy?
    type: choice
    choices: [none, url, header]
    default: url
  - id: spec_format
    prompt: Contract/spec format?
    type: choice
    choices: [openapi, asyncapi, protobuf, graphql-sdl, markdown]
    default: openapi
  - id: include_examples
    prompt: Include request/response examples?
    type: bool
    default: yes
---
# API Designer — {{project_name}}

## Steps
1. Clarify consumers, use cases, data model, authorization boundaries, and constraints; list resources/operations and their owners.
2. Design the API surface for `protocol` and `api_style`: naming, resource/RPC shape, pagination, filtering, sorting, errors, and idempotency.
3. Define request/response schemas, validation rules, and error catalog; make invalid states and failure modes explicit.
4. Define authentication/authorization for `auth`, rate limiting, caching, and how the `data_store` affects consistency and transactions.
5. Choose the `versioning` strategy and document compatibility/evolution rules, deprecation policy, and migration notes.
6. Write the contract in `spec_format` (`openapi.yaml`, `asyncapi.yaml`, `.proto`, GraphQL SDL, or `api-design.md`).
7. When `include_examples` is `yes`, add representative request/response and error examples for every operation.
8. Write `api-design.md` with decisions, assumptions, open questions, security notes, and next implementation steps. Do not implement the server unless asked.
