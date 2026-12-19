---
name: effect-af
description: Use when authoring, refactoring, or auditing TypeScript code that uses Effect (especially Effect 4 / effect@4.x) to make services, layers, typed errors, resource lifecycles, concurrency, HTTP clients, config providers, and Schema boundaries fully idiomatic — replacing manual DI bags, Promise-shaped service interfaces, AsyncLocalStorage, untyped try/catch, and nested Effect.runPromise bridges. Not for non-Effect TypeScript codebases or frontend CSS/layout tasks.
---

# Effect AF

Make Effect codebases natively Effect-first: explicit Services and Layers over AsyncLocalStorage or manual dependency bags, Effect-returning service interfaces over Promise wrappers, typed tagged errors over `try/catch`, scoped resource lifecycles over manual `finally`, enforced static fences over prose rules, and Effect Schema as the single source of truth at every boundary.

## Core Rules

1. **Check the installed Effect major version before writing code.**
   Inspect `node_modules/effect/package.json` and verify exports directly when unsure. Effect 4 differs from Effect 3 (`Context.Service` replaces `Context.Tag`, `Effect.catch` replaces `Effect.catchAll`, `Schema.toJsonSchemaDocument` + `Schema.toCodecJson` replace v3 JSON Schema helpers, and `effect/http` provides `HttpClient` + `HttpClientResponse`).
2. **Use `Context.Service` + `Layer` for every side-effecting dependency.**
   - Never pass manual `deps` bags through business logic, and never hide dependencies in `AsyncLocalStorage` (ALS) or module singletons.
   - Express dependencies in the Effect `R` channel via `yield* MyService` inside `Effect.fn` / `Effect.gen`.
   - Compose the application graph once at the root (`makeAppLayer`) with `Layer.effect`, `Layer.succeed`, `Layer.provide`, `Layer.provideMerge`, and `Layer.mergeAll`.
3. **Treat configuration as a supplied, validated dependency.**
   - Parse environment settings once when building the config Layer (`Config` + `ConfigProvider`), never by scattering `process.env` reads across domain code.
   - Keep missing defaults distinct from invalid supplied values (fail Layer construction when a supplied value violates the schema).
   - Provide `ConfigProvider.fromUnknown(...)` in config parsing tests and `Layer.succeed(MyConfig, ...)` in domain behavior tests.
4. **Make service interfaces return `Effect.Effect<A, E>`, never `Promise<A>`.**
   - Wrap third-party Promise/SDK/HTTP/FS boundaries **once** inside the `*Live` Layer implementation using `Effect.tryPromise({ try: (signal) => ..., catch: (cause) => new MyTaggedError({ ... }) })`.
   - Prefer `effect/http` (`HttpClient.filterStatusOk` + `HttpClientResponse.schemaBodyJson`) over hand-rolled `fetch` + `JSON.parse`, keeping `status` and `body` failure phases distinct and testable via an in-memory `HttpClient` Layer.
   - Pass the `AbortSignal` provided by `Effect.tryPromise`'s `try: (signal) => ...` callback straight into `fetch`, `Bun.spawn`, or SDK calls so Effect fiber interruption cancels in-flight I/O automatically.
5. **Never bridge Effect → Promise → Effect.**
   - Call `Effect.runPromise` (or `Effect.runPromiseExit`) **only** at the outermost host boundary (CLI `main.ts`, HTTP handler, webhook entrypoint, or test runner).
   - Never call `Effect.runPromise` inside an `Effect.gen` / `Effect.fn` callback or inside a Promise-based lock/helper — convert the lock or resource into `Effect.acquireRelease` + `Effect.scoped` instead.
6. **Manage every handle, lock, and subprocess with `Effect.acquireRelease` and `Scope`, and recycle durable state.**
   - Databases, file descriptors, locks, browsers, and child processes belong in `Layer.effect(..., Effect.acquireRelease(...))` or `Effect.acquireUseRelease`.
   - **Steady state:** for every durable table, log, queue, or cache that accumulates data beyond one `Scope`, pair it with a deliberate retention/pruning mechanism.
7. **Handle expected failures without hiding defects.**
   - Declare expected domain refusals and transport faults with `Schema.TaggedError` / `Data.TaggedError` carrying useful diagnostic fields (`operation`, `status`, `phase`, `retryAfterMs`). Keep expected failures distinct from unexpected defects.
   - Recover selectively with `Effect.catchTag` / `Effect.catchTags`. Never put `try/catch` around `yield*` inside `Effect.gen` (it cannot catch Effect failures in `E`).
   - Use `Effect.catchCause` / `Effect.catchDefect` **only** at outer fault barriers, and always log the redacted error tag and diagnostic fields before translating into a user-facing response. Never silently turn a failed provider call into an empty result when callers need to distinguish refusal/outage from "no items".
8. **Bound concurrency, retries, and dead letters.**
   - Prefer `Effect.fn("module.operation")(function* (...) { ... })` so every meaningful operation carries a tracing span, and verify with a recording tracer that refused/failed operations fail their span.
   - Use `Effect.all(items, { concurrency: N })` and `Effect.timeout` / `Schedule` (`Schedule.exponential`, `Schedule.jittered`, `Schedule.recurs`) with an explicit retry budget and shared rate-limit awareness rather than unbounded `Promise.all` or independent per-call retry loops.
   - Only retry idempotent operations automatically; give exhausted/parked work a durable dead-letter record, a lifecycle balance check (`received = completed + ignored + failed + running`), and an explicit redrive path.
9. **Use Effect `Schema` as the single source of truth across every surface.**
   - Decode external JSON, env vars, SQLite rows, HTTP replies, and LLM tool arguments with `Schema` — never `as Record<string, unknown>` casts.
   - Project one Schema-typed capability contract to CLI, HTTP, MCP, and Code Mode rather than duplicating validation per surface. When advertising JSON Schema to LLMs via `Schema.toJsonSchemaDocument(S)`, decode arguments with `Schema.toCodecJson(S)`.
10. **Enforce the fence in code, and test that the fence still catches.**
    - Push recurring Effect rules up the enforcement ladder (compiler diagnostics, lint rules, pre-commit hooks) rather than relying only on prose.
    - Add a **planted-bug fence test** that feeds invalid Effect patterns (floating Effect, `try/catch` around `yield*` in `Effect.gen`, nested `Effect.runPromise`, `AsyncLocalStorage`) to the real checker/fence and asserts that each planted bug fails the check.
11. **Test via supplied `Layer` implementations, not global monkey-patching.**
    - Provide fake services with `Layer.succeed(MyService, ...)` or an in-memory `HttpClient` Layer, and add property/model-based tests for state machines and recovery invariants. Never add `allowXForTest` booleans inside production modules.

## Audit Workflow

When asked to run an `effect-af` pass on an existing codebase:

1. **Inventory boundaries:** List all side-effecting modules (config, DB/store, HTTP/transport, LLM/SDK, subprocess/sandbox, CLI entrypoint) and durable state accumulators.
2. **Hunt anti-patterns:** Flag `Effect.runPromise` outside entrypoints/tests, Promise-returning service interfaces, repeated `Effect.tryPromise` at call sites, `try/catch` inside `Effect.gen`, silent `catchCause` hiding defects/HTTP codes, `as` casts on external data, manual `deps` objects, unbounded retries/tables, and un-scoped resources.
3. **Refactor bottom-up:**
   - Define structured `Schema.TaggedError` / `Data.TaggedError` types per boundary.
   - Convert service interfaces (`Context.Service`) to return `Effect.Effect<A, E>`, move `Effect.tryPromise({ try: (signal) => ... })` or `effect/http` `HttpClient` into `*Live` Layers, and supply config via `ConfigProvider`.
   - Convert locks/DBs/clients to `Effect.acquireRelease` Layers and add steady-state pruning + redrive for durable queues/tables.
   - Rewrite orchestration functions with `Effect.fn`, `Effect.all`, `Effect.catchTag`, `Schedule`, and structured `Effect.log*`.
   - Add or verify the static Effect fence + a planted-bug test proving the fence still catches.
4. **Verify:** Run the repo's typecheck, strict lint, fence test, unit tests, and property/state-machine tests. Confirm zero remaining nested `Effect.runPromise` calls in `src/`.

## On-Demand Reference

Read [`references/effect-v4-patterns.md`](references/effect-v4-patterns.md) for concrete Effect 4.x code patterns, Effect 3 → 4 API differences, and curated community references (Effect source patterns, Rat Stack lore, Dillon Mulroy, Rhys / Executor, effect.website).
